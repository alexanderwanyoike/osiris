"""The Osiris tools' record: what they changed and ran, and for which session.

One JSON object per line, the same shape as the Harness log's entries, so the
Harness can read both as one. Osiris owns this file and its format, so the
Osiris tools write no file of the Harness's.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import datetime
from pathlib import Path
from typing import Any

from osiris.platform import FileSystem
from osiris.records.lines import JsonLines, now

#: Relative to the home: the person's data, beside the Harness log.
RECORD_FILE = ".local/share/osiris/tools/record.jsonl"


class ToolRecord:
    def __init__(
        self,
        files: FileSystem,
        path: Path,
        clock: Callable[[], datetime] = now,
    ) -> None:
        self._lines = JsonLines(files, path, clock)

    def write(self, kind: str, **fields: object) -> None:
        self._lines.write(kind, **fields)

    def entries(self) -> list[dict[str, Any]]:
        return self._lines.entries()

    def keep(self, entries: Iterable[dict[str, Any]]) -> None:
        """Write the record again with only ``entries``, as when the Harness
        erases a deleted Conversation."""
        self._lines.keep(entries)
