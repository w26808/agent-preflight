"""The documented examples must behave exactly as the docs claim.

If these tests fail, either the tool changed or the README is lying. Both are
worth catching before a release.
"""

from __future__ import annotations

from pathlib import Path

from agent_preflight.linter import lint_paths
from agent_preflight.models import Options

REPO = Path(__file__).resolve().parent.parent
EXAMPLES = REPO / "examples"


def run(name, **kwargs):
    return lint_paths(
        REPO,
        [EXAMPLES / name],
        options=Options(**kwargs),
        patterns=("examples/*.md",),
    )


def test_broken_example_triggers_many_rules():
    rules = {finding.rule for finding in run("bad-AGENTS.md")}
    assert {"broken-link", "missing-script", "unclosed-fence", "todo-marker"} <= rules
    assert "placeholder" in rules


def test_good_example_is_clean():
    assert run("good-AGENTS.md") == []


def test_readme_documents_every_rule():
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    from agent_preflight.rules import RULES

    for rule in RULES:
        assert "`{}`".format(rule.identifier) in readme, rule.identifier


def test_changelog_mentions_current_version():
    from agent_preflight import __version__

    changelog = (REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "``" not in changelog
    assert __version__ in changelog
