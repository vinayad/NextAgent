"""The flagship demo: progress-aware incident response.

Run:  python examples/02_incident_response.py

Watch how NextAgent adapts when the first root-cause hypothesis turns out to be
wrong: instead of marching down a fixed runbook, it routes straight back to the
hypothesis agent the moment the failed fix reopens that gap. See
``examples/benchmark.py`` for the head-to-head numbers against a fixed pipeline.
"""

from nextagent import NextAgent

from incident_scenario import GOAL, INITIAL_GAPS, build_agents

engine = NextAgent(agents=build_agents())
result = engine.run(GOAL, initial_gaps=list(INITIAL_GAPS))
print(result)
