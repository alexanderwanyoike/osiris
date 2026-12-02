"""What Osiris's entry points may import. Thoth lives in its own repository
and uses Osiris's code, never the reverse."""

from __future__ import annotations

import ast
from pathlib import Path

PROVISION = Path(__file__).parent.parent / "provision"


def imported(path: Path) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(), str(path))):
        if isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
            modules.update(f"{node.module}.{alias.name}" for alias in node.names)
        elif isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
    return modules


def test_no_osiris_entry_point_imports_the_harness() -> None:
    """import-linter sees only the osiris package; Osiris's own apps, ISO
    build and setup scripts sit outside it."""
    root = PROVISION.parent
    entry_points = [
        *root.glob("apps/*/*.py"),
        *root.glob("iso/*.py"),
        *PROVISION.glob("*.py"),
    ]
    users = [
        str(path.relative_to(root))
        for path in sorted(entry_points)
        if any(name == "thoth" or name.startswith("thoth.") for name in imported(path))
    ]
    assert users == []
