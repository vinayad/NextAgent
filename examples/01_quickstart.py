"""30-second quickstart: build a tiny agent pool and watch NextAgent route it.

Run:  python examples/01_quickstart.py
"""

from nextagent import AgentResult, Gap, NextAgent, function_agent


# An agent is just a function: look at the state, return what you changed.
def researcher(state):
    return AgentResult(
        summary="gathered requirements and constraints",
        confidence=0.4,
        resolved_gaps=["unclear-requirements"],
        new_gaps=[Gap("no-draft", "write a first draft", tags={"writing"})],
    )


def writer(state):
    return AgentResult(
        summary="wrote a complete first draft",
        confidence=0.7,
        resolved_gaps=["no-draft"],
        new_gaps=[Gap("unreviewed", "review for quality", tags={"review"})],
    )


def critic(state):
    return AgentResult(
        summary="reviewed and approved the draft",
        confidence=0.95,
        resolved_gaps=["unreviewed"],
    )


engine = NextAgent(agents=[
    function_agent("researcher", researcher, handles_tags={"research"}),
    function_agent("writer", writer, handles_tags={"writing"}),
    function_agent("critic", critic, handles_tags={"review"}),
])

result = engine.run(
    "Produce a reviewed report",
    initial_gaps=[Gap("unclear-requirements", "what does done look like?", tags={"research"})],
)

# `print(result)` renders the full decision trace — who was picked, why, and
# how much each step actually moved the goal forward.
print(result)
