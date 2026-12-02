"""What osiris-setup runs."""

from __future__ import annotations

import ast
from pathlib import Path

SETUP = Path(__file__).parent.parent / "provision" / "setup.py"


def scripts() -> list[str]:
    """SETUP's SCRIPTS, read from its source: importing it runs its imports
    of the installed tree."""
    for node in ast.walk(ast.parse(SETUP.read_text(), str(SETUP))):
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "SCRIPTS"
            for target in node.targets
        ):
            value = ast.literal_eval(node.value)
            assert isinstance(value, tuple)
            return [str(name) for name in value]
    raise AssertionError("setup.py has no SCRIPTS")


def test_osiris_setup_leaves_thoth_to_thoth_setup() -> None:
    """On an upgrade the thoth package's pacman hook runs thoth-setup after
    osiris-setup. On an install archinstall does."""
    assert "harness.py" not in scripts()
    assert "themes.py" in scripts()
