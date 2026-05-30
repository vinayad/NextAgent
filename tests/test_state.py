import unittest

from nextagent import Gap, State, Step


class TestState(unittest.TestCase):
    def test_open_gaps_and_tags(self):
        s = State(goal="g", gaps=[
            Gap("a", "x", tags={"t1"}),
            Gap("b", "y", tags={"t2"}, resolved=True),
        ])
        self.assertEqual([g.id for g in s.open_gaps()], ["a"])
        self.assertEqual(s.open_tags(), {"t1"})

    def test_resolve_and_add_gap_idempotent(self):
        s = State(goal="g")
        s.add_gap(Gap("a", "x"))
        s.add_gap(Gap("a", "x"))  # duplicate id ignored
        self.assertEqual(len(s.gaps), 1)
        self.assertTrue(s.resolve_gap("a"))
        self.assertFalse(s.resolve_gap("a"))  # already resolved
        self.assertFalse(s.resolve_gap("missing"))

    def _push(self, s, delta):
        s.history.append(Step(agent="x", summary="", progress_delta=delta,
                              confidence_before=0, confidence_after=0, cost=1))

    def test_recent_progress(self):
        s = State(goal="g")
        for d in (0.1, 0.2, 0.3):
            self._push(s, d)
        self.assertAlmostEqual(s.recent_progress(window=2), 0.25)

    def test_is_stuck_requires_full_window(self):
        s = State(goal="g")
        self._push(s, 0.0)
        self._push(s, 0.0)
        # Only 2 steps with window 3 -> not enough history to declare stuck.
        self.assertFalse(s.is_stuck(window=3))
        self._push(s, 0.0)
        self.assertTrue(s.is_stuck(window=3, threshold=0.02))

    def test_not_stuck_when_progressing(self):
        s = State(goal="g")
        for d in (0.1, 0.1, 0.1):
            self._push(s, d)
        self.assertFalse(s.is_stuck(window=3, threshold=0.02))


if __name__ == "__main__":
    unittest.main()
