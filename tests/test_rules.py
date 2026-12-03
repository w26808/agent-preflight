"""One test per rule, driven by small temporary repositories."""

from __future__ import annotations

from pathlib import Path

from agent_preflight.linter import lint_paths
from agent_preflight.models import Options


def ids(findings):
    return sorted({finding.rule for finding in findings})


def lint(root: Path, name: str = "AGENTS.md", **kwargs):
    options = Options(**kwargs)
    return lint_paths(root, [root / name], options=options)


def test_broken_link(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                See [the guide](docs/guide.md) and [the missing one](docs/nope.md).
            """,
            "docs/guide.md": "# Guide\n",
        }
    )
    findings = lint(root)
    broken = [item for item in findings if item.rule == "broken-link"]
    assert len(broken) == 1
    assert "docs/nope.md" in broken[0].message
    assert broken[0].line == 3
    assert broken[0].severity == "error"


def test_broken_anchor(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                Jump to [install](#installation).
                Jump to [build](#build).
            """
        }
    )
    broken = [item for item in lint(root) if item.rule == "broken-link"]
    assert [item.line for item in broken] == [3, 4]


def test_anchor_resolves_after_slugification(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                ## Getting Started

                See [start](#getting-started).
            """
        }
    )
    assert "broken-link" not in ids(lint(root))


def test_external_links_are_ignored(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                - [docs](https://example.com/missing.md)
                - [mail](mailto:team@example.com)
            """
        }
    )
    assert "broken-link" not in ids(lint(root))


def test_links_inside_fences_are_ignored(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                ```markdown
                [broken](nowhere.md)
                ```
            """
        }
    )
    assert "broken-link" not in ids(lint(root))


def test_missing_script(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                Run `scripts/setup.sh` first, then `make test`.
            """,
            "scripts/setup.sh": "#!/bin/sh\n",
        }
    )
    findings = [item for item in lint(root) if item.rule == "missing-script"]
    assert findings == []


def test_missing_script_detects_absent_path(write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nRun `scripts/ghost.sh` first.\n"})
    findings = [item for item in lint(root) if item.rule == "missing-script"]
    assert len(findings) == 1
    assert "scripts/ghost.sh" in findings[0].message


def test_missing_script_ignores_elided_paths(write_tree):
    root = write_tree(
        {"AGENTS.md": "# P\n\nEdit `src/.../loader.py` and `pkg/*/main.go`.\n"}
    )
    assert "missing-script" not in ids(lint(root))


def test_unclosed_fence(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                ```bash
                make test
            """
        }
    )
    findings = [item for item in lint(root) if item.rule == "unclosed-fence"]
    assert len(findings) == 1
    assert findings[0].severity == "error"


def test_empty_section(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                One sentence of context.

                ## Build

                ## Test

                `make test`
            """
        }
    )
    findings = [item for item in lint(root) if item.rule == "empty-section"]
    assert [item.line for item in findings] == [5]


def test_parent_section_with_subsections_is_not_empty(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                Short intro.

                ## Workflow

                ### Build

                Run the tests.

                ### Test

                Run them again.
            """
        }
    )
    assert "empty-section" not in ids(lint(root))


def test_empty_subsection_reports_its_own_line(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                Short intro.

                ## Workflow

                ### Build

                ### Test

                Run them.
            """
        }
    )
    findings = [item for item in lint(root) if item.rule == "empty-section"]
    assert [item.line for item in findings] == [7]


def test_section_with_html_comment_only_is_empty(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                ## Build

                <!-- filled later -->
            """
        }
    )
    assert "empty-section" in ids(lint(root))


def test_duplicate_heading(write_tree):
    root = write_tree(
        {
            "AGENTS.md": """
                # Project

                ## Rules

                Be nice.

                ## rules

                Be nice again.
            """
        }
    )
    findings = [item for item in lint(root) if item.rule == "duplicate-heading"]
    assert len(findings) == 1
    assert findings[0].line == 7


def test_heading_skip(write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\n### Deep\n\ntext\n"})
    findings = [item for item in lint(root) if item.rule == "heading-skip"]
    assert len(findings) == 1
    assert findings[0].severity == "info"


def test_todo_marker(write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nTODO: document the release flow.\n"})
    findings = [item for item in lint(root) if item.rule == "todo-marker"]
    assert len(findings) == 1
    assert "TODO" in findings[0].message


def test_todo_names_are_not_markers(write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nUse TODOS.md for open work.\n"})
    assert "todo-marker" not in ids(lint(root))


def test_placeholder(write_tree):
    root = write_tree(
        {"AGENTS.md": "# {{project_name}}\n\nDeploy with <YOUR_API_TOKEN>.\n"}
    )
    findings = [item for item in lint(root) if item.rule == "placeholder"]
    assert len(findings) == 2


def test_non_portable_path(write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nSource lives in /home/alice/work/repo.\n"})
    findings = [item for item in lint(root) if item.rule == "non-portable-path"]
    assert len(findings) == 1
    assert "alice" in findings[0].message


def test_duplicate_line(write_tree):
    sentence = "Always run the full test suite before you open a pull request, please."
    root = write_tree({"AGENTS.md": "# P\n\n" + sentence + "\n\n" + sentence + "\n"})
    findings = [item for item in lint(root) if item.rule == "duplicate-line"]
    assert len(findings) == 1
    assert findings[0].line == 5


def test_duplicate_line_ignores_short_lines(write_tree):
    root = write_tree({"AGENTS.md": "# P\n\n- ok\n- ok\n"})
    assert "duplicate-line" not in ids(lint(root))


def test_oversized(write_tree):
    body = "# P\n\n" + "\n\n".join("Paragraph {}".format(i) for i in range(20))
    root = write_tree({"AGENTS.md": body + "\n"})
    findings = [item for item in lint(root, max_lines=10) if item.rule == "oversized"]
    assert len(findings) == 1
    assert "20" in findings[0].message or "over the 10 line budget" in findings[0].message


def test_oversized_disabled_with_zero(write_tree):
    body = "# P\n\n" + "\n\n".join("Paragraph {}".format(i) for i in range(20))
    root = write_tree({"AGENTS.md": body + "\n"})
    assert "oversized" not in ids(lint(root, max_lines=0))


def test_select_limits_rules(write_tree):
    root = write_tree({"AGENTS.md": "# P\n\nTODO: x\n\nRun `ghost.sh`\n"})
    findings = lint(root, select=("todo-marker",))
    assert ids(findings) == ["todo-marker"]


def test_ignore_skips_rule(write_tree):
    root = write_tree({"AGENTS.md": "# P\n\nTODO: x\n"})
    assert ids(lint(root, ignore=("todo-marker",))) == []
