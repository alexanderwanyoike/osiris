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
            modules.update(f"{node.module}.{alias.name}" for alias in node.names)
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


def test_no_osiris_entry_point_imports_the_harness() -> None:
    """import-linter sees only the osiris package; Osiris's own apps, ISO
    build and setup scripts sit outside it."""
    root = PROVISION.parent
    entry_points = [
        *(p for p in root.glob("apps/*/*.py") if p.parent.name != "harness"),
        *root.glob("iso/*.py"),
        *(p for p in PROVISION.glob("*.py") if p.name != "harness.py"),
    ]
    users = [
        str(path.relative_to(root))
        for path in sorted(entry_points)
        if any(
            name == "osiris.harness" or name.startswith("osiris.harness.")
            for name in imported(path)
        )
    ]
    assert users == []


def test_cinnamon_enables_the_harness_by_the_names_its_setup_installs() -> None:
    harness = (PROVISION / "harness.py").read_text()
    cinnamon = (PROVISION / "cinnamon.py").read_text()
    for name in (
        'DRAWER_EXTENSION = "harness-drawer@osiris"',
        'PANEL_BUTTON = "harness@osiris"',
    ):
        assert name in harness and name in cinnamon


#: The Harness's own modules among osiris.apps, which may use its code.
HARNESS_APPS = {"harness_tools", "picture_tools"}


def test_every_osiris_app_module_is_held_to_using_none_of_the_harness() -> None:
    """The contract lists osiris.apps module by module, so a new one must be
    added to it or named as the Harness's."""
    root = Path(__file__).parent.parent
    apps = {p.stem for p in (root / "osiris" / "apps").glob("*.py")} - {"__init__"}
    contract = (
        (root / ".importlinter")
        .read_text()
        .split("[importlinter:contract:osiris-uses-no-harness]")[1]
    )
    listed = {
        line.strip().removeprefix("osiris.apps.")
        for line in contract.splitlines()
        if line.strip().startswith("osiris.apps.")
    }
    assert listed == apps - HARNESS_APPS
