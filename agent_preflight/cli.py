"""Command line interface: `agent-preflight [paths...]`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from . import __version__
from .linter import DEFAULT_PATTERNS, LintError, lint_paths
from .models import Options, SEVERITIES
from .report import FORMATS, render, summarize
from .rules import RULES, rule_table


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-preflight",
        description=(
            "Preflight checks for AI agent instruction files "
            "(AGENTS.md, CLAUDE.md, .cursorrules, and friends)."
        ),
        epilog="Exit codes: 0 clean or below --fail-on, 1 findings at or above "
        "--fail-on, 2 usage error.",
    )
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="files to check (default: auto-discover common instruction files)",
    )
    parser.add_argument(
        "-C",
        "--directory",
        type=Path,
        default=Path("."),
        help="repository root used for discovery and relative paths (default: .)",
    )
    parser.add_argument(
        "--pattern",
        action="append",
        dest="patterns",
        metavar="GLOB",
        help="extra discovery glob, may be repeated (default: the built-in list)",
    )
    parser.add_argument(
        "--format",
        choices=FORMATS,
        default="text",
        help="output format (default: text)",
    )
    parser.add_argument(
        "--fail-on",
        choices=SEVERITIES,
        default="error",
        help="lowest severity that makes the run fail (default: error)",
    )
    parser.add_argument(
        "--select",
        action="append",
        default=[],
        metavar="RULE",
        help="run only these rules, may be repeated",
    )
    parser.add_argument(
        "--ignore",
        action="append",
        default=[],
        metavar="RULE",
        help="skip these rules, may be repeated",
    )
    parser.add_argument(
        "--max-lines",
        type=int,
        default=400,
        help="line budget for the oversized rule (0 disables it, default: 400)",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="disable ANSI styling in text output",
    )
    parser.add_argument(
        "--list-rules",
        action="store_true",
        help="print the rule table and exit",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="agent-preflight " + __version__,
    )
    return parser


def format_rule_table() -> str:
    rows = [("ID", "SEVERITY", "TITLE")]
    for rule in rule_table():
        rows.append((rule["id"], rule["severity"], rule["title"]))
    widths = [max(len(row[index]) for row in rows) for index in range(3)]
    lines = []
    for position, row in enumerate(rows):
        line = "  ".join(
            cell.ljust(widths[index]) for index, cell in enumerate(row)
        ).rstrip()
        lines.append(line)
        if position == 0:
            lines.append("  ".join("-" * width for width in widths))
    return "\n".join(lines)


def validate_rules(names: Sequence[str]) -> Optional[str]:
    known = {rule.identifier for rule in RULES}
    unknown = sorted(name for name in names if name not in known)
    if unknown:
        return "unknown rule(s): {} (see --list-rules)".format(", ".join(unknown))
    return None


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_rules:
        print(format_rule_table())
        return 0

    problem = validate_rules(list(args.select) + list(args.ignore))
    if problem:
        parser.error(problem)

    root = args.directory
    if not root.is_dir():
        parser.error("not a directory: {}".format(root))

    patterns = tuple(args.patterns) if args.patterns else DEFAULT_PATTERNS
    options = Options(
        max_lines=args.max_lines,
        select=tuple(args.select),
        ignore=tuple(args.ignore),
    )

    try:
        findings = lint_paths(root, args.paths, options=options, patterns=patterns)
    except LintError as error:
        print("agent-preflight: {}".format(error), file=sys.stderr)
        return 2

    color = not args.no_color and sys.stdout.isatty()
    rendered = render(findings, args.format, color=color)
    if rendered:
        print(rendered)

    summary = summarize(findings)
    if args.format in ("text", "github"):
        print(summary, file=sys.stderr if args.format == "github" else sys.stdout)

    from .linter import exit_code_for

    return exit_code_for(findings, fail_on=args.fail_on)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
