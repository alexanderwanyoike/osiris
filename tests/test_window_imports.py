"""What Thoth's window may import. import-linter sees only the osiris package,
and the window's files sit outside it, so this reads their imports itself."""

from __future__ import annotations

import ast
from pathlib import Path

WINDOW = Path(__file__).parent.parent / "apps" / "harness"
#: The tools' launcher, which moves into Osiris with the tools.
LAUNCHER = WINDOW / "tool_server.py"


def imported(path: Path) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(), str(path))):
        if isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
            # "from osiris.apps import tool_server" names the module as a name.
            modules.update(f"{node.module}.{alias.name}" for alias in node.names)
        elif isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
    return modules


def test_the_window_does_not_import_the_osiris_tools() -> None:
    users = [
        path.name
        for path in sorted(WINDOW.glob("*.py"))
        if path != LAUNCHER and "osiris.apps.tool_server" in imported(path)
    ]
    assert users == []
