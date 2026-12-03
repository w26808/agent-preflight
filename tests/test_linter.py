"""Tests for discovery, loading and exit codes."""

from __future__ import annotations

import pytest

from agent_preflight.linter import (
    DEFAULT_PATTERNS,
    LintError,
    count_by_severity,
    discover,
    exit_code_for,
    lint_paths,
    load,
    sort_findings,
)
from agent_preflight.models import Finding, Options


def test_discover_finds_known_files(write_tree):
    root = write_tree({"AGENTS.md": "# A\n", ".cursorrules": "rule\n", "other.txt": "x\n"})
    found = {path.name for path in discover(root)}
    assert found == {"AGENTS.md", ".cursorrules"}


def test_discover_expands_globs(write_tree):
    root = write_tree(
        {".cursor/rules/style.mdc": "# Style\n", ".cursor/rules/api.mdc": "# API\n"}
    )
    names = sorted(path.name for path in discover(root))
    assert names == ["api.mdc", "style.mdc"]


def test_discover_deduplicates(write_tree):
    root = write_tree({"AGENTS.md": "# A\n"})
    found = discover(root, ["AGENTS.md", "AGENTS.md"])
    assert len(found) == 1


def test_discover_returns_empty_when_nothing_matches(tmp_path):
    assert discover(tmp_path) == []


def test_load_rejects_directories(tmp_path):
    with pytest.raises(LintError):
        load([tmp_path])


def test_load_requires_existing_file(tmp_path):
    with pytest.raises(LintError):
        load([tmp_path / "ghost.md"])


def test_load_uses_relative_display_path(write_tree):
    root = write_tree({"docs/AGENTS.md": "# A\n"})
    sources = load([root / "docs" / "AGENTS.md"], root=root)
    assert sources[0].display == "docs/AGENTS.md"


def test_display_path_always_uses_forward_slashes(write_tree):
    # Windows separates path components with a backslash. GitHub Actions file
    # annotations and Markdown links both require forward slashes, so the
    # reported path must not depend on the host platform.
    root = write_tree({"a/b/c/AGENTS.md": "# A\n"})
    sources = load([root / "a" / "b" / "c" / "AGENTS.md"], root=root)
    assert sources[0].display == "a/b/c/AGENTS.md"
    assert "\\" not in sources[0].display


def test_load_decodes_invalid_utf8(tmp_path):
    target = tmp_path / "AGENTS.md"
    target.write_bytes(b"# A\n\xff\xfe broken\n")
    sources = load([target], root=tmp_path)
    assert "broken" in sources[0].text


def test_lint_paths_without_files_raises(tmp_path):
    with pytest.raises(LintError):
        lint_paths(tmp_path)


def test_lint_paths_rejects_unknown_rule(write_tree):
    root = write_tree({"AGENTS.md": "# A\n"})
    with pytest.raises(LintError):
        lint_paths(root, [], options=Options(select=("nope",)))


def test_sort_findings_is_deterministic():
    findings = [
        Finding("b", "info", "m", "z.md", 2),
        Finding("a", "error", "m", "a.md", 9),
        Finding("c", "warning", "m", "a.md", 3),
    ]
    ordered = [(item.path, item.line) for item in sort_findings(findings)]
    assert ordered == [("a.md", 3), ("a.md", 9), ("z.md", 2)]


def test_count_by_severity():
    counts = count_by_severity(
        [
            Finding("a", "error", "m", "x.md"),
            Finding("b", "error", "m", "x.md"),
            Finding("c", "info", "m", "x.md"),
        ]
    )
    assert counts == {"error": 2, "warning": 0, "info": 1}


def test_exit_code_for_severity_gate():
    findings = [Finding("a", "warning", "m", "x.md")]
    assert exit_code_for(findings, "error") == 0
    assert exit_code_for(findings, "warning") == 1
    assert exit_code_for([], "info") == 0


def test_exit_code_rejects_unknown_severity():
    with pytest.raises(ValueError):
        exit_code_for([], "catastrophic")


def test_default_patterns_cover_common_tools():
    joined = " ".join(DEFAULT_PATTERNS)
    for name in ("AGENTS.md", "CLAUDE.md", "cursorrules", "copilot-instructions"):
        assert name in joined
