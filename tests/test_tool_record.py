"""The Osiris tools' record: what they changed and ran, for whichever
assistant asked, kept by Osiris in the person's home."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from osiris.platform import FakeFileSystem
from osiris.records.tools import RECORD_FILE, ToolRecord

HOME = Path("/home/tester")
NOON = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)


def record(files: FakeFileSystem) -> ToolRecord:
    return ToolRecord(files, HOME / RECORD_FILE, clock=lambda: NOON)


def test_what_is_written_is_read_back_in_order_with_its_time() -> None:
    files = FakeFileSystem()
    record(files).write("ran", session="ses_1", tool="osiris_list_themes")
    record(files).write("changed", session="ses_1", summary="Made Harbour", undo=None)
    assert record(files).entries() == [
        {
            "time": NOON.isoformat(),
            "kind": "ran",
            "session": "ses_1",
            "tool": "osiris_list_themes",
        },
        {
            "time": NOON.isoformat(),
            "kind": "changed",
            "session": "ses_1",
            "summary": "Made Harbour",
            "undo": None,
        },
    ]


def test_nothing_written_reads_as_nothing() -> None:
    assert record(FakeFileSystem()).entries() == []


def test_the_record_can_be_written_again_with_only_some_entries() -> None:
    """How the Harness erases a deleted Conversation from it."""
    files = FakeFileSystem()
    record(files).write("changed", session="ses_1", summary="Made Harbour", undo=None)
    record(files).write("changed", session="ses_2", summary="Made Nord", undo=None)
    kept = [e for e in record(files).entries() if e["session"] != "ses_1"]
    record(files).keep(kept)
    assert [entry["session"] for entry in record(files).entries()] == ["ses_2"]
