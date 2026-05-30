import unittest

from nextagent import AgentResult, ProgressEvaluator


class TestEvaluator(unittest.TestCase):
    def setUp(self):
        self.ev = ProgressEvaluator(w_confidence=1.0, w_gap=0.5, w_cost=0.05, w_risk=0.2)

    def test_confidence_gain_dominates(self):
        delta = self.ev.score(0.2, 0.5, 1, 1, AgentResult(summary=""), cost=1.0)
        # 1.0*0.3 + 0.5*0 - 0.05*1 - 0 = 0.25
        self.assertAlmostEqual(delta, 0.25)

    def test_gap_reduction_rewarded(self):
        delta = self.ev.score(0.5, 0.5, 2, 0, AgentResult(summary=""), cost=0.0)
        # 0 + 0.5*(2/2) = 0.5
        self.assertAlmostEqual(delta, 0.5)

    def test_risk_and_cost_penalize(self):
        delta = self.ev.score(0.5, 0.5, 1, 1, AgentResult(summary="", risk=1.0), cost=2.0)
        # 0 + 0 - 0.05*2 - 0.2*1 = -0.3
        self.assertAlmostEqual(delta, -0.3)


if __name__ == "__main__":
    unittest.main()
