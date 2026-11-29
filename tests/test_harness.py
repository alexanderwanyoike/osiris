"""The Harness: one session, a log of everything, and actions by tier."""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import pytest

from osiris.harness.admin import Request
from osiris.harness.engine import (
    Answered,
    Event,
    Failed,
    FileChange,
    Finished,
    FormAnswer,
    ModelRef,
    Past,
    PastTurn,
    Reply,
    Revert,
    Stopped,
    Text,
    Tokens,
    ToolCalled,
    ToolRequested,
)
from osiris.harness.harness import (
    DENIED,
    REFUSED,
    Allowed,
    Answer,
    Asking,
    Harness,
    Refused,
)
from osiris.harness.log import LOG_FILE, HarnessLog
from osiris.harness.picker import Entry, Reference
from osiris.platform import FakeFileSystem, HttpError

HOME = Path("/home/tester")
NOON = datetime(2026, 10, 17, 12, 0, tzinfo=UTC)
GPT = ModelRef("openai", "gpt-5.5")
TOKENS = Tokens(input=10, output=4, reasoning=2, cache_read=0, cache_write=0)


@dataclass
class FakeEngine:
    started: list[ModelRef | None] = field(default_factory=list)
    directories: list[Path | None] = field(default_factory=list)
    sent: list[tuple[str, str]] = field(default_factory=list)
    withdrawn: list[tuple[str, str]] = field(default_factory=list)
    replies: list[tuple[str, str, Reply, str]] = field(default_factory=list)
    forms_answered: list[tuple[str, str, dict[str, FormAnswer]]] = field(
        default_factory=list
    )
    #: Why the Engine refuses a form's answer, if it does.
    form_refused: HttpError | None = None
    stopped: list[str] = field(default_factory=list)
    cut: list[str] = field(default_factory=list)
    reverted: list[tuple[str, str]] = field(default_factory=list)
    reverts_kept: list[str] = field(default_factory=list)
    reverts_cancelled: list[str] = field(default_factory=list)
    revert_gives: Revert = field(default_factory=lambda: Revert((), restorable=True))
    switched: list[tuple[str, ModelRef]] = field(default_factory=list)
    renamed: list[tuple[str, str]] = field(default_factory=list)
    moved: list[tuple[str, Path]] = field(default_factory=list)
    archived: list[str] = field(default_factory=list)
    deleted: list[str] = field(default_factory=list)
    attached: list[tuple[str, Path]] = field(default_factory=list)
    #: Folders the Engine let go of while idle, forgetting the tools there.
    unloaded: set[Path] = field(default_factory=set)
    past: list[PastTurn] = field(default_factory=list)
    referenced: list[tuple[str, tuple[Reference, ...]]] = field(default_factory=list)

    def start(
        self, model: ModelRef | None = None, directory: Path | None = None
    ) -> str:
        self.started.append(model)
        self.directories.append(directory)
        return f"ses_{len(self.started)}"

    def send(
        self, session: str, text: str, references: tuple[Reference, ...] = ()
    ) -> str:
        self.sent.append((session, text))
        if references:
            self.referenced.append((session, references))
        return f"msg_{len(self.sent)}"

    def withdraw(self, session: str, message: str) -> None:
        self.withdrawn.append((session, message))

    def events(self) -> Iterator[Event]:
        return iter(())

    def reply(self, session: str, request: str, answer: Reply, message: str) -> None:
        self.replies.append((session, request, answer, message))

    def answer_form(
        self, session: str, form: str, answers: Mapping[str, FormAnswer]
    ) -> None:
        if self.form_refused is not None:
            raise self.form_refused
        self.forms_answered.append((session, form, dict(answers)))

    def stop(self, session: str) -> None:
        self.stopped.append(session)

    def cut_in(self, session: str) -> None:
        self.cut.append(session)

    def revert(self, session: str, message: str) -> Revert:
        self.reverted.append((session, message))
        return self.revert_gives

    def keep_revert(self, session: str) -> None:
        self.reverts_kept.append(session)

    def cancel_revert(self, session: str) -> None:
        self.reverts_cancelled.append(session)

    def switch_model(self, session: str, model: ModelRef) -> None:
        self.switched.append((session, model))

    def rename(self, session: str, title: str) -> None:
        self.renamed.append((session, title))

    def move(self, session: str, directory: Path) -> None:
        self.moved.append((session, directory))

    def archive(self, session: str) -> None:
        self.archived.append(session)

    def delete(self, session: str) -> None:
        self.deleted.append(session)

    def attach_tools(self, name: str, command: list[str], directory: Path) -> None:
        self.attached.append((name, directory))
        self.unloaded.discard(directory)

    def has_tools(self, name: str, directory: Path) -> bool:
        return (name, directory) in self.attached and directory not in self.unloaded

    def where(self, session: str) -> Path:
        return POMODORO

    def history(self, session: str) -> list[PastTurn]:
        return self.past

    def conversations(self) -> list[Past]:
        return [Past("ses_1", "hello", HOME, 1.0)]


POMODORO = HOME / "Code" / "pomodoro"


def harness(
    model: ModelRef | None = GPT,
    allowed: list[bool] | None = None,
) -> tuple[Harness, FakeEngine, FakeFileSystem]:
    engine, files = FakeEngine(), FakeFileSystem()
    log = HarnessLog(files, HOME / LOG_FILE, clock=lambda: NOON)
    subject = Harness(
        engine,
        log,
        model,
        directory=HOME,
        tools=(("osiris", ["python3", "tool_server.py"]),),
        auto_mode=lambda: bool(allowed and allowed[0]),
    )
    return subject, engine, files


def entries(files: FakeFileSystem) -> list[dict[str, object]]:
    return [json.loads(line) for line in files.read(HOME / LOG_FILE).splitlines()]


def test_the_first_question_opens_a_session_with_the_chosen_model() -> None:
    subject, engine, _ = harness()
    subject.ask("hello")
    assert engine.started == [GPT]
    assert engine.sent == [("ses_1", "hello")]


def test_later_questions_continue_the_same_conversation() -> None:
    subject, engine, _ = harness()
    subject.ask("hello")
    subject.ask("and again")
    assert engine.started == [GPT]
    assert engine.sent == [("ses_1", "hello"), ("ses_1", "and again")]


REVIEW = Reference(Entry("skill", "review", "review", ""), start=0, end=7)


def test_what_was_picked_goes_with_the_question() -> None:
    subject, engine, _ = harness()
    subject.ask("/review the timer", (REVIEW,))
    assert engine.referenced == [("ses_1", (REVIEW,))]


def test_what_was_picked_goes_with_a_message_sent_now() -> None:
    subject, engine, _ = harness()
    subject.send_now("/review the timer", (REVIEW,))
    assert engine.referenced == [("ses_1", (REVIEW,))]


def test_the_session_starts_in_the_harnesss_folder() -> None:
    subject, engine, _ = harness()
    subject.ask("hello")
    assert engine.directories == [HOME]


def test_without_a_chosen_model_the_engine_default_is_used() -> None:
    subject, engine, _ = harness(model=None)
    subject.ask("hello")
    assert engine.started == [None]


def test_what_is_sent_is_logged_with_the_time() -> None:
    subject, _, files = harness()
    subject.ask("hello")
    assert entries(files) == [
        {
            "time": "2026-10-17T12:00:00+00:00",
            "kind": "sent",
            "session": "ses_1",
            "text": "hello",
        }
    ]


def test_an_answer_is_logged_with_the_model_that_gave_it() -> None:
    subject, _, files = harness()
    subject.ask("hello")
    subject.handle(Answered("ses_1", GPT, TOKENS, cost=0.0))
    entry = entries(files)[-1]
    assert entry["kind"] == "answered"
    assert entry["provider"] == "openai"
    assert entry["model"] == "gpt-5.5"
    assert entry["tokens"] == {
        "input": 10,
        "output": 4,
        "reasoning": 2,
        "cache_read": 0,
        "cache_write": 0,
    }


def test_an_action_without_a_tier_is_held_and_logged_as_asked() -> None:
    subject, engine, files = harness()
    subject.ask("hello")
    subject.handle(ToolRequested("ses_1", "per_1", "shell", ("ls /etc",)))
    assert engine.replies == []
    entry = entries(files)[-1]
    assert entry["kind"] == "asked"
    assert entry["action"] == "shell"
    assert entry["resources"] == ["ls /etc"]


@pytest.mark.parametrize(
    ("action", "resources"),
    [
        ("osiris_apply_theme", ("*",)),
        ("read", ("Code/pomodoro/main.py",)),
        ("edit", ("Code/pomodoro/main.py",)),
    ],
)
def test_whatever_the_engine_asks_about_waits_for_the_person(
    action: str, resources: tuple[str, ...]
) -> None:
    """The Engine's rules decided it should ask, so no tier of the Harness's
    answers in the person's place (ADR 0020)."""
    subject, engine, _ = harness()
    subject.ask("make it calm")
    decision = subject.handle(ToolRequested("ses_1", "per_1", action, resources))
    assert isinstance(decision, Asking)
    assert engine.replies == []


def test_an_action_outside_the_tier_waits_for_the_person() -> None:
    subject, engine, files = harness()
    subject.ask("tidy up")
    decision = subject.handle(
        ToolRequested("ses_1", "per_1", "bash", ("ls",), "call_1", ("ls *",))
    )
    assert decision == Asking("ses_1", "per_1", "bash", ("ls",), "call_1", ("ls *",))
    assert engine.replies == []
    assert entries(files)[-1]["kind"] == "asked"


def asked_to_list_etc() -> tuple[Harness, FakeEngine, FakeFileSystem]:
    subject, engine, files = harness()
    subject.ask("what is in /etc")
    subject.handle(
        ToolRequested("ses_1", "per_1", "shell", ("ls /etc",), "call_1", ("ls *",))
    )
    return subject, engine, files


def test_allowing_once_runs_the_action_and_is_logged() -> None:
    subject, engine, files = asked_to_list_etc()
    decision = subject.answer("ses_1", "per_1", Answer.ONCE)
    assert engine.replies == [("ses_1", "per_1", Reply.ONCE, "")]
    assert decision == Allowed("ses_1", "shell", ("ls /etc",), "call_1")
    entry = entries(files)[-1]
    assert (entry["kind"], entry["answer"]) == ("replied", "once")


def test_a_card_answered_leaves_the_tokens_spent_readable() -> None:
    """Reopening the Conversation adds up its tokens from the log."""
    subject, _, files = asked_to_list_etc()
    subject.answer("ses_1", "per_1", Answer.ONCE)
    subject.handle(Answered("ses_1", GPT, TOKENS, cost=0.0))
    assert HarnessLog(files, HOME / LOG_FILE).tokens_spent("ses_1") == 16


def test_a_card_left_open_when_its_answer_ends_answers_nothing() -> None:
    """The Engine has dropped the request; replying to it would only fail."""
    subject, engine, _ = asked_to_list_etc()
    subject.handle(Finished("ses_1"))
    assert subject.answer("ses_1", "per_1", Answer.ONCE) is None
    assert engine.replies == []


def test_denying_refuses_the_action_and_thoth_is_told() -> None:
    subject, engine, files = asked_to_list_etc()
    decision = subject.answer("ses_1", "per_1", Answer.DENY)
    assert engine.replies == [("ses_1", "per_1", Reply.REJECT, REFUSED)]
    assert decision == Refused("ses_1", "shell", ("ls /etc",), "call_1", DENIED)
    assert entries(files)[-1]["answer"] == "deny"


def test_a_typed_reply_refuses_the_action_and_reaches_thoth() -> None:
    subject, engine, files = asked_to_list_etc()
    decision = subject.answer(
        "ses_1", "per_1", Answer.DENY, reply="Look in /etc/osiris only"
    )
    assert engine.replies == [
        ("ses_1", "per_1", Reply.REJECT, "Look in /etc/osiris only")
    ]
    assert isinstance(decision, Refused)
    assert decision.reason == "You replied: Look in /etc/osiris only"
    assert entries(files)[-1]["reply"] == "Look in /etc/osiris only"


def test_always_allowing_leaves_the_engine_to_keep_allowing_it() -> None:
    """The Engine saves the rule for the Project, so the Harness keeps none and
    the Engine stops asking (ADR 0020)."""
    subject, engine, files = asked_to_list_etc()
    decision = subject.answer("ses_1", "per_1", Answer.ALWAYS)
    assert engine.replies == [("ses_1", "per_1", Reply.ALWAYS, "")]
    assert isinstance(decision, Allowed)
    assert entries(files)[-1]["answer"] == "always"
    again = subject.handle(ToolRequested("ses_1", "per_2", "shell", ("ls /usr",)))
    assert isinstance(again, Asking)


def test_a_form_the_person_answers_reaches_the_engine_and_is_logged() -> None:
    subject, engine, files = harness()
    subject.ask("make it look like lavender at dusk")
    subject.answer_form("ses_1", "frm_1", {"q0": "Deep dusk", "q1": ("Wallpaper",)})
    assert engine.forms_answered == [
        ("ses_1", "frm_1", {"q0": "Deep dusk", "q1": ("Wallpaper",)})
    ]
    entry = entries(files)[-1]
    assert (entry["kind"], entry["answers"]) == (
        "form-answered",
        {"q0": "Deep dusk", "q1": ["Wallpaper"]},
    )


def test_a_form_answer_the_engine_refuses_is_logged_and_says_why() -> None:
    """The form still waits at the Engine; the card must not be lost."""
    subject, engine, files = harness()
    subject.ask("make it look like lavender at dusk")
    engine.form_refused = HttpError(400, "Expected string array for form field: q1")
    why = subject.answer_form("ses_1", "frm_1", {"q1": "Clock"})
    assert why == "HTTP 400: Expected string array for form field: q1"
    entry = entries(files)[-1]
    assert (entry["kind"], entry["error"]) == ("form-answer-failed", why)


def test_a_card_waiting_in_one_conversation_holds_up_no_other() -> None:
    subject, engine, _ = asked_to_list_etc()
    subject.new_conversation()
    subject.ask("make it calm")
    subject.handle(ToolRequested("ses_2", "per_2", "read", ("Code/pomodoro/a.py",)))
    subject.answer("ses_2", "per_2", Answer.ONCE)
    assert engine.replies == [("ses_2", "per_2", Reply.ONCE, "")]


def test_a_message_sent_while_busy_waits_and_can_be_withdrawn() -> None:
    subject, engine, files = harness()
    subject.ask("count to sixty")
    waiting = subject.ask("stop at ten")
    assert waiting == "msg_2"
    subject.withdraw(waiting)
    assert engine.withdrawn == [("ses_1", "msg_2")]
    assert entries(files)[-1]["kind"] == "withdrawn"


def test_an_allowed_action_is_passed_on_with_what_it_touches() -> None:
    subject, _, _ = harness(allowed=[True])
    subject.ask("add a pause button")
    decision = subject.handle(
        ToolRequested("ses_1", "per_1", "edit", ("Code/pomodoro/main.py",))
    )
    assert isinstance(decision, Allowed)
    assert decision.resources == ("Code/pomodoro/main.py",)


def test_a_denial_tells_the_model_the_person_said_no() -> None:
    """Commands and files are no longer out of reach, only this one was
    refused, so the model should not try it another way unasked."""
    assert "said no" in REFUSED
    assert "cannot run commands" not in REFUSED


def test_every_tool_call_is_logged_even_one_that_never_asked() -> None:
    subject, _, files = harness()
    subject.ask("hello")
    subject.handle(ToolCalled("ses_1", "call_1", {"query": "x"}, executed=True))
    entry = entries(files)[-1]
    assert entry["kind"] == "tool"
    assert entry["input"] == {"query": "x"}
    assert entry["executed"] is True


def test_a_failure_is_logged_with_its_reason() -> None:
    subject, _, files = harness()
    subject.ask("hello")
    subject.handle(Failed("ses_1", "no account connected"))
    entry = entries(files)[-1]
    assert entry["kind"] == "failed"
    assert entry["message"] == "no account connected"


def test_streamed_text_is_passed_on_but_not_logged_piece_by_piece() -> None:
    subject, _, files = harness()
    subject.ask("hello")
    event = Text("ses_1", "hel")
    assert subject.handle(event) is event
    assert [entry["kind"] for entry in entries(files)] == ["sent"]


def test_stopping_interrupts_the_conversation_and_is_logged() -> None:
    subject, engine, files = harness()
    subject.ask("hello")
    subject.stop()
    assert engine.stopped == ["ses_1"]
    subject.handle(Stopped("ses_1"))
    assert [entry["kind"] for entry in entries(files)] == ["sent", "stopped"]


def test_stopping_before_anything_was_asked_does_nothing() -> None:
    subject, engine, _ = harness()
    subject.stop()
    assert engine.stopped == []


def test_another_programs_sessions_are_left_alone() -> None:
    """opencode's event stream carries every session on the service, including
    ones its own terminal app opened. The Harness must not answer or log them."""
    subject, engine, files = harness()
    subject.ask("hello")
    elsewhere = ToolRequested("ses_tui", "per_9", "shell", ("make",))
    assert subject.handle(elsewhere) is None
    subject.handle(Answered("ses_tui", GPT, TOKENS, cost=0.0))
    assert engine.replies == []
    assert [entry["kind"] for entry in entries(files)] == ["sent"]


def test_before_anything_is_asked_no_session_is_the_harnesss() -> None:
    subject, engine, files = harness()
    assert subject.handle(ToolRequested("ses_tui", "per_9", "shell", ())) is None
    assert engine.replies == []
    assert not files.exists(HOME / LOG_FILE)


def test_a_new_model_before_any_question_opens_the_session_on_it() -> None:
    subject, engine, _ = harness(model=None)
    subject.use_model(GPT)
    subject.ask("hello")
    assert engine.started == [GPT]
    assert engine.switched == []


def test_a_new_model_mid_conversation_switches_the_open_session() -> None:
    subject, engine, _ = harness(model=None)
    subject.ask("hello")
    subject.use_model(GPT)
    assert engine.switched == [("ses_1", GPT)]


@pytest.mark.parametrize(
    ("action", "resources"),
    [
        ("read", (".ssh/id_ed25519",)),
        ("read", ("Code/pomodoro/main.py",)),
        ("read", ("Code/pomodoro/../../.ssh/id_ed25519",)),
        ("edit", ("Code/pomodoro/main.py", ".bashrc")),
        ("external_directory", ("/etc/*",)),
        ("edit", ("Code/pomodoro-evil/main.py",)),
        ("bash", ("Code/pomodoro",)),
    ],
)
def test_files_are_asked_about_wherever_the_engine_asks(
    action: str, resources: tuple[str, ...]
) -> None:
    subject, engine, _ = harness()
    subject.ask("add a pause button")
    decision = subject.handle(ToolRequested("ses_1", "per_1", action, resources))
    assert isinstance(decision, Asking)
    assert engine.replies == []


def test_a_new_conversation_opens_a_new_session_on_its_first_question() -> None:
    subject, engine, _ = harness()
    subject.ask("hello")
    subject.new_conversation()
    subject.ask("something else")
    assert engine.started == [GPT, GPT]
    assert engine.sent == [("ses_1", "hello"), ("ses_2", "something else")]


@pytest.mark.parametrize(
    "end", [Finished("ses_1"), Stopped("ses_1"), Failed("ses_1", "no account")]
)
def test_after_a_new_conversation_an_ended_sessions_events_are_left_alone(
    end: Event,
) -> None:
    subject, _, _ = harness()
    subject.ask("hello")
    subject.handle(end)
    subject.new_conversation()
    assert subject.handle(Text("ses_1", "late text")) is None


def test_a_session_still_working_after_a_new_conversation_is_still_served() -> None:
    """Its permission requests must still be answered, or it would hang."""
    subject, engine, _ = harness(allowed=[True])
    subject.ask("make it calm")
    subject.new_conversation()
    decision = subject.handle(
        ToolRequested("ses_1", "per_1", "osiris_apply_theme", ("*",))
    )
    assert isinstance(decision, Allowed)
    assert engine.replies == [("ses_1", "per_1", Reply.ONCE, "")]


def test_moving_away_while_a_question_is_still_being_sent_keeps_it_on_its_session() -> (
    None
):
    """The drawer sends on a thread, and the person may start a new
    Conversation once the session is open but before the question is sent."""
    subject, engine, _ = harness()

    def renamed_then_moved_away(session: str, title: str) -> None:
        engine.renamed.append((session, title))
        subject.new_conversation()

    engine.rename = renamed_then_moved_away  # type: ignore[method-assign]
    subject.ask("hello")
    assert engine.sent == [("ses_1", "hello")]
    assert subject.running == {"ses_1"}


def test_the_first_question_names_the_session() -> None:
    subject, engine, _ = harness()
    subject.ask("Make me a calm theme\nfor working late")
    subject.ask("now warmer")
    assert engine.renamed == [("ses_1", "Make me a calm theme")]


def test_a_past_conversation_is_resumed_in_its_own_session() -> None:
    subject, engine, _ = harness()
    engine.past = [PastTurn("make a timer", "Made it.", GPT)]
    assert subject.resume("ses_9") == engine.past
    subject.ask("add a pause button")
    assert engine.started == []
    assert engine.sent == [("ses_9", "add a pause button")]
    assert subject.handle(Text("ses_9", "Done")) == Text("ses_9", "Done")


def test_the_harness_names_its_past_conversations() -> None:
    subject, _, _ = harness()
    assert subject.conversations() == [Past("ses_1", "hello", HOME, 1.0)]


def test_the_session_on_screen_is_known_once_something_is_asked() -> None:
    subject, _, _ = harness()
    assert subject.session is None
    subject.ask("hello")
    assert subject.session == "ses_1"


def test_the_sessions_still_working_are_known() -> None:
    subject, _, _ = harness()
    assert subject.running == frozenset()
    subject.ask("hello")
    subject.new_conversation()
    subject.ask("something else")
    assert subject.running == {"ses_1", "ses_2"}
    subject.handle(Finished("ses_1"))
    assert subject.running == {"ses_2"}


def test_reopening_a_session_still_working_makes_it_current_and_keeps_it_running() -> (
    None
):
    subject, engine, _ = harness()
    subject.ask("hello")
    subject.new_conversation()
    subject.resume("ses_1")
    assert subject.running == {"ses_1"}
    subject.stop()
    assert engine.stopped == ["ses_1"]


def test_a_conversation_with_no_project_takes_its_programs_project() -> None:
    subject, engine, _ = harness()
    subject.ask("build me a timer")
    subject.worked_on("ses_1", POMODORO)
    assert engine.moved == [("ses_1", POMODORO)]


def test_a_conversation_in_a_project_stays_there() -> None:
    subject, engine, _ = harness()
    subject.ask("build me a timer")
    subject.worked_on("ses_1", POMODORO)
    subject.worked_on("ses_1", HOME / "Code" / "notes")
    assert engine.moved == [("ses_1", POMODORO)]


def test_a_program_worked_on_off_screen_never_moves_the_conversation_on_screen() -> (
    None
):
    """The drawer hears that a session worked on a Program after it ends,
    when the person may have moved to another Conversation."""
    subject, engine, _ = harness()
    subject.ask("build me a timer")
    subject.new_conversation()
    subject.ask("something else")
    subject.worked_on("ses_1", POMODORO)
    assert engine.moved == []
    assert subject.directory == HOME


def test_a_past_conversation_can_be_moved_into_a_project() -> None:
    subject, engine, _ = harness()
    subject.move("ses_old", POMODORO)
    assert engine.moved == [("ses_old", POMODORO)]


def test_a_conversation_moved_into_a_project_keeps_osiris_tools() -> None:
    """The history's pass moves a Conversation while it may still be
    answering; the Engine keeps the tool server per folder (#218)."""
    subject, engine, _ = harness()
    subject.ask("build me a timer")
    subject.move("ses_1", POMODORO)
    assert ("osiris", POMODORO) in engine.attached


def test_moving_the_conversation_on_screen_moves_where_it_runs() -> None:
    """The history's pass may move it mid-answer (#221)."""
    subject, _, _ = harness()
    subject.ask("build me a timer")
    subject.move("ses_1", POMODORO)
    assert subject.directory == POMODORO


def test_moving_another_conversation_leaves_the_one_on_screen_where_it_is() -> None:
    subject, _, _ = harness()
    subject.ask("build me a timer")
    subject.move("ses_old", POMODORO)
    assert subject.directory == HOME


def test_the_tools_are_attached_in_a_folder_before_a_session_moves_there() -> None:
    """A running answer moves between steps; the step after must find them."""
    subject, engine, _ = harness()
    subject.ask("build me a timer")
    attached_then: list[bool] = []
    engine.move = lambda _s, folder: attached_then.append(  # type: ignore[method-assign]
        ("osiris", folder) in engine.attached
    )
    subject.move("ses_1", POMODORO)
    assert attached_then == [True]


def test_two_moves_into_one_folder_at_once_attach_the_tools_once() -> None:
    """At an answer's end the Harness's own move and the history's pass run
    on two threads; a second attach would stop the server mid-step."""
    import threading
    import time

    subject, engine, _ = harness()
    subject.ask("build me a timer")
    record = engine.attach_tools

    def slow(name: str, command: list[str], directory: Path) -> None:
        time.sleep(0.05)
        record(name, command, directory)

    engine.attach_tools = slow  # type: ignore[method-assign]
    moves = [
        threading.Thread(target=subject.move, args=("ses_1", POMODORO))
        for _ in range(2)
    ]
    for move in moves:
        move.start()
    for move in moves:
        move.join()
    assert engine.attached.count(("osiris", POMODORO)) == 1


def test_any_conversation_says_which_folder_it_runs_in() -> None:
    """Asked of the Engine, so one answered off screen is found too (#219)."""
    subject, _, _ = harness()
    assert subject.folder_of("ses_9") == POMODORO


def test_a_new_conversation_can_start_in_a_project() -> None:
    subject, engine, _ = harness()
    subject.new_conversation(POMODORO)
    subject.ask("add a pause button")
    assert engine.directories == [POMODORO]


def test_a_new_conversation_with_no_project_starts_at_home() -> None:
    subject, engine, _ = harness()
    subject.new_conversation(POMODORO)
    subject.new_conversation()
    subject.ask("hello")
    assert engine.directories == [HOME]


def test_archiving_keeps_a_conversation_out_of_the_way() -> None:
    subject, engine, _ = harness()
    subject.archive("ses_old")
    assert engine.archived == ["ses_old"]


def test_deleting_erases_a_conversation_from_the_engine_and_the_log() -> None:
    subject, engine, files = harness()
    subject.ask("hello")
    subject.new_conversation()
    subject.ask("something else")
    subject.delete("ses_1")
    assert engine.deleted == ["ses_1"]
    assert all(entry.get("session") != "ses_1" for entry in entries(files))
    assert any(entry.get("session") == "ses_2" for entry in entries(files))


def test_deleting_the_conversation_on_screen_starts_a_new_one() -> None:
    subject, engine, _ = harness()
    subject.ask("hello")
    subject.delete("ses_1")
    subject.ask("again")
    assert engine.sent[-1] == ("ses_2", "again")


def test_a_deleted_session_is_no_longer_running() -> None:
    subject, _, _ = harness()
    subject.ask("hello")
    subject.new_conversation()
    subject.ask("something else")
    subject.delete("ses_1")
    assert subject.running == {"ses_2"}


def test_the_tools_are_attached_where_the_session_runs_once_each() -> None:
    subject, engine, _ = harness()
    subject.ask("hello")
    subject.ask("again")
    subject.worked_on("ses_1", POMODORO)
    assert engine.attached == [("osiris", HOME), ("osiris", POMODORO)]


def with_both_servers() -> tuple[Harness, FakeEngine]:
    engine, files = FakeEngine(), FakeFileSystem()
    subject = Harness(
        engine,
        HarnessLog(files, HOME / LOG_FILE, clock=lambda: NOON),
        GPT,
        directory=HOME,
        tools=(("osiris", ["serve"]), ("osiris_harness", ["serve-own"])),
    )
    return subject, engine


def test_every_tool_server_is_attached_where_the_session_runs() -> None:
    """The Osiris tools and the Harness's own tools run side by side."""
    subject, engine = with_both_servers()
    subject.ask("hello")
    assert engine.attached == [("osiris", HOME), ("osiris_harness", HOME)]


def test_only_the_server_the_engine_forgot_is_attached_again() -> None:
    """Attaching one still running would stop it under a tool call."""
    subject, engine = with_both_servers()
    subject.ask("hello")
    engine.attached.remove(("osiris_harness", HOME))
    subject.ask("again")
    assert engine.attached == [("osiris", HOME), ("osiris_harness", HOME)]


def test_restarting_attaches_every_server_again() -> None:
    """Turning auto mode on or off restarts them, so the Harness's own tools
    tell the model what it may now run."""
    subject, engine = with_both_servers()
    subject.ask("hello")
    subject.restart_tools()
    assert engine.attached == [("osiris", HOME), ("osiris_harness", HOME)] * 2


def test_a_question_after_the_engine_forgot_the_tools_attaches_them_again() -> None:
    """The Engine unloads a folder left idle and forgets what was attached
    there; a running server is left alone, so no tool call is cut off."""
    subject, engine, _ = harness()
    subject.ask("hello")
    engine.unloaded.add(HOME)
    subject.ask("an hour later")
    subject.ask("and again")
    assert engine.attached == [("osiris", HOME), ("osiris", HOME)]


def test_a_resumed_conversation_runs_in_its_own_folder() -> None:
    subject, engine, _ = harness()
    subject.resume("ses_9")
    assert engine.attached == [("osiris", POMODORO)]
    assert subject.directory == POMODORO


def test_a_reply_the_engine_cannot_take_is_logged_and_the_conversation_goes_on() -> (
    None
):
    from osiris.platform import HttpError

    subject, engine, files = harness(allowed=[True])
    subject.ask("hello")

    def broken(*_args: object, **_kwargs: object) -> None:
        raise HttpError(500, "busy")

    engine.reply = broken  # type: ignore[method-assign]
    decision = subject.handle(
        ToolRequested("ses_1", "per_1", "osiris_apply_theme", ("*",))
    )
    assert isinstance(decision, Allowed)
    assert "reply-failed" in [entry["kind"] for entry in entries(files)]


def test_a_refusal_names_the_ai_as_the_person_knows_it() -> None:
    """The model passes a refusal on in its own words; "the Harness" is only
    the project's word for it."""
    assert "Harness" not in REFUSED
    assert "Osiris" in REFUSED


def test_once_auto_mode_is_on_nothing_waits() -> None:
    allowed = [False]
    subject, engine, _ = harness(allowed=allowed)
    subject.ask("what is in /etc")
    asked = subject.handle(ToolRequested("ses_1", "per_1", "bash", ("ls /etc",)))
    allowed[0] = True
    decision = subject.handle(ToolRequested("ses_1", "per_2", "bash", ("ls /etc",)))
    assert isinstance(asked, Asking)
    assert engine.replies == [("ses_1", "per_2", Reply.ONCE, "")]
    assert decision == Allowed("ses_1", "bash", ("ls /etc",))


def test_turning_auto_mode_on_allows_what_already_waits_on_a_card() -> None:
    """It is turned on when the cards pile up (review of #241)."""
    allowed = [False]
    subject, engine, _ = harness(allowed=allowed)
    subject.ask("what is in /etc")
    subject.handle(ToolRequested("ses_1", "per_1", "bash", ("ls /etc",), "c1"))
    subject.handle(ToolRequested("ses_1", "per_2", "bash", ("ls /usr",), "c2"))
    allowed[0] = True
    decisions = subject.allow_waiting()
    assert engine.replies == [
        ("ses_1", "per_1", Reply.ONCE, ""),
        ("ses_1", "per_2", Reply.ONCE, ""),
    ]
    assert decisions == [
        Allowed("ses_1", "bash", ("ls /etc",), "c1"),
        Allowed("ses_1", "bash", ("ls /usr",), "c2"),
    ]
    assert subject.allow_waiting() == []


def test_what_auto_mode_allows_is_logged_as_auto_mode() -> None:
    """So the log shows the person did not answer it themselves."""
    subject, _, files = harness(allowed=[True])
    subject.ask("what is in /etc")
    subject.handle(ToolRequested("ses_1", "per_1", "shell", ("ls /etc",)))
    entry = entries(files)[-1]
    assert (entry["kind"], entry["by"]) == ("allowed", "auto mode")


def test_restarting_the_tools_attaches_them_again_where_they_run() -> None:
    """Each tool server reads what it may tell the model when it starts."""
    subject, engine, _ = harness()
    subject.ask("hello")
    subject.restart_tools()
    subject.new_conversation(POMODORO)
    subject.ask("add a pause button")
    assert engine.attached == [("osiris", HOME), ("osiris", HOME), ("osiris", POMODORO)]


def in_auto_mode() -> tuple[Harness, FakeEngine, FakeFileSystem]:
    return harness(allowed=[True])


def test_an_admin_request_belongs_to_the_session_whose_last_command_ran_sudo() -> None:
    subject, _, _ = in_auto_mode()
    subject.ask("install cowsay")
    subject.handle(ToolRequested("ses_1", "per_1", "shell", ("sudo pacman -S cowsay",)))
    assert subject.running_sudo() == "ses_1"


def test_a_sudo_command_the_engines_rules_allowed_still_finds_its_session() -> None:
    """Such a command never asks, so the Harness knows it only as a tool call."""
    subject, _, _ = harness()
    subject.ask("install cowsay")
    subject.handle(
        ToolCalled("ses_1", "call_1", {"command": "sudo pacman -S cowsay"}, False)
    )
    assert subject.running_sudo() == "ses_1"


def test_a_session_whose_last_command_did_not_run_sudo_has_no_admin_request() -> None:
    subject, _, _ = in_auto_mode()
    subject.ask("install cowsay")
    subject.handle(ToolRequested("ses_1", "per_1", "bash", ("sudo pacman -S cowsay",)))
    subject.handle(ToolRequested("ses_1", "per_2", "bash", ("pseudocode --help",)))
    assert subject.running_sudo() is None


def test_a_refused_sudo_is_no_sessions_admin_request() -> None:
    subject, _, _ = harness()
    subject.ask("install cowsay")
    subject.handle(ToolRequested("ses_1", "per_1", "bash", ("sudo pacman -S cowsay",)))
    assert subject.running_sudo() is None


def test_a_session_that_has_finished_has_no_admin_request() -> None:
    subject, _, _ = in_auto_mode()
    subject.ask("install cowsay")
    subject.handle(ToolRequested("ses_1", "per_1", "bash", ("sudo pacman -S cowsay",)))
    subject.handle(Finished("ses_1"))
    assert subject.running_sudo() is None


def test_of_two_sessions_running_sudo_the_latest_to_start_it_asks() -> None:
    subject, _, _ = in_auto_mode()
    subject.ask("install cowsay")
    subject.new_conversation()
    subject.ask("restart sshd")
    subject.handle(ToolRequested("ses_2", "per_1", "bash", ("sudo systemctl stop x",)))
    subject.handle(ToolRequested("ses_1", "per_2", "bash", ("sudo pacman -S cowsay",)))
    assert subject.running_sudo() == "ses_1"


def test_an_admin_password_answer_is_logged_without_the_password() -> None:
    subject, _, files = in_auto_mode()
    subject.ask("install cowsay")
    subject.admin_answered("ses_1", Request(("pacman", "-S", "cowsay")), approved=True)
    assert entries(files)[-1] == {
        "time": NOON.isoformat(),
        "kind": "admin",
        "session": "ses_1",
        "command": ["pacman", "-S", "cowsay"],
        "user": "root",
        "approved": True,
    }


def test_a_sudo_command_is_known_before_the_engine_is_told_to_run_it() -> None:
    """The helper can ask as soon as the command starts, which is as soon as
    the Engine has the reply."""
    subject, engine, _ = in_auto_mode()
    subject.ask("install cowsay")
    seen: list[str | None] = []
    engine.reply = lambda *_args, **_kwargs: seen.append(subject.running_sudo())  # type: ignore[method-assign]
    subject.handle(ToolRequested("ses_1", "per_1", "shell", ("sudo pacman -S cowsay",)))
    assert seen == ["ses_1"]


def test_going_back_keeps_the_engines_revert_and_is_logged() -> None:

    subject, engine, files = harness()
    subject.ask("make y.txt")
    subject.handle(Finished("ses_1"))
    change = FileChange("y.txt", "deleted", 0, 1, "-y\n")
    engine.revert_gives = Revert((change,), restorable=True)
    assert subject.go_back("ses_1", "msg_1") == Revert((change,), restorable=True)
    assert engine.reverted == [("ses_1", "msg_1")]
    assert engine.reverts_kept == ["ses_1"]
    entry = entries(files)[-1]
    assert (entry["kind"], entry["message"], entry["files"]) == (
        "went-back",
        "msg_1",
        ["y.txt"],
    )


def test_where_the_files_cannot_be_restored_nothing_goes_back() -> None:
    """Rather than the Conversation going back while its files stay changed."""
    subject, engine, files = harness()
    subject.ask("make y.txt")
    subject.handle(Finished("ses_1"))
    engine.revert_gives = Revert((), restorable=False)
    assert subject.go_back("ses_1", "msg_1").restorable is False
    assert engine.reverts_kept == []
    assert engine.reverts_cancelled == ["ses_1"]
    assert entries(files)[-1]["kind"] == "could-not-go-back"


def test_a_conversation_still_answering_does_not_go_back() -> None:
    """The Engine refuses a revert while the session runs (opencode 2.2.4)."""
    subject, engine, _ = harness()
    subject.ask("make y.txt")
    assert subject.go_back("ses_1", "msg_1") is None
    assert engine.reverted == []


def test_going_back_logs_how_many_questions_it_dropped() -> None:
    subject, _, files = harness()
    subject.ask("make y.txt")
    subject.handle(Finished("ses_1"))
    subject.go_back("ses_1", "msg_1", questions=3)
    assert entries(files)[-1]["questions"] == 3


def test_a_session_the_engine_says_is_busy_does_not_go_back() -> None:
    """One the Harness did not start may still be answering (opencode 2.2.4
    answers 409 then); it is told as still answering, not as a failure."""
    from osiris.platform import HttpError

    subject, engine, _ = harness()
    subject.resume("ses_9")

    def busy(*_args: object) -> Revert:
        raise HttpError(409, "Session is busy")

    engine.revert = busy  # type: ignore[method-assign]
    assert subject.go_back("ses_9", "msg_1") is None


def test_sending_now_steers_the_message_in_and_cuts_in() -> None:
    subject, engine, files = harness()
    subject.ask("count to sixty")
    message = subject.send_now("stop, count to ten")
    assert message == "msg_2"
    assert engine.sent[-1] == ("ses_1", "stop, count to ten")
    assert engine.cut == ["ses_1"]
    assert [e["kind"] for e in entries(files)[-2:]] == ["sent", "cut-in"]


def test_the_stop_cutting_in_causes_leaves_the_session_working() -> None:
    """The Engine resumes it at once with the message; its events must still
    reach it, even off screen."""
    subject, _, _ = harness()
    subject.ask("count to sixty")
    subject.send_now("stop, count to ten")
    subject.handle(Stopped("ses_1"))
    assert subject.running == {"ses_1"}
    subject.handle(Stopped("ses_1"))
    assert subject.running == frozenset()


def test_an_answer_that_ends_before_the_cut_in_lands_takes_no_later_stop() -> None:
    """The answer finished on its own as the person cut in: the next stop the
    person makes must still end the session."""
    subject, _, _ = harness()
    subject.ask("count to sixty")
    subject.send_now("stop, count to ten")
    subject.handle(Finished("ses_1"))
    subject.ask("count to five")
    subject.handle(Stopped("ses_1"))
    assert subject.running == frozenset()


def test_sending_now_with_nothing_running_does_not_cut_in() -> None:
    """There is no step to stop, and no stop would come to resume through."""
    subject, engine, _ = harness()
    subject.ask("count to sixty")
    subject.handle(Finished("ses_1"))
    subject.send_now("and to ten")
    assert engine.cut == []
