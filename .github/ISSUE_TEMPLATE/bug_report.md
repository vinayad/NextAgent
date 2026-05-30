---
name: Bug report
about: Report a reproducible problem in NextAgent (routing, scoring, stop conditions, API)
title: "[Bug] "
labels: bug
---

## Describe the bug

A clear, concise description of what went wrong and what you expected instead.

## Minimal reproduction

The smallest self-contained snippet that triggers the bug. NextAgent has zero runtime
dependencies, so this should run on a clean Python install.

```python
from nextagent import NextAgent, function_agent

def diagnose(state):
    # ...
    ...

agents = [
    function_agent("diagnose", diagnose, handles_tags={"diagnosis"}),
    # ...
]

engine = NextAgent(agents)
result = engine.run("describe the goal here", initial_gaps=[...])
print(result)
```

If the bug depends on a custom `Selector`, `ProgressEvaluator`, or `StopPolicy`, include
how you constructed it (e.g. `Selector(cost_weight=0.1, redundancy_penalty=0.5)`).

## Expected vs actual

- **Expected:** what you thought would happen (which agent should have been chosen, what
  `stop_reason` you expected, the confidence/cost you anticipated, etc.).
- **Actual:** what actually happened (wrong agent selected, premature/late stop, wrong
  `final_confidence`, exception/traceback, etc.).

## Trace output

Paste the rendered trace. `str(result)` (or `print(result)`) gives a human-readable
trace of every step, the chosen agent, progress deltas, and the stop reason.

```
<paste output of print(result) here>
```

If an exception was raised, paste the full traceback instead (or in addition).

## Environment

- **NextAgent version:** (e.g. output of `pip show nextagent`, or commit SHA if installed from source)
- **Python version:** (e.g. `python --version` — NextAgent requires >=3.9)
- **OS:** (e.g. macOS 14, Ubuntu 22.04, Windows 11)
- **Install method:** (PyPI / `pip install -e .` from source / other)
