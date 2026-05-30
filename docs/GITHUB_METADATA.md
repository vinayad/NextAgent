# GitHub Repository Metadata

Reference for configuring the [NextAgent](https://github.com/vinayad/NextAgent) repository on GitHub.
Not consumed by code — this is a checklist for the maintainer.

## 1. "About" description

Paste into **Settings → General → Description** (keep under 350 chars):

> Progress-driven orchestration for AI systems. Always choose the next best agent. A lightweight routing layer that picks whichever agent is most likely to make the next meaningful progress — not the one a fixed pipeline says is "next". Pure Python standard library, zero runtime deps, Python >=3.9.

Website field: link to the docs site once it exists; until then leave blank or point at the README.

## 2. Topics

Paste into **About → Topics** (comma- or space-separated in the UI):

```
agents
ai-agents
multi-agent
agent-orchestration
llm
llm-agents
workflow-automation
decision-making
python
ai-framework
```

## 3. Social preview card (1280x640)

Upload under **Settings → General → Social preview**. Suggested text for the card:

- **Wordmark:** `NextAgent`
- **Tagline (primary):** `Always choose the next best agent.`
- **Sub-line (secondary):** `Progress-driven orchestration for multi-agent AI systems.`
- **Footer chips:** `Pure stdlib` · `Zero deps` · `Python 3.9+` · `MIT`
- **Optional proof point:** `8 steps vs 12 (fixed) vs 42 (random)` — the benchmark headline.

Design notes: dark background, monospace wordmark, one accent color. Keep total words low so it reads at thumbnail size. Avoid screenshots of code — the tagline does the work.

## 4. First 10 issues to file

Drawn from the README roadmap. Titles are issue-ready; bodies are seeds, expand as needed.
Items marked **[good first issue]** are scoped, low-context, and don't touch the core selection math.

1. **Publish `nextagent` to PyPI**
   Set up the build/publish flow (hatchling is already configured in `pyproject.toml`). Reserve the name, add a GitHub Action for `python -m build` + `twine upload` on tag.

2. **LangGraph adapter**
   Let a NextAgent `Selector` drive routing inside a LangGraph graph (or wrap LangGraph nodes as `Agent`s). Document the mapping between LangGraph state and `State`/`Gap`.

3. **CrewAI adapter**
   Wrap CrewAI agents/tasks as NextAgent `Agent`s so the progress-aware selector can choose among them. Example under `examples/`.

4. **OpenAI Agents SDK adapter**
   Bridge the OpenAI Agents SDK so its tools/agents are selectable via NextAgent. Show a minimal handoff example.

5. **Async execution support**
   Add an async run path (e.g. `arun`) so agents that do I/O can be awaited. Engine loop stays the same; only the `act` call and cost accounting become async-aware.

6. **JSON / OpenTelemetry trace export** *[good first issue]*
   Serialize `Trace`/`TraceEvent` to JSON, and add an optional OpenTelemetry span exporter. Pure-stdlib JSON path; OTel behind an extra so the core stays dependency-free.

7. **Persistent checkpoint + resume** *[good first issue]*
   Save `State` (goal, confidence, gaps, history, blackboard, total_cost) to disk and resume a run from it. Round-trip test in `tests/`.

8. **Learned / bandit selection policy**
   Add an optional `Selector` variant that updates agent weights online (e.g. a bandit over the realized-success multiplier) instead of the fixed scoring formula. Keep the default deterministic selector as-is.

9. **More example scenarios** *[good first issue]*
   Add 2–3 scenarios beyond incident response (e.g. research-and-write, data-pipeline debugging) under `examples/`, mirroring the structure of `examples/02_incident_response.py`.

10. **Docs site** *[good first issue]*
    Stand up a docs site (MkDocs or similar) from the README and `docs/`. **[good first issue]** also for the sub-task: add a contributor quickstart page covering `python -m unittest discover -s tests`.

(That is 5 issues tagged good first issue: #6, #7, #9, #10, plus the docs contributor sub-task on #10. If a sixth is wanted, the JSON-only half of #6 can be split out.)

Also add the labels themselves before filing: `good first issue`, `enhancement`, `adapter`, `docs`, `help wanted`.

## 5. v0.1.0 release checklist

- [ ] Version set to `0.1.0` in `pyproject.toml`.
- [ ] All tests pass: `python -m unittest discover -s tests` (18 tests).
- [ ] Examples run clean: `01_quickstart.py`, `02_incident_response.py`, `03_llm_agents.py`.
- [ ] Benchmark reproduces the published numbers: `python examples/benchmark.py`
      (NextAgent 8 steps / 1 no-op / 9.5 cost; fixed 12 / 5; random ~42.2 / ~35.5; all reach 0.96 confidence).
- [ ] `README.md` links resolve (relative links to `nextagent/`, `examples/`, `tests/`).
- [ ] `LICENSE` present and MIT; author attributed (Vinay Yadav).
- [ ] Public API in `nextagent/__init__.py` matches the README's documented surface.
- [ ] `python -m build` produces sdist + wheel with no warnings.
- [ ] Install check in a clean venv: `pip install dist/*.whl` then `import nextagent`.
- [ ] Confirm zero runtime dependencies (any extras are optional and gated).
- [ ] "About" description, topics, and social preview configured (sections 1–3).
- [ ] First 10 issues filed and labeled (section 4).
- [ ] Tag and push: `git tag v0.1.0 && git push --tags`.
- [ ] Create the GitHub Release with notes (highlight the benchmark and the zero-dep design).
- [ ] Publish to PyPI (see issue #1) and verify `pip install nextagent` works from a clean environment.
