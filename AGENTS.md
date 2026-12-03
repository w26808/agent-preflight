# AGENTS.md

Guidance for AI coding agents working in this repository.

## What this project is

`agent-preflight` is a dependency-free Python linter for AI agent instruction
files. The whole value of the tool is precision: a linter that cries wolf gets
switched off, so every rule must stay quiet on legitimate documentation.

## Layout

```text
agent_preflight/
  markdown.py   fence, heading and link scanning
  rules.py      one pure function per rule plus the RULES table
  linter.py     discovery, loading, sorting, exit codes
  report.py     text / markdown / json / github rendering
  cli.py        argparse front end
tests/          pytest suite, one test per rule plus edge cases
```

## The one rule that matters

`agent_preflight/rules.py` is the only place checks are implemented. A rule is a
pure function `(SourceFile, Context) -> Iterable[Finding]` registered in the
`RULES` tuple. Nothing else may read the filesystem during a check.

## Before you finish any change

```bash
python -m pytest
agent-preflight --fail-on warning
```

Both must pass. The second command runs the tool on this repository, so a stale
README or a broken relative link in the docs is a build failure.

## Style

- Standard library only. Adding a runtime dependency needs a good reason in the
  pull request description.
- Python 3.10 compatible syntax: no PEP 604 `X | Y` annotations at runtime,
  no `except*` groups, no PEP 695 generics.
- Every new rule ships with a positive test and a test proving it stays quiet
  inside a fenced code block.
- Docstrings are one line, imperative, and say what the function guarantees.
