"""A long-running child process: started from an argv, talked to over its
pipes, and stopped on request or with the parent."""

from __future__ import annotations

import sys

from osiris.platform.child_process import SubprocessChildren

ECHO = ("import sys\nfor line in sys.stdin:\n    print(line, end='', flush=True)\n")


def test_a_child_is_started_written_to_read_from_and_stopped() -> None:
    child = SubprocessChildren().start(sys.executable, "-c", ECHO)
    child.stdin.write(b"hello\n")
    child.stdin.flush()
    assert child.stdout.readline() == b"hello\n"
    child.stop()
    assert not child.running
