"""Programs that run alongside Osiris and talk over their pipes.

``ChildProcesses`` and the ``ChildProcess`` it gives are the port;
``SubprocessChildren`` and its ``PopenChild`` are the real adapter.
Each child is started through util-linux's ``setpriv --pdeathsig``, so it is
stopped when its parent stops, with no ``preexec_fn``, which is unsafe once
threads run. The kernel sends that signal when the *thread* that started the
child ends, not the whole process, so start a child from a thread that lives
as long as the child should. The signal reaches only the child: a program it
started is not signalled, and the kernel clears the setting across fork. A
parent that dies before setpriv has set the signal leaves the child running
too. For a systemd service, stopping the service ends all of them, with the
rest of the service's control group; ``stop`` ends them in any case. Where
nothing reaps orphans (systemd does), a zombie keeps the group alive and
``stop`` takes its full six seconds.

The pipes are plain blocking files. An asyncio client wraps them with
``loop.connect_read_pipe`` and ``connect_write_pipe``. To stop, it closes its
write transport, waits for the read transport's ``connection_lost``, and only
then calls ``stop``, which can wait six seconds, through ``asyncio.to_thread``:
``stop`` closes the files under the transports, and a read transport whose
file is closed from another thread never hears the end of the output.
"""

from __future__ import annotations

import contextlib
import os
import signal
import subprocess
import time
from collections.abc import Mapping
from pathlib import Path
from typing import IO, Protocol, runtime_checkable

#: How long a child has to stop on its own before it is killed.
_STOP_SECONDS = 5

#: How long a killed child's group has to be gone before stop returns.
_KILL_SECONDS = 1


class ChildProcess(Protocol):
    """One running child: write to ``stdin``, read from ``stdout``."""

    @property
    def stdin(self) -> IO[bytes]: ...

    @property
    def stdout(self) -> IO[bytes]: ...

    @property
    def pid(self) -> int: ...

    @property
    def running(self) -> bool: ...

    def stop(self) -> None:
        """Ask the child to end, and kill it if it does not in time."""
        ...


class PopenChild:
    """A child started by ``SubprocessChildren``."""

    def __init__(self, popen: subprocess.Popen[bytes]) -> None:
        if popen.stdin is None or popen.stdout is None:
            raise ValueError("a child needs pipes for stdin and stdout")
        self._popen = popen
        self._stdin: IO[bytes] = popen.stdin
        self._stdout: IO[bytes] = popen.stdout

    @property
    def stdin(self) -> IO[bytes]:
        return self._stdin

    @property
    def stdout(self) -> IO[bytes]:
        return self._stdout

    @property
    def pid(self) -> int:
        return self._popen.pid

    @property
    def running(self) -> bool:
        return self._popen.poll() is None

    def stop(self) -> None:
        # The end of its input lets an ACP agent end on its own. What is still
        # buffered is dropped rather than flushed into a pipe the child may no
        # longer read; the file is closed even when that flush fails.
        if not self._stdin.closed:
            os.set_blocking(self._stdin.fileno(), False)
            with contextlib.suppress(OSError):
                self._stdin.close()
        # The child leads its own process group, so the programs it started
        # are signalled with it.
        self._signal(signal.SIGTERM)
        self._wait_for_group(_STOP_SECONDS)
        self._signal(signal.SIGKILL)
        self._wait_for_group(_KILL_SECONDS)
        self._popen.wait()
        self._stdout.close()

    def _wait_for_group(self, seconds: float) -> None:
        deadline = time.monotonic() + seconds
        while self._group_alive() and time.monotonic() < deadline:
            time.sleep(0.05)

    def _group_alive(self) -> bool:
        # The child's own exit does not end the group: a program it started
        # may outlive it. Reaping the child first stops its zombie counting.
        self._popen.poll()
        try:
            os.killpg(self._popen.pid, 0)
        except ProcessLookupError:
            return False
        return True

    def _signal(self, number: signal.Signals) -> None:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(self._popen.pid, number)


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
        return PopenChild(
            subprocess.Popen(
                ["setpriv", "--pdeathsig", "TERM", "--", *argv],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                env=env,
                cwd=cwd,
                process_group=0,
            )
        )
