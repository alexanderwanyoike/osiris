"""The Harness's own tools: what its model may do that the Harness offers, not
Osiris. It speaks MCP over stdio beside the Osiris tools."""

from __future__ import annotations

from collections.abc import Callable

from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from osiris.apps.picture_tools import TOLD, add_picture_tools
from osiris.apps.session_tools import SessionTools
from osiris.harness.connectors import HARNESS_TOOLS
from osiris.harness.log import HarnessLog
from osiris.harness.media.pictures import Pictures
from osiris.harness.proposals import plain
from osiris.themes.store import ThemeStore

#: What the model may touch beyond its tools, by the person's choice
#: (osiris.harness.trust).
REACH = {
    False: "A command, or a change outside a Program's folder, asks the person "
    "first, who may say no; ask only for what the request needs.",
    True: "The person has turned on auto mode: commands and changes run without "
    "asking unless their rules forbid them, though a Program's code still belongs "
    "in its own folder.",
}


def server(
    log: HarnessLog,
    *,
    skill_taken: Callable[[str], bool] = lambda _name: False,
    auto_mode: bool = False,
    store: ThemeStore | None = None,
    pictures: Pictures | None = None,
) -> SessionTools:
    """The picture tools are offered only where pictures can be made."""
    painting = store is not None and pictures is not None
    told = f"{TOLD}\n\n{REACH[auto_mode]}" if painting else REACH[auto_mode]
    tools = SessionTools(HARNESS_TOOLS, log, told)
    logged = tools.logged
    if store is not None and pictures is not None:
        add_picture_tools(tools, store, pictures, logged)

    # A look, because it changes nothing until the person keeps the skill.
    @tools.tool(annotations=ToolAnnotations(read_only_hint=True))
    def propose_skill(name: str, description: str, body: str) -> str:
        """Propose a skill: how to do a kind of task again, worked out while
        doing it. The person reads it in full and keeps it or not; nothing is
        written until they keep it. Propose one only after a long or hard
        task whose way of working is worth keeping, and say so in a line.

        name: its id, lower-case words joined by hyphens: "tidy-imports".
        description: one line saying when to use it.
        body: the skill itself, in Markdown: the steps, checks and pitfalls.
        """
        if not plain(name):
            raise ToolError(
                f"{name!r} cannot name a skill: use lower-case words joined by "
                "hyphens, such as tidy-imports."
            )
        if skill_taken(name):
            raise ToolError(
                f"There is already a skill called {name}; propose it under another "
                "name."
            )
        logged.write("proposed-skill", name=name, description=description, body=body)
        return (
            f"Proposed the {name} skill. The person will read it and keep it or "
            "not; do not write it yourself."
        )

    return tools
