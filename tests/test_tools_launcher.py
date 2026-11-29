"""The Osiris tools' launcher, run the way /usr/bin/osiris-tools runs it."""

from __future__ import annotations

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
