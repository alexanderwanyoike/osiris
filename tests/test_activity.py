"""Each step of an answer in plain words, as the drawer shows it."""

from __future__ import annotations

import pytest

from osiris.harness.activity import Step, elapsed, summary


@pytest.mark.parametrize(
    ("action", "resources", "doing"),
    [
        ("read", ("main.py",), "Reading main.py"),
        ("edit", ("pomodoro/main.py",), "Editing pomodoro/main.py"),
        ("list", ("pomodoro",), "Listing pomodoro"),
    ],
)
def test_a_file_step_says_what_it_is_doing_to_which_file(
    action: str, resources: tuple[str, ...], doing: str
) -> None:
    assert Step(action, resources).doing == doing


@pytest.mark.parametrize(
    ("action", "resources", "record"),
    [
        ("read", ("main.py",), "Read main.py"),
        ("edit", ("pomodoro/main.py",), "Edited pomodoro/main.py"),
        ("list", ("pomodoro",), "Listed pomodoro"),
    ],
)
def test_a_finished_step_is_recorded_in_the_past_tense(
    action: str, resources: tuple[str, ...], record: str
) -> None:
    assert Step(action, resources).record == record


@pytest.mark.parametrize(
    ("path", "shown"),
    [
        ("/home/tester/Code/pomodoro/main.py", "pomodoro/main.py"),
        ("Code/pomodoro/src/timer.py", "src/timer.py"),
        ("/home/tester/Code/pomodoro/*", "Code/pomodoro"),
    ],
)
def test_a_long_path_is_shown_by_its_last_two_parts(path: str, shown: str) -> None:
    assert Step("read", (path,)).doing == f"Reading {shown}"


def test_a_step_on_several_files_names_the_first_and_counts_the_rest() -> None:
    step = Step("edit", ("pomodoro/main.py", "pomodoro/timer.py", "README.md"))
    assert step.doing == "Editing pomodoro/main.py and 2 more"


@pytest.mark.parametrize(
    ("tool", "doing", "record"),
    [
        ("list_themes", "Looking at the themes", "Looked at the themes"),
        ("create_theme", "Making a theme", "Made a theme"),
        ("apply_theme", "Applying a theme", "Applied a theme"),
        ("list_programs", "Looking at your programs", "Looked at your programs"),
        ("create_program", "Making a program", "Made a program"),
        ("commit_program", "Saving a change", "Saved a change"),
        ("check_program", "Checking the program", "Checked the program"),
        ("make_wallpaper", "Making a wallpaper", "Made a wallpaper"),
    ],
)
def test_an_osiris_tool_is_named_by_what_it_does(
    tool: str, doing: str, record: str
) -> None:
    step = Step(f"osiris_{tool}", ("*",))
    assert (step.doing, step.record) == (doing, record)


@pytest.mark.parametrize(
    "action",
    [
        "osiris_harness_make_picture_theme",
        # A Conversation from before the picture tools moved.
        "osiris_make_picture_theme",
    ],
)
def test_a_picture_theme_is_named_by_what_it_does(action: str) -> None:
    step = Step(action, ("*",))
    assert (step.doing, step.record) == (
        "Making a theme from a picture",
        "Made a theme from a picture",
    )


@pytest.mark.parametrize("action", ["bash", "shell"])
def test_a_command_is_named_as_written(action: str) -> None:
    step = Step(action, ("ls /etc",))
    assert (step.doing, step.record) == ("Running ls /etc", "Ran ls /etc")


def test_a_long_command_is_cut_at_a_word_and_marked_as_cut() -> None:
    step = Step("bash", ("find /home/tester/Code -name '*.py' -newer main.py",))
    assert step.doing == "Running find /home/tester/Code -name '*.py'…"


@pytest.mark.parametrize(
    ("action", "pattern", "doing", "record"),
    [
        ("glob", "**/*.py", "Finding **/*.py", "Found **/*.py"),
        ("grep", "def main", "Searching for def main", "Searched for def main"),
    ],
)
def test_a_search_is_named_by_its_pattern(
    action: str, pattern: str, doing: str, record: str
) -> None:
    step = Step(action, (pattern,))
    assert (step.doing, step.record) == (doing, record)


def test_a_page_fetched_is_named_by_its_site() -> None:
    step = Step("webfetch", ("https://docs.gtk.org/gtk4/class.Label.html",))
    assert (step.doing, step.record) == (
        "Fetching docs.gtk.org",
        "Fetched docs.gtk.org",
    )


def test_a_web_search_is_named_by_its_query() -> None:
    step = Step("websearch", ("gtk4 css animation",))
    assert step.doing == "Searching the web for gtk4 css animation"


def test_a_subagent_is_named_as_the_helper_asked() -> None:
    step = Step("subagent", ("reviewer",))
    assert (step.doing, step.record) == (
        "Asking the reviewer",
        "Asked the reviewer",
    )


def test_a_folder_outside_the_project_is_named_by_its_last_two_parts() -> None:
    step = Step("external_directory", ("/home/tester/Code/pomodoro/*",))
    assert (step.doing, step.record) == (
        "Looking in Code/pomodoro",
        "Looked in Code/pomodoro",
    )


@pytest.mark.parametrize(
    ("action", "doing", "record"),
    [
        ("todowrite", "Using todowrite", "Used todowrite"),
        ("doom_loop", "Using doom loop", "Used doom loop"),
        ("osiris_delete_theme", "Using delete theme", "Used delete theme"),
        ("osiris_harness_propose_skill", "Using propose skill", "Used propose skill"),
    ],
)
def test_an_action_osiris_has_no_words_for_is_named_by_its_own(
    action: str, doing: str, record: str
) -> None:
    step = Step(action, ("*",))
    assert (step.doing, step.record) == (doing, record)


@pytest.mark.parametrize(
    ("action", "doing"),
    [
        ("read", "Reading a file"),
        ("external_directory", "Looking in a folder"),
        ("bash", "Running a command"),
        ("grep", "Searching for something"),
    ],
)
def test_a_step_that_names_nothing_still_reads_as_a_sentence(
    action: str, doing: str
) -> None:
    assert Step(action, ()).doing == doing


@pytest.mark.parametrize(
    ("action", "resources", "record"),
    [
        ("bash", ("ls /etc",), "Not allowed to run ls /etc"),
        ("edit", (".bashrc",), "Not allowed to edit .bashrc"),
        ("osiris_delete_theme", ("*",), "Not allowed to use delete theme"),
    ],
)
def test_a_refused_step_is_recorded_as_not_allowed(
    action: str, resources: tuple[str, ...], record: str
) -> None:
    assert Step(action, resources, allowed=False).record == record


@pytest.mark.parametrize(("count", "said"), [(1, "Used 1 tool"), (4, "Used 4 tools")])
def test_the_steps_of_an_answer_are_summed_up_as_tools_used(
    count: int, said: str
) -> None:
    assert summary([Step("read", ("main.py",))] * count) == said


@pytest.mark.parametrize(
    ("seconds", "said"),
    [(0.4, "0s"), (14.9, "14s"), (59, "59s"), (60, "1m 00s"), (65, "1m 05s")],
)
def test_time_spent_is_said_in_seconds_then_minutes(seconds: float, said: str) -> None:
    assert elapsed(seconds) == said


@pytest.mark.parametrize(
    ("action", "question"),
    [
        ("shell", "Run a command?"),
        ("read", "Read a file?"),
        ("osiris_apply_theme", "Apply a theme?"),
    ],
)
def test_a_held_step_is_asked_about_in_plain_words(action: str, question: str) -> None:
    assert Step(action, ("x",)).question == question
