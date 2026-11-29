"""What Osiris's setup scripts may import. The Harness's setup leaves with the
Harness for its own repository, so no other script may lean on it."""

from __future__ import annotations

import ast
from pathlib import Path

PROVISION = Path(__file__).parent.parent / "provision"


def imported(path: Path) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(), str(path))):
        if isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
        elif isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
    return modules


def test_no_other_setup_script_imports_the_harness_setup() -> None:
    users = [
        path.name
        for path in sorted(PROVISION.glob("*.py"))
        if path.name != "harness.py" and "harness" in imported(path)
    ]
    assert users == []
