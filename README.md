<div align="center">

# NextAgent

### Always choose the next best agent.

**Progress-driven orchestration for AI systems.** NextAgent selects the most impactful agent based on solution state, confidence gaps, and expected progress — not on a fixed plan.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/tests-passing-brightgreen.svg)](tests/)
[![Dependencies: 0](https://img.shields.io/badge/core%20dependencies-0-success.svg)](pyproject.toml)
[![Status: alpha](https://img.shields.io/badge/status-alpha-orange.svg)](#roadmap)

</div>

---

Most multi-agent systems ask:

> **“What task is this? Which agent handles it?”**

NextAgent asks a different, harder question:

> **“Given what we know *right now*, which agent is most likely to create the next meaningful progress?”**

That one shift makes agent systems **more adaptive, cheaper, and far less likely to get stuck** — because the router reacts to the *state of the solution*, not to a script written before the problem was understood.

NextAgent is a **lightweight routing layer**, not another heavyweight framework. The core is **pure Python standard library — zero dependencies**. Your agents can be plain functions, tool calls, LLM calls, or whole crews from LangGraph / CrewAI / AutoGen / the OpenAI Agents SDK. NextAgent only decides *which one runs next*.

---

## Why it matters (a real benchmark, not a toy)

A production incident where **the first root-cause hypothesis is wrong and the first fix fails** — so the plan *has* to change mid-flight. Same agents, same engine, same stop policy. Only the routing strategy differs:

| Strategy | Steps | Wasted (no-op) steps | Cost | Final confidence |
|---|---:|---:|---:|---:|
| **NextAgent** (progress-aware) | **8** | **1** | **9.5** | 0.96 |
| Fixed pipeline (hand-written order) | 12 | 5 | 13.0 | 0.96 |
| Random selection (avg of 8 seeds) | 42.2 | 35.5 | 47.3 | 0.96 |

> NextAgent solves it in **33% fewer steps than a hand-written pipeline** and **~5× fewer than random** — and its single "wasted" step is the failed fix itself, which *any* responder must attempt before learning it's wrong. The numbers are produced by the simulation, not hand-tuned. Reproduce them:
>
> ```bash
> python examples/benchmark.py
> ```

When the plan needs to change, the fixed pipeline can't jump back to an earlier agent without cycling through every step again. NextAgent routes **straight to the agent the current state needs**.

---

## 30-second quickstart

```bash
git clone https://github.com/vinayad/NextAgent.git
cd NextAgent
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

```python
from nextagent import AgentResult, Gap, NextAgent, function_agent

# An agent is just a function: look at the state, return what you changed.
def researcher(state):
    return AgentResult(summary="gathered requirements", confidence=0.4,
                       resolved_gaps=["unclear-requirements"],
                       new_gaps=[Gap("no-draft", "write a draft", tags={"writing"})])

def writer(state):
    return AgentResult(summary="wrote a first draft", confidence=0.7,
                       resolved_gaps=["no-draft"],
                       new_gaps=[Gap("unreviewed", "review it", tags={"review"})])

def critic(state):
    return AgentResult(summary="reviewed and approved", confidence=0.95,
                       resolved_gaps=["unreviewed"])

engine = NextAgent(agents=[
    function_agent("researcher", researcher, handles_tags={"research"}),
    function_agent("writer",     writer,     handles_tags={"writing"}),
    function_agent("critic",     critic,     handles_tags={"review"}),
])

result = engine.run(
    "Produce a reviewed report",
    initial_gaps=[Gap("unclear-requirements", "what is done?", tags={"research"})],
)
print(result)   # renders the full decision trace
```

---

## The decision trace — see *why* every agent was chosen

NextAgent records each routing decision with its full score breakdown. This is the thing you screenshot, and the thing you stare at when a run goes sideways:

```
[ 4] risk               Δ+0.325 ▰▰▰▰▰▰▰▰▰▰ conf=0.65 gaps=1
     ↳ risk: score=+0.750 (relevance=1.00 x reliability=0.80 - cost=0.50 - redundancy=0.00)  | next best: mitigation: score=+0.280 (...)
       risk: low blast radius, safe to roll out behind a flag
[ 5] mitigation         Δ-0.680 ▱▱▱▱▱▱▱▱▱▱ conf=0.65 gaps=2
     ↳ mitigation: score=+0.280 (relevance=0.60 x reliability=0.80 - cost=2.00 - redundancy=0.00)  | ...
       mitigation(v1): bumped pool size — errors persist, fix FAILED
[ 6] hypothesis         Δ+0.270 ▰▰▰▰▰▰▰▰▰▱ conf=0.72 gaps=1
     ↳ hypothesis: score=+0.540 (...)  ← routed back here the instant the failed fix reopened the gap
       hypothesis(v2): real cause is a leaked DB session, not pool size
```

---

## How it works

NextAgent runs a tight, progress-aware loop:

```
while not should_stop(state):
    decision = selector.select(state, agents)   # score every agent's *expected* progress
    if decision.chosen is None:                  # nothing relevant left to try
        break
    result = decision.chosen.act(state)          # run the popped agent
    apply(result, state)                         # resolve/open gaps, update confidence
    delta = evaluator.score(before, state)       # measure *realized* progress
    update_realized_success(decision.chosen)     # reward levers that deliver
```

**Selection** scores each candidate agent *before* running it:

```
score = relevance          # do its skills match the open gaps? (weighted by severity)
      * reliability         # static prior × its realized track record this run
      - cost_weight * cost  # cheaper is better
      - redundancy_penalty  # don't re-run an agent that just stalled
```

**Progress** is scored *after* each step:

```
delta = w_conf * confidence_gain
      + w_gap  * gap_reduction
      - w_cost * cost
      - w_risk * risk
```

**Stopping** is progress-aware too: the loop ends when confidence hits target, no gaps remain, the budget is spent, or the run is **stuck** (recent progress flatlines) — so it bails instead of burning the budget spinning in place.

Full write-up in [docs/algorithm.md](docs/algorithm.md) and [docs/architecture.md](docs/architecture.md).

---

## Core concepts

| Concept | What it is |
|---|---|
| **`State`** | The single source of truth: goal, confidence, open `Gap`s, history, blackboard memory. |
| **`Gap`** | An unresolved sub-problem with `tags`. Agents resolve gaps and open new ones. |
| **`Agent` / `Capability`** | Anything that acts on the state. Its capability declares the gap *tags* it handles, plus cost and reliability. |
| **`Selector`** | The core idea — scores agents by *expected forward progress* and pops the best. |
| **`ProgressEvaluator`** | Turns a state transition into a single progress delta. Swap in your own metric. |
| **`StopPolicy`** | Budget- and progress-aware stop conditions, including stuckness detection. |
| **`Trace`** | A readable, inspectable record of every decision and its rationale. |

---

## NextAgent vs. agent frameworks

NextAgent is **complementary**, not competing. It's the decision layer that sits *above* your agents:

- **LangGraph / AutoGen / CrewAI / OpenAI Agents SDK** define *how* agents run, share state, and use tools.
- **NextAgent** decides *which* agent should run next, based on live progress — and can wrap agents from any of them (an agent is just `State -> AgentResult`).

See [docs/comparison.md](docs/comparison.md) for a side-by-side.

---

## Examples

| File | What it shows |
|---|---|
| [examples/01_quickstart.py](examples/01_quickstart.py) | The 30-second tour. |
| [examples/02_incident_response.py](examples/02_incident_response.py) | The flagship demo: adaptive incident response. |
| [examples/benchmark.py](examples/benchmark.py) | Head-to-head vs fixed pipeline and random. |
| [examples/03_llm_agents.py](examples/03_llm_agents.py) | Wiring real LLM agents (provider-agnostic). |

```bash
python examples/02_incident_response.py
python examples/benchmark.py
```

---

## When to use NextAgent

✅ The right sequence of steps **isn't known up front** and depends on what you learn.
✅ Plans **change mid-flight** (failed fixes, new evidence, dead ends).
✅ You want **cost-aware** routing and a **visible audit trail** of decisions.
✅ Real-time / operational decision-making (incident response, triage, research loops).

🚫 A simple, fixed, always-the-same pipeline — then a plain function chain is fine.

---

## Roadmap

- [ ] Publish to PyPI (`pip install nextagent`)
- [ ] First-class adapters: LangGraph node, CrewAI crew, OpenAI Agents SDK handoff
- [ ] Persistent state / checkpoint + resume
- [ ] Pluggable learned selection policies (bandits, value models)
- [ ] Async + parallel agent execution
- [ ] Trace export (JSON / OpenTelemetry)

See the [open issues](https://github.com/vinayad/NextAgent/issues) for good first contributions.

---

## Tests

```bash
python -m unittest discover -s tests     # zero dependencies
# or, with pytest:
pip install -e ".[dev]" && pytest
```

---

## Documentation

Start with the [documentation guide](docs/index.md). The [contributor quickstart](docs/contributing.md)
covers running the tests and previewing the site locally with MkDocs.

## Contributing

Contributions are very welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) and our [Code of Conduct](CODE_OF_CONDUCT.md). Good first issues are labeled in the tracker.

## License

[MIT](LICENSE) © Vinay Yadav
