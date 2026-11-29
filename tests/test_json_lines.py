"""A file of JSON lines, as the Harness log and the Osiris tools' record keep."""

from __future__ import annotations

from pathlib import Path

from osiris.platform import FakeFileSystem
from osiris.records.lines import JsonLines

PATH = Path("/home/tester/.local/share/osiris/harness/log.jsonl")


def test_a_line_damaged_by_a_crash_is_passed_over() -> None:
    """A machine that loses power mid-write can leave a run of zero bytes in
    place of a line; the lines around it still read, so one damaged line
    does not hide a person's whole history."""
    files = FakeFileSystem()
    files.write(
        PATH,
        '{"time": "1", "kind": "sent", "session": "ses_1", "text": "hi"}\n'
        + "\0" * 40
        + "\n"
        + '{"time": "2", "kind": "answered", "session": "ses_1"}\n',
    )
    assert [entry["kind"] for entry in JsonLines(files, PATH).entries()] == [
        "sent",
        "answered",
    ]


def test_a_line_written_after_the_damage_on_the_same_line_still_reads() -> None:
    """The zero bytes can take the newline too, so the next line written
    after the restart begins right after them."""
    files = FakeFileSystem()
    files.write(PATH, "\0" * 40 + '{"time": "2", "kind": "sent"}\n')
    assert [entry["kind"] for entry in JsonLines(files, PATH).entries()] == ["sent"]


def test_a_line_that_is_not_an_entry_is_passed_over() -> None:
    """Every reader looks up fields by name, so a hand-edited line holding a
    bare value would break the whole read the same way."""
    files = FakeFileSystem()
    files.write(PATH, '42\n"x"\n[1]\n{"time": "2", "kind": "sent"}\n')
    assert [entry["kind"] for entry in JsonLines(files, PATH).entries()] == ["sent"]
