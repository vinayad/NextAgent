"""Tracing — make every routing decision visible.

A router you can't inspect is a router you can't trust. NextAgent records every
decision (the chosen agent, the full score breakdown, the resulting progress
delta) and can render it as a readable timeline. This is the thing you put in
your README GIF and the thing you stare at when a run goes sideways.

The trace is plain data (:class:`TraceEvent` records), so you can also ship it
to a log pipeline, a dashboard, or an eval harness.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TraceEvent:
    index: int
    agent: str
    rationale: str
    summary: str
    progress_delta: float
    confidence_after: float
    cost: float
    open_gaps_after: int
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class Trace:
    goal: str = ""
    events: list[TraceEvent] = field(default_factory=list)
    stop_reason: str = ""

    def add(self, event: TraceEvent) -> None:
        self.events.append(event)

    def render(self) -> str:
        """A compact, human-readable timeline of the run."""
        lines = [f"NextAgent run — goal: {self.goal}", "=" * 60]
        for e in self.events:
            bar = _delta_bar(e.progress_delta)
            lines.append(
                f"[{e.index:>2}] {e.agent:<18} Δ{e.progress_delta:+.3f} {bar} "
                f"conf={e.confidence_after:.2f} gaps={e.open_gaps_after}"
            )
            lines.append(f"     ↳ {e.rationale}")
            lines.append(f"       {e.summary}")
        lines.append("=" * 60)
        steps = len(self.events)
        total_cost = sum(e.cost for e in self.events)
        final_conf = self.events[-1].confidence_after if self.events else 0.0
        lines.append(
            f"stopped: {self.stop_reason} | steps={steps} "
            f"cost={total_cost:.1f} final_confidence={final_conf:.2f}"
        )
        return "\n".join(lines)


def _delta_bar(delta: float, width: int = 10) -> str:
    n = max(0, min(width, round(delta * width / 0.3)))  # ~0.3 delta fills the bar
    return "▰" * n + "▱" * (width - n)
