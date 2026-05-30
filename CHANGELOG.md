# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-05-30

Initial public release.

### Added
- Progress-aware engine (`NextAgent`) that selects the next agent by expected
  forward progress rather than task type.
- `Selector` with a transparent, inspectable scoring formula
  (relevance × reliability − cost − redundancy).
- `ProgressEvaluator` for scoring realized progress deltas.
- `StopPolicy` with budget- and progress-aware stop conditions, including
  stuckness detection.
- `Trace` with a human-readable decision timeline (`str(result)`).
- `function_agent` helper plus an `Agent` base class for custom/LLM agents.
- Examples: quickstart, flagship incident-response demo, LLM-agent wiring, and a
  reproducible benchmark vs. a fixed pipeline and random selection.
- Zero runtime dependencies; pure Python standard library; Python 3.9+.

[Unreleased]: https://github.com/vinayad/NextAgent/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/vinayad/NextAgent/releases/tag/v0.1.0
