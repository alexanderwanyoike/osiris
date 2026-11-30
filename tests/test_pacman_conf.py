"""Removing the install medium's repository from the installed system.

The input is what archinstall itself appends, produced by its own
`repositories_config`, so a change to that format shows up here.
"""

from __future__ import annotations

from archinstall.lib.models.mirrors import (
    CustomRepository,
    MirrorConfiguration,
    SignCheck,
    SignOption,
)

from osiris.provision.pacman_conf import (
    with_hosted_repository,
    with_repository_before,
    without_local_repository,
)

STOCK = """[options]
HoldPkg     = pacman glibc
Architecture = auto

[core]
Include = /etc/pacman.d/mirrorlist

[extra]
Include = /etc/pacman.d/mirrorlist
"""


def appended(url: str) -> str:
    repository = CustomRepository(
        name="osiris",
        url=url,
        sign_check=SignCheck.Optional,
        sign_option=SignOption.TrustAll,
    )
    return MirrorConfiguration(custom_repositories=[repository]).repositories_config()


def test_the_install_mediums_repository_is_removed() -> None:
    text = STOCK + appended("file:///usr/share/osiris/repo")
    cleaned = without_local_repository(text, "osiris")
    assert "[osiris]" not in cleaned
    assert "file://" not in cleaned
    assert cleaned.strip() == STOCK.strip()


def test_a_hosted_repository_is_kept() -> None:
    text = STOCK + appended("https://repo.example.org/$arch")
    assert without_local_repository(text, "osiris") == text


def test_a_section_in_the_middle_leaves_the_rest_alone() -> None:
    local = "[osiris]\nSigLevel = Optional TrustAll\nServer = file:///repo\n\n"
    text = STOCK.replace("[extra]", local + "[extra]")
    cleaned = without_local_repository(text, "osiris")
    assert cleaned == STOCK


def test_nothing_to_remove() -> None:
    assert without_local_repository(STOCK, "osiris") == STOCK


def test_both_copies_archinstall_writes_are_removed() -> None:
    """One arrives with the live pacman.conf, the other is appended after."""
    local = appended("file:///usr/share/osiris/repo")
    cleaned = without_local_repository(STOCK + local + local, "osiris")
    assert "[osiris]" not in cleaned
    assert cleaned.strip() == STOCK.strip()


HOSTED = "https://osiris-downloads.alphaneuron.net/repo/$arch"


def test_the_install_mediums_repository_is_replaced_by_the_hosted_one() -> None:
    text = STOCK + appended("file:///usr/share/osiris/repo")
    updated = with_hosted_repository(text, "osiris", HOSTED)
    assert "file://" not in updated
    assert updated == STOCK + (
        f"\n[osiris]\nSigLevel = Required DatabaseOptional\nServer = {HOSTED}\n"
    )


def test_a_system_without_the_repository_gains_it() -> None:
    """Machines whose setup only removed the medium's repository."""
    updated = with_hosted_repository(STOCK, "osiris", HOSTED)
    assert updated.count("[osiris]") == 1
    assert f"Server = {HOSTED}" in updated


def test_naming_the_hosted_repository_twice_changes_nothing() -> None:
    once = with_hosted_repository(STOCK, "osiris", HOSTED)
    assert with_hosted_repository(once, "osiris", HOSTED) == once


THOTH_SERVER = "https://osiris-downloads.alphaneuron.net/thoth/$arch"


def test_thoth_is_listed_above_osiris() -> None:
    """pacman takes a package from the first repository that has it, so the
    copy of thoth in [osiris] must never hide a newer one in [thoth]."""
    text = with_hosted_repository(STOCK, "osiris", HOSTED)
    updated = with_repository_before(text, "thoth", THOTH_SERVER, "osiris")
    assert updated == STOCK + (
        f"\n[thoth]\nSigLevel = Required DatabaseOptional\nServer = {THOTH_SERVER}\n"
        f"\n[osiris]\nSigLevel = Required DatabaseOptional\nServer = {HOSTED}\n"
    )


def test_a_thoth_section_already_there_is_left_alone() -> None:
    """Wherever the person put it, and however they configured it."""
    text = with_hosted_repository(STOCK, "osiris", HOSTED) + (
        "\n[thoth]\nSigLevel = Never\nServer = https://mirror.example.org/$arch\n"
    )
    assert with_repository_before(text, "thoth", THOTH_SERVER, "osiris") == text


def test_without_osiris_thoth_is_added_at_the_end() -> None:
    updated = with_repository_before(STOCK, "thoth", THOTH_SERVER, "osiris")
    assert updated == STOCK + (
        f"\n[thoth]\nSigLevel = Required DatabaseOptional\nServer = {THOTH_SERVER}\n"
    )
