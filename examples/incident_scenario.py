"""A deterministic incident-response scenario used by the demo and benchmark.

This is the flagship example because incident response is *genuinely* a
progress-driven problem: you don't know the dependency order up front, and the
plan changes as you learn. Here the first root-cause hypothesis turns out to be
wrong, so the first mitigation fails and the team must loop back to re-diagnose
— exactly the situation where a fixed pipeline wastes effort and progress-aware
routing shines.

Everything is deterministic (no LLM, no randomness in the agents themselves) so
the benchmark numbers are reproducible and emerge from the simulation rather
than being hand-tuned. The agents read/write small flags on ``state.blackboard``
to model real handoffs and the one failed-fix feedback loop.
"""

from __future__ import annotations

from nextagent import AgentResult, Gap, State, function_agent

INITIAL_GAPS = [Gap("unknown-cause", "users report 500s; cause unknown", tags={"triage"})]
GOAL = "Resolve the production incident and restore the service"


def _triage(state: State) -> AgentResult:
    if not any(g.id == "unknown-cause" for g in state.open_gaps()):
        return AgentResult(summary="triage: nothing to classify", risk=0.0)
    return AgentResult(
        summary="triage: error spike isolated to the checkout DB layer",
        confidence=0.15,
        resolved_gaps=["unknown-cause"],
        new_gaps=[Gap("need-logs", "pull DB + app error logs", tags={"logs"}, severity=1.0)],
    )


def _log_analysis(state: State) -> AgentResult:
    logs = [g for g in state.open_gaps() if "logs" in g.tags]
    if not logs:
        return AgentResult(summary="log-analysis: no logs requested", risk=0.0)
    new = []
    if not any(g.id == "need-hypothesis" for g in state.gaps):
        new.append(Gap("need-hypothesis", "form a root-cause hypothesis", tags={"hypothesis"}))
    return AgentResult(
        summary="log-analysis: found connection-pool exhaustion signature",
        confidence=0.35,
        resolved_gaps=[g.id for g in logs],
        new_gaps=new,
    )


def _hypothesis(state: State) -> AgentResult:
    hyps = [g for g in state.open_gaps() if "hypothesis" in g.tags]
    if not hyps:
        return AgentResult(summary="hypothesis: nothing to theorize about", risk=0.0)
    rethink = state.blackboard.get("rethink", False)
    new = [
        Gap("need-risk", "assess blast radius of the proposed fix", tags={"risk"}, severity=1.0),
        Gap("need-mitigation", "apply the fix", tags={"mitigation"}, severity=0.6),
    ]
    if rethink:
        return AgentResult(
            summary="hypothesis(v2): real cause is a leaked DB session, not pool size",
            confidence=0.72,
            resolved_gaps=[g.id for g in hyps],
            new_gaps=new,
            artifacts={"hypothesis_version": 2},
        )
    return AgentResult(
        summary="hypothesis(v1): suspect undersized connection pool",
        confidence=0.55,
        resolved_gaps=[g.id for g in hyps],
        new_gaps=new,
        artifacts={"hypothesis_version": 1},
    )


def _risk(state: State) -> AgentResult:
    risks = [g for g in state.open_gaps() if "risk" in g.tags]
    if not risks:
        return AgentResult(summary="risk: nothing to assess", risk=0.0)
    return AgentResult(
        summary="risk: low blast radius, safe to roll out behind a flag",
        confidence=max(state.confidence, 0.65),
        resolved_gaps=[g.id for g in risks],
    )


def _mitigation(state: State) -> AgentResult:
    needs_mit = any(g.id == "need-mitigation" for g in state.open_gaps())
    risk_done = any(g.id == "need-risk" and g.resolved for g in state.gaps)
    if not needs_mit or not risk_done:
        # Precondition unmet: can't safely deploy a fix without a risk read.
        return AgentResult(summary="mitigation: blocked (risk not yet assessed)", risk=0.1)

    attempts = state.blackboard.get("mitigation_attempts", 0)
    if attempts == 0:
        # First fix is based on the wrong hypothesis — it fails in prod.
        return AgentResult(
            summary="mitigation(v1): bumped pool size — errors persist, fix FAILED",
            confidence=max(state.confidence, 0.6),
            risk=0.4,
            new_gaps=[Gap("rethink", "fix failed; re-diagnose root cause", tags={"hypothesis"}, severity=1.0)],
            artifacts={"mitigation_attempts": 1, "rethink": True},
        )
    return AgentResult(
        summary="mitigation(v2): patched the session leak — error rate back to baseline",
        confidence=0.88,
        resolved_gaps=["need-mitigation"],
        new_gaps=[Gap("need-comms", "post status update + notify stakeholders", tags={"comms"})],
        artifacts={"mitigation_attempts": 2},
    )


def _comms(state: State) -> AgentResult:
    comms = [g for g in state.open_gaps() if "comms" in g.tags]
    if not comms:
        return AgentResult(summary="comms: nothing to announce", risk=0.0)
    return AgentResult(
        summary="comms: incident resolved, status page updated",
        confidence=0.96,
        resolved_gaps=[g.id for g in comms],
    )


def build_agents() -> list:
    """A fresh pool of incident-response agents with capability profiles."""
    return [
        function_agent("triage", _triage, handles_tags={"triage"}, cost=1.0,
                       description="Classify the incident and scope the affected system"),
        function_agent("log-analysis", _log_analysis, handles_tags={"logs"}, cost=1.5,
                       description="Dig through logs/metrics for an error signature"),
        function_agent("hypothesis", _hypothesis, handles_tags={"hypothesis"}, cost=1.0,
                       description="Form (or revise) a root-cause hypothesis"),
        function_agent("risk", _risk, handles_tags={"risk"}, cost=0.5,
                       description="Assess blast radius before any change goes out"),
        function_agent("mitigation", _mitigation, handles_tags={"mitigation"}, cost=2.0,
                       description="Apply the fix"),
        function_agent("comms", _comms, handles_tags={"comms"}, cost=0.5,
                       description="Communicate status to stakeholders"),
    ]
