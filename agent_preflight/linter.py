"""Turn files on disk into findings, and findings into a report."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

from .models import (
    SEVERITIES,
    SEVERITY_RANK,
    Context,
    Finding,
    Options,
    SourceFile,
)
from .rules import RULES, selected_rules

DEFAULT_PATTERNS: Sequence[str] = (
    "AGENTS.md",
    "CLAUDE.md",
    ".cursorrules",
    ".cursor/rules/*.mdc",
    "GEMINI.md",
    ".github/copilot-instructions.md",
    ".windsurfrules",
)

MAX_BYTES = 2 * 1024 * 1024


class LintError(Exception):
    """Raised when the inputs cannot be linted at all."""


def discover(root: Path, patterns: Sequence[str] = DEFAULT_PATTERNS) -> List[Path]:
    """Expand the default patterns (or user globs) into a sorted file list."""

    found: List[Path] = []
    for pattern in patterns:
        if any(char in pattern for char in "*?["):
            found.extend(path for path in sorted(root.glob(pattern)) if path.is_file())
        else:
            candidate = root / pattern
            if candidate.is_file():
                found.append(candidate)

    unique: List[Path] = []
    seen = set()
    for path in found:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        unique.append(resolved)
    return unique


def load(paths: Iterable[Path], root: Optional[Path] = None) -> List[SourceFile]:
    """Read files into SourceFile objects, decoding UTF-8 leniently."""

    base = Path(root) if root is not None else Path.cwd()
    sources: List[SourceFile] = []
    for path in paths:
        if not path.is_file():
            raise LintError("not a file: " + str(path))
        size = path.stat().st_size
        if size > MAX_BYTES:
            raise LintError("file is larger than 2 MiB: " + str(path))
        raw = path.read_bytes().decode("utf-8", errors="replace")
        # Report paths with forward slashes everywhere. Windows would
        # otherwise produce "docs\\AGENTS.md", which breaks GitHub Actions
        # file annotations and Markdown links built from the path.
        try:
            display = path.resolve().relative_to(base.resolve()).as_posix()
        except ValueError:
            display = path.as_posix()
        sources.append(
            SourceFile(path=path.resolve(), display=display, lines=raw.splitlines())
        )
    return sources


def sort_findings(findings: Iterable[Finding]) -> List[Finding]:
    """Stable order: by file, then line, then severity, then rule id."""

    return sorted(
        findings,
        key=lambda item: (
            item.path,
            item.line if item.line is not None else 0,
            -SEVERITY_RANK.get(item.severity, 0),
            item.rule,
        ),
    )


def lint_sources(
    sources: Sequence[SourceFile],
    options: Optional[Options] = None,
    repo_root: Optional[Path] = None,
) -> List[Finding]:
    """Run every selected rule over every file."""

    opts = options or Options()
    context = Context(
        files=list(sources),
        options=opts,
        repo_root=Path(repo_root) if repo_root is not None else Path.cwd(),
    )
    try:
        active = selected_rules(select=opts.select, ignore=opts.ignore)
    except KeyError as error:
        raise LintError(str(error))

    findings: List[Finding] = []
    for source in sources:
        for rule in active:
            findings.extend(rule.check(source, context))
    return sort_findings(findings)


def count_by_severity(findings: Iterable[Finding]) -> Dict[str, int]:
    counts = {severity: 0 for severity in SEVERITIES}
    for finding in findings:
        counts[finding.severity] = counts.get(finding.severity, 0) + 1
    return counts


def exit_code_for(findings: Iterable[Finding], fail_on: str = "error") -> int:
    """Return 0 when nothing reaches the gate, 1 otherwise."""

    threshold = SEVERITY_RANK.get(fail_on)
    if threshold is None:
        raise ValueError("unknown severity: " + fail_on)
    for finding in findings:
        if SEVERITY_RANK.get(finding.severity, 0) >= threshold:
            return 1
    return 0


def lint_paths(
    root: Path,
    paths: Sequence[Path] = (),
    options: Optional[Options] = None,
    patterns: Sequence[str] = DEFAULT_PATTERNS,
) -> List[Finding]:
    """Convenience wrapper shared by the CLI and the tests."""

    opts = options or Options()
    root = Path(root)
    if opts.select:
        unknown = [name for name in opts.select if name not in {r.identifier for r in RULES}]
        if unknown:
            raise LintError("unknown rule(s): " + ", ".join(sorted(unknown)))

    targets = [Path(item) for item in paths] if paths else discover(root, patterns)
    if not targets:
        raise LintError("no instruction files found; pass a path or use --pattern")
    sources = load(targets, root=root)
    return lint_sources(sources, opts, repo_root=root)
