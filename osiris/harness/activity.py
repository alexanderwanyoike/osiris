"""Each step of an answer, as a person reads it while Osiris works and after."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from osiris.harness.connectors import OWN_SERVERS


def _path(resource: str) -> str:
    """The last two parts of a path; a folder pattern loses its ``*``."""
    parts = [part for part in resource.removesuffix("*").split("/") if part]
    return "/".join(parts[-2:])


#: What Osiris is doing between steps.
THINKING = "Thinking"
#: What Osiris is doing while its answer streams.
WRITING = "Writing"

#: The most of a command, pattern or query a row shows.
LONGEST = 40


def _as_written(resource: str) -> str:
    """Whole if it fits, else cut at the last word that does."""
    if len(resource) <= LONGEST:
        return resource
    head = resource[:LONGEST]
    cut = head.rsplit(" ", 1)[0] if " " in head else head[:-1]
    return cut.rstrip() + "…"


def _site(address: str) -> str:
    return address.partition("://")[2].partition("/")[0] or address


@dataclass(frozen=True)
class Phrase:
    doing: str
    done: str
    #: The verb after "Not allowed to".
    plain: str
    #: What the action is always done to; empty names its resources instead.
    what: str = ""
    #: How one of its resources reads.
    shown: Callable[[str], str] = _path
    #: What it is done to when the Engine names nothing.
    unnamed: str = "something"


_COMMAND = Phrase("Running", "Ran", "run", shown=_as_written, unnamed="a command")

#: The Engine's actions, as words.
PHRASES = {
    "read": Phrase("Reading", "Read", "read", unnamed="a file"),
    "edit": Phrase("Editing", "Edited", "edit", unnamed="a file"),
    "list": Phrase("Listing", "Listed", "list", unnamed="a folder"),
    "external_directory": Phrase(
        "Looking in", "Looked in", "look in", unnamed="a folder"
    ),
    "glob": Phrase("Finding", "Found", "find", shown=_as_written),
    "grep": Phrase("Searching for", "Searched for", "search for", shown=_as_written),
    "webfetch": Phrase("Fetching", "Fetched", "fetch", shown=_site),
    "websearch": Phrase(
        "Searching the web for",
        "Searched the web for",
        "search the web for",
        shown=_as_written,
    ),
    "subagent": Phrase(
        "Asking", "Asked", "ask", shown=lambda agent: f"the {agent}", unnamed="a helper"
    ),
    "bash": _COMMAND,
    "shell": _COMMAND,
    "osiris_list_themes": Phrase(
        "Looking at", "Looked at", "look at", what="the themes"
    ),
    "osiris_create_theme": Phrase("Making", "Made", "make", what="a theme"),
    "osiris_apply_theme": Phrase("Applying", "Applied", "apply", what="a theme"),
    "osiris_list_programs": Phrase(
        "Looking at", "Looked at", "look at", what="your programs"
    ),
    "osiris_create_program": Phrase("Making", "Made", "make", what="a program"),
    "osiris_commit_program": Phrase("Saving", "Saved", "save", what="a change"),
    "osiris_check_program": Phrase("Checking", "Checked", "check", what="the program"),
    "osiris_make_wallpaper": Phrase("Making", "Made", "make", what="a wallpaper"),
    "osiris_harness_make_picture_theme": Phrase(
        "Making", "Made", "make", what="a theme from a picture"
    ),
}
# A Conversation from before the picture tools moved names them the old way.
PHRASES["osiris_make_picture_theme"] = PHRASES["osiris_harness_make_picture_theme"]


@dataclass(frozen=True)
class Step:
    """One action the Harness decided on while answering."""

    action: str
    resources: tuple[str, ...]
    allowed: bool = True
    #: The Engine's tool call this step decided on, and what the model gave it.
    call: str = ""
    input: Mapping[str, object] | None = None
    #: What the tool gave back once it ran, or why it failed.
    output: str = ""
    error: str = ""
    exit: int | None = None
    #: The Harness's rule that refused it.
    refused_by: str = ""

    @property
    def doing(self) -> str:
        return f"{self._phrase.doing} {self._what}"

    @property
    def record(self) -> str:
        if not self.allowed:
            return f"Not allowed to {self._phrase.plain} {self._what}"
        return f"{self._phrase.done} {self._what}"

    @property
    def question(self) -> str:
        """How the person is asked whether it may go ahead."""
        phrase = self._phrase
        return f"{phrase.plain.capitalize()} {phrase.what or phrase.unnamed}?"

    @property
    def _phrase(self) -> Phrase:
        if self.action in PHRASES:
            return PHRASES[self.action]
        return Phrase("Using", "Used", "use", what=tool_name(self.action))

    @property
    def _what(self) -> str:
        phrase = self._phrase
        if phrase.what:
            return phrase.what
        if not self.resources:
            return phrase.unnamed
        first, *rest = self.resources
        shown = phrase.shown(first)
        return f"{shown} and {len(rest)} more" if rest else shown


def summary(steps: Sequence[Step]) -> str:
    return f"Used {len(steps)} tool{'' if len(steps) == 1 else 's'}"


def elapsed(seconds: float) -> str:
    """Whole seconds only, so the count steps once a second."""
    minutes, rest = divmod(int(seconds), 60)
    return f"{minutes}m {rest:02d}s" if minutes else f"{rest}s"


def tool_name(action: str) -> str:
    """An action in words, without the name of the server that offers it.
    Longest first, as the Harness's own tools' name starts with the other."""
    for server in sorted(OWN_SERVERS, key=len, reverse=True):
        if action.startswith(f"{server}_"):
            return action.removeprefix(f"{server}_").replace("_", " ")
    return action.replace("_", " ")
