"""A file of JSON objects, one per line, each with the time it was written."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from osiris.platform import FileSystem


def now() -> datetime:
    return datetime.now(UTC)


class JsonLines:
    def __init__(
        self,
        files: FileSystem,
        path: Path,
        clock: Callable[[], datetime] = now,
    ) -> None:
        self._files = files
        self._path = path
        self._clock = clock

    def write(self, kind: str, **fields: object) -> None:
        entry = {"time": self._clock().isoformat(), "kind": kind, **fields}
        self._files.append(self._path, json.dumps(entry, ensure_ascii=False) + "\n")

    def entries(self) -> list[dict[str, Any]]:
        """Every line that reads as JSON. A machine that loses power mid-write
        can leave zero bytes in place of a line; the rest still read."""
        if not self._files.exists(self._path):
            return []
        entries = []
        for line in self._files.read(self._path).splitlines():
            try:
                entry = json.loads(line.strip("\0"))
            except json.JSONDecodeError:
                continue
            if isinstance(entry, dict):
                entries.append(entry)
        return entries

    def keep(self, entries: Iterable[dict[str, Any]]) -> None:
        """Write the file again with only ``entries``. A file never written is
        not made."""
        if self._files.exists(self._path):
            self._files.write(
                self._path,
                "".join(
                    json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries
                ),
            )
