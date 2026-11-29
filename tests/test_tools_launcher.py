"""The Osiris tools' launcher, run the way /usr/bin/osiris-tools runs it."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

MAIN = Path(__file__).parent.parent / "apps" / "tools" / "main.py"


def test_the_launcher_finds_its_own_adapters_when_run_by_path() -> None:
    """runpy.run_path, as the installed command uses it, puts nothing of the
    script's own folder on the path, so the launcher must."""
    loads = (
        "import runpy, sys\n"
        "sys.argv[0] = 'osiris-tools'\n"
        f"runpy.run_path({str(MAIN)!r}, run_name='loaded')\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", loads], cwd="/", capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr


def test_nothing_in_the_tools_folder_imports_the_harness() -> None:
    """import-linter sees only the osiris package, and these files sit outside
    it; Osiris ships them without the Harness."""
    users = []
    for path in sorted(MAIN.parent.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(), str(path))):
            names = (
                [node.module or ""]
                if isinstance(node, ast.ImportFrom)
                else [alias.name for alias in node.names]
                if isinstance(node, ast.Import)
                else []
            )
            if any(
                name == "osiris.harness" or name.startswith("osiris.harness.")
                for name in names
            ):
                users.append(path.name)
    assert users == []
