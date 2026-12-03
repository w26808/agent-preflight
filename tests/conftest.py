"""Shared pytest helpers."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest


@pytest.fixture()
def write_tree(tmp_path):
    """Create files from a {relative_path: content} mapping and return the root."""

    def _write_tree(mapping, root=None):
        base = Path(root) if root is not None else tmp_path
        for name, content in mapping.items():
            target = base / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(textwrap.dedent(content).lstrip("\n"), encoding="utf-8")
        return base

    return _write_tree
