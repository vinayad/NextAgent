"""How to wire real LLM agents into NextAgent.

NextAgent is a routing layer, not an LLM runtime — so an "LLM agent" is just an
:class:`~nextagent.Agent` whose ``act`` calls your model and maps the reply onto
an :class:`~nextagent.AgentResult`. You stay in control of prompts, tools, and
providers; NextAgent only decides *which* agent runs next.

This file uses a fake ``complete()`` so it runs with no API key. Swap it for
your provider (Anthropic, OpenAI, local, ...) and the rest is unchanged.

Run:  python examples/03_llm_agents.py
"""

from __future__ import annotations

import json

from nextagent import Agent, AgentResult, Capability, Gap, NextAgent, State


def complete(system: str, user: str) -> str:
    """Stand-in for a real LLM call. Replace with your provider's SDK, e.g.:

        from anthropic import Anthropic
        client = Anthropic()
        msg = client.messages.create(
            model="claude-opus-4-8",
            max_tokens=1024,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return msg.content[0].text
    """
    # Deterministic canned replies so the example is runnable offline. A real
    # model would read the state in `user` and decide what to do; here we fake
    # two distinct responses based on which role is asking.
    if "outline" in system:
        return json.dumps({
            "summary": "drafted an outline covering the three required sections",
            "confidence": 0.55,
            "resolved_gaps": ["needs-outline"],
            "new_gaps": [{"id": "needs-draft", "description": "expand the outline", "tags": ["writing"]}],
        })
    return json.dumps({
        "summary": "expanded the outline into a complete brief",
        "confidence": 0.92,
        "resolved_gaps": ["needs-draft"],
        "new_gaps": [],
    })


class LLMAgent(Agent):
    """A generic agent backed by an LLM. Give it a role and the tags it owns."""

    def __init__(self, name: str, role: str, handles_tags: set[str], cost: float = 1.0):
        super().__init__(Capability(name=name, handles_tags=handles_tags, cost=cost, description=role))
        self.role = role

    def act(self, state: State) -> AgentResult:
        system = (
            f"You are the {self.role} agent. Make concrete progress on the goal. "
            "Reply ONLY as JSON with keys: summary, confidence (0..1), "
            "resolved_gaps (list of gap ids), new_gaps (list of {id, description, tags})."
        )
        user = (
            f"Goal: {state.goal}\n"
            f"Confidence so far: {state.confidence:.2f}\n"
            f"Open gaps: {[{'id': g.id, 'tags': sorted(g.tags)} for g in state.open_gaps()]}\n"
            f"Recent work: {[s.summary for s in state.history[-3:]]}"
        )
        data = json.loads(complete(system, user))
        return AgentResult(
            summary=data.get("summary", ""),
            confidence=data.get("confidence"),
            resolved_gaps=data.get("resolved_gaps", []),
            new_gaps=[Gap(g["id"], g.get("description", ""), tags=set(g.get("tags", [])))
                      for g in data.get("new_gaps", [])],
        )


if __name__ == "__main__":
    engine = NextAgent(agents=[
        LLMAgent("outliner", "outline", handles_tags={"outline"}),
        LLMAgent("writer", "writing", handles_tags={"writing"}),
    ])
    result = engine.run(
        "Write a short technical brief",
        initial_gaps=[Gap("needs-outline", "produce an outline", tags={"outline"})],
    )
    print(result)
