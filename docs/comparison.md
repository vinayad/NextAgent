# NextAgent vs. Agent Frameworks

**TL;DR:** NextAgent is not another agent runtime. It is a small, dependency-free **routing/decision layer** that answers one question — *"given the current state of the solution, which agent should run next?"* — and hands the actual execution back to whatever framework you already use.

Most popular frameworks ship two things: (1) a *runtime* that runs agents, manages messages/tools, and handles I/O; and (2) some *control flow* that decides what runs next (a graph, a manager agent, a fixed sequence, group chat, etc.). NextAgent only touches (2), and only a slice of it: progress-driven next-best-agent selection. You keep your runtime.

## The core distinction

- **Frameworks orchestrate.** They define *how* an agent runs and *how* messages flow.
- **NextAgent decides.** It scores your registered agents against the current [`State`](https://github.com/vinayad/NextAgent/blob/main/nextagent/state.py) — open [`Gap`](https://github.com/vinayad/NextAgent/blob/main/nextagent/state.py)s, confidence, recent progress — and picks the one most likely to make the next meaningful progress. See [`selector.py`](https://github.com/vinayad/NextAgent/blob/main/nextagent/selector.py) for the scoring and [`engine.py`](https://github.com/vinayad/NextAgent/blob/main/nextagent/engine.py) for the loop.

Selection score (before running an agent):

```
score = relevance * reliability - cost_weight*cost - redundancy_penalty
```

where `relevance` sums gap severity over open gaps whose tags intersect the agent's `handles_tags`, and `reliability` is adjusted by a realized-success multiplier (EMA, bounded 0.2..2.0). Routing by *state*, not by task type, is the whole point.

## How NextAgent relates to each framework

> Note: the descriptions below are deliberately high-level. These projects move fast; treat specifics as "as of writing" and check upstream docs for current behavior.

### LangGraph
A graph-based orchestration library (from the LangChain team) for building stateful, multi-step agent workflows as explicit nodes and edges. It is strong when you want a durable, inspectable control graph with checkpoints and conditional edges. NextAgent is complementary: you can wrap LangGraph nodes/agents as NextAgent [`Agent`](https://github.com/vinayad/NextAgent/blob/main/nextagent/agent.py)s (or via `function_agent`) and let NextAgent decide *which node to enter next* based on solution progress, rather than hard-coding every conditional edge. If your routing logic is mostly static, LangGraph's edges may be all you need.

### Microsoft AutoGen
A framework for multi-agent *conversations* — agents talk to each other (and tools) to solve a task, often via patterns like group chat with a manager. It excels at conversational collaboration and code-execution loops. NextAgent does not replace the conversation; it can sit above a roster of AutoGen agents as the "who speaks next" decision when you want that choice driven by measured progress and cost rather than turn-taking heuristics. Each AutoGen agent can be adapted into an `Agent.act(state)` that returns an [`AgentResult`](https://github.com/vinayad/NextAgent/blob/main/nextagent/agent.py).

### CrewAI
A framework for role-based agent "crews" with tasks and processes (sequential or hierarchical). It is good when your problem decomposes cleanly into roles and an ordered (or manager-delegated) plan. NextAgent relates by offering a progress-aware alternative to a fixed sequence: wrap each crew member as an agent and let the selector re-route to the agent the *state* needs — useful precisely when a plan must change mid-flight. If your task genuinely is a fixed pipeline, CrewAI's built-in process is simpler.

### OpenAI Agents SDK
A lightweight SDK for building agents with tools and **handoffs**, where one agent can transfer control to another. Handoffs are agent-authored and local. NextAgent offers a different control style: a central, external selector that scores *all* candidate agents against global state each step, instead of each agent deciding its own handoff. You can use both — let agents handle their own tool loops via the SDK, and let NextAgent make the higher-level next-agent decision across them.

## Comparison table

| Tool | Primary role | Routing model | Relationship to NextAgent |
| --- | --- | --- | --- |
| **LangGraph** | Stateful orchestration runtime (graph of nodes/edges) | Explicit graph edges + conditional functions | Complementary: wrap nodes as agents; NextAgent picks the next node by progress instead of hard-coded edges |
| **Microsoft AutoGen** | Multi-agent conversation runtime | Conversation / group-chat turn-taking (often manager-mediated) | Complementary: NextAgent can decide "who acts next" across AutoGen agents by progress + cost |
| **CrewAI** | Role-based crews with tasks/processes | Sequential or hierarchical (manager) process | Complementary: replaces a fixed sequence with progress-aware re-routing over the same roles |
| **OpenAI Agents SDK** | Lightweight agent + tool + handoff SDK | Agent-authored handoffs (local, peer-to-peer) | Complementary: NextAgent adds a central selector scoring all agents against global state |
| **NextAgent** | Routing/decision layer only | Progress-driven next-best-agent scoring over global state | — (this project) |

NextAgent is **pure Python standard library, zero runtime dependencies** ([`pyproject.toml`](https://github.com/vinayad/NextAgent/blob/main/pyproject.toml)), which makes it cheap to drop on top of any of the above without dragging in a conflicting dependency tree.

## Why a separate decision layer at all?

Because *when the plan is wrong, routing matters most.* The flagship benchmark ([`examples/benchmark.py`](https://github.com/vinayad/NextAgent/blob/main/examples/benchmark.py)) models a production incident where the first root-cause hypothesis is wrong and the first fix fails — so the plan has to change mid-flight. Same engine, agents, and stop policy; only the selector differs:

| Strategy | Steps | No-op steps | Cost | Final confidence |
| --- | --- | --- | --- | --- |
| NextAgent (progress-aware) | 8 | 1 | 9.5 | 0.96 |
| Fixed pipeline | 12 | 5 | 13.0 | 0.96 |
| Random selection (avg 8 seeds) | 42.2 | 35.5 | 47.3 | 0.96 |

Honest framing: NextAgent's single no-op is the failed-fix attempt that *any* responder must make. A fixed pipeline can't jump back to an earlier agent without cycling the whole sequence; NextAgent routes straight to the agent the state needs. All three reach the same final confidence — the difference is the path, not the destination.

## When NextAgent is overkill

Reach for it only when routing is actually a decision worth making:

- **Single agent, or a genuinely fixed sequence.** If A always runs then B then C, a plain loop or your framework's sequential process is simpler and clearer.
- **Static, well-understood branching.** If a couple of `if` conditions or LangGraph edges fully capture your control flow, you don't need a scorer.
- **No notion of "progress."** NextAgent's value comes from tracking gaps, confidence, and realized progress. If your task has no measurable intermediate state, the selector has little to go on.
- **You want one tool to do everything.** NextAgent intentionally does *not* run agents, manage tools, or handle I/O. If you want an all-in-one runtime, pick a framework above and (optionally) add NextAgent later.

It pays off when you have **several capable agents**, an outcome that is **uncertain or likely to require re-planning**, and you care about **steps and cost** — not just eventually getting there.

See also: [`examples/03_llm_agents.py`](https://github.com/vinayad/NextAgent/blob/main/examples/03_llm_agents.py) for adapting external agents, and the [README](https://github.com/vinayad/NextAgent/blob/main/README.md) for the full API.
