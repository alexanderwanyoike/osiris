"""The Harness's own tools: what its model may do that is the Harness's to
offer, not Osiris's, such as proposing a skill."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from osiris.apps.harness_tools import server
from osiris.harness.log import LOG_FILE, HarnessLog
from osiris.harness.proposals import Proposal
from osiris.platform import FakeFileSystem

HOME = Path("/home/tester")
TIDY = {"name": "tidy-imports", "description": "Sort imports", "body": "Run ruff."}


def asked(text: str) -> HarnessLog:
    log = HarnessLog(FakeFileSystem(), HOME / LOG_FILE)
    log.write("sent", session="ses_1", text=text)
    return log


def call(
    log: HarnessLog,
    name: str,
    arguments: dict[str, Any],
    taken: Callable[[str], bool] = lambda _name: False,
) -> Any:
    return asyncio.run(server(log, skill_taken=taken).call_tool(name, arguments))


def test_the_harness_offers_proposing_a_skill_as_a_look() -> None:
    offered = asyncio.run(server(asked("hi")).list_tools())
    assert [tool.name for tool in offered] == ["propose_skill"]
    assert offered[0].annotations.read_only_hint is True


def test_a_proposed_skill_is_logged_for_the_question_being_answered() -> None:
    log = asked("tidy my imports")
    call(log, "propose_skill", TIDY)
    assert log.proposals_by_question("ses_1") == [
        [Proposal("tidy-imports", "Sort imports", "Run ruff.")]
    ]


def test_a_skill_with_a_name_that_could_lead_elsewhere_is_refused() -> None:
    log = asked("tidy my imports")
    with pytest.raises(ToolError, match="cannot name a skill"):
        call(log, "propose_skill", {**TIDY, "name": "../evil"})
    assert log.proposals_by_question("ses_1") == [[]]


def test_a_skill_is_never_proposed_under_a_name_already_taken() -> None:
    """Keeping it would write over the person's own, or Osiris's reviewer."""
    log = asked("propose a review skill")
    with pytest.raises(ToolError, match="already"):
        call(
            log,
            "propose_skill",
            {**TIDY, "name": "review"},
            taken=lambda name: name == "review",
        )
    assert log.proposals_by_question("ses_1") == [[]]


def test_every_call_is_logged_under_the_harness_tools_name() -> None:
    log = asked("tidy my imports")
    call(log, "propose_skill", TIDY)
    assert log.ran_by_question("ses_1") == [["osiris_harness_propose_skill"]]


def test_the_model_is_told_what_waits_for_the_person_and_what_auto_mode_lets_run() -> (
    None
):
    """Commands ask rather than being out of reach (ADR 0020). Auto mode is
    the Harness's, so its own tools say it, not the Osiris tools."""
    careful = server(asked("hi"), auto_mode=False).instructions or ""
    assert "asks the person" in careful
    assert "auto mode" not in careful
    auto = server(asked("hi"), auto_mode=True).instructions or ""
    assert "auto mode" in auto
    assert "rules forbid" in auto
