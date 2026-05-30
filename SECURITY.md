# Security Policy

## Supported versions

NextAgent is in early development (`0.1.x`, alpha). Only the latest `0.1.x`
release receives security fixes. There are no LTS branches yet.

| Version | Supported |
| ------- | --------- |
| 0.1.x   | ✅ (latest patch) |
| < 0.1   | ❌        |

## Reporting a vulnerability

Please report security issues **privately**. Do **not** open a public GitHub
issue or pull request for anything security-sensitive.

- Email: **vinay5jan@gmail.com**
- Include: affected version, a description of the issue, and a minimal
  reproduction if you have one.

You can expect an initial acknowledgement within **72 hours**. We'll work with
you on a fix and coordinate a disclosure timeline before any public discussion.
As a solo, volunteer-maintained project, response times are best-effort.

## Security model (read this)

NextAgent is a **routing layer**, not a sandbox. The core
([`nextagent/`](nextagent/)) is pure Python standard library with zero runtime
dependencies, and it does not by itself open files, sockets, or subprocesses.

What it *does* do is decide **which of the agents you register** runs next, then
call that agent's `act(state)`. The important consequence:

> Agents run with **your** privileges. NextAgent executes whatever code you give
> it — LLM clients, HTTP calls, shell commands, filesystem access, etc. It does
> not isolate, rate-limit, or vet that code.

Concretely, you are responsible for the trust boundary:

- **Treat agent code as you would any dependency.** A registered agent can do
  anything the host process can.
- **Treat LLM and tool outputs as untrusted input.** Summaries, artifacts, and
  `blackboard` values flow back into routing decisions. If an agent shells out
  based on model output, prompt injection can become command injection. Validate
  and escape before acting on generated content.
- **Sandbox side-effecting agents.** Run anything that touches the shell,
  network, secrets, or the filesystem with least privilege — containers,
  restricted credentials, allowlists, network egress controls.
- **Mind your budgets.** [`StopPolicy`](nextagent/policies.py) (`max_steps`,
  `max_cost`) bounds a run, but it is a control-flow guardrail, not a security
  boundary. Don't rely on it to contain a misbehaving agent.
- **Don't put secrets in `State`.** The trace ([`RunResult`](nextagent/engine.py),
  `str(result)`) is designed to be printed and shared. Keep credentials out of
  gaps, artifacts, summaries, and the blackboard.

### Out of scope

Vulnerabilities in agents *you* write or in third-party LLM/tool services are
not NextAgent issues. Reports about the routing engine, the example code under
[`examples/`](examples/), or the published package are in scope.

Thanks for helping keep NextAgent and its users safe.
