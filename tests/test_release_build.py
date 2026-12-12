"""The release container installs what every bundled package needs to build.

makepkg runs without --nodeps for the bundled packages, so a missing
dependency stops a release after the tag, where CI does not look."""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest

from osiris.iso import package

REPOSITORY = Path(__file__).resolve().parents[1]


def release_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "release_script", REPOSITORY / "iso" / "release.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def needs(name: str, field: str) -> list[str]:
    text = (REPOSITORY / "iso" / "bundled" / name / "PKGBUILD").read_text()
    match = re.search(rf"^{field}=\(([^)]*)\)", text, re.MULTILINE)
    quoted = re.findall(r"'([^']+)'", match.group(1)) if match else []
    return [re.split(r"[<>=]", name)[0] for name in quoted]


@pytest.mark.parametrize("name", package.BUNDLED)
def test_the_release_installs_what_a_bundled_package_builds_with(name: str) -> None:
    missing = set(needs(name, "makedepends")) - set(release_script().BUILD_DEPENDS)
    assert missing == set()


def test_the_release_installs_what_the_acp_library_runs_on() -> None:
    """Plank's run-time needs come with gtk3; the ACP library's do not."""
    missing = set(needs("python-agent-client-protocol", "depends")) - {"python"}
    assert missing <= set(release_script().BUILD_DEPENDS)
