"""End-to-end tests for the command line interface."""

from __future__ import annotations

import json

import pytest

from agent_preflight.cli import main


def run(capsys, *argv):
    code = main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_list_rules(capsys):
    code, out, _ = run(capsys, "--list-rules")
    assert code == 0
    assert "broken-link" in out
    assert "SEVERITY" in out


def test_clean_file_exits_zero(capsys, write_tree):
    root = write_tree(
        {"AGENTS.md": "# Project\n\nShort description.\n\n## Build\n\nRun the tests.\n"}
    )
    code, out, _ = run(capsys, "-C", str(root), str(root / "AGENTS.md"))
    assert code == 0
    assert "OK: no findings" in out


def test_error_severity_fails_the_run(capsys, write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nSee [gone](missing.md).\n"})
    code, out, _ = run(capsys, "-C", str(root), str(root / "AGENTS.md"))
    assert code == 1
    assert "broken-link" in out


def test_fail_on_warning(capsys, write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nTODO: later\n"})
    code_error, _, _ = run(
        capsys, "-C", str(root), "--fail-on", "error", str(root / "AGENTS.md")
    )
    assert code_error == 0
    code_warning, _, _ = run(
        capsys, "-C", str(root), "--fail-on", "warning", str(root / "AGENTS.md")
    )
    assert code_warning == 1


def test_fail_on_info_catches_style_nits(capsys, write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nIntro text.\n\n### Deep\n\ntext\n"})
    code_warning, _, _ = run(
        capsys, "-C", str(root), "--fail-on", "warning", str(root / "AGENTS.md")
    )
    assert code_warning == 0
    code_info, _, _ = run(
        capsys, "-C", str(root), "--fail-on", "info", str(root / "AGENTS.md")
    )
    assert code_info == 1


def test_json_format_is_machine_readable(capsys, write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nTODO: later\n"})
    code, out, _ = run(
        capsys, "-C", str(root), "--format", "json", str(root / "AGENTS.md")
    )
    payload = json.loads(out)
    assert code == 0
    assert payload["findings"][0]["rule"] == "todo-marker"
    assert payload["findings"][0]["severity"] == "warning"
    assert payload["findings"][0]["line"] == 3


def test_markdown_format(capsys, write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nTODO: later\n"})
    _, out, _ = run(capsys, "-C", str(root), "--format", "markdown", str(root / "AGENTS.md"))
    assert out.startswith("## agent-preflight")
    assert "| warning |" in out


def test_github_format_uses_workflow_commands(capsys, write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nSee [gone](missing.md).\n\nTODO: x\n"})
    _, out, err = run(capsys, "-C", str(root), "--format", "github", str(root / "AGENTS.md"))
    assert "::error file=" in out
    assert "::warning file=" in out
    assert "finding(s)" in err


def test_unknown_rule_is_a_usage_error(capsys, write_tree):
    root = write_tree({"AGENTS.md": "# Project\n"})
    with pytest.raises(SystemExit) as error:
        main(["-C", str(root), "--select", "nope", str(root / "AGENTS.md")])
    assert error.value.code == 2


def test_missing_directory_is_a_usage_error(capsys, tmp_path):
    with pytest.raises(SystemExit) as error:
        main(["-C", str(tmp_path / "nope")])
    assert error.value.code == 2


def test_no_files_found_exits_two(capsys, tmp_path):
    code, out, err = run(capsys, "-C", str(tmp_path))
    assert code == 2
    assert "no instruction files found" in err


def test_discovery_finds_agents_md(capsys, write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nTODO: later\n"})
    code, out, _ = run(capsys, "-C", str(root))
    assert "TODO" in out or "todo-marker" in out


def test_custom_pattern(capsys, write_tree):
    root = write_tree({"docs/agent-notes.md": "# Notes\n\nTODO: later\n"})
    code, out, _ = run(capsys, "-C", str(root), "--pattern", "docs/*.md")
    assert "todo-marker" in out


def test_max_lines_flag(capsys, write_tree):
    body = "# P\n\n" + "\n\n".join("Paragraph {}".format(i) for i in range(30))
    root = write_tree({"AGENTS.md": body + "\n"})
    _, out, _ = run(capsys, "-C", str(root), "--max-lines", "5", str(root / "AGENTS.md"))
    assert "oversized" in out


def test_ignore_flag(capsys, write_tree):
    root = write_tree({"AGENTS.md": "# Project\n\nTODO: later\n"})
    _, out, _ = run(
        capsys,
        "-C",
        str(root),
        "--ignore",
        "todo-marker",
        "--format",
        "json",
        str(root / "AGENTS.md"),
    )
    assert json.loads(out)["findings"] == []
