"""A tool server that knows, during each call, which Engine session made it.

One server serves every Conversation in a Project, so a call says its session
in the request's meta. Both the Osiris tools and the Harness's own tools log
by it.
"""

from __future__ import annotations

from collections.abc import Callable
from contextvars import ContextVar
from typing import Any, Protocol

from mcp.server.mcpserver import Context, MCPServer
from mcp.types import CallToolResult, InputRequiredResult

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


class SessionTools(MCPServer):
    """Keeps, for the length of each call, the session that made it."""

    #: Told each tool's name as its call starts; set once the log is known.
    on_call: Callable[[str], None] | None = None

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any],
        context: Context | None = None,
    ) -> CallToolResult | InputRequiredResult:
        token = _asking.set(_session_of(context))
        try:
            if self.on_call is not None:
                self.on_call(name)
            return await super().call_tool(name, arguments, context)
        finally:
            _asking.reset(token)


class Log(Protocol):
    def write(self, kind: str, **fields: object) -> None: ...


class Logged:
    """A log, each entry naming the session whose call wrote it."""

    def __init__(self, log: Log) -> None:
        self._log = log

    def write(self, kind: str, **fields: object) -> None:
        session = _asking.get()
        self._log.write(kind, **({"session": session} if session else {}), **fields)
