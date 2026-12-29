# Contributor quickstart

Use Python 3.9 or newer. From a terminal, clone the project and create a
virtual environment:

```sh
git clone https://github.com/vinayad/NextAgent.git
cd NextAgent
python -m venv .venv
```

Activate it with `source .venv/bin/activate` in Bash or
`.\.venv\Scripts\Activate.ps1` in PowerShell. Run the remaining commands
from the repository root, not from `docs/`.

## Run the tests and an example

```sh
python -m pip install -e ".[dev]"
python -m unittest discover -s tests
python examples/01_quickstart.py
```

The test run should end in `OK`. The example prints a decision trace
without contacting a model provider. If you change routing behavior, run
`python examples/benchmark.py` and explain any change in results in your
pull request. See the [contribution guide](https://github.com/vinayad/NextAgent/blob/main/CONTRIBUTING.md)
for the full checklist.

## Preview a documentation change

MkDocs is only needed for the documentation:

```sh
python -m pip install "mkdocs==1.6.1"
python -m mkdocs build --strict
python -m mkdocs serve
```

Open the local URL printed by MkDocs. Edit a page in `docs/` and check its
links in the preview. If you add a page, include it in the navigation in
`mkdocs.yml`. Stop the server with Ctrl+C and run the strict build again.
Commit the Markdown and configuration, not the generated `site/` directory.
