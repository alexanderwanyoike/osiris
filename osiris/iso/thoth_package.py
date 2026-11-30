"""The thoth package each Osiris release carries, fetched from [thoth].

A machine upgrading onto Thoth has no [thoth] section until setup runs after
that upgrade, so the package is also put in [osiris]; and the install medium's
repository needs it to install offline. [thoth]'s database names its file.
"""

from __future__ import annotations

import io
import tarfile

from osiris.iso.package import THOTH


class NoThothPackage(LookupError):
    """[thoth]'s database lists no thoth package."""


def filename(database: bytes) -> str:
    """The file of the thoth package a repo-add database lists."""
    with tarfile.open(fileobj=io.BytesIO(database), mode="r:gz") as archive:
        for member in archive.getmembers():
            if not member.name.endswith("/desc"):
                continue
            extracted = archive.extractfile(member)
            if extracted is None:
                continue
            fields = _fields(extracted.read().decode())
            if fields.get("NAME") == THOTH:
                return fields["FILENAME"]
    raise NoThothPackage(f"no {THOTH} package in the database")


def _fields(desc: str) -> dict[str, str]:
    """`%KEY%` lines, each followed by its first value line."""
    lines = desc.splitlines()
    return {
        line.strip("%"): lines[index + 1]
        for index, line in enumerate(lines[:-1])
        if line.startswith("%") and line.endswith("%")
    }
