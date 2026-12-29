# Architecture

NextAgent is a progress-driven **routing layer** for multi-agent systems. It does not
run models, manage prompts, or own your tools. Its single job is to answer one question
on every step: *given the current state of the solution, which agent is most likely to
create the next meaningful progress?*

The core is **pure Python standard library** with zero runtime dependencies (Python
>=3.9). Everything below is plain dataclasses and small, pure functions — easy to read,
test, fork, and reason about.

## Module layout

The package lives in [`nextagent/`](https://github.com/vinayad/NextAgent/tree/main/nextagent) and splits into seven small modules,
each with one responsibility.

| Module | Type(s) | Responsibility |
| --- | --- | --- |
| [`state.py`](https://github.com/vinayad/NextAgent/blob/main/nextagent/state.py) | `State`, `Gap` | The shared, evolving solution state: goal, confidence, open `Gap`s, history, and a free-form `blackboard`. Helpers: `open_gaps()`, `open_tags()`, `add_gap()`, `resolve_gap()`, `recent_progress(window)`, `is_stuck(window, threshold)`. |
| [`agent.py`](https://github.com/vinayad/NextAgent/blob/main/nextagent/agent.py) | `Agent`, `Capability`, `AgentResult`, `function_agent` | The unit of work. An `Agent` implements `act(state) -> AgentResult`. A `Capability` declares `handles_tags`, `cost`, and `reliability`. `AgentResult` reports `summary`, `confidence`, `resolved_gaps`, `new_gaps`, `artifacts`, `cost`, and `risk`. |
| [`selector.py`](https://github.com/vinayad/NextAgent/blob/main/nextagent/selector.py) | `Selector`, `Score`, `Decision` | Scores every agent against the current state *before* running it and returns a `Decision` (`.chosen`, `.scores`, `.note`, `.rationale()`). |
| [`evaluator.py`](https://github.com/vinayad/NextAgent/blob/main/nextagent/evaluator.py) | `ProgressEvaluator` | Scores the *realized* progress delta of a step *after* it runs. |
| [`policies.py`](https://github.com/vinayad/NextAgent/blob/main/nextagent/policies.py) | `StopPolicy`, `StopReason` | Decides when to stop the loop and why. |
| [`trace.py`](https://github.com/vinayad/NextAgent/blob/main/nextagent/trace.py) | `Trace`, `TraceEvent`, `Step` | Records each step for inspection and rendering. |
| [`engine.py`](https://github.com/vinayad/NextAgent/blob/main/nextagent/engine.py) | `NextAgent`, `RunResult` | Owns the loop that wires the others together. |

## Data flow through one step

The engine ([`NextAgent.run`](https://github.com/vinayad/NextAgent/blob/main/nextagent/engine.py)) loops over a single `State`,
mutating it in place and appending a `Step` per iteration until the `StopPolicy` says
to halt.

```
                       ┌─────────────────────────────────────────────┐
                       │                  State                        │
                       │  goal · confidence · gaps · history ·         │
                       │  blackboard · total_cost                      │
                       └───────────────┬───────────────────────────────┘
                                       │  (read)
                                       v
                            ┌──────────────────────┐
            realized ─────► │      Selector        │   score = relevance * reliability
            success         │  .select(state,      │           - cost_weight*cost
            multipliers     │   agents, realized)  │           - redundancy_penalty
                            └──────────┬───────────┘
                                       │  Decision.chosen  (None -> "exhausted")
                                       v
                            ┌──────────────────────┐
                            │     Agent.act(state) │   any State -> AgentResult callable
                            └──────────┬───────────┘
                                       │  AgentResult
                                       v
                            ┌──────────────────────┐
                            │   apply to State     │   resolve/open gaps, set confidence,
                            │                      │   merge artifacts, add cost
                            └──────────┬───────────┘
                                       │
                                       v
                            ┌──────────────────────┐
                            │  ProgressEvaluator   │   delta = w_confidence*conf_gain
                            │  .score(...)         │         + w_gap*gap_reduction
                            └──────────┬───────────┘         - w_cost*cost - w_risk*risk
                                       │  progress_delta
                                       v
                            ┌──────────────────────┐
                            │ realized-success     │   EMA per agent, starts 1.0,
                            │ multiplier update    │   bounded 0.2 .. 2.0
                            └──────────┬───────────┘
                                       │  (feeds back into Selector next step)
                                       v
                            ┌──────────────────────┐
                            │     StopPolicy       │   solved · no_gaps · budget_steps ·
                            │  .should_stop(state) │   budget_cost · stuck · exhausted
                            └──────────┬───────────┘
                                       │  loop / stop
                                       v
                                  RunResult
```

Concretely, per iteration:

1. **Select.** The `Selector` scores each agent. `relevance` is the sum of `severity`
   over open gaps whose tags intersect the agent's `handles_tags`; `reliability` is the
   capability's `reliability` times its realized-success multiplier. A
   `redundancy_penalty` applies if the agent ran last step and that step stalled. The
   highest positive score wins; if none is positive the run stops as `exhausted`.
2. **Act.** The chosen agent's `act(state)` returns an `AgentResult`.
3. **Apply.** The engine resolves/opens gaps, updates confidence, merges `artifacts`
   into the blackboard, and accumulates cost on the `State`.
4. **Evaluate.** The `ProgressEvaluator` computes the realized `progress_delta`.
5. **Learn.** That agent's realized-success multiplier is nudged (EMA) toward whether
   it actually produced progress — so an agent that keeps no-op'ing is down-weighted.
6. **Record & check.** A `Step` is appended to the `Trace`; the `StopPolicy` decides
   whether to continue.

## Why this beats type-based routing

The selector reads *state*, not *task type*. When the first root-cause hypothesis is
wrong and the first fix fails, NextAgent routes straight back to the agent the state now
needs instead of cycling a whole pipeline. See [`examples/benchmark.py`](https://github.com/vinayad/NextAgent/blob/main/examples/benchmark.py):
on the incident scenario NextAgent finishes in **8 steps / 1 no-op / cost 9.5**, versus a
fixed pipeline at **12 / 5 / 13.0** and random selection at **42.2 / 35.5 / 47.3** (avg of
8 seeds) — all reaching final confidence **0.96**. The single NextAgent no-op is the
failed-fix attempt any responder must make.

## Extension points

Every collaborator is injected through `NextAgent(agents, *, selector=, evaluator=,
policy=)`, so you override exactly what you need and keep the rest.

- **Custom `Agent`.** Subclass `Agent` and implement `act(state) -> AgentResult`, or wrap
  a plain function with `function_agent(name, fn, *, handles_tags, cost, reliability,
  description)`. An agent is *just* a `State -> AgentResult` callable — nothing more.
- **Custom `Selector`.** Implement `select(state, agents, realized=None) -> Decision`.
  The default tunes via `cost_weight`, `redundancy_penalty`, and `stall_threshold`. For
  contrast, [`examples/baselines.py`](https://github.com/vinayad/NextAgent/blob/main/examples/baselines.py) ships `FixedOrderSelector`
  (static pipeline) and `RandomSelector` — both plug into the *same* engine, which is how
  the benchmark stays apples-to-apples.
- **Custom `ProgressEvaluator`.** Re-weight what "progress" means via `w_confidence`,
  `w_gap`, `w_cost`, `w_risk`, or replace `score(...)` entirely (e.g. to reward closing
  high-severity gaps first).
- **Custom `StopPolicy`.** Implement `should_stop(state) -> StopReason | None`. The
  default exposes `target_confidence`, `max_steps`, `max_cost`, `stuck_window`, and
  `stuck_threshold`.

## Plugging in LLM and framework agents

Because the contract is the minimal `State -> AgentResult`, NextAgent stays dependency-free
while integrating anything. An LLM agent reads what it needs from `state.goal`,
`state.open_gaps()`, and `state.blackboard`, calls your model or framework (LangChain,
an HTTP API, a tool, a shell command), and returns an `AgentResult` summarizing what it
did and which gaps it resolved or opened. The routing core never imports those libraries —
they live entirely inside your `act()`. See
[`examples/03_llm_agents.py`](https://github.com/vinayad/NextAgent/blob/main/examples/03_llm_agents.py) for the pattern.
