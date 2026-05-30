"""Agents and their capability profiles.

An agent in NextAgent is anything that can look at the current :class:`State`
and try to move it forward. It does not need to be an LLM — it can be a plain
Python function, a tool call, a retrieval step, or a full sub-crew from another
framework. That is deliberate: NextAgent is a *routing layer*, not a runtime.

Two ways to make an agent:

1. Subclass :class:`Agent` and implement ``act``.
2. Wrap a plain function with :func:`function_agent`.

Every agent carries a :class:`Capability` describing which gap *tags* it can
address and how much it costs. The router reads that profile to decide whether
an agent is worth popping — without having to run it first.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from .state import Gap, State


@dataclass
class Capability:
    """A static description of what an agent is good at.

    ``handles_tags`` is matched against the tags of open gaps. ``cost`` is a
    relative effort/latency/$$ estimate (lower is cheaper). ``reliability`` is
    a prior (0..1) for how often this agent delivers when it is relevant; the
    engine updates a *realized* success signal as the run proceeds.
    """

    name: str
    handles_tags: set[str] = field(default_factory=set)
    cost: float = 1.0
    reliability: float = 0.8
    description: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.handles_tags, set):
            self.handles_tags = set(self.handles_tags)


@dataclass
class AgentResult:
    """What an agent returns after acting.

    Agents report progress in the vocabulary of the state: a new overall
    ``confidence`` estimate, which gaps they resolved, which new gaps they
    discovered, and any artifacts to drop on the blackboard. The engine applies
    this to the state and lets the evaluator score the delta.
    """

    summary: str
    confidence: float | None = None  # new overall estimate; None = unchanged
    resolved_gaps: list[str] = field(default_factory=list)
    new_gaps: list[Gap] = field(default_factory=list)
    artifacts: dict[str, Any] = field(default_factory=dict)
    cost: float | None = None  # overrides Capability.cost for this run
    risk: float = 0.0  # 0..1 — how risky/uncertain this contribution is


class Agent:
    """Base class for agents. Subclass and implement :meth:`act`."""

    capability: Capability

    def __init__(self, capability: Capability) -> None:
        self.capability = capability

    @property
    def name(self) -> str:
        return self.capability.name

    def act(self, state: State) -> AgentResult:  # pragma: no cover - abstract
        raise NotImplementedError

    def __repr__(self) -> str:
        return f"<Agent {self.name!r}>"


class _FunctionAgent(Agent):
    def __init__(self, capability: Capability, fn: Callable[[State], AgentResult]):
        super().__init__(capability)
        self._fn = fn

    def act(self, state: State) -> AgentResult:
        return self._fn(state)


def function_agent(
    name: str,
    fn: Callable[[State], AgentResult],
    *,
    handles_tags: set[str] | None = None,
    cost: float = 1.0,
    reliability: float = 0.8,
    description: str = "",
) -> Agent:
    """Wrap a plain ``State -> AgentResult`` function as an agent.

    >>> def triage(state):
    ...     return AgentResult(summary="classified", confidence=0.2)
    >>> agent = function_agent("triage", triage, handles_tags={"triage"})
    """
    cap = Capability(
        name=name,
        handles_tags=handles_tags or set(),
        cost=cost,
        reliability=reliability,
        description=description,
    )
    return _FunctionAgent(cap, fn)
