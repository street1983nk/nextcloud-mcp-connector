"""Registration of the contacts tools. The logic lives in :mod:`mcp_connector.tools.contacts`.

contacts_search: one sentence, two parameters. The description says "name or email
address" because that is exactly what the server side filter matches: a model that searches
for a phone number here would get an empty answer and no explanation.

contacts_create writes one new card. Its limits (lengths, counts, control characters) stay
in the tool layer and out of the schema, so a model gets a ToolError with a hint instead of a
pydantic error, and tools/list stays small.
"""

from typing import Annotated

from mcp.server.mcpserver import Context
from pydantic import Field

from .. import deps
from ..tools import contacts as contacts_tools
from . import CREATE_ONLY, READ_ONLY, compact, graceful, mcp


@mcp.tool(annotations=READ_ONLY, structured_output=False)
@graceful
async def contacts_search(
    query: Annotated[str, Field(description="Part of a name or of a mail address, e.g. meier")],
    limit: Annotated[
        int, Field(ge=1, le=contacts_tools.MAX_LIMIT, description="Maximum number of contacts")
    ] = contacts_tools.DEFAULT_LIMIT,
    ctx: Context | None = None,
) -> str:
    """Search the user's contacts by name or email address."""
    clients = deps.resolve_clients(ctx)
    return compact(await contacts_tools.search(clients, query=query, limit=limit))


@mcp.tool(annotations=CREATE_ONLY, structured_output=False)
@graceful
async def contacts_create(
    full_name: Annotated[str, Field(description="Full name of the person, e.g. Jana Meier")],
    emails: Annotated[list[str] | None, Field(description="Mail addresses")] = None,
    phones: Annotated[list[str] | None, Field(description="Phone numbers")] = None,
    organization: Annotated[str | None, Field(description="Company or organisation")] = None,
    addressbook: Annotated[
        str | None,
        Field(
            description="Address book name as contacts_search reports it; default: contacts, "
            "else your one private book"
        ),
    ] = None,
    ctx: Context | None = None,
) -> str:
    """Create a new contact in an address book; returns the card the server stored."""
    clients = deps.resolve_clients(ctx)
    return compact(
        await contacts_tools.create(
            clients,
            full_name=full_name,
            emails=emails,
            phones=phones,
            organization=organization,
            addressbook=addressbook,
        )
    )
