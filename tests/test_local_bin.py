"""~/.local/bin is on every user's PATH: in zsh, which the desktop session
starts through, and in systemd user services such as Thoth's."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from osiris.provision import local_bin

GENERATOR = Path(
    "/usr/lib/systemd/user-environment-generators/30-systemd-environment-d-generator"
)


@pytest.mark.skipif(shutil.which("zsh") is None, reason="zsh is not installed")
def test_zsh_puts_local_bin_first_and_once(tmp_path: Path) -> None:
    zshenv = tmp_path / "zshenv"
    zshenv.write_text(local_bin.ZSHENV)
    # zsh -f still reads /etc/zsh/zshenv, so on an Osiris machine this passes
    # with the line taken out; it goes red only where that file is absent.
    zsh = shutil.which("zsh")
    assert zsh is not None
    printed = subprocess.run(
        [zsh, "-f", "-c", f"source {zshenv}; source {zshenv}; print -r -- $PATH"],
        env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    assert printed == f"{tmp_path}/.local/bin:/usr/bin:/bin"


@pytest.mark.skipif(not GENERATOR.exists(), reason="systemd is not installed")
def test_user_services_have_local_bin_first(tmp_path: Path) -> None:
    folder = tmp_path / "environment.d"
    folder.mkdir()
    (folder / Path(local_bin.ENVIRONMENT_D).name).write_text(local_bin.ENVIRONMENT)
    generated = subprocess.run(
        [str(GENERATOR)],
        env={
            **os.environ,
            "HOME": "/home/someone",
            "PATH": "/usr/bin:/bin",
            "XDG_CONFIG_HOME": str(tmp_path),
        },
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "PATH=/home/someone/.local/bin:/usr/bin:/bin" in generated.splitlines()
