"""Programs that run alongside Osiris and talk over their pipes.

``ChildProcesses`` is the port. ``SubprocessChildren`` is the real adapter.
Each child is started through util-linux's ``setpriv --pdeathsig``, so it is
stopped when its parent stops, with no ``preexec_fn``, which is unsafe once
threads run. The kernel sends that signal when the *thread* that started the
child ends, not the whole process, so start a child from a thread that lives
as long as the child should.
"""

from __future__ import annotations

import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import IO, Protocol, runtime_checkable

#: How long a child has to stop on its own before it is killed.
_STOP_SECONDS = 5


class ChildProcess:
    """One running child: write to ``stdin``, read from ``stdout``."""

    def __init__(self, popen: subprocess.Popen[bytes]) -> None:
        self._popen = popen
        assert popen.stdin is not None and popen.stdout is not None
        self.stdin: IO[bytes] = popen.stdin
        self.stdout: IO[bytes] = popen.stdout

    @property
    def pid(self) -> int:
        return self._popen.pid

    @property
    def running(self) -> bool:
        return self._popen.poll() is None

    def stop(self) -> None:
        """Ask the child to end, and kill it if it does not in time."""
        self._popen.terminate()
        try:
            self._popen.wait(_STOP_SECONDS)
        except subprocess.TimeoutExpired:
            self._popen.kill()
            self._popen.wait()


@runtime_checkable
class ChildProcesses(Protocol):
    """Somewhere to start a child that keeps running."""

    def start(
        self,
        *argv: str,
        env: Mapping[str, str] | None = None,
        cwd: Path | None = None,
    ) -> ChildProcess: ...


class SubprocessChildren:
    """The real one."""

    def start(
        self,
        *argv: str,
        env: Mapping[str, str] | None = None,
        cwd: Path | None = None,
    ) -> ChildProcess:
        return ChildProcess(
            subprocess.Popen(
                ["setpriv", "--pdeathsig", "TERM", "--", *argv],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                env=env,
                cwd=cwd,
            )
        )
