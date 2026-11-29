"""How the Osiris tools are started, for whoever attaches them to an Engine."""

from __future__ import annotations

from pathlib import Path

from osiris.platform import FileSystem

#: The command Osiris installs to start the tools (provision/themes.py).
COMMAND = "/usr/bin/osiris-tools"


def command(files: FileSystem, python: str, repo: Path) -> list[str]:
    """Osiris's command, or a checkout's own copy where Osiris is not installed."""
    if files.exists(Path(COMMAND)):
        return [COMMAND]
    return [python, str(repo / "apps" / "tools" / "main.py")]
