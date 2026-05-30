"""The selector — NextAgent's core idea, in one file.

Traditional routers ask *"what task is this?"* and dispatch by type. NextAgent
asks *"given the current state of the solution, which agent is most likely to
create the next meaningful progress?"* — and answers it **before** running any
agent, by scoring each candidate against the live state.

For every candidate agent we compute an expected-forward-progress score:

    score =  relevance          # do its skills match the open gaps?
           * reliability        # prior * realized track record this run
           - w_cost * cost      # cheaper is better
           - redundancy_penalty # don't re-run an agent that just stalled

The agent with the highest positive score is "popped". If nothing scores above
zero — every relevant lever has been pulled — the selector returns ``None`` and
the engine decides whether to escalate or stop.

The scoring is fully transparent: :meth:`Selector.select` returns a
:class:`Decision` carrying the per-agent breakdown, which the trace renders so a
human can see *why* each agent was chosen.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .agent import Agent
from .state import State


@dataclass
class Score:
    """The breakdown of one agent's expected-progress score."""

    agent: str
    relevance: float
    reliability: float
    cost: float
    redundancy_penalty: float
    total: float

    def explain(self) -> str:
        return (
            f"{self.agent}: score={self.total:+.3f} "
            f"(relevance={self.relevance:.2f} x reliability={self.reliability:.2f} "
            f"- cost={self.cost:.2f} - redundancy={self.redundancy_penalty:.2f})"
        )


@dataclass
class Decision:
    """The selector's output: the chosen agent plus every candidate's score."""

    chosen: Agent | None
    scores: list[Score] = field(default_factory=list)
    note: str = ""  # baseline selectors can supply their own rationale text

    def rationale(self) -> str:
        if self.note:
            return self.note
        if self.chosen is None:
            return "no agent scored positive expected progress"
        chosen = next(s for s in self.scores if s.agent == self.chosen.name)
        runners = [s for s in self.scores if s.agent != self.chosen.name]
        runners.sort(key=lambda s: s.total, reverse=True)
        why = chosen.explain()
        if runners:
            why += f"  | next best: {runners[0].explain()}"
        return why


@dataclass
class Selector:
    """Scores agents by expected forward progress and pops the best one.

    ``cost_weight`` trades progress against effort. ``redundancy_penalty``
    discourages immediately re-running an agent that just produced little, so
    the engine explores other levers instead of hammering the same one.
    """

    cost_weight: float = 0.1
    redundancy_penalty: float = 0.5
    stall_threshold: float = 0.03  # delta below this counts as "stalled"

    def score_agent(
        self, agent: Agent, state: State, realized: dict[str, float]
    ) -> Score:
        cap = agent.capability
        open_gaps = state.open_gaps()

        # Relevance: how much open, blocking work this agent's skills cover.
        relevance = sum(
            g.severity for g in open_gaps if g.tags & cap.handles_tags
        )

        # Reliability: static prior nudged by what this agent has actually
        # delivered so far this run (realized success multiplier, default 1.0).
        reliability = cap.reliability * realized.get(agent.name, 1.0)

        # Redundancy: penalize re-running the agent from the last step if that
        # step stalled — a strong signal that lever is currently exhausted.
        redundancy = 0.0
        if state.history and state.history[-1].agent == agent.name:
            if state.history[-1].progress_delta < self.stall_threshold:
                redundancy = self.redundancy_penalty

        total = relevance * reliability - self.cost_weight * cap.cost - redundancy
        return Score(
            agent=agent.name,
            relevance=relevance,
            reliability=reliability,
            cost=cap.cost,
            redundancy_penalty=redundancy,
            total=total,
        )

    def select(
        self,
        state: State,
        agents: list[Agent],
        realized: dict[str, float] | None = None,
    ) -> Decision:
        realized = realized or {}
        scores = [self.score_agent(a, state, realized) for a in agents]

        # Choose the highest positive score. Ties break toward the cheaper
        # agent (lower cost), then lexicographically for determinism.
        positive = [s for s in scores if s.total > 0]
        chosen_agent = None
        if positive:
            best = max(
                positive,
                key=lambda s: (s.total, -s.cost, -ord(s.agent[0]) if s.agent else 0),
            )
            chosen_agent = next(a for a in agents if a.name == best.agent)

        return Decision(chosen=chosen_agent, scores=scores)
