"""Core data structures shared by the linter and the rule modules."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Tuple

SEVERITIES: Tuple[str, ...] = ("info", "warning", "error")
SEVERITY_RANK: Dict[str, int] = {"info": 0, "warning": 1, "error": 2}


@dataclass(frozen=True)
class Finding:
    """One problem found in one file."""

    rule: str
    severity: str
    message: str
    path: str
    line: Optional[int] = None
    suggestion: Optional[str] = None

    def as_dict(self) -> Dict[str, object]:
        return {
            "rule": self.rule,
            "severity": self.severity,
            "message": self.message,
            "path": self.path,
            "line": self.line,
            "suggestion": self.suggestion,
        }


@dataclass
class SourceFile:
    """A single instruction file, already split into lines."""

    path: Path
    display: str
    lines: List[str]

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


@dataclass
class Options:
    """User-tunable knobs for a lint run."""

    max_lines: int = 400
    select: Tuple[str, ...] = ()
    ignore: Tuple[str, ...] = ()


@dataclass
class Context:
    """Everything a rule may look at while checking one file."""

    files: List[SourceFile] = field(default_factory=list)
    options: Options = field(default_factory=Options)
    index: Dict[Path, SourceFile] = field(default_factory=dict)
    repo_root: Optional[Path] = None


Check = Callable[[SourceFile, Context], Iterable[Finding]]


@dataclass(frozen=True)
class Rule:
    identifier: str
    title: str
    severity: str
    description: str
    check: Check


def emit(
    source: SourceFile,
    rule: Rule,
    message: str,
    *,
    line: Optional[int] = None,
    suggestion: Optional[str] = None,
    severity: Optional[str] = None,
) -> Finding:
    """Build a finding for `source`, defaulting to the rule's own severity."""

    return Finding(
        rule=rule.identifier,
        severity=severity or rule.severity,
        message=message,
        path=source.display,
        line=line,
        suggestion=suggestion,
    )
