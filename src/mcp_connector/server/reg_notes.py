"""Registration of the notes tools. The logic lives in :mod:`mcp_connector.tools.notes`.

Search, read and create are listed unconditionally. ``tools/list`` stays static even on an
instance without the Notes app, because a credential dependent listing is not cacheable,
breaks the token budget measurement and surprises clients that persist tool lists. The honest
answer to a missing app is the sentence the tool returns, not a hidden tool (SRV-04).

``notes_update`` registers only behind ``NC_MCP_NOTES_UPDATE`` (issue 58). That switch is the
administrator's and is read once at start, so the listing of a running server stays static.
"""

from typing import Annotated

from mcp.server.mcpserver import Context
from pydantic import Field

from .. import config, deps
from ..tools import notes as notes_tools
from . import CREATE_ONLY, READ_ONLY, UPDATE_EXISTING, compact, graceful, mcp


@mcp.tool(annotations=READ_ONLY, structured_output=False)
@graceful
async def notes_search(
    query: Annotated[str, Field(description="Words to look for in note titles and contents")],
    limit: Annotated[int, Field(ge=1, le=100, description="Maximum number of hits")] = 25,
    ctx: Context | None = None,
) -> str:
    """Search the user's Nextcloud notes by title and content."""
    clients = deps.resolve_clients(ctx)
    return compact(await notes_tools.search(clients, query=query, limit=limit))


@mcp.tool(annotations=READ_ONLY, structured_output=False)
@graceful
async def notes_read(
    note_id: Annotated[str, Field(description="Note id from notes_search, e.g. note:12")],
    ctx: Context | None = None,
) -> str:
    """Read one note including its full content."""
    clients = deps.resolve_clients(ctx)
    return compact(await notes_tools.read(clients, note_id=note_id))


@mcp.tool(annotations=CREATE_ONLY, structured_output=False)
@graceful
async def notes_create(
    title: Annotated[str, Field(description="Title of the new note")],
    content: Annotated[str, Field(description="Note text, Markdown is supported")],
    category: Annotated[str | None, Field(description="Optional category folder")] = None,
    ctx: Context | None = None,
) -> str:
    """Create a new note; the returned title is the one the server stored."""
    clients = deps.resolve_clients(ctx)
    return compact(
        await notes_tools.create(clients, title=title, content=content, category=category)
    )


if config.notes_update_enabled():

    @mcp.tool(annotations=UPDATE_EXISTING, structured_output=False)
    @graceful
    async def notes_update(
        note_id: Annotated[str, Field(description="Note id, e.g. note:12")],
        content: Annotated[str, Field(description="Complete new text of the note")],
        etag: Annotated[str, Field(description="ETag returned by notes_read")],
        ctx: Context | None = None,
    ) -> str:
        """Replace the whole text of one existing note, not a part of it.
        Title, category and location stay unchanged.
        Errors if the note changed since it was read; read it again and decide."""
        clients = deps.resolve_clients(ctx)
        return compact(
            await notes_tools.update(clients, note_id=note_id, content=content, etag=etag)
        )
