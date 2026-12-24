"""Registration of the file tools. The logic lives in :mod:`mcp_connector.tools.files`.

No tool takes a user name: the identity comes from the auth channel through
``deps.resolve_clients`` only (threat T-01-12, confused deputy).
"""

import base64
from typing import Annotated, NotRequired, TypedDict
from urllib.parse import quote

from mcp.server.mcpserver import Context
from mcp.types import BlobResourceContents, EmbeddedResource, TextContent
from pydantic import Field, WithJsonSchema

from .. import config, deps
from ..errors import ToolError
from ..tools import files as files_tools
from . import CREATE_IDEMPOTENT, CREATE_ONLY, READ_ONLY, UPDATE_EXISTING, compact, graceful, mcp


class _OpenAIFile(TypedDict):
    download_url: str
    file_id: str
    mime_type: NotRequired[str]
    file_name: NotRequired[str]


# Keep the ChatGPT file schema literal and compact. OpenAI's scanner requires all four
# properties, with only download_url and file_id required. WithJsonSchema also avoids the
# titles/defaults Pydantic would add to a nested model, which keeps tools/list under the
# connector's deliberately strict 18 kB budget.
OpenAIFile = Annotated[
    _OpenAIFile | None,
    WithJsonSchema(
        {
            "type": "object",
            "properties": {
                "download_url": {"type": "string"},
                "file_id": {"type": "string"},
                "mime_type": {"type": "string"},
                "file_name": {"type": "string"},
            },
            "required": ["download_url", "file_id"],
            "additionalProperties": False,
        }
    ),
]


@mcp.tool(annotations=READ_ONLY, structured_output=False)
@graceful
async def files_search(
    query: Annotated[str, Field(description="Part of a file or folder name, e.g. budget")],
    folder: Annotated[str, Field(description="Folder to search in, e.g. /Docs")] = "/",
    limit: Annotated[
        int, Field(ge=1, le=files_tools.MAX_SEARCH_LIMIT, description="Maximum number of hits")
    ] = files_tools.DEFAULT_SEARCH_LIMIT,
    cursor: Annotated[str, Field(description="'next' value of the previous answer")] = "",
    ctx: Context | None = None,
) -> str:
    """Search files and folders by name (matches names, not file contents)."""
    clients = deps.resolve_clients(ctx)
    return compact(
        await files_tools.search(
            clients, query=query, folder=folder, limit=limit, cursor=cursor or None
        )
    )


@mcp.tool(annotations=READ_ONLY, structured_output=False)
@graceful
async def files_list(
    path: Annotated[str, Field(description="Folder path, e.g. /Docs")] = "/",
    limit: Annotated[
        int, Field(ge=1, le=files_tools.MAX_LIST_LIMIT, description="Maximum number of entries")
    ] = files_tools.DEFAULT_LIST_LIMIT,
    cursor: Annotated[str, Field(description="'next' value of the previous answer")] = "",
    ctx: Context | None = None,
) -> str:
    """List the direct children of a folder."""
    clients = deps.resolve_clients(ctx)
    return compact(
        await files_tools.list_dir(clients, path=path, limit=limit, cursor=cursor or None)
    )


@mcp.tool(annotations=READ_ONLY, structured_output=False)
@graceful
async def files_read(
    path: Annotated[str, Field(description="Path inside the user's files, e.g. /Docs/notes.md")],
    offset: Annotated[int, Field(ge=0, description="Byte offset for a continued read")] = 0,
    ctx: Context | None = None,
) -> str:
    """Read a text file from Nextcloud; large files come back truncated with a next offset."""
    clients = deps.resolve_clients(ctx)
    return compact(await files_tools.read(clients, path=path, offset=offset))


@mcp.tool(annotations=READ_ONLY, structured_output=False)
@graceful
async def files_read_as_markdown(
    path: Annotated[str, Field(description="Path of the document, e.g. /Docs/policy.docx")],
    offset: Annotated[int, Field(ge=0, description="Character offset for a continued read")] = 0,
    ctx: Context | None = None,
) -> str:
    """Read a DOCX, XLSX, PPTX or PDF file as Markdown, truncated with a next offset when long."""
    clients = deps.resolve_clients(ctx)
    return compact(await files_tools.read_as_markdown(clients, path=path, offset=offset))


@mcp.tool(annotations=READ_ONLY, structured_output=False)
@graceful
async def files_download(
    path: Annotated[str, Field(description="Path of the file to download, e.g. /Docs/scan.pdf")],
    offset: Annotated[
        int, Field(ge=0, description="Byte offset; continue with next_offset from the prior chunk")
    ] = 0,
    chunk_bytes: Annotated[
        int,
        Field(
            ge=1,
            le=files_tools.HARD_DOWNLOAD_BYTES,
            description="Bytes in this chunk; default and maximum 8 MiB",
        ),
    ] = files_tools.DEFAULT_DOWNLOAD_BYTES,
    ctx: Context | None = None,
) -> list[TextContent | EmbeddedResource]:
    """Download a file of any size in chunks; repeat with next_offset while truncated is true."""
    clients = deps.resolve_clients(ctx)
    result = await files_tools.download(clients, path=path, offset=offset, max_bytes=chunk_bytes)
    metadata = {key: value for key, value in result.items() if key != "content"}
    return [
        TextContent(text=compact(metadata)),
        EmbeddedResource(
            resource=BlobResourceContents(
                uri=(
                    f"nextcloud://files{quote(result['path'], safe='/')}"
                    f"?offset={result['offset']}&bytes={result['bytes']}"
                ),
                mime_type=result["content_type"],
                blob=base64.b64encode(result["content"]).decode("ascii"),
            )
        ),
    ]


@mcp.tool(
    annotations=CREATE_ONLY,
    meta={"openai/fileParams": ["file"]},
    structured_output=False,
)
@graceful
async def files_upload(
    path: Annotated[str, Field(description="New path; must not exist")],
    content: Annotated[
        str | None,
        Field(description="UTF-8 text; omit for binary"),
    ] = None,
    content_base64: Annotated[
        str | None,
        Field(description="Base64 chunk of binary"),
    ] = None,
    total_bytes: Annotated[
        int | None,
        Field(ge=0, description="Total binary bytes"),
    ] = None,
    chunk_index: Annotated[
        int,
        Field(ge=1, le=files_tools.MAX_UPLOAD_CHUNKS, description="Chunk number from 1"),
    ] = 1,
    upload_id: Annotated[
        str,
        Field(description="Continuation id"),
    ] = "",
    final: Annotated[
        bool,
        Field(description="Assemble after this chunk"),
    ] = False,
    content_type: Annotated[
        str,
        Field(description="Binary MIME type"),
    ] = "application/octet-stream",
    file: OpenAIFile = None,
    ctx: Context | None = None,
) -> str:
    """Create a new file from text, base64 or a ChatGPT attachment (then only path and file; the type comes from it)."""  # noqa: E501
    clients = deps.resolve_clients(ctx)
    if file is not None:
        if content is not None or content_base64 is not None:
            raise ToolError(
                message="Use file, content or content_base64, not several.",
                hint="For attachments send only file and path.",
            )
        if content_type != "application/octet-stream":
            raise ToolError(
                message="content_type cannot be supplied with a ChatGPT attachment.",
                hint="The attachment mime_type controls the uploaded type.",
            )
        if any((total_bytes is not None, upload_id, final, chunk_index != 1)):
            raise ToolError(
                message="Base64 chunk fields cannot be combined with a ChatGPT attachment.",
                hint="For attachments send only file and path.",
            )
        return compact(
            await files_tools.upload_attachment(
                clients,
                path=path,
                download_url=file["download_url"],
                file_id=file["file_id"],
                mime_type=file.get("mime_type", ""),
            )
        )
    if content_base64 is not None:
        if content is not None:
            raise ToolError(
                message="Send either content or content_base64, not both.",
                hint="Use content_base64 for PDF and other binary files.",
            )
        if total_bytes is None:
            raise ToolError(
                message="total_bytes is required with content_base64.",
                hint="Set it to the complete file size in bytes.",
            )
        return compact(
            await files_tools.upload_binary(
                clients,
                path=path,
                content_base64=content_base64,
                total_bytes=total_bytes,
                chunk_index=chunk_index,
                upload_id=upload_id,
                final=final,
                content_type=content_type,
            )
        )
    if any((total_bytes is not None, upload_id, final, chunk_index != 1)):
        raise ToolError(
            message="Binary upload fields require content_base64.",
            hint="Send the file bytes as base64, or remove the binary fields for text.",
        )
    if content is None:
        raise ToolError(
            message="Send content for a text file or content_base64 for a binary file.",
            hint="For a PDF, encode one chunk of its bytes as base64.",
        )
    return compact(await files_tools.upload(clients, path=path, content=content))


@mcp.tool(annotations=CREATE_IDEMPOTENT, structured_output=False)
@graceful
async def files_create_folder(
    path: Annotated[str, Field(description="Folder path to create, e.g. /Projects/2026")],
    parents: Annotated[
        bool, Field(description="Also create missing parent folders, at most 10 new ones")
    ] = False,
    ctx: Context | None = None,
) -> str:
    """Create a folder; an existing folder answers created false, an existing file at
    the path returns an error."""
    clients = deps.resolve_clients(ctx)
    return compact(await files_tools.create_folder(clients, path=path, parents=parents))


if config.files_update_enabled() and not config.files_update_attachment_enabled():
    # The attachment switch is off: files_update is the text-only tool of 0.9.0, unchanged,
    # so the default surface does not change.

    @mcp.tool(annotations=UPDATE_EXISTING, structured_output=False)
    @graceful
    async def files_update(
        path: Annotated[str, Field(description="Existing text file path; must already exist")],
        content: Annotated[str, Field(description="Complete replacement content as UTF-8 text")],
        etag: Annotated[str, Field(description="ETag returned when the file was read")],
        ctx: Context | None = None,
    ) -> str:
        """Replace an existing UTF-8 text file only when its ETag still matches.

        This is a whole-file replacement: read the complete file first and send the
        complete new content, not a partial read. The file must already exist and keeps
        its path. If the file changed or was deleted, the update is rejected and
        the client must read it again and decide what to do. Whether an older version is
        kept depends on the Nextcloud storage backend.
        """

        clients = deps.resolve_clients(ctx)
        return compact(
            await files_tools.update(
                clients,
                path=path,
                content=content,
                etag=etag,
            )
        )

elif config.files_update_enabled():

    @mcp.tool(
        annotations=UPDATE_EXISTING,
        meta={"openai/fileParams": ["file"]},
        structured_output=False,
    )
    @graceful
    async def files_update(
        path: Annotated[str, Field(description="Existing file path; must exist")],
        etag: Annotated[str, Field(description="ETag returned by files_read or files_download")],
        content: Annotated[
            str | None,
            Field(description="Complete replacement as UTF-8 text; omit when sending file"),
        ] = None,
        file: OpenAIFile = None,
        ctx: Context | None = None,
    ) -> str:
        """Replace an existing file only when its ETag still matches.

        Send content (complete new UTF-8 text) or file (a ChatGPT attachment), with the ETag
        from files_read or files_download. With file, send only path, etag and file. This
        replaces the whole file, which must exist and keeps its path. An attachment must be of
        the existing file's known type (Office and OpenDocument by type markers, PDF and images
        by first bytes only). If the file changed or was deleted, the update is rejected; read
        it again and decide. Whether an old version is kept depends on the storage backend.
        """

        if content is not None and file is not None:
            raise ToolError(
                message="Send content or file, not both.",
                hint="Use content for a text file and file for a ChatGPT attachment.",
            )
        if content is None and file is None:
            raise ToolError(
                message="Send content for a text file or file for a ChatGPT attachment.",
                hint="Read the file first with files_read or files_download to get its ETag.",
            )
        clients = deps.resolve_clients(ctx)
        if file is None:
            return compact(
                await files_tools.update(clients, path=path, content=content or "", etag=etag)
            )
        return compact(
            await files_tools.update_attachment(
                clients,
                path=path,
                etag=etag,
                download_url=file["download_url"],
                file_id=file["file_id"],
                mime_type=file.get("mime_type", ""),
            )
        )


if config.files_move_enabled():

    @mcp.tool(annotations=UPDATE_EXISTING, structured_output=False)
    @graceful
    async def files_move(
        path: Annotated[str, Field(description="File to move")],
        folder: Annotated[str, Field(description="Existing target folder, e.g. /Archive")],
        etag: Annotated[str, Field(description="ETag returned when the file was read")],
        ctx: Context | None = None,
    ) -> str:
        """Move one file into an existing folder; it keeps its name. Errors if the file
        changed since it was read or if that name already exists there."""
        clients = deps.resolve_clients(ctx)
        return compact(await files_tools.move(clients, path=path, folder=folder, etag=etag))
