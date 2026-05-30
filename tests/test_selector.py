import unittest

from nextagent import AgentResult, Gap, Selector, State, function_agent


def _noop(state):
    return AgentResult(summary="noop")


class TestSelector(unittest.TestCase):
    def setUp(self):
        self.a = function_agent("a", _noop, handles_tags={"t1"})
        self.b = function_agent("b", _noop, handles_tags={"t2"})
        self.sel = Selector()

    def test_picks_agent_matching_open_gap(self):
        state = State(goal="g", gaps=[Gap("g1", "x", tags={"t2"})])
        decision = self.sel.select(state, [self.a, self.b])
        self.assertEqual(decision.chosen.name, "b")

    def test_no_relevant_agent_returns_none(self):
        state = State(goal="g", gaps=[Gap("g1", "x", tags={"t3"})])
        decision = self.sel.select(state, [self.a, self.b])
        self.assertIsNone(decision.chosen)

    def test_severity_breaks_between_relevant_agents(self):
        state = State(goal="g", gaps=[
            Gap("g1", "x", tags={"t1"}, severity=0.3),
            Gap("g2", "y", tags={"t2"}, severity=0.9),
        ])
        decision = self.sel.select(state, [self.a, self.b])
        self.assertEqual(decision.chosen.name, "b")

    def test_realized_multiplier_influences_choice(self):
        # Two equally-relevant agents; the one with a better track record wins.
        a2 = function_agent("a", _noop, handles_tags={"t"})
        b2 = function_agent("b", _noop, handles_tags={"t"})
        state = State(goal="g", gaps=[Gap("g1", "x", tags={"t"})])
        decision = self.sel.select(state, [a2, b2], realized={"a": 0.5, "b": 1.5})
        self.assertEqual(decision.chosen.name, "b")

    def test_rationale_is_human_readable(self):
        state = State(goal="g", gaps=[Gap("g1", "x", tags={"t1"})])
        decision = self.sel.select(state, [self.a, self.b])
        self.assertIn("score=", decision.rationale())


if __name__ == "__main__":
    unittest.main()
