"""The Osiris tools' launcher, run the way /usr/bin/osiris-tools runs it."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

from osiris.apps.tools_command import COMMAND, TOOLS_DIR

MAIN = Path(__file__).parent.parent / "apps" / "tools" / "main.py"


SETUP = Path(__file__).parent.parent / "provision" / "themes.py"


def setup_value(name: str) -> str:
    """A string the setup script assigns; it runs as root, so it is read, not
    imported."""
    for node in ast.parse(SETUP.read_text()).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == name
            for target in node.targets
        ):
            value = ast.literal_eval(node.value)
            assert isinstance(value, str)
            return value
    raise AssertionError(f"provision/themes.py assigns no {name}")


def test_osiris_installs_the_tools_where_the_harness_looks_for_them() -> None:
    assert setup_value("TOOLS_DIR") == TOOLS_DIR
    assert setup_value("TOOLS_COMMAND") == COMMAND


def test_the_installed_launcher_loads_the_tools_from_any_folder() -> None:
    """The launcher text the setup writes, pointed at this checkout's tools,
    run from / as the Engine runs it. runpy puts nothing of the script's own
    folder on the path, so the launcher must."""
    loads = setup_value("TOOLS_LAUNCHER").format(main=MAIN)
    loads = loads.replace('run_name="__main__"', 'run_name="loaded"')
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
                + [f"{node.module}.{alias.name}" for alias in node.names]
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
