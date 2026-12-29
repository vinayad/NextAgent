# NextAgent

NextAgent picks the next agent based on the gaps that remain in a task.
It is a routing library, not a model runtime. Each agent can be an ordinary
Python function that reads state and reports what it changed.

## Follow one decision

The [quickstart example](https://github.com/vinayad/NextAgent/blob/main/examples/01_quickstart.py)
starts with an open question about the requirements for a report.
A researcher resolves it and adds a writing task. A writer produces a draft
and adds a review task. A critic reviews the draft.

Run the example from an [installed checkout](contributing.md). Read the
printed trace one step at a time: which gap was open, who could address it,
and what changed after the agent ran? The order follows the changing gaps
rather than a hard-coded sequence.

## Where to go next

- [Algorithm](algorithm.md): how an agent is scored and progress is measured.
- [Architecture](architecture.md): where state, selection and stopping decisions live.
- [Framework comparison](comparison.md): how routing fits alongside other tools.
- [Contributor quickstart](contributing.md): install a checkout, run tests and preview these pages.
