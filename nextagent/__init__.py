"""NextAgent — progress-driven orchestration for AI systems.

Most multi-agent systems route by task type. NextAgent routes by *progress
state*: given how solved the goal currently is, what gaps remain, and how the
last steps went, it chooses the agent most likely to create the next meaningful
unit of progress.

Quickstart
----------
>>> from nextagent import NextAgent, AgentResult, Gap, function_agent
>>>
>>> def triage(state):
...     return AgentResult(
...         summary="classified as DB incident",
...         confidence=0.2,
...         resolved_gaps=["unknown-cause"],
...         new_gaps=[Gap("need-logs", "pull DB error logs", tags={"logs"})],
...     )
>>>
>>> engine = NextAgent(agents=[function_agent("triage", triage, handles_tags={"triage"})])
>>> result = engine.run("resolve incident", initial_gaps=[Gap("unknown-cause", "?", tags={"triage"})])
>>> print(result)
"""

from .agent import Agent, AgentResult, Capability, function_agent
from .engine import NextAgent, RunResult
from .evaluator import ProgressEvaluator
from .policies import StopPolicy, StopReason
from .selector import Decision, Score, Selector
from .state import Gap, State, Step
from .trace import Trace, TraceEvent

__version__ = "0.1.0"

__all__ = [
    "NextAgent",
    "RunResult",
    "Agent",
    "AgentResult",
    "Capability",
    "function_agent",
    "ProgressEvaluator",
    "Selector",
    "Decision",
    "Score",
    "StopPolicy",
    "StopReason",
    "State",
    "Gap",
    "Step",
    "Trace",
    "TraceEvent",
    "__version__",
]
