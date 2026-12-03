"""Tests for the renderers."""

from __future__ import annotations

from agent_preflight.models import Finding
from agent_preflight.report import (
    render_github,
    render_json,
    render_markdown,
    render_text,
    summarize,
)


def sample():
    return [
        Finding(
            rule="broken-link",
            severity="error",
            message="link target 'docs/x.md' does not exist",
            path="AGENTS.md",
            line=12,
            suggestion="create the file",
        ),
        Finding(
            rule="todo-marker",
            severity="warning",
            message="unfinished marker TODO at line 3",
            path="CLAUDE.md",
            line=None,
        ),
    ]


def test_text_includes_location_and_hint():
    out = render_text(sample())
    assert "AGENTS.md:12: error:" in out
    assert "hint: create the file" in out
    assert "CLAUDE.md: warning:" in out


def test_text_can_be_colored():
    assert "\033[1m" in render_text(sample(), color=True)


def test_markdown_table():
    out = render_markdown(sample())
    assert out.count("|") >= 8
    assert "All checks passed" in render_markdown([])


def test_json_round_trips():
    import json

    payload = json.loads(render_json(sample()))
    assert payload["findings"][1]["rule"] == "todo-marker"
    assert payload["findings"][1]["line"] is None


def test_github_skips_info():
    findings = sample() + [
        Finding(rule="oversized", severity="info", message="too long", path="A.md")
    ]
    out = render_github(findings)
    assert "::error file=AGENTS.md,line=12" in out
    assert "::warning file=CLAUDE.md" in out
    assert "oversized" not in out


def test_summarize():
    assert summarize([]) == "OK: no findings"
    assert summarize(sample()).startswith("2 finding(s)")


def test_unknown_format_is_rejected():
    from agent_preflight.report import render

    try:
        render([], "yaml")
    except ValueError as error:
        assert "unknown format" in str(error)
    else:  # pragma: no cover
        raise AssertionError("expected ValueError")
