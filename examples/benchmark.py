"""Benchmark: progress-aware routing vs a fixed pipeline vs random selection.

Same engine, same agents, same stop policy — only the selector changes. The
numbers below are produced by running the simulation, not hand-written, so you
can reproduce them with:

    python examples/benchmark.py

The takeaway: when the plan has to change mid-flight (here, the first root-cause
hypothesis is wrong and the first fix fails), progress-aware routing goes
straight back to the agent the *state* needs, while a fixed pipeline must cycle
through every step again — and random flails.
"""

from __future__ import annotations

import copy

from nextagent import NextAgent, ProgressEvaluator, StopPolicy
from nextagent.selector import Selector

from baselines import FixedOrderSelector, RandomSelector
from incident_scenario import GOAL, INITIAL_GAPS, build_agents

# Identical policy for every strategy → a fair fight. Stuckness is disabled so
# the weaker baselines aren't cut short; they get to run until they solve it.
POLICY = StopPolicy(target_confidence=0.9, max_steps=80, stuck_threshold=-1.0)
EVALUATOR = ProgressEvaluator()

# A sensible static order an engineer might hand-write for incident response.
FIXED_ORDER = ["triage", "log-analysis", "hypothesis", "risk", "mitigation", "comms"]


def run_with(selector):
    engine = NextAgent(
        agents=build_agents(), selector=selector, evaluator=EVALUATOR, policy=POLICY
    )
    return engine.run(GOAL, initial_gaps=copy.deepcopy(INITIAL_GAPS))


def count_noops(result) -> int:
    # A step that resolved no gaps and barely moved confidence is wasted effort.
    return sum(
        1
        for s in result.state.history
        if not s.resolved_gaps and abs(s.confidence_after - s.confidence_before) < 1e-9
    )


def summarize(label, result) -> dict:
    return {
        "strategy": label,
        "steps": result.steps,
        "noops": count_noops(result),
        "cost": round(result.total_cost, 1),
        "confidence": round(result.final_confidence, 2),
        "solved": result.stop_reason.code in ("solved", "no_gaps"),
    }


def main() -> None:
    rows = []

    progress = run_with(Selector())
    rows.append(summarize("NextAgent (progress-aware)", progress))

    fixed = run_with(FixedOrderSelector(order=FIXED_ORDER))
    rows.append(summarize("Fixed pipeline", fixed))

    # Average random over several seeds for a stable, honest number.
    seeds = range(8)
    rand_results = [run_with(RandomSelector(seed=s)) for s in seeds]
    rows.append(
        {
            "strategy": "Random selection (avg of 8 seeds)",
            "steps": round(sum(r.steps for r in rand_results) / len(rand_results), 1),
            "noops": round(sum(count_noops(r) for r in rand_results) / len(rand_results), 1),
            "cost": round(sum(r.total_cost for r in rand_results) / len(rand_results), 1),
            "confidence": round(sum(r.final_confidence for r in rand_results) / len(rand_results), 2),
            "solved": all(r.stop_reason.code in ("solved", "no_gaps") for r in rand_results),
        }
    )

    _print_table(rows)

    print("\nNextAgent's decision trace on this incident:\n")
    print(progress.trace.render())


def _print_table(rows: list[dict]) -> None:
    headers = ["strategy", "steps", "noops", "cost", "confidence", "solved"]
    widths = {h: max(len(h), *(len(str(r[h])) for r in rows)) for h in headers}
    line = "  ".join(h.ljust(widths[h]) for h in headers)
    print(line)
    print("-" * len(line))
    for r in rows:
        print("  ".join(str(r[h]).ljust(widths[h]) for h in headers))


if __name__ == "__main__":
    main()
