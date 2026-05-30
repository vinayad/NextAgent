---
name: Feature request
about: Suggest an idea or improvement for NextAgent
title: "[Feature] "
labels: enhancement
---

## Problem / motivation

What problem are you trying to solve? Describe the use case rather than the
solution — e.g. "I'm routing a fleet of agents and I can't express X" or
"the selector picks the wrong agent when Y."

If it relates to routing behavior, mention which piece is involved
([`Selector`](../../nextagent/selector.py),
[`ProgressEvaluator`](../../nextagent/evaluator.py),
[`StopPolicy`](../../nextagent/policies.py), or the
[engine loop](../../nextagent/engine.py)).

## Proposed solution

What would you like to happen? If it touches the public API
([`nextagent/__init__.py`](../../nextagent/__init__.py)), sketch the signature
or behavior you have in mind. A short before/after snippet helps.

## Alternatives considered

What workarounds did you try, and why do they fall short? (Custom `selector=`,
`evaluator=`, or `policy=` arguments, a subclassed `Agent`, adjusting the
selection weights, etc.)

## Would this add a core dependency?

NextAgent's core is **pure Python standard library — zero runtime
dependencies** (Python >= 3.9). Please confirm one of:

- [ ] No new dependency — implementable with the standard library only.
- [ ] Needs a third-party package, but it could live in an optional extra
      or an `examples/` integration rather than the core.
- [ ] Unsure — happy to discuss the trade-off.

## Additional context

Anything else: related issues, links, the scenario you're routing, or
reproduction details. If it's about selection quality, the trace from
`str(result)` is often the most useful thing to paste.
