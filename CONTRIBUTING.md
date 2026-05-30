# Contributing to NextAgent

Thanks for your interest in NextAgent! This is a young project aiming for a high quality bar, and thoughtful contributions of every size are welcome — bug reports, docs, examples, tests, and code.

NextAgent is a lightweight, progress-driven routing layer for multi-agent systems. The most important architectural rule is below, so please read it before opening a PR.

> **The core has zero runtime dependencies.** Everything under [`nextagent/`](nextagent/) is pure Python standard library (Python >= 3.9). Please keep it that way.

## Dev setup

```bash
git clone https://github.com/vinayad/NextAgent
cd NextAgent
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

The editable install picks up your local changes immediately. The `[dev]` extra pulls in test/lint tooling only — none of it leaks into the runtime core.

## Running tests

The suite uses the stdlib `unittest` runner (18 tests):

```bash
python -m unittest discover -s tests
```

If you prefer `pytest`, it works too and discovers the same tests:

```bash
pytest
```

Please add or update tests for any behavior you change. Keep tests deterministic — the selector and evaluator are pure functions of state, so there's no excuse for flakiness.

## Running the examples and benchmark

The [`examples/`](examples/) directory is the fastest way to understand the engine:

```bash
python examples/01_quickstart.py
python examples/02_incident_response.py
python examples/benchmark.py
```

[`examples/benchmark.py`](examples/benchmark.py) is the flagship comparison (progress-aware routing vs. a fixed pipeline vs. random selection) on a production-incident scenario where the first hypothesis is wrong. It's reproducible — if your change alters the reported numbers, that's a signal worth explaining in your PR.

## Code style

- **Stdlib-only core.** No third-party imports anywhere under `nextagent/`. If a feature seems to need a dependency, open an issue first so we can discuss alternatives.
- **Type hints** on public functions, methods, and dataclass fields.
- **Docstrings** that match the tone and format of the existing modules ([`selector.py`](nextagent/selector.py), [`evaluator.py`](nextagent/evaluator.py), [`engine.py`](nextagent/engine.py) are good references). Explain *why* a formula or threshold exists, not just *what* the code does.
- Prefer small, readable functions and clear names over cleverness. The selection and progress formulas are the heart of the library — keep them legible.
- Don't break the public API in [`nextagent/__init__.py`](nextagent/__init__.py) without flagging it explicitly.

## Proposing a feature

**Open an issue first.** Describe the use case and how it fits the "always choose the next best agent" model. This saves you from building something that conflicts with the design, and lets us shape the API together before code is written. Small fixes and docs can go straight to a PR.

## Pull request checklist

Before you open a PR, please confirm:

- [ ] Tests pass: `python -m unittest discover -s tests`
- [ ] New behavior has tests
- [ ] **No new dependencies in the core** (`nextagent/`)
- [ ] Type hints and docstrings added/updated to match existing style
- [ ] Docs and relevant examples updated if behavior changed
- [ ] If benchmark numbers change, the PR explains why

Keep PRs focused — one logical change per PR is much easier to review and merge.

## Good first issues

New here? Look for issues labeled [`good first issue`](https://github.com/vinayad/NextAgent/labels/good%20first%20issue) on the tracker. Doc improvements, new example scenarios, and additional test coverage are all great starting points and genuinely useful.

## License

By contributing, you agree that your contributions are licensed under the project's [MIT License](LICENSE).
