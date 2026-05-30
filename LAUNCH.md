# Launch Playbook (internal)

Working notes for shipping NextAgent publicly. Not user-facing — kept in-repo so the
checklist and copy live next to the code they describe. Update as we go.

NextAgent is a **progress-driven routing layer** for multi-agent systems: instead of
routing by task type, it asks "given the current state, which agent is most likely to
make the next meaningful progress?" Pure standard library, zero runtime deps, Python >=3.9.

All numbers below come from [`examples/benchmark.py`](examples/benchmark.py) — a
**reproducible simulation**, not a production claim. Keep that framing in every post.

---

## 1. Pre-launch checklist

Treat this as a gate. Don't post until every box is real.

- [ ] **README polished** — [`README.md`](README.md): one-sentence hook above the fold,
      install, 10-line quickstart, the benchmark table, and an honest "what this is / isn't".
- [ ] **Benchmark reproducible** — `python examples/benchmark.py` runs clean and prints the
      table below on a fresh clone with no extra installs. Re-run on Python 3.9 and 3.12.
- [ ] **Tests green** — `python -m unittest discover -s tests` → 18 tests, 0 failures.
- [ ] **Repo metadata** — short description set, ~5-8 topics
      (`multi-agent`, `agent-routing`, `llm`, `orchestration`, `python`, `ai-agents`,
      `agentic`, `zero-dependencies`), and a social-preview image uploaded
      (Settings → General → Social preview).
- [ ] **LICENSE** present — MIT, already in [`LICENSE`](LICENSE).
- [ ] **CONTRIBUTING.md** — how to run tests, code style, "no runtime deps" rule, PR expectations.
- [ ] **CODE_OF_CONDUCT.md** — Contributor Covenant, contact = maintainer email.
- [ ] **SECURITY.md** — how to report (email), supported versions, expected response window.
- [ ] **8-10 good-first-issues filed and labeled** `good first issue` + `help wanted`:
  - [ ] More `examples/` scenarios (research pipeline, code-review loop, data-cleaning).
  - [ ] Adapter snippets for LangChain / LlamaIndex / plain-function agents.
  - [ ] `Selector` tuning guide: what `cost_weight` / `redundancy_penalty` actually do.
  - [ ] Structured/JSON trace export from [`trace.py`](nextagent/trace.py).
  - [ ] CSV/markdown dump option for `examples/benchmark.py`.
  - [ ] Type-hint coverage pass + `py.typed` marker.
  - [ ] Docstring polish on `State` helpers (`open_gaps`, `is_stuck`, `recent_progress`).
  - [ ] CI: GitHub Actions matrix (3.9–3.12) running unittest.
  - [ ] More tests around `StopPolicy` stop reasons (`stuck`, `exhausted`, `budget_cost`).
  - [ ] README "mental model" diagram of the select → run → evaluate loop.
- [ ] **Demo media** — asciinema cast (or GIF) of
      [`examples/02_incident_response.py`](examples/02_incident_response.py) showing the
      decision trace, and a second clip of [`examples/benchmark.py`](examples/benchmark.py)
      printing the table. Embed both in the README.

---

## 2. Demo recording script (60–90s)

Terminal only. Light theme, large font, no notifications. Record with asciinema
(`asciinema rec`) for crisp text; export GIF if a platform needs it.

1. **(0–8s) Frame it.** Title card / first line of README on screen:
   *"NextAgent — a routing layer that always picks the next best agent. Std-lib only."*
2. **(8–35s) The trace.** Run `python examples/02_incident_response.py`. Let the run print
   its step-by-step trace (`str(RunResult)`). Pause on the moment the **first root-cause
   hypothesis is wrong and the first fix fails** — point out that the router does *not* keep
   marching down a pipeline; it re-routes back to the agent the *current state* needs.
3. **(35–70s) The receipts.** Run `python examples/benchmark.py`. Hold on the printed table:

   | Strategy | Steps | No-op steps | Cost | Final confidence |
   |---|---|---|---|---|
   | NextAgent (progress-aware) | 8 | 1 | 9.5 | 0.96 |
   | Fixed pipeline | 12 | 5 | 13.0 | 0.96 |
   | Random selection (avg 8 seeds) | 42.2 | 35.5 | 47.3 | 0.96 |

   Say the honest line out loud: *"All three reach the same 0.96 confidence. NextAgent's one
   no-op is the failed fix any responder has to try. The win is fewer wasted steps because it
   can jump straight back to the right agent instead of cycling the whole sequence."*
4. **(70–90s) Close.** Show the repo URL and `pip install` line. "Zero deps, MIT, 18 tests.
   Issues and PRs welcome."

---

## 3. Ready-to-post copy

> Reusable framing — paste verbatim, then tweak per platform:
> NextAgent is a small, std-lib-only routing layer for multi-agent systems. The benchmark
> is a reproducible simulation in the repo, not a production benchmark.

### LinkedIn

> I open-sourced **NextAgent** — a lightweight routing layer for multi-agent AI systems.
>
> Most agent frameworks route by task *type*. NextAgent routes by *progress*: given the
> current state of the solution, which agent is most likely to make the next meaningful step?
>
> I built a reproducible benchmark around a production-incident scenario where the first
> root-cause hypothesis is wrong and the first fix fails — so the plan has to change mid-flight.
> Same engine, same agents, same stop policy; only the routing strategy differs:
>
> • NextAgent: 8 steps, 1 no-op, cost 9.5
> • Fixed pipeline: 12 steps, 5 no-ops, cost 13.0
> • Random: ~42 steps, ~36 no-ops, cost ~47
>
> All three reach 0.96 confidence — the difference is wasted work. A fixed pipeline can't jump
> back to an earlier agent without cycling the whole sequence; NextAgent routes straight to the
> agent the state needs.
>
> Pure Python standard library, zero runtime dependencies, MIT. It's my first public repo and
> I'd genuinely value sharp feedback.
>
> github.com/vinayad/NextAgent

### X / Twitter thread

1/ I open-sourced NextAgent: a routing layer for multi-agent systems that always picks the
*next best agent*. Not by task type — by which agent is most likely to make the next bit of
progress given the current state. Pure std lib, zero deps, MIT. 🧵

2/ Most frameworks wire agents into a fixed pipeline. That's fine until reality bites: the first
root-cause hypothesis is wrong, the first fix fails, and now your pipeline is marching past the
problem instead of back to it.

3/ I built a reproducible benchmark on exactly that incident-response scenario. Same engine,
agents, and stop policy — only the routing differs:
• NextAgent: 8 steps / 1 no-op / cost 9.5
• Fixed pipeline: 12 / 5 / 13.0
• Random (avg 8 seeds): 42.2 / 35.5 / 47.3

4/ All three hit 0.96 confidence. The honest read: NextAgent's single no-op is the failed fix
any responder has to attempt. The win is *fewer wasted steps* — it can route straight back to
the agent the state needs instead of cycling the whole sequence.

5/ The core is small and readable: a selector scores agents by relevance × reliability minus
cost and redundancy, an evaluator scores realized progress per step, and a stop policy ends on
solved / no-gaps / budget / stuck / exhausted.

6/ It's my first public repo. Run the benchmark in one command, read the trace, tear it apart:
github.com/vinayad/NextAgent

### Hacker News — Show HN

**Title:** Show HN: NextAgent – a progress-driven routing layer for multi-agent systems

**First comment:**

> Author here. NextAgent is a small routing layer for multi-agent setups. Instead of routing by
> task type, it scores agents by who's most likely to make the next meaningful progress given
> the current state, then runs that one and re-evaluates. Core is pure Python standard library
> with zero runtime dependencies (Python 3.9+, MIT).
>
> The thing I most want feedback on is the benchmark in `examples/benchmark.py`. It's a
> *simulation*, not a production measurement — I want to be upfront about that. The scenario is a
> production incident where the first root-cause hypothesis is wrong and the first fix fails, so
> the plan must change mid-flight. Holding the engine, agents, and stop policy fixed and varying
> only the routing strategy:
>
>     Strategy                      Steps  No-op  Cost  Final conf
>     NextAgent (progress-aware)      8      1     9.5    0.96
>     Fixed pipeline                 12      5    13.0    0.96
>     Random (avg 8 seeds)           42.2   35.5  47.3    0.96
>
> All three converge to the same confidence; the difference is wasted steps. NextAgent's one
> no-op is the failed-fix attempt any responder must make — I'm not claiming it avoids that. The
> claim is narrower: it can jump back to the agent the state needs instead of cycling a whole
> pipeline.
>
> Run `python examples/benchmark.py` on a fresh clone to reproduce, and
> `python -m unittest discover -s tests` for the 18 tests. Happy to be told where the model is
> too simple or where the framing oversells. Repo: https://github.com/vinayad/NextAgent

### Reddit

**r/Python** — *Title:* NextAgent: a progress-driven routing layer for multi-agent systems (std-lib only, MIT)

> NextAgent routes multi-agent systems by *progress* rather than task type: given the current
> state, which agent is most likely to make the next meaningful step? Core is pure Python
> standard library — zero runtime dependencies, Python 3.9+.
>
> There's a reproducible benchmark (a simulation, not a production claim) on an incident where
> the first fix fails and the plan has to change. Same engine/agents/stop-policy, routing varied:
> NextAgent 8 steps / 1 no-op / cost 9.5 vs fixed pipeline 12 / 5 / 13.0 vs random ~42 / ~36 / ~47,
> all reaching 0.96 confidence. The win is fewer wasted steps, not higher final quality.
>
> `python examples/benchmark.py` reproduces it; `python -m unittest discover -s tests` runs 18
> tests. It's my first public repo — feedback welcome. https://github.com/vinayad/NextAgent

**r/LocalLLaMA** — *Title:* A tiny std-lib routing layer that picks the next best agent by progress, not task type

> If you're orchestrating local models as multiple agents, you've probably hit the fixed-pipeline
> problem: the first plan is wrong and the chain keeps marching anyway. NextAgent scores agents by
> relevance × reliability minus cost/redundancy and runs whichever is most likely to make progress
> on the *current* state, then re-evaluates. It's model-agnostic — you plug in any callable as an
> agent (see `examples/03_llm_agents.py`), so it sits on top of whatever you're already running
> locally. Zero deps, MIT.
>
> Reproducible simulation in the repo: on an incident where the first fix fails, NextAgent uses
> 8 steps (1 no-op) vs a fixed pipeline's 12 (5 no-ops), both at 0.96 confidence — fewer wasted
> calls because it re-routes instead of cycling. https://github.com/vinayad/NextAgent

> **r/MachineLearning note:** self-promotion is restricted. Either post in the weekly
> **Saturday Showoff** thread, or make it a proper `[P]` (Project) post that leads with the
> method and the reproducible benchmark, not the pitch. Lead with the selection/progress
> formulas and the honest framing; link the repo at the end.

### Newsletter / Discord blurb

> **NextAgent** — a std-lib-only routing layer for multi-agent AI. It picks the next agent by
> who's most likely to make progress on the current state, not by task type. Reproducible
> in-repo benchmark: on an incident where the first fix fails, it uses 8 steps vs a fixed
> pipeline's 12 (same 0.96 confidence) by re-routing instead of cycling. Zero deps, MIT, 18 tests.
> https://github.com/vinayad/NextAgent

---

## 4. GitHub Trending strategy

The goal is sustained, honest interest — not a one-day spike.

- **Timing.** Trending weights recent stars heavily, so concentrate the launch. Aim for a
  Tue–Thu morning US Eastern, which overlaps US daytime + EU afternoon. Post HN and the social
  copy within the same ~2-hour window so the inbound lands together.
- **Sequence.** HN Show HN first (highest-signal audience and most likely to surface real
  critique), then X thread, then LinkedIn, then the relevant subreddit. Stagger by 30–60 min so
  you can actually respond to each.
- **First 48 hours = support shift.** Respond to every issue and comment fast and substantively.
  Triage bug reports immediately; turn good questions into doc fixes or issues. Fast, honest
  replies are what convert a visitor into a star and a contributor.
- **Make the first run flawless.** The single biggest conversion risk is a broken
  `python examples/benchmark.py` on a fresh clone. Test it on a clean machine/venv before posting.
- **Honest engagement only.** Do **not** buy stars, run star-exchange schemes, or use sock
  puppets — it gets repos flagged and torches credibility with exactly the engineers we want.
  Ask your real network to look *only if they find it genuinely useful.*
- **Keep the framing straight.** Always call the benchmark a reproducible simulation, never imply
  production numbers. State that all strategies reach 0.96 confidence and the win is wasted-step
  reduction. Over-claiming is the fastest way to lose the HN/r/ML crowd.
- **Have follow-ups ready.** Land 1–2 merged good-first-issue PRs in the first few days to signal
  the project is alive and review-responsive. Pin a "Roadmap / where to help" issue.
