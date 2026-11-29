"""How the Osiris tools are started, for whoever attaches them to an Engine."""

from __future__ import annotations

from pathlib import Path

from osiris.platform import FileSystem

#: The command Osiris installs to start the tools, and where it installs them
#: (provision/themes.py).
COMMAND = "/usr/bin/osiris-tools"
TOOLS_DIR = "/usr/share/osiris/tools"


def command(files: FileSystem, python: str, repo: Path) -> list[str]:
    """Osiris's command, or a checkout's own copy where Osiris is not installed."""
    if files.exists(Path(COMMAND)):
        return [COMMAND]
    return [python, str(repo / "apps" / "tools" / "main.py")]


def folder(files: FileSystem, repo: Path) -> Path:
    """The tools' folder, whose theme engine adapter the Harness's own tools
    also use: Osiris's, or a checkout's own where Osiris is not installed."""
    if files.exists(Path(TOOLS_DIR) / "main.py"):
        return Path(TOOLS_DIR)
    return repo / "apps" / "tools"
