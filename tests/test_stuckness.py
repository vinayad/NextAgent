import unittest

from nextagent import AgentResult, Gap, NextAgent, StopPolicy, function_agent


def _spinner(state):
    # Always "works" on the gap but never closes it or moves confidence much:
    # the classic stuck loop a fixed pipeline would ride to the budget limit.
    return AgentResult(summary="spinning", confidence=state.confidence + 0.001)


class TestStuckness(unittest.TestCase):
    def test_engine_bails_when_progress_flatlines(self):
        engine = NextAgent(
            agents=[function_agent("spinner", _spinner, handles_tags={"t"})],
            policy=StopPolicy(target_confidence=0.99, max_steps=100,
                              stuck_window=3, stuck_threshold=0.02),
        )
        result = engine.run("never solved", initial_gaps=[Gap("g", "?", tags={"t"})])
        self.assertEqual(result.stop_reason.code, "stuck")
        # It gave up quickly rather than burning the whole 100-step budget.
        self.assertLess(result.steps, 10)


if __name__ == "__main__":
    unittest.main()
