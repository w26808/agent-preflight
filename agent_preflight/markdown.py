"""A tiny, dependency-free Markdown scanner.

Only the pieces that matter for instruction files are implemented: ATX headings,
fenced code blocks and inline links/images. Anything rendered as prose inside a
code fence is ignored on purpose, so a rule never fires on ``` bash examples.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterator, List, Sequence, Set

FENCE_RE = re.compile(r"^( {0,3})(`{3,}|~{3,})(.*)$")
HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
LINK_RE = re.compile(
    r"(!?)\[([^\]\n]*)\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'][^\"']*[\"'])?\s*\)"
)


@dataclass(frozen=True)
class Fence:
    start: int
    end: int
    info: str
    closed: bool


@dataclass(frozen=True)
class Heading:
    line: int
    level: int
    text: str


def scan_fences(lines: Sequence[str]) -> List[Fence]:
    """Return every fenced block, including one left unclosed at EOF."""

    fences: List[Fence] = []
    open_start = None
    open_char = ""
    open_len = 0
    open_info = ""

    for number, raw in enumerate(lines, start=1):
        match = FENCE_RE.match(raw.rstrip("\n"))
        if match is None:
            continue
        marker = match.group(2)
        info = match.group(3)

        if open_start is None:
            open_start = number
            open_char = marker[0]
            open_len = len(marker)
            open_info = info.strip()
            continue

        if marker[0] == open_char and len(marker) >= open_len and not info.strip():
            fences.append(Fence(start=open_start, end=number, info=open_info, closed=True))
            open_start = None

    if open_start is not None:
        fences.append(Fence(start=open_start, end=len(lines), info=open_info, closed=False))
    return fences


def fenced_line_numbers(lines: Sequence[str]) -> Set[int]:
    numbers: Set[int] = set()
    for fence in scan_fences(lines):
        numbers.update(range(fence.start, fence.end + 1))
    return numbers


def iter_prose_lines(lines: Sequence[str], strip_inline: bool = True) -> Iterator[tuple]:
    """Yield (line_number, text) for lines that are not inside a code fence.

    By default inline code spans are blanked out so that `docs/missing.md`
    written in backticks is not mistaken for a link. Rules that care about the
    spans themselves pass `strip_inline=False`.
    """

    skip = fenced_line_numbers(lines)
    for number, raw in enumerate(lines, start=1):
        if number in skip:
            continue
        text = INLINE_CODE_RE.sub("", raw) if strip_inline else raw
        if not text.strip():
            continue
        yield number, text


def iter_headings(lines: Sequence[str]) -> Iterator[Heading]:
    skip = fenced_line_numbers(lines)
    for number, raw in enumerate(lines, start=1):
        if number in skip:
            continue
        match = HEADING_RE.match(raw.rstrip("\n"))
        if match is None:
            continue
        yield Heading(line=number, level=len(match.group(1)), text=match.group(2).strip())


def slugify(text: str) -> str:
    """Approximate the GitHub anchor slug for a heading."""

    slug = re.sub(r"[^\w\- ]", "", text.strip().lower())
    return slug.replace(" ", "-")


def anchors_for(headings: Sequence[Heading]) -> Set[str]:
    """Collect anchor slugs, including the -1/-2 suffixes GitHub adds."""

    seen: dict = {}
    anchors: Set[str] = set()
    for heading in headings:
        base = slugify(heading.text)
        count = seen.get(base, 0)
        seen[base] = count + 1
        anchors.add(base if count == 0 else "{}-{}".format(base, count))
    return anchors
