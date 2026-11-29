"""The Osiris tools' record: what they changed and ran, and for which session.

One JSON object per line, the same shape as the Harness log's entries, so the
Harness can read both as one. Osiris owns this file and its format, so the
Osiris tools write no file of the Harness's.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from osiris.platform import FileSystem

#: Relative to the home: the person's data, beside the Harness log.
RECORD_FILE = ".local/share/osiris/tools/record.jsonl"


def _now() -> datetime:
    return datetime.now(UTC)


class ToolRecord:
    def __init__(
        self,
        files: FileSystem,
        path: Path,
        clock: Callable[[], datetime] = _now,
    ) -> None:
        self._files = files
        self._path = path
        self._clock = clock

    def write(self, kind: str, **fields: object) -> None:
        entry = {"time": self._clock().isoformat(), "kind": kind, **fields}
        self._files.append(self._path, json.dumps(entry, ensure_ascii=False) + "\n")

    def entries(self) -> list[dict[str, Any]]:
        if not self._files.exists(self._path):
            return []
        return [json.loads(line) for line in self._files.read(self._path).splitlines()]

    def forget(self, session: str) -> None:
        """Erase what was done for a deleted Conversation."""
        if not self._files.exists(self._path):
            return
        kept = [entry for entry in self.entries() if entry.get("session") != session]
        self._files.write(
            self._path,
            "".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in kept),
        )
