"""The thoth package each Osiris release carries, fetched from [thoth]."""

from __future__ import annotations

import io
import tarfile

import pytest

from osiris.iso import thoth_package
from osiris.platform.http import FakeHttpClient


def database(*entries: tuple[str, str, str]) -> bytes:
    """A repository database as repo-add writes it: a gzipped tar holding a
    `desc` per package, named by each package's name and version."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for name, version, filename in entries:
            desc = (
                f"%FILENAME%\n{filename}\n\n%NAME%\n{name}\n\n%VERSION%\n{version}\n\n"
            ).encode()
            info = tarfile.TarInfo(f"{name}-{version}/desc")
            info.size = len(desc)
            archive.addfile(info, io.BytesIO(desc))
    return buffer.getvalue()


def test_the_package_file_is_read_from_the_database() -> None:
    data = database(("thoth", "0.1.0-1", "thoth-0.1.0-1-any.pkg.tar.zst"))
    assert thoth_package.filename(data) == "thoth-0.1.0-1-any.pkg.tar.zst"


def test_a_database_without_thoth_is_refused() -> None:
    """A release must not go out without the package machines upgrade onto."""
    data = database(("other", "1.0-1", "other-1.0-1-any.pkg.tar.zst"))
    with pytest.raises(thoth_package.NoThothPackage):
        thoth_package.filename(data)


def test_the_package_and_its_signature_are_fetched_from_thoth() -> None:
    folder = "https://osiris-downloads.alphaneuron.net/thoth/x86_64"
    name = "thoth-0.1.0-1-any.pkg.tar.zst"
    http = FakeHttpClient(
        downloads={
            f"{folder}/thoth.db": database(("thoth", "0.1.0-1", name)),
            f"{folder}/{name}": b"package",
            f"{folder}/{name}.sig": b"signature",
        }
    )
    fetched = thoth_package.fetch(http, "x86_64")
    assert (fetched.filename, fetched.package, fetched.signature) == (
        name,
        b"package",
        b"signature",
    )


@pytest.mark.parametrize(
    "name",
    [
        "../thoth-0.1.0-1-any.pkg.tar.zst",
        "/tmp/x",
        "",
        "osiris.gpg",
        "osiris-0.6.0-1-any.pkg.tar.zst",
    ],
)
def test_a_filename_that_is_not_a_thoth_package_is_refused(name: str) -> None:
    """[thoth]'s database is not signed, and the release writes the file
    under this name before it checks the signature."""
    with pytest.raises(thoth_package.NoThothPackage):
        thoth_package.filename(database(("thoth", "0.1.0-1", name)))
