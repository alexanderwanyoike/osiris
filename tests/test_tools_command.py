"""Where the Osiris tools are, for whoever starts them or uses their adapters."""

from __future__ import annotations

from pathlib import Path

from osiris.apps.tools_command import COMMAND, TOOLS_DIR, command, folder
from osiris.platform import FakeFileSystem


def test_the_installed_tools_folder_is_used_where_osiris_is_installed() -> None:
    files = FakeFileSystem()
    files.write(Path(TOOLS_DIR) / "main.py", "")
    assert folder(files, Path("/repo")) == Path(TOOLS_DIR)


def test_from_a_checkout_its_own_tools_folder_is_used() -> None:
    assert folder(FakeFileSystem(), Path("/repo")) == Path("/repo/apps/tools")


def test_installed_tools_start_from_their_folder_while_the_command_is_missing() -> None:
    """A setup stopped before it wrote /usr/bin/osiris-tools still leaves the
    tools runnable, from the one folder both answers come from."""
    files = FakeFileSystem()
    files.write(Path(TOOLS_DIR) / "main.py", "")
    assert command(files, "python3", Path("/usr/share")) == [
        "python3",
        f"{TOOLS_DIR}/main.py",
    ]


def test_the_tools_start_from_the_command_osiris_installs() -> None:
    files = FakeFileSystem()
    files.write(Path(COMMAND), "")
    assert command(files, "python3", Path("/repo")) == [COMMAND]


def test_from_a_checkout_the_tools_start_from_its_own_copy() -> None:
    assert command(FakeFileSystem(), "python3", Path("/repo")) == [
        "python3",
        "/repo/apps/tools/main.py",
    ]
