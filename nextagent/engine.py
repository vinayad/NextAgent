"""The engine — the progress-aware loop that ties everything together.

This is the public entry point. You hand it a pool of agents and a goal; it
repeatedly:

1. asks the :class:`~nextagent.selector.Selector` which agent has the highest
   *expected* forward progress given the current state,
2. runs that agent,
3. applies the result to the state and scores the *realized* progress with the
   :class:`~nextagent.evaluator.ProgressEvaluator`,
4. updates that agent's realized-success signal (so a lever that keeps
   delivering gets preferred, and one that stalls gets down-weighted),
5. checks the :class:`~nextagent.policies.StopPolicy`.

The result bundles the final state and a full :class:`~nextagent.trace.Trace`.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .agent import Agent, AgentResult
from .evaluator import ProgressEvaluator
from .policies import StopPolicy, StopReason
from .selector import Decision, Selector
from .state import Gap, State, Step
from .trace import Trace, TraceEvent


@dataclass
class RunResult:
    state: State
    trace: Trace
    stop_reason: StopReason
    steps: int
    total_cost: float
    final_confidence: float

    def __str__(self) -> str:
        return self.trace.render()


class NextAgent:
    """A progress-driven orchestrator over a pool of agents.

    >>> engine = NextAgent(agents=[...])
    >>> result = engine.run("resolve the production incident")
    >>> print(result)  # renders the decision trace
    """

    def __init__(
        self,
        agents: list[Agent],
        *,
        selector: Selector | None = None,
        evaluator: ProgressEvaluator | None = None,
        policy: StopPolicy | None = None,
    ) -> None:
        if not agents:
            raise ValueError("NextAgent needs at least one agent")
        self.agents = agents
        self.selector = selector or Selector()
        self.evaluator = evaluator or ProgressEvaluator()
        self.policy = policy or StopPolicy()

    def run(
        self,
        goal: str,
        *,
        initial_gaps: list[Gap] | None = None,
        initial_confidence: float = 0.0,
    ) -> RunResult:
        state = State(
            goal=goal,
            confidence=initial_confidence,
            gaps=list(initial_gaps or []),
        )
        trace = Trace(goal=goal)
        realized: dict[str, float] = {}  # agent -> realized-success multiplier

        stop: StopReason | None = None
        while True:
            stop = self.policy.should_stop(state)
            if stop is not None:
                break

            decision = self.selector.select(state, self.agents, realized)
            if decision.chosen is None:
                stop = StopReason(
                    "exhausted", "no agent can make further progress on open gaps"
                )
                break

            self._run_step(state, trace, decision, realized)

        trace.stop_reason = str(stop)
        return RunResult(
            state=state,
            trace=trace,
            stop_reason=stop,
            steps=len(state.history),
            total_cost=state.total_cost,
            final_confidence=state.confidence,
        )

    # ------------------------------------------------------------------
    def _run_step(
        self,
        state: State,
        trace: Trace,
        decision: Decision,
        realized: dict[str, float],
    ) -> None:
        agent = decision.chosen
        assert agent is not None

        conf_before = state.confidence
        open_before = len(state.open_gaps())

        result = agent.act(state)
        cost = result.cost if result.cost is not None else agent.capability.cost

        # Apply the agent's reported changes to the shared state.
        resolved = [gid for gid in result.resolved_gaps if state.resolve_gap(gid)]
        opened = []
        for g in result.new_gaps:
            state.add_gap(g)
            opened.append(g.id)
        state.blackboard.update(result.artifacts)
        if result.confidence is not None:
            state.confidence = _clamp(result.confidence)
        state.total_cost += cost

        open_after = len(state.open_gaps())
        delta = self.evaluator.score(
            confidence_before=conf_before,
            confidence_after=state.confidence,
            open_gaps_before=open_before,
            open_gaps_after=open_after,
            result=result,
            cost=cost,
        )

        # Update the realized-success multiplier for this agent: reward levers
        # that deliver, down-weight ones that stall. Bounded so it nudges
        # routing without letting one lucky/unlucky step dominate.
        prev = realized.get(agent.name, 1.0)
        signal = 1.0 + max(-0.5, min(1.0, delta * 4))
        realized[agent.name] = _clamp(0.6 * prev + 0.4 * signal, lo=0.2, hi=2.0)

        state.history.append(
            Step(
                agent=agent.name,
                summary=result.summary,
                progress_delta=delta,
                confidence_before=conf_before,
                confidence_after=state.confidence,
                cost=cost,
                resolved_gaps=resolved,
                opened_gaps=opened,
                rationale=decision.rationale(),
            )
        )
        trace.add(
            TraceEvent(
                index=len(state.history),
                agent=agent.name,
                rationale=decision.rationale(),
                summary=result.summary,
                progress_delta=delta,
                confidence_after=state.confidence,
                cost=cost,
                open_gaps_after=open_after,
            )
        )


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))
