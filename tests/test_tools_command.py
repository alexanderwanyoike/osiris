"""Where the Osiris tools are, for whoever starts them or uses their adapters."""

from __future__ import annotations

from pathlib import Path

from osiris.apps.tools_command import TOOLS_DIR, folder
from osiris.platform import FakeFileSystem


def test_the_installed_tools_folder_is_used_where_osiris_is_installed() -> None:
    files = FakeFileSystem()
    files.write(Path(TOOLS_DIR) / "main.py", "")
    assert folder(files, Path("/repo")) == Path(TOOLS_DIR)


def test_from_a_checkout_its_own_tools_folder_is_used() -> None:
    assert folder(FakeFileSystem(), Path("/repo")) == Path("/repo/apps/tools")
