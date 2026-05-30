"""Problem state — the single source of truth NextAgent reasons over.

The whole point of NextAgent is that routing decisions are made from the
*current state of the solution*, not from a fixed plan. So this module defines
a small, transparent state object: the goal, how confident we are that it is
solved, the open gaps that still block us, and the history of what each agent
actually achieved.

Everything here is plain stdlib dataclasses — no heavy dependencies, easy to
serialize, easy to inspect.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Gap:
    """An unresolved sub-problem standing between us and the goal.

    Gaps are how agents communicate "what still needs doing". An agent resolves
    gaps it handles and may open new ones it discovered. The router selects the
    next agent by matching agent capabilities against the *tags* of open gaps.
    """

    id: str
    description: str
    tags: set[str] = field(default_factory=set)
    severity: float = 1.0  # 0..1 — how much this gap blocks the goal
    resolved: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.tags, set):
            self.tags = set(self.tags)


@dataclass
class Step:
    """A record of one agent invocation and what it changed.

    The history of steps is what lets the evaluator measure progress velocity
    and the policy detect stuckness.
    """

    agent: str
    summary: str
    progress_delta: float
    confidence_before: float
    confidence_after: float
    cost: float
    resolved_gaps: list[str] = field(default_factory=list)
    opened_gaps: list[str] = field(default_factory=list)
    rationale: str = ""  # why the router picked this agent


@dataclass
class State:
    """The evolving state of a problem being solved.

    ``confidence`` is the engine's running estimate of how solved the goal is
    (0 = untouched, 1 = done). ``gaps`` holds open and resolved sub-problems.
    ``blackboard`` is free-form shared memory agents can read and write.
    """

    goal: str
    confidence: float = 0.0
    gaps: list[Gap] = field(default_factory=list)
    history: list[Step] = field(default_factory=list)
    blackboard: dict[str, Any] = field(default_factory=dict)
    total_cost: float = 0.0

    # --- gap helpers -----------------------------------------------------
    def open_gaps(self) -> list[Gap]:
        return [g for g in self.gaps if not g.resolved]

    def open_tags(self) -> set[str]:
        tags: set[str] = set()
        for g in self.open_gaps():
            tags |= g.tags
        return tags

    def add_gap(self, gap: Gap) -> None:
        if not any(g.id == gap.id for g in self.gaps):
            self.gaps.append(gap)

    def resolve_gap(self, gap_id: str) -> bool:
        for g in self.gaps:
            if g.id == gap_id and not g.resolved:
                g.resolved = True
                return True
        return False

    # --- progress helpers ------------------------------------------------
    def recent_progress(self, window: int = 3) -> float:
        """Average progress delta over the last ``window`` steps.

        This is the "velocity" signal. Near-zero or negative means we are
        spinning our wheels.
        """
        if not self.history:
            return 0.0
        recent = self.history[-window:]
        return sum(s.progress_delta for s in recent) / len(recent)

    def is_stuck(self, window: int = 3, threshold: float = 0.02) -> bool:
        """True when recent steps stopped producing meaningful progress.

        Requires a full ``window`` of history so we never declare stuckness
        before the run has had a chance to move.
        """
        if len(self.history) < window:
            return False
        return self.recent_progress(window) < threshold

    def steps_by(self, agent_name: str) -> int:
        return sum(1 for s in self.history if s.agent == agent_name)

    def last_agent(self) -> str | None:
        return self.history[-1].agent if self.history else None
