"""The thoth package each Osiris release carries, fetched from [thoth].

A machine upgrading onto Thoth has no [thoth] section until setup runs after
that upgrade, so the package is also put in [osiris]. The install medium's
repository needs it too, because osiris depends on it. [thoth]'s database names
its file.
"""

from __future__ import annotations

import io
import tarfile
from dataclasses import dataclass
from pathlib import PurePosixPath

from osiris.iso.package import THOTH, THOTH_SERVER
from osiris.platform.http import HttpClient

#: Far above any thoth package (0.1.0 is 156 KB), so a wrong file at the
#: address cannot fill the build's memory.
LIMIT = 64 * 1024 * 1024


class NoThothPackage(LookupError):
    """[thoth]'s database lists no thoth package file Osiris can take."""


@dataclass(frozen=True)
class Fetched:
    filename: str
    package: bytes
    signature: bytes


def fetch(http: HttpClient, arch: str) -> Fetched:
    """The latest thoth package for ``arch``, with its detached signature."""
    folder = THOTH_SERVER.replace("$arch", arch)
    name = filename(http.download(f"{folder}/{THOTH}.db", limit=LIMIT))
    return Fetched(
        filename=name,
        package=http.download(f"{folder}/{name}", limit=LIMIT),
        signature=http.download(f"{folder}/{name}.sig", limit=LIMIT),
    )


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
                return _package_file(fields.get("FILENAME", ""))
    raise NoThothPackage(f"no {THOTH} package in the database")


def _package_file(name: str) -> str:
    """``name``, if it is a thoth package file's plain name: the database is
    not signed, and the file is written under it beside Osiris's own."""
    plain = PurePosixPath(name).name == name
    if not (plain and name.startswith(f"{THOTH}-") and name.endswith(".pkg.tar.zst")):
        raise NoThothPackage(f"not a {THOTH} package file name: {name!r}")
    return name


def _fields(desc: str) -> dict[str, str]:
    """`%KEY%` lines, each followed by its first value line."""
    lines = desc.splitlines()
    return {
        line.strip("%"): lines[index + 1]
        for index, line in enumerate(lines[:-1])
        if line.startswith("%") and line.endswith("%")
    }
