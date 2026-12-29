# The NextAgent Algorithm

NextAgent is a **progress-driven routing layer**. Most multi-agent frameworks route
by *task type* ("this looks like a coding task, send it to the coder"). NextAgent
instead routes by *solution state*: at every step it asks **"given where the solution
is right now, which agent is most likely to create the next meaningful unit of
progress?"** That single question is the whole product. The rest of this document
explains how it is answered.

The core is pure Python standard library — no runtime dependencies, Python >= 3.9.

## Why route by state instead of by task

A fixed pipeline encodes the *expected* path through a problem. Real problems
deviate: the first root-cause hypothesis is wrong, the first fix fails, a verification
step uncovers a new gap. When that happens a pipeline either stalls or has to cycle the
whole sequence again to get back to an earlier agent. Routing by state has no such
constraint — if the state now needs the diagnostician again, the diagnostician scores
highest again, and control jumps straight back to it.

See [examples/benchmark.py](https://github.com/vinayad/NextAgent/blob/main/examples/benchmark.py) for the flagship comparison on a
production-incident scenario where the first hypothesis is wrong and the first fix
fails:

| Strategy | Steps | No-op steps | Cost | Final confidence |
|---|---|---|---|---|
| NextAgent (progress-aware) | 8 | 1 | 9.5 | 0.96 |
| Fixed pipeline | 12 | 5 | 13.0 | 0.96 |
| Random selection (avg 8 seeds) | 42.2 | 35.5 | 47.3 | 0.96 |

All three reach the same final confidence; NextAgent gets there with the fewest steps
and the least wasted work. The one NextAgent no-op is the failed-fix attempt that *any*
responder must make — it is honest, not avoidable.

## The loop

State flows through [`State`](https://github.com/vinayad/NextAgent/blob/main/nextagent/state.py): a goal, a confidence in `[0, 1]`,
a list of open [`Gap`](https://github.com/vinayad/NextAgent/blob/main/nextagent/state.py)s (each with `tags` and a `severity`),
a history of [`Step`](https://github.com/vinayad/NextAgent/blob/main/nextagent/state.py)s, a shared `blackboard`, and accumulated
cost. Each tick of the engine ([`engine.py`](https://github.com/vinayad/NextAgent/blob/main/nextagent/engine.py)) does this:

```text
state = State(goal, confidence=initial_confidence, gaps=initial_gaps)
while not policy.should_stop(state):
    decision = selector.select(state, agents, realized=success_multipliers)
    if decision.chosen is None:           # no agent scores positive
        stop_reason = "exhausted"; break
    agent  = decision.chosen
    result = agent.act(state)             # -> AgentResult

    # apply the result to the state
    confidence_before = state.confidence
    state.confidence  = result.confidence if result.confidence is not None else state.confidence
    for gid in result.resolved_gaps: state.resolve_gap(gid)
    for gap in result.new_gaps:      state.add_gap(gap)
    state.blackboard.update(result.artifacts)
    state.total_cost += result.cost

    # score how much progress actually happened, then learn from it
    delta = evaluator.score(confidence_before, state.confidence, gap_reduction, cost, risk)
    success_multipliers[agent] = update_ema(agent, delta)   # realized-success feedback
    state.history.append(Step(agent, ..., progress_delta=delta, ...))
return RunResult(state, trace, stop_reason, steps, total_cost, final_confidence)
```

Two scoring stages bracket each agent run: **selection** decides who goes *next* (a
prediction), and the **progress evaluator** measures what *actually* happened (the
ground truth). The gap between them is the learning signal.

## Selection score

[`Selector.select`](https://github.com/vinayad/NextAgent/blob/main/nextagent/selector.py) computes a [`Score`](https://github.com/vinayad/NextAgent/blob/main/nextagent/selector.py)
per candidate agent:

```text
score = relevance * reliability  -  cost_weight * cost  -  redundancy_penalty
```

The agent with the highest score is chosen. If no agent scores positive, the run stops
as `exhausted`.

### relevance — does this agent address what's open?

`relevance = sum(gap.severity for open gap whose tags intersect agent.handles_tags)`

It is the total severity this agent can speak to *right now*. An agent that handles
`{"db", "latency"}` is irrelevant to a state whose only open gap is tagged `{"auth"}`
(relevance 0) and highly relevant once a `{"db"}` gap with severity 2.0 opens.

### reliability — how trustworthy is this agent, adjusted by track record?

`reliability = capability.reliability * realized_success_multiplier`

The static `reliability` (default `0.8`) is the author's prior. The multiplier is an
**EMA over realized progress deltas**: it starts at `1.0` and is bounded to
`[0.2, 2.0]`. An agent that keeps delivering real progress drifts above `1.0` and gets
preferred; one that keeps producing no-ops decays toward `0.2` and gets routed around.
This is how a failed first fix stops the engine from blindly retrying the same agent.

### cost — penalize expensive agents proportionally

`- cost_weight * cost` discounts an agent by its declared `cost` scaled by
`cost_weight` (default `0.1`). With the default weight a cost of 1.0 shaves 0.1 off the
score — enough to break ties between two otherwise-equal agents, not enough to block a
clearly-relevant expensive agent.

### redundancy — don't spin on the same agent

`redundancy_penalty` (default `0.5`) is subtracted only if this agent **ran last step
and that step stalled** (progress below `stall_threshold`, default `0.03`). It nudges
the engine to try a different agent after a flat result, while still allowing a return
later once the state has changed.

### Worked mini-example

State has two open gaps: `G1 {db} severity 2.0` and `G2 {docs} severity 0.5`.
Two candidates:

- `dba` — `handles_tags={db}`, `reliability=0.8`, `cost=2.0`, EMA `1.0`
- `writer` — `handles_tags={docs}`, `reliability=0.8`, `cost=0.5`, EMA `1.0`

With `cost_weight=0.1`, neither ran last step (no redundancy penalty):

```text
dba    = (2.0 * 0.8) - 0.1*2.0 = 1.60 - 0.20 = 1.40
writer = (0.5 * 0.8) - 0.1*0.5 = 0.40 - 0.05 = 0.35
```

`dba` is chosen — the high-severity `db` gap dominates even though `dba` costs more.
If `dba` then runs and stalls, its EMA drops and a `0.5` redundancy penalty applies next
tick, so the engine reconsiders `writer` instead of grinding on `dba`.

## Progress delta

After a step, [`ProgressEvaluator.score`](https://github.com/vinayad/NextAgent/blob/main/nextagent/evaluator.py) measures realized
progress:

```text
delta = w_confidence*confidence_gain + w_gap*gap_reduction - w_cost*cost - w_risk*risk
```

Defaults: `w_confidence=1.0`, `w_gap=0.5`, `w_cost=0.05`, `w_risk=0.2`. `confidence_gain`
is the increase in state confidence; `gap_reduction` is severity-weighted gaps closed;
`cost` and `risk` come off the [`AgentResult`](https://github.com/vinayad/NextAgent/blob/main/nextagent/agent.py). A step that raises
confidence and closes a gap scores high; a step that costs a lot, opens risk, and moves
nothing scores near zero or negative — a **no-op**.

### Why realized delta feeds back into reliability

Selection is a *forecast* made from priors. The delta is what *actually* happened. By
feeding the realized delta into each agent's EMA multiplier, the selector's future
forecasts are corrected by observed reality: predicted-good-but-actually-flat agents lose
standing, and quietly-effective agents gain it. The system tunes itself within a single
run without any model training — it is just an exponential moving average over a scalar.

## Stuckness and stopping

[`StopPolicy.should_stop`](https://github.com/vinayad/NextAgent/blob/main/nextagent/policies.py) is checked at the top of every loop
and returns a [`StopReason(code, detail)`](https://github.com/vinayad/NextAgent/blob/main/nextagent/policies.py). Stuckness uses
`State.is_stuck(window, threshold)` / `recent_progress(window)`: if the summed progress
delta over the last `stuck_window` steps (default `3`) is below `stuck_threshold`
(default `0.02`), the solution has flatlined and the run halts rather than burning budget.

`StopReason` codes:

- **solved** — `state.confidence >= target_confidence` (default `0.9`).
- **no_gaps** — no open gaps remain; the work is done even if confidence is short of target.
- **budget_steps** — `max_steps` reached (default `25`).
- **budget_cost** — `total_cost >= max_cost` (default effectively unbounded, `1e9`).
- **stuck** — recent progress flatlined (see above).
- **exhausted** — the selector found no agent with a positive score; nothing left to try.

## Tuning

A few knobs cover most situations:

- **`cost_weight`** (selector, default `0.1`) — raise it when agents have very different
  costs and you want the cheap-but-adequate agent preferred; lower it toward `0` when you
  only care about progress.
- **evaluator weights** — raise `w_gap` if closing gaps matters more than raw confidence;
  raise `w_risk` to make risky steps register as smaller progress (which also pulls the
  agent's EMA down faster).
- **`stuck_threshold` / `stuck_window`** (policy) — lower the threshold or widen the
  window for problems with naturally slow, lumpy progress so the engine doesn't give up
  too early; tighten them to fail fast on cheap experiments.
- **`redundancy_penalty` / `stall_threshold`** (selector) — increase the penalty to force
  more aggressive diversification after a flat step; raise the stall threshold if you
  consider small gains to be stalls.

Start from the defaults — they produce the benchmark numbers above — and adjust one knob
at a time while watching the trace (`str(result)` renders it).
