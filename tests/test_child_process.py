"""A long-running child process: started from an argv, talked to over its
pipes, and stopped on request or with the parent."""

from __future__ import annotations

import contextlib
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from osiris.platform.child_process import SubprocessChildren

ECHO = "import sys\nfor line in sys.stdin:\n    print(line, end='', flush=True)\n"


def test_a_child_is_started_written_to_read_from_and_stopped() -> None:
    child = SubprocessChildren().start(sys.executable, "-c", ECHO)
    try:
        child.stdin.write(b"hello\n")
        child.stdin.flush()
        assert child.stdout.readline() == b"hello\n"
    finally:
        child.stop()
    assert not child.running


PARENT = """
import sys, time
from osiris.platform.child_process import SubprocessChildren
child = SubprocessChildren().start(sys.executable, "-c", "import time; time.sleep(60)")
print(child.pid, flush=True)
time.sleep(60)
"""


def _alive(pid: int) -> bool:
    """A zombie no one has reaped yet has ended too."""
    try:
        status = Path(f"/proc/{pid}/status").read_text()
    except FileNotFoundError, ProcessLookupError:
        return False
    return "State:\tZ" not in status


def _wait_past_setpriv(pid: int) -> None:
    """setpriv sets the parent-death signal after Popen returns; a parent
    killed before that leaves the child with no signal to get."""
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        with contextlib.suppress(FileNotFoundError, ProcessLookupError):
            if not Path(f"/proc/{pid}/cmdline").read_bytes().startswith(b"setpriv"):
                return
        time.sleep(0.01)


def test_a_child_does_not_live_on_after_its_parent_stops() -> None:
    parent = subprocess.Popen(
        [sys.executable, "-c", PARENT],
        stdout=subprocess.PIPE,
        env={**os.environ, "PYTHONPATH": str(Path(__file__).parents[1])},
    )
    assert parent.stdout is not None
    child = int(parent.stdout.readline())
    _wait_past_setpriv(child)
    parent.kill()
    parent.wait()
    deadline = time.monotonic() + 5
    while _alive(child) and time.monotonic() < deadline:
        time.sleep(0.05)
    try:
        assert not _alive(child)
    finally:
        if _alive(child):
            with contextlib.suppress(ProcessLookupError):
                os.kill(child, 9)


GRANDPARENT = """
import subprocess, sys, time
grandchild = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
print(grandchild.pid, flush=True)
time.sleep(60)
"""


def test_stopping_a_child_stops_the_programs_it_started() -> None:
    child = SubprocessChildren().start(sys.executable, "-c", GRANDPARENT)
    grandchild = int(child.stdout.readline())
    child.stop()
    deadline = time.monotonic() + 5
    while _alive(grandchild) and time.monotonic() < deadline:
        time.sleep(0.05)
    try:
        assert not _alive(grandchild)
    finally:
        if _alive(grandchild):
            with contextlib.suppress(ProcessLookupError):
                os.kill(grandchild, 9)


def test_a_child_that_has_ended_can_be_stopped() -> None:
    child = SubprocessChildren().start(sys.executable, "-c", "pass")
    deadline = time.monotonic() + 5
    while child.running and time.monotonic() < deadline:
        time.sleep(0.01)
    child.stop()
    assert not child.running


def test_stopping_a_child_closes_its_pipes() -> None:
    child = SubprocessChildren().start(sys.executable, "-c", ECHO)
    child.stop()
    assert (child.stdin.closed, child.stdout.closed) == (True, True)


IGNORES_TERM = (
    "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"
)

STUBBORN = f"""
import signal, subprocess, sys, time
grandchild = subprocess.Popen([sys.executable, "-c", {IGNORES_TERM!r}])
time.sleep(0.2)
print(grandchild.pid, flush=True)
time.sleep(60)
"""


def test_a_program_that_ignores_the_stop_signal_is_killed() -> None:
    child = SubprocessChildren().start(sys.executable, "-c", STUBBORN)
    grandchild = int(child.stdout.readline())
    child.stop()
    try:
        assert not _alive(grandchild)
    finally:
        if _alive(grandchild):
            with contextlib.suppress(ProcessLookupError):
                os.kill(grandchild, 9)


def test_a_child_that_stopped_reading_can_be_stopped() -> None:
    child = SubprocessChildren().start(
        sys.executable, "-c", "import time; time.sleep(60)"
    )
    descriptor = child.stdin.fileno()
    os.set_blocking(descriptor, False)
    with contextlib.suppress(BlockingIOError):
        while True:
            os.write(descriptor, b"x" * 65536)
    os.set_blocking(descriptor, True)
    child.stdin.write(b"left in the buffer")
    stopping = threading.Thread(target=child.stop, daemon=True)
    stopping.start()
    stopping.join(10)
    try:
        assert not stopping.is_alive()
    finally:
        if child.running:
            os.killpg(child.pid, 9)


def test_a_child_whose_input_is_closed_can_be_stopped() -> None:
    """An asyncio write transport closes the input when it is done."""
    child = SubprocessChildren().start(
        sys.executable, "-c", "import time; time.sleep(60)"
    )
    child.stdin.close()
    child.stop()
    assert not child.running


def test_a_child_can_be_stopped_twice() -> None:
    child = SubprocessChildren().start(sys.executable, "-c", ECHO)
    child.stop()
    child.stop()
    assert not child.running
