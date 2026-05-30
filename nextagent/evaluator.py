"""Progress evaluation — scoring how much an agent actually moved the goal.

After an agent acts, we need a single scalar that answers: *did that help, and
how much?* That number (the "progress delta") is the heartbeat of NextAgent. It
drives stuckness detection and it updates each agent's realized-success signal,
which in turn shapes future routing.

The default formula is intentionally simple and inspectable:

    delta =  w_conf * confidence_gain
           + w_gap  * gap_reduction
           - w_cost * cost
           - w_risk * risk

You can swap in your own :class:`ProgressEvaluator` subclass if your domain has
a richer notion of progress (e.g. test pass-rate, eval score, reward model).
"""

from __future__ import annotations

from dataclasses import dataclass

from .agent import AgentResult
from .state import State


@dataclass
class ProgressEvaluator:
    """Turns a before/after state transition into a progress delta.

    Weights are exposed so the notion of "progress" is tunable per domain
    without touching the engine.
    """

    w_confidence: float = 1.0
    w_gap: float = 0.5
    w_cost: float = 0.05
    w_risk: float = 0.2

    def score(
        self,
        confidence_before: float,
        confidence_after: float,
        open_gaps_before: int,
        open_gaps_after: int,
        result: AgentResult,
        cost: float,
    ) -> float:
        confidence_gain = confidence_after - confidence_before

        # Net gaps closed (resolved minus newly opened), normalized so that
        # discovering a swarm of new gaps doesn't dominate the signal.
        denom = max(open_gaps_before, 1)
        gap_reduction = (open_gaps_before - open_gaps_after) / denom

        return (
            self.w_confidence * confidence_gain
            + self.w_gap * gap_reduction
            - self.w_cost * cost
            - self.w_risk * result.risk
        )
