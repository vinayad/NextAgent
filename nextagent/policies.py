"""Stop policies — when does the loop end?

A progress-aware loop needs an equally progress-aware exit. The default policy
stops when any of these is true:

* confidence reaches the target (the goal is solved well enough),
* there are no open gaps left to work on,
* the step or cost budget is exhausted, or
* the run is stuck — recent progress has flatlined and no escalation helped.

Stuckness is the interesting one: rather than burning the whole budget spinning
in place, NextAgent notices the lack of progress and bails (or, if you wire one
up, hands off to a planner/critic to reframe the gaps).
"""

from __future__ import annotations

from dataclasses import dataclass

from .state import State


@dataclass
class StopReason:
    code: str
    detail: str

    def __str__(self) -> str:
        return f"{self.code}: {self.detail}"


@dataclass
class StopPolicy:
    """Budget- and progress-aware stop conditions for the engine loop."""

    target_confidence: float = 0.9
    max_steps: int = 25
    max_cost: float = 1e9
    stuck_window: int = 3
    stuck_threshold: float = 0.02

    def should_stop(self, state: State) -> StopReason | None:
        if state.confidence >= self.target_confidence:
            return StopReason(
                "solved", f"confidence {state.confidence:.2f} >= target {self.target_confidence:.2f}"
            )
        if state.history and not state.open_gaps():
            return StopReason("no_gaps", "no open gaps remain")
        if len(state.history) >= self.max_steps:
            return StopReason("budget_steps", f"reached max_steps={self.max_steps}")
        if state.total_cost >= self.max_cost:
            return StopReason("budget_cost", f"reached max_cost={self.max_cost}")
        if state.is_stuck(self.stuck_window, self.stuck_threshold):
            return StopReason(
                "stuck",
                f"recent progress {state.recent_progress(self.stuck_window):.3f} "
                f"< {self.stuck_threshold} over {self.stuck_window} steps",
            )
        return None
