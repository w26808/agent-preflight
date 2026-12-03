"""The rule set.

Every rule is a pure function of one file plus the surrounding context, which
keeps them cheap to reason about and trivial to unit test.
"""

from __future__ import annotations

import re
from typing import Dict, Iterator, List, Sequence, Tuple

from .markdown import (
    LINK_RE,
    anchors_for,
    iter_headings,
    iter_prose_lines,
    scan_fences,
)
from .models import Context, Finding, Rule, SourceFile, emit

TODO_RE = re.compile(r"\b(TODO|FIXME|XXX|HACK|TBD)\b")
PLACEHOLDER_RE = re.compile(r"\{\{[^{}\n]{1,60}\}\}|<[A-Z][A-Z0-9_]{2,}>")
HOME_PATH_RE = re.compile(r"(?:^|[\s(\x60\"'])/(?:Users|home)/([A-Za-z0-9._-]+)")
BACKTICK_RE = re.compile(r"\x60([^\x60\n]+)\x60")
TIMESTAMP_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
SKIP_SCHEMES = ("http://", "https://", "mailto:", "tel:", "data:", "ftp://", "//")


def _relative_target(target: str) -> str:
    """Strip fragments/queries and percent-decoding from a link target."""

    cleaned = target.split("#", 1)[0].split("?", 1)[0]
    return cleaned.replace("%20", " ").strip()


def _looks_local(target: str) -> bool:
    if not target or target.startswith(SKIP_SCHEMES) or target.startswith("{{"):
        return False
    return True


def check_broken_link(source: SourceFile, context: Context) -> Iterator[Finding]:
    """A relative Markdown link must resolve on disk or to an existing anchor."""

    rule = RULES_BY_ID["broken-link"]
    anchors = anchors_for(list(iter_headings(source.lines)))

    for number, text in iter_prose_lines(source.lines):
        for match in LINK_RE.finditer(text):
            target = match.group(3)
            if not _looks_local(target):
                continue

            if target.startswith("#"):
                fragment = target[1:].lower()
                if fragment and fragment not in anchors:
                    yield emit(
                        source,
                        rule,
                        "anchor '{}' does not match any heading in this file".format(target),
                        line=number,
                        suggestion="fix the heading text or repoint the link",
                    )
                continue

            relative = _relative_target(target)
            if not relative:
                continue
            resolved = (source.path.parent / relative).resolve()
            if not resolved.exists():
                yield emit(
                    source,
                    rule,
                    "link target '{}' does not exist".format(relative),
                    line=number,
                    suggestion="create the file or drop the link",
                )


def check_missing_script(source: SourceFile, context: Context) -> Iterator[Finding]:
    """Backticked paths such as scripts/setup.sh should exist in the repo."""

    rule = RULES_BY_ID["missing-script"]
    roots = [source.path.parent, context.repo_root]

    for number, text in iter_prose_lines(source.lines, strip_inline=False):
        for span in BACKTICK_RE.findall(text):
            candidate = span.strip().split()[0] if span.strip() else ""
            candidate = candidate.rstrip(".,:;!?)]}\"'")
            if "/" not in candidate or candidate.startswith(("/", "~")):
                continue
            if "..." in candidate or "*" in candidate or "{" in candidate:
                continue
            if not re.search(r"\.[A-Za-z0-9]{1,6}$", candidate):
                continue
            if any((root / candidate).exists() for root in roots if root is not None):
                continue
            yield emit(
                source,
                rule,
                "referenced path '{}' is not present in the repository".format(candidate),
                line=number,
                suggestion="check the path or remove the reference",
            )


def check_empty_section(source: SourceFile, context: Context) -> Iterator[Finding]:
    """A heading with no body is usually a leftover from editing.

    A section ends at the next heading of the same or a higher level, so a
    parent heading is allowed to contain nothing but its subsections.
    """

    rule = RULES_BY_ID["empty-section"]
    headings = list(iter_headings(source.lines))
    last_line = len(source.lines)
    for position, heading in enumerate(headings):
        stop = last_line
        for later in headings[position + 1:]:
            if later.level <= heading.level:
                stop = later.line - 1
                break
        body = [
            line
            for line in source.lines[heading.line:stop]
            if line.strip() and not line.strip().startswith("<!--")
        ]
        if not body:
            yield emit(
                source,
                rule,
                "section '{}' has no content".format(heading.text or "(untitled)"),
                line=heading.line,
                suggestion="write the section or delete the heading",
            )


def check_duplicate_heading(source: SourceFile, context: Context) -> Iterator[Finding]:
    rule = RULES_BY_ID["duplicate-heading"]
    seen: Dict[str, int] = {}
    for heading in iter_headings(source.lines):
        key = heading.text.strip().lower()
        if not key:
            continue
        if key in seen:
            yield emit(
                source,
                rule,
                "heading '{}' already appeared on line {}".format(heading.text, seen[key]),
                line=heading.line,
                suggestion="merge the sections or rename one of them",
            )
        else:
            seen[key] = heading.line


def check_heading_skip(source: SourceFile, context: Context) -> Iterator[Finding]:
    rule = RULES_BY_ID["heading-skip"]
    previous = None
    for heading in iter_headings(source.lines):
        if previous is not None and heading.level - previous.level > 1:
            yield emit(
                source,
                rule,
                "heading level jumps from h{} to h{}".format(previous.level, heading.level),
                line=heading.line,
                suggestion="use h{} or add the intermediate heading".format(previous.level + 1),
            )
        previous = heading


def check_unclosed_fence(source: SourceFile, context: Context) -> Iterator[Finding]:
    rule = RULES_BY_ID["unclosed-fence"]
    for fence in scan_fences(source.lines):
        if not fence.closed:
            yield emit(
                source,
                rule,
                "code fence opened here is never closed",
                line=fence.start,
                suggestion="add the closing fence",
            )


def check_todo_marker(source: SourceFile, context: Context) -> Iterator[Finding]:
    rule = RULES_BY_ID["todo-marker"]
    for number, text in iter_prose_lines(source.lines):
        match = TODO_RE.search(text)
        if match:
            yield emit(
                source,
                rule,
                "unfinished marker {} at line {}".format(match.group(1), number),
                line=number,
                suggestion="resolve it or move the note to the issue tracker",
            )


def check_placeholder(source: SourceFile, context: Context) -> Iterator[Finding]:
    rule = RULES_BY_ID["placeholder"]
    for number, text in iter_prose_lines(source.lines):
        for match in PLACEHOLDER_RE.finditer(text):
            yield emit(
                source,
                rule,
                "unfilled placeholder {}".format(match.group(0)),
                line=number,
                suggestion="replace it with a real value before publishing",
            )


def check_non_portable_path(source: SourceFile, context: Context) -> Iterator[Finding]:
    rule = RULES_BY_ID["non-portable-path"]
    for number, text in iter_prose_lines(source.lines):
        match = HOME_PATH_RE.search(text)
        if match:
            yield emit(
                source,
                rule,
                "absolute home path for user '{}' leaks a local machine layout".format(
                    match.group(1)
                ),
                line=number,
                suggestion="use a repository-relative path or $HOME",
            )


def check_duplicate_line(source: SourceFile, context: Context) -> Iterator[Finding]:
    rule = RULES_BY_ID["duplicate-line"]
    seen: Dict[str, int] = {}
    for number, text in iter_prose_lines(source.lines):
        stripped = " ".join(text.split())
        if len(stripped) < 40 or stripped.startswith(("#", "|", "-", "*")):
            continue
        if stripped in seen:
            yield emit(
                source,
                rule,
                "line repeats the text on line {}".format(seen[stripped]),
                line=number,
                suggestion="keep a single copy so the two cannot drift",
            )
        else:
            seen[stripped] = number


def check_oversized(source: SourceFile, context: Context) -> Iterator[Finding]:
    rule = RULES_BY_ID["oversized"]
    limit = context.options.max_lines
    total = len(source.lines)
    if limit > 0 and total > limit:
        yield emit(
            source,
            rule,
            "file has {} lines, over the {} line budget".format(total, limit),
            line=None,
            suggestion="split stable reference material into separate linked files",
        )


RULES: Tuple[Rule, ...] = (
    Rule(
        identifier="broken-link",
        title="Broken relative link",
        severity="error",
        description="A relative link points at a file or anchor that does not exist.",
        check=check_broken_link,
    ),
    Rule(
        identifier="missing-script",
        title="Missing referenced path",
        severity="warning",
        description="A backticked repository path such as scripts/build.sh is absent.",
        check=check_missing_script,
    ),
    Rule(
        identifier="unclosed-fence",
        title="Unclosed code fence",
        severity="error",
        description="A fenced code block is opened but never closed.",
        check=check_unclosed_fence,
    ),
    Rule(
        identifier="empty-section",
        title="Empty section",
        severity="warning",
        description="A heading is followed by no content before the next heading.",
        check=check_empty_section,
    ),
    Rule(
        identifier="duplicate-heading",
        title="Duplicate heading",
        severity="warning",
        description="The same heading text appears more than once in a file.",
        check=check_duplicate_heading,
    ),
    Rule(
        identifier="heading-skip",
        title="Skipped heading level",
        severity="info",
        description="Heading levels jump, for example h1 straight to h3.",
        check=check_heading_skip,
    ),
    Rule(
        identifier="todo-marker",
        title="Unfinished marker",
        severity="warning",
        description="Instructions still contain TODO, FIXME, HACK, XXX or TBD.",
        check=check_todo_marker,
    ),
    Rule(
        identifier="placeholder",
        title="Unfilled placeholder",
        severity="warning",
        description="Template text such as {{project}} or <YOUR_TOKEN> was not replaced.",
        check=check_placeholder,
    ),
    Rule(
        identifier="non-portable-path",
        title="Non-portable absolute path",
        severity="info",
        description="An absolute /home or /Users path leaks a specific machine.",
        check=check_non_portable_path,
    ),
    Rule(
        identifier="duplicate-line",
        title="Duplicated instruction",
        severity="info",
        description="The same sentence appears twice, a common drift source.",
        check=check_duplicate_line,
    ),
    Rule(
        identifier="oversized",
        title="Oversized instruction file",
        severity="info",
        description="The file exceeds the configured line budget.",
        check=check_oversized,
    ),
)

RULES_BY_ID: Dict[str, Rule] = {rule.identifier: rule for rule in RULES}


def selected_rules(select: Sequence[str] = (), ignore: Sequence[str] = ()) -> List[Rule]:
    """Return the rules to run, honouring --select and --ignore."""

    requested = set(select) | set(ignore)
    unknown = sorted(name for name in requested if name not in RULES_BY_ID)
    if unknown:
        raise KeyError("unknown rule(s): {}".format(", ".join(unknown)))

    chosen = [RULES_BY_ID[name] for name in select] if select else list(RULES)
    return [rule for rule in chosen if rule.identifier not in set(ignore)]


def rule_table() -> List[Dict[str, str]]:
    return [
        {
            "id": rule.identifier,
            "title": rule.title,
            "severity": rule.severity,
            "description": rule.description,
        }
        for rule in RULES
    ]
