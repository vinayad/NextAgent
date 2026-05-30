import unittest

from nextagent import (
    AgentResult,
    Gap,
    NextAgent,
    StopPolicy,
    function_agent,
)


def _triage(state):
    return AgentResult(
        summary="classified",
        confidence=0.4,
        resolved_gaps=["unknown"],
        new_gaps=[Gap("need-fix", "fix it", tags={"fix"})],
    )


def _fix(state):
    return AgentResult(summary="fixed", confidence=0.95, resolved_gaps=["need-fix"])


class TestEngine(unittest.TestCase):
    def _engine(self, **policy):
        agents = [
            function_agent("triage", _triage, handles_tags={"triage"}),
            function_agent("fix", _fix, handles_tags={"fix"}),
        ]
        return NextAgent(agents=agents, policy=StopPolicy(**policy))

    def test_solves_goal_in_dependency_order(self):
        engine = self._engine(target_confidence=0.9, max_steps=10)
        result = engine.run("solve", initial_gaps=[Gap("unknown", "?", tags={"triage"})])
        self.assertEqual(result.stop_reason.code, "solved")
        self.assertEqual([s.agent for s in result.state.history], ["triage", "fix"])
        self.assertGreaterEqual(result.final_confidence, 0.9)

    def test_trace_records_every_step(self):
        engine = self._engine()
        result = engine.run("solve", initial_gaps=[Gap("unknown", "?", tags={"triage"})])
        self.assertEqual(len(result.trace.events), result.steps)
        self.assertIn("solved", result.trace.stop_reason)

    def test_exhausted_when_no_relevant_agent(self):
        # An open gap whose tag no agent handles -> engine can't progress.
        engine = self._engine(max_steps=10)
        result = engine.run("solve", initial_gaps=[Gap("orphan", "?", tags={"nobody"})])
        self.assertEqual(result.stop_reason.code, "exhausted")
        self.assertEqual(result.steps, 0)

    def test_requires_at_least_one_agent(self):
        with self.assertRaises(ValueError):
            NextAgent(agents=[])


if __name__ == "__main__":
    unittest.main()
