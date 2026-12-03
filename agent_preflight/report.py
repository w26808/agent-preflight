"""Render findings as text, Markdown, JSON, or GitHub Actions annotations."""

from __future__ import annotations

import json
from typing import Iterable, List

from .models import Finding

FORMATS = ("text", "markdown", "json", "github")


def location(finding: Finding) -> str:
    if finding.line is None:
        return finding.path
    return "{}:{}".format(finding.path, finding.line)


def render_text(findings: Iterable[Finding], color: bool = False) -> str:
    lines: List[str] = []
    for finding in findings:
        headline = "{}: {}: {}".format(location(finding), finding.severity, finding.message)
        if color:
            headline = "\033[1m{}\033[0m".format(headline)
        lines.append(headline)
        lines.append("    rule: {}".format(finding.rule))
        if finding.suggestion:
            lines.append("    hint: {}".format(finding.suggestion))
    return "\n".join(lines)


def render_markdown(findings: Iterable[Finding], title: str = "agent-preflight") -> str:
    items = list(findings)
    if not items:
        return "## {}\n\nAll checks passed.\n".format(title)
    rows = ["| severity | rule | location | message |", "| --- | --- | --- | --- |"]
    for finding in items:
        rows.append(
            "| {} | `{}` | `{}` | {} |".format(
                finding.severity, finding.rule, location(finding), finding.message
            )
        )
    return "## {}\n\n{}\n".format(title, "\n".join(rows))


def render_json(findings: Iterable[Finding]) -> str:
    payload = {"findings": [finding.as_dict() for finding in findings]}
    return json.dumps(payload, indent=2, ensure_ascii=False)


def render_github(findings: Iterable[Finding]) -> str:
    """Emit workflow commands understood by GitHub Actions runners."""

    lines: List[str] = []
    for finding in findings:
        if finding.severity == "info":
            continue
        command = "error" if finding.severity == "error" else "warning"
        properties = ["file={}".format(finding.path)]
        if finding.line is not None:
            properties.append("line={}".format(finding.line))
        properties.append("title={}".format(finding.rule))
        lines.append(
            "::{} {}::{}".format(
                command, ",".join(properties), finding.message.replace("\n", " ")
            )
        )
    return "\n".join(lines)


def summarize(findings: Iterable[Finding]) -> str:
    counts = {"error": 0, "warning": 0, "info": 0}
    for finding in findings:
        counts[finding.severity] = counts.get(finding.severity, 0) + 1
    total = sum(counts.values())
    if total == 0:
        return "OK: no findings"
    return "{} finding(s): {} error, {} warning, {} info".format(
        total, counts["error"], counts["warning"], counts["info"]
    )


def render(findings: Iterable[Finding], fmt: str = "text", color: bool = False) -> str:
    items = list(findings)
    if fmt == "text":
        return render_text(items, color=color)
    if fmt == "markdown":
        return render_markdown(items)
    if fmt == "json":
        return render_json(items)
    if fmt == "github":
        return render_github(items)
    raise ValueError("unknown format: " + fmt)
