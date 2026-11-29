"""A tool server that knows, during each call, which Engine session made it.

One server serves every Conversation in a Project, so a call says its session
in the request's meta. Both the Osiris tools and the Harness's own tools log
by it, and give the model their known failures through explained_by.
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from contextvars import ContextVar
from typing import Any, Protocol

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, InputRequiredResult, ToolAnnotations

#: The Action tiers, as the model sees them on each tool.
LOOK = ToolAnnotations(read_only_hint=True)
UNDOABLE = ToolAnnotations(read_only_hint=False, destructive_hint=False)

#: Where the Engine names, on each tool call, the session it makes it for.
SESSION_META = "ai.opencode/sessionID"

_asking: ContextVar[str | None] = ContextVar("asking", default=None)


def _session_of(context: Context | None) -> str | None:
    try:
        meta = context.request_context.meta if context is not None else None
    except ValueError:  # called outside a request, as the tests do
        return None
    session = meta.get(SESSION_META) if meta else None
    return session if isinstance(session, str) else None


class Log(Protocol):
    def write(self, kind: str, **fields: object) -> None: ...


class SessionTools(MCPServer):
    """Keeps, for the length of each call, the session that made it, and logs
    each call as it starts. Only warnings reach the Engine's output."""

    def __init__(self, name: str, log: Log, instructions: str) -> None:
        super().__init__(name, instructions=instructions, log_level="WARNING")
        self.logged = Logged(log)

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any],
        context: Context | None = None,
    ) -> CallToolResult | InputRequiredResult:
        token = _asking.set(_session_of(context))
        try:
            # Said here, by the server that runs it, so the Harness shows every
            # call however the model's code reached it.
            self.logged.write("ran", tool=f"{self.name}_{name}")
            return await super().call_tool(name, arguments, context)
        finally:
            _asking.reset(token)


class Logged:
    """A log, each entry naming the session whose call wrote it."""

    def __init__(self, log: Log) -> None:
        self._log = log

    def write(self, kind: str, **fields: object) -> None:
        session = _asking.get()
        self._log.write(kind, **({"session": session} if session else {}), **fields)


def explained_by[**P, R](
    errors: tuple[type[Exception], ...], tool: Callable[P, R]
) -> Callable[P, R]:
    """``tool``, giving the model any of ``errors`` with its reason; the SDK
    withholds the reason of any exception that is not a ToolError."""

    @functools.wraps(tool)
    def call(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return tool(*args, **kwargs)
        except errors as error:
            raise ToolError(str(error)) from error

    return call
