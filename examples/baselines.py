"""Baseline selectors for an apples-to-apples comparison.

These plug into the *same* :class:`~nextagent.NextAgent` engine as the real
progress-aware selector — only the agent-choosing logic changes. That keeps the
benchmark fair: identical agents, identical evaluator, identical stop policy.
The only variable is *how the next agent is chosen*.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from nextagent import Agent, State
from nextagent.selector import Decision


@dataclass
class FixedOrderSelector:
    """A classic static pipeline: cycle agents in a fixed order, blind to state.

    This is what most hand-written agent chains do. It can't skip an
    irrelevant step or jump back to an earlier agent, so when the plan needs to
    change it pays for it in wasted, no-op invocations.
    """

    order: list[str]

    def select(self, state: State, agents: list[Agent], realized=None) -> Decision:
        names = self.order
        pos = len(state.history) % len(names)
        name = names[pos]
        agent = next(a for a in agents if a.name == name)
        return Decision(chosen=agent, note=f"fixed pipeline {pos + 1}/{len(names)} → {name}")


@dataclass
class RandomSelector:
    """Pick an agent uniformly at random — a lower bound for routing quality."""

    seed: int = 0

    def __post_init__(self) -> None:
        self._rng = random.Random(self.seed)

    def select(self, state: State, agents: list[Agent], realized=None) -> Decision:
        agent = self._rng.choice(agents)
        return Decision(chosen=agent, note="random pick")
