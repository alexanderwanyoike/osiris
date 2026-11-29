"""The Harness log: everything sent to a model and everything done, kept.

One JSON object per line, appended and never rewritten, so the person can read
it with any tool and nothing in it changes after the fact; the one exception is
deleting a Conversation, which erases it from here too (CONTEXT.md).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

from osiris.harness.proposals import Proposal
from osiris.platform import FileSystem
from osiris.records.lines import JsonLines, now

#: Relative to the home: the person's data, not configuration.
LOG_FILE = ".local/share/osiris/harness/log.jsonl"


@dataclass(frozen=True)
class Change:
    """Something an action changed, and the step that reverses it, if any."""

    summary: str
    undo: Mapping[str, str] | None
    program: str | None = None


def _made_by(change: Mapping[str, Any], asking: str) -> str:
    """The session a change was made for; one logged before changes named
    their session belongs to the session asked last."""
    session = change.get("session", asking)
    return session if isinstance(session, str) else asking


class Record(Protocol):
    """Another program's record of what it did for the Harness's sessions,
    in the log's own line shape, such as the Osiris tools'."""

    def entries(self) -> list[dict[str, Any]]: ...

    def forget(self, session: str) -> None: ...


class HarnessLog:
    def __init__(
        self,
        files: FileSystem,
        path: Path,
        clock: Callable[[], datetime] = now,
        records: Sequence[Record] = (),
    ) -> None:
        self._lines = JsonLines(files, path, clock)
        #: Read as part of the log, in time order; written only by their owners.
        self._records = tuple(records)

    def write(self, kind: str, **fields: object) -> None:
        self._lines.write(kind, **fields)

    def programs_worked_on(self) -> list[tuple[str, str]]:
        """Each session that changed a Program, and the first Program it changed."""
        first: dict[str, str] = {}
        session = ""
        for entry in self._entries():
            session = entry.get("session", session)
            if entry["kind"] == "changed" and entry.get("program"):
                first.setdefault(session, entry["program"])
        return list(first.items())

    def programs_of(self, session: str) -> list[str]:
        """The Programs a session changed, each once, in the order it first did."""
        changed: dict[str, None] = {}
        current = ""
        for entry in self._entries():
            current = entry.get("session", current)
            if (
                current == session
                and entry["kind"] == "changed"
                and entry.get("program")
            ):
                changed.setdefault(entry["program"])
        return list(changed)

    def forget(self, session: str) -> None:
        """Erase everything logged for a deleted Conversation."""
        kept = []
        current = ""
        for entry in self._lines.entries():
            current = entry.get("session", current)
            if current != session:
                kept.append(entry)
        self._lines.keep(kept)
        for record in self._records:
            record.forget(session)

    def tokens_spent(self, session: str) -> int:
        """The tokens a session's answers used, counted as the drawer counts
        them while it answers: input, output and reasoning."""
        return sum(
            entry["tokens"]["input"]
            + entry["tokens"]["output"]
            + entry["tokens"]["reasoning"]
            for entry in self._entries()
            if entry["kind"] == "answered" and entry.get("session") == session
        )

    def _entries(self) -> list[dict[str, Any]]:
        entries = self._lines.entries()
        if not self._records:
            return entries
        for record in self._records:
            entries.extend(record.entries())
        # Stable, so entries logged in the same instant keep their order.
        return sorted(entries, key=lambda entry: str(entry["time"]))

    def asked_at(self, session: str) -> datetime | None:
        """When the session was last asked a question."""
        sent = [
            entry["time"]
            for entry in self._entries()
            if entry["kind"] == "sent" and entry.get("session") == session
        ]
        return datetime.fromisoformat(sent[-1]) if sent else None

    def changes_by_question(self, session: str) -> list[list[Change]]:
        """For each question the session was asked, in order, the changes it
        led to: those naming the session, logged after it."""
        return self._by_question(
            session,
            "changed",
            lambda e: Change(e["summary"], e["undo"], e.get("program")),
        )

    def proposals_by_question(self, session: str) -> list[list[Proposal]]:
        """For each question the session was asked, in order, the skills
        proposed while answering it."""
        return self._by_question(
            session,
            "proposed-skill",
            lambda e: Proposal(e["name"], e["description"], e["body"]),
        )

    def ran_by_question(self, session: str) -> list[list[str]]:
        """For each question the session was asked, the tools of Osiris's own
        servers that ran while answering it, as the Engine names them."""
        return self._by_question(session, "ran", lambda e: str(e["tool"]))

    def _by_question[T](
        self, session: str, kind: str, made: Callable[[dict[str, Any]], T]
    ) -> list[list[T]]:
        """For each question the session was asked, the entries of ``kind``
        logged while answering it, made into what they record."""
        questions: list[list[T]] = []
        asking = ""
        for entry in self._entries():
            if entry["kind"] == "sent":
                asking = entry.get("session", "")
                if asking == session:
                    questions.append([])
            elif entry["kind"] == "went-back" and entry.get("session") == session:
                del questions[len(questions) - entry.get("questions", 0) :]
            elif (
                entry["kind"] == kind
                and questions
                and _made_by(entry, asking) == session
            ):
                questions[-1].append(made(entry))
        return questions

    def decided(self) -> dict[str, bool]:
        """Each proposed skill the person kept or declined, by name."""
        return {
            entry["name"]: entry["kept"]
            for entry in self._entries()
            if entry["kind"] == "skill-decided"
        }

    def last_changes(self) -> list[Change]:
        """The changes logged since the last question was sent."""
        changes: list[Change] = []
        for entry in self._entries():
            if entry["kind"] == "sent":
                changes = []
            elif entry["kind"] == "changed":
                changes.append(
                    Change(entry["summary"], entry["undo"], entry.get("program"))
                )
        return changes
