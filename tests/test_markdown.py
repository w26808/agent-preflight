"""Unit tests for the hand-rolled Markdown scanner."""

from __future__ import annotations

from agent_preflight.markdown import (
    anchors_for,
    fenced_line_numbers,
    iter_headings,
    iter_prose_lines,
    scan_fences,
    slugify,
)


def test_scan_fences_detects_closed_block():
    lines = ["intro", "```bash", "make test", "```", "outro"]
    fences = scan_fences(lines)
    assert len(fences) == 1
    assert fences[0].start == 2
    assert fences[0].end == 4
    assert fences[0].info == "bash"
    assert fences[0].closed is True


def test_scan_fences_reports_unclosed_block():
    lines = ["text", "```python", "print(1)"]
    fences = scan_fences(lines)
    assert len(fences) == 1
    assert fences[0].closed is False
    assert fences[0].end == 3


def test_scan_fences_requires_matching_marker_length():
    lines = ["````md", "```", "still code", "````"]
    fences = scan_fences(lines)
    assert len(fences) == 1
    assert fences[0].start == 1
    assert fences[0].end == 4


def test_scan_fences_handles_tilde_blocks():
    lines = ["~~~yaml", "a: 1", "~~~"]
    fences = scan_fences(lines)
    assert len(fences) == 1 and fences[0].closed


def test_fenced_line_numbers_covers_whole_block():
    lines = ["a", "```", "b", "```", "c"]
    assert fenced_line_numbers(lines) == {2, 3, 4}


def test_iter_prose_lines_skips_fences_and_inline_code():
    lines = [
        "keep `docs/missing.md` out",
        "```",
        "inside fence",
        "```",
        "  ",
    ]
    prose = list(iter_prose_lines(lines))
    assert prose == [(1, "keep  out")]


def test_iter_headings_ignores_hash_lines_inside_fences():
    lines = ["# Title", "```", "# not a heading", "```", "## Sub"]
    headings = list(iter_headings(lines))
    assert [heading.text for heading in headings] == ["Title", "Sub"]
    assert [heading.level for heading in headings] == [1, 2]


def test_iter_headings_strips_trailing_hashes():
    headings = list(iter_headings(["## Usage ##"]))
    assert headings[0].text == "Usage"


def test_slugify_matches_github_shape():
    assert slugify("Getting Started!") == "getting-started"
    assert slugify("API / v2") == "api--v2"


def test_anchors_for_adds_numeric_suffixes():
    from agent_preflight.markdown import Heading

    headings = [Heading(1, 2, "Setup"), Heading(5, 2, "Setup")]
    assert anchors_for(headings) == {"setup", "setup-1"}
