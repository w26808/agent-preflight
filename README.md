# agent-preflight

[![CI](https://github.com/your-name/agent-preflight/actions/workflows/ci.yml/badge.svg)](https://github.com/your-name/agent-preflight/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**Lint the instruction files that steer your AI coding agents.**

`AGENTS.md`, `CLAUDE.md`, `.cursorrules`, `.cursor/rules/*.mdc` and
`.github/copilot-instructions.md` are now part of the build. They rot silently:
a script gets renamed, a link rots, a `TODO` ships to production, a template
placeholder is never filled in. `agent-preflight` catches that in CI the same
way you already check code.

- **Zero runtime dependencies.** Pure Python 3.8+, nothing to audit.
- **11 rules** for links, structure, staleness and portability.
- **Fast** -- plain line scanning, no Markdown parser, no network.
- **Friendly output** -- text for humans, Markdown for PR comments, JSON for
  tooling, and native GitHub Actions annotations.

## Install

```bash
pip install agent-preflight
```

Or run it from a checkout without installing:

```bash
python -m agent_preflight.cli --help
```

## Use

```bash
# Check every instruction file the tool knows about
agent-preflight

# Check specific files
agent-preflight AGENTS.md docs/agents/*.md

# Fail CI on warnings too, and let GitHub annotate the diff
agent-preflight --fail-on warning --format github

# See what can be checked
agent-preflight --list-rules
```

Exit codes: `0` clean (or below `--fail-on`), `1` findings at or above
`--fail-on`, `2` usage error.

### A sample run

```text
AGENTS.md:12: error: link target 'docs/onboarding.md' does not exist
    rule: broken-link
    hint: create the file or drop the link
AGENTS.md:40: warning: unfinished marker TODO at line 40
    rule: todo-marker
    hint: resolve it or move the note to the issue tracker
2 finding(s): 1 error, 1 warning, 0 info
```

## Rules

| ID | Severity | What it catches |
| --- | --- | --- |
| `broken-link` | error | Relative link or `#anchor` that resolves to nothing |
| `missing-script` | warning | Backticked path such as `scripts/build.sh` that is absent |
| `unclosed-fence` | error | A code fence that is never closed |
| `empty-section` | warning | A heading followed by no content |
| `duplicate-heading` | warning | The same heading twice in one file |
| `heading-skip` | info | Heading levels that jump, e.g. h1 to h3 |
| `todo-marker` | warning | Leftover `TODO`/`FIXME`/`HACK`/`XXX`/`TBD` |
| `placeholder` | warning | Template text like `{{project}}` or `<YOUR_TOKEN>` |
| `non-portable-path` | info | Absolute `/home/<user>` or `/Users/<user>` paths |
| `duplicate-line` | info | The same sentence twice -- a classic drift source |
| `oversized` | info | File longer than `--max-lines` (default 400) |

Run a subset with `--select`, or silence one with `--ignore`. Both accept the
rule IDs above and may be repeated.

Everything inside fenced code blocks is ignored, so a rule never fires on the
example commands in your docs.

## In CI

```yaml
name: Agent docs
on: [push, pull_request]
jobs:
  preflight:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: pip install agent-preflight
      - run: agent-preflight --fail-on warning --format github
```

## As a pre-commit hook

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/your-name/agent-preflight
    rev: v0.1.0
    hooks:
      - id: agent-preflight
```

## Configuration

There is no config file by design -- every knob is a flag, so the behaviour of a
run is visible in the command that produced it. If you need per-repository
policy, put the flags in a Makefile target or a CI step.

## How it works

```text
agent_preflight/
  markdown.py   a small fence/heading/link scanner (no parser dependency)
  rules.py      one pure function per rule: (file, context) -> findings
  linter.py     discovery, loading, sorting, exit codes
  report.py     text / markdown / json / github rendering
  cli.py        argparse front end
```

Rules receive a `SourceFile` (path plus lines) and a `Context` (sibling files,
options, repository root) and yield `Finding` objects. Adding a rule means
writing one function and appending a `Rule(...)` entry -- see
[`CONTRIBUTING.md`](CONTRIBUTING.md).

## Development

```bash
python -m pip install -e ".[dev]"
python -m pytest
python -m flake8 agent_preflight tests
agent-preflight --fail-on warning   # dogfood: this repo checks itself
```

The suite is plain `pytest` -- no plugins are required. If you have unrelated
pytest plugins installed globally and the run fails during collection, use
`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest`.

## License

MIT -- see [`LICENSE`](LICENSE).
