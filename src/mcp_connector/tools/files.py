"""File tools: finding, browsing, reading and downloading files, and creating new ones.

Three guards protect the model's context window and the user's data (threat T-01-13):
the path guard runs before any request, ``files_read`` refuses binary content instead of
shipping base64, and the size cap turns a large read into a marked slice with a
``next_offset`` instead of a multi-megabyte answer.

The binary download path has a per-response size ceiling and a continuation offset. It
returns an MCP embedded resource instead of putting base64 into a text answer, so a capable
client can save or forward the file without feeding its bytes to the model.

The two list tools add another guard: every answer that had to stop early says so with
``truncated`` and hands out a cursor handle, so a folder with ten thousand entries costs
one page, not one context window (threat T-01-34).

``upload`` and ``create_folder`` are the only writes in this package that add something,
and both can only create. Everything that could turn an upload into a replace is refused
before the request or by Nextcloud itself; a folder that already exists is left as it is.
"""

import asyncio
import base64
import dataclasses
import datetime
import email.utils
import re
import tempfile
import uuid
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from posixpath import basename, dirname
from typing import IO, Any
from urllib.parse import urlsplit

import httpx

from .. import config, documents, ids, paging
from ..documents import detect as document_detect
from ..errors import (
    REASON_GUARD_TRIPPED,
    REASON_PERMISSION_DENIED,
    REASON_TIMEOUT,
    REASON_UNKNOWN_ID,
    REASON_UNREACHABLE,
    ConflictError,
    ToolError,
)
from ..nextcloud import NcClients
from ..nextcloud.clients import dav
from ..nextcloud.exclusion import ExclusionGuard, TagScope
from . import attachment_type, withhold

DEFAULT_MAX_BYTES = 512 * 1024
HARD_MAX_BYTES = 2 * 1024 * 1024

#: Slices of files_read_as_markdown are counted in characters of the converted text, because
#: the source has no useful byte positions. Same two numbers as the byte slices above.
DEFAULT_MAX_CHARS = 524288
HARD_MAX_CHARS = 2097152

#: A download is carried inline as an MCP embedded resource. Bound each response, rather
#: than the total file: callers continue at ``next_offset`` until the whole file is local.
DEFAULT_DOWNLOAD_BYTES = 8 * 1024 * 1024
HARD_DOWNLOAD_BYTES = 8 * 1024 * 1024

#: Nextcloud's v2 chunk endpoint accepts chunks from 5 MiB through 5 GiB, except for the
#: final chunk. Keep each MCP request bounded while allowing a file to span up to 10,000 parts.
HARD_UPLOAD_CHUNK_BYTES = 8 * 1024 * 1024
MIN_UPLOAD_CHUNK_BYTES = 5 * 1024 * 1024
MAX_UPLOAD_CHUNKS = 10_000

#: How many folders one ``create_folder`` call may add (D-31-01). Counted before the
#: first write, so the cap alone never leaves half a chain behind.
MAX_NEW_FOLDERS = 10

DEFAULT_SEARCH_LIMIT = 25
#: Nextcloud's own default cap for a search without an explicit limit. Going past it would
#: only make an answer longer, not more useful.
MAX_SEARCH_LIMIT = 100

DEFAULT_LIST_LIMIT = 100
MAX_LIST_LIMIT = 200

#: Ceiling for the number of hits fetched to serve one page. WebDAV SEARCH knows a limit
#: but no offset, so a later page is served by asking for more results and slicing. This
#: keeps that trick from turning into an unbounded request on page four hundred.
MAX_SEARCH_FETCH = 500

#: One sentence against a whole class of wrong model statements (pitfall 5). It rides on
#: every answer, not only on the empty ones: a short hit list is exactly the situation in
#: which a model concludes "the document does not exist".
SEARCH_NOTE = "matched on names only; contents are not indexed"

#: Appended to the note when the answer stopped at :data:`MAX_SEARCH_FETCH`. Without it a
#: capped answer would be indistinguishable from a complete one (WR-02).
SEARCH_CAP_NOTE = f"result window capped at {MAX_SEARCH_FETCH} hits; narrow the folder or the term"

_QUERY_HINT = (
    "Give part of a file or folder name, for example 'budget'. "
    "Words that only appear inside a document are not indexed."
)

_TEXT_TYPES = frozenset(
    {
        "application/json",
        "application/xml",
        "application/yaml",
        "application/x-yaml",
        "application/javascript",
        "application/sql",
    }
)
_TEXT_SUFFIXES = ("+json", "+xml", "+yaml")

# Names only parameters the registered tool actually has (WR-03): ``files_read`` takes
# ``path`` and ``offset``; ``max_bytes`` exists for Python callers only.
_SLICE_HINT = (
    "Large files are served in slices. Read from offset 0 and continue at the "
    "next_offset from each answer until truncated is no longer set."
)

DEFAULT_CONTENT_TYPE = "text/markdown"

# type/subtype with the token characters of RFC 9110. No parameters, no whitespace, and
# above all no control characters that could split the request header.
_CONTENT_TYPE_RE = re.compile(r"^[A-Za-z0-9!#$%&'*+.^_`|~-]+/[A-Za-z0-9!#$%&'*+.^_`|~-]+$")
_UPLOAD_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
#: A file id as Nextcloud hands it out: ASCII digits only (``str.isdigit`` takes more).
_FILE_ID = re.compile(r"[0-9]+")

# Restrict multi-tenant Azure to the verified OpenAI accounts, named exactly: account names
# under blob.core.windows.net can be registered by anyone, so there is no suffix rule for
# it. OpenAI names them oaisdmntpr<region>. denmarkeast comes from a live upload; eastus2
# from issue 88 (AppAPI, Nextcloud 35.0.4) and eastus3 from issue 89 (stdio, Nextcloud
# 35.0.3). Further exact hosts come from config.attachment_hosts() on every call.
_OPENAI_FILE_HOST_SUFFIXES = ("oaiusercontent.com",)
_OPENAI_AZURE_HOSTS = frozenset(
    {
        "oaisdmntprdenmarkeast.blob.core.windows.net",
        "oaisdmntpreastus2.blob.core.windows.net",
        "oaisdmntpreastus3.blob.core.windows.net",
    }
)
_OPENAI_FILE_TIMEOUT = httpx.Timeout(120.0, connect=10.0)
_OPENAI_TOTAL_SECONDS = 300.0
MAX_ATTACHMENT_BYTES = 512 * 1024 * 1024

# One staged attachment per process (including its PUT and temporary-file cleanup).
# This bounds cumulative staging disk use even with concurrent MCP requests.
_ATTACHMENT_STAGING_SEMAPHORE = asyncio.Semaphore(1)


_FILE_TARGET_HINT = (
    "Give the full path of the new file, for example /Docs/meeting-notes.md. "
    "This tool writes files; it does not create folders."
)


async def search(
    clients: NcClients,
    query: str,
    folder: str = "/",
    limit: int = DEFAULT_SEARCH_LIMIT,
    cursor: str | None = None,
) -> dict[str, Any]:
    """Search file and folder names below ``folder`` and return a compact hit list.

    The hits keep the order Nextcloud returns them in. That is deliberate: a later page is
    fetched by asking the server for more results and skipping the ones already seen, and
    re-sorting a partial result would make page two repeat entries from page one.

    A limit outside the range is capped instead of refused. The model asked a legitimate
    question with an unhelpful number, and an error would only cost a round trip.

    Hits tagged ``kein-ki`` or below a tagged folder are left out without a trace, and
    the offsets of the cursor count visible hits only, so ``truncated`` never turns into
    a counter of withheld ones (EXCL-01). When the tag check cannot be answered, the hit
    list is empty with one ``degraded`` entry (D-27-03).

    A tagged folder, or one below a tagged folder, given as ``folder`` does not exist as a
    search root (D-28-19): it answers with exactly the ``File not found`` of an invented
    folder, the same scope path included, instead of an empty hit list that would tell the
    two apart. No request is added for it; the one SEARCH is sent either way.
    """
    term = (query or "").strip()
    if not term:
        raise ToolError(message="The search term is empty.", hint=_QUERY_HINT)

    target_folder = dav.safe_path(folder)
    capped = min(max(limit, 1), MAX_SEARCH_LIMIT)

    offset = 0
    if cursor:
        state = paging.decode_cursor(cursor)
        paging.check_scope(state, "q", term, "search")
        paging.check_scope(state, "f", target_folder, "search")
        offset = paging.read_offset(state)

    search_scope = dav.search_scope(clients.creds, target_folder)
    # One more than the window, so "there is more" is an observation and not a guess.
    needed = offset + capped + 1
    tags, first = await asyncio.gather(
        clients.exclusion.scope(clients),
        dav.search(
            clients.client, clients.creds, search_scope, term, min(needed, MAX_SEARCH_FETCH)
        ),
        return_exceptions=True,
    )
    if isinstance(tags, BaseException):
        raise tags
    if tags.state == "unverifiable":
        return {
            "query": term,
            "folder": target_folder,
            "count": 0,
            "items": [],
            "note": SEARCH_NOTE,
            "degraded": [withhold.degraded_entry("source")],
        }
    # D-28-17: the error of the SEARCH answers first, so a 5xx or a timeout reads alike for
    # a tagged and an invented root (review WR-01 of phase 28). An invented root never gets
    # past this line, because SEARCH itself answers it with a 404; a tagged root exists and
    # arrives here with its 207.
    if isinstance(first, BaseException):
        raise first
    # D-28-19: a tagged folder does not exist as a search root. It answers with the 404 of
    # an invented root, from the same factory.
    if tags.excludes(path=target_folder):
        raise dav.not_found(search_scope)
    hits, at_ceiling = await _visible_hits(clients, tags, search_scope, term, needed, first)

    window = hits[offset : offset + capped]
    result: dict[str, Any] = {
        "query": term,
        "folder": target_folder,
        "count": len(window),
        "items": [_as_item(hit) for hit in window],
        "note": SEARCH_NOTE,
    }
    if len(hits) > offset + capped:
        result["truncated"] = True
        result["next"] = paging.encode_cursor({"o": offset + capped, "q": term, "f": target_folder})
    elif at_ceiling:
        # The sentinel row could not be requested: the fetch was clamped at the ceiling
        # and the server filled it completely, so more hits may exist. No cursor here,
        # because a later page cannot be served past the ceiling (WR-02).
        result["truncated"] = True
        result["note"] = f"{SEARCH_NOTE}; {SEARCH_CAP_NOTE}"
    return result


async def list_dir(
    clients: NcClients,
    path: str = "/",
    limit: int = DEFAULT_LIST_LIMIT,
    cursor: str | None = None,
) -> dict[str, Any]:
    """List the direct children of one folder, folders first and then names.

    The order is fixed here rather than left to the server, because the pages of a listing
    are cut out of it: an unstable order would silently drop or repeat entries between two
    pages.

    Entries tagged ``kein-ki`` or below a tagged folder are left out without a trace, and
    a tagged target answers like a missing one (EXCL-01). When the tag check cannot be
    answered, the listing is empty with one ``degraded`` entry (D-27-03).
    """
    target = dav.safe_path(path)
    capped = min(max(limit, 1), MAX_LIST_LIMIT)

    offset = 0
    if cursor:
        state = paging.decode_cursor(cursor)
        paging.check_scope(state, "p", target, "listing")
        offset = paging.read_offset(state)

    scope, listing = await asyncio.gather(
        clients.exclusion.scope(clients),
        dav.propfind_children(clients.client, clients.creds, target),
        return_exceptions=True,
    )
    if isinstance(scope, BaseException):
        raise scope
    if scope.state == "unverifiable":
        # The PROPFIND outcome is not read at all, not even its 404: an existing and a
        # missing folder have to answer the same while the check cannot be answered.
        return {
            "path": target,
            "count": 0,
            "items": [],
            "degraded": [withhold.degraded_entry("source")],
        }
    if isinstance(listing, BaseException):
        raise listing
    itself, entries = listing
    # The target first and before its form: "is a file" would confirm a withheld file.
    if _withheld(scope, itself):
        raise dav.not_found(target)
    if not itself["is_collection"]:
        raise ToolError(
            message=f"{target} is a file, not a folder.",
            hint="Use files_read to read a file, or list the folder that contains it.",
        )

    # Filtered before the sort and the window, so count, truncated and next only ever
    # see what the caller may see (D-v1.7-02).
    children = [entry for entry in entries if not _withheld(scope, entry)]
    children.sort(key=lambda entry: (not entry["is_collection"], entry["name"].casefold()))
    window = children[offset : offset + capped]

    result: dict[str, Any] = {
        "path": target,
        "count": len(window),
        "items": [_as_item(child) for child in window],
    }
    if len(children) > offset + capped:
        result["truncated"] = True
        result["next"] = paging.encode_cursor({"o": offset + capped, "p": target})
    return result


def _withheld(scope: TagScope, entry: dict[str, Any]) -> bool:
    """Whether a dav entry (absolute home path, fileid) is tagged or below a tagged folder."""
    return scope.excludes(path=entry["path"], fileid=entry["fileid"] or None)


async def _visible_hits(
    clients: NcClients,
    scope: TagScope,
    search_scope: str,
    term: str,
    needed: int,
    first: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], bool]:
    """The visible hits of a search, fetched until ``needed`` of them are known.

    ``first`` is the answer to the first SEARCH, which ran alongside the guard with the
    limit ``min(needed, MAX_SEARCH_FETCH)``. Filtering can leave fewer visible hits than
    the window plus its sentinel row needs; then the search is repeated with a doubled
    limit, until enough are visible, the server returned fewer than asked for (nothing
    more exists) or the limit reached :data:`MAX_SEARCH_FETCH`. Only then does
    ``truncated`` rest on an observation of a visible hit, never on a withheld one. The
    repeated searches share the scope, so they cost no REPORT; without a tag the first
    answer always suffices and exactly one SEARCH goes out, as before.

    The second value says whether the answer stopped at the ceiling with a full raw
    list, so more hits may exist than could be asked for (the ``SEARCH_CAP_NOTE`` case).
    """
    fetch = min(needed, MAX_SEARCH_FETCH)
    raw = first
    while True:
        visible = [hit for hit in raw if not _withheld(scope, hit)]
        if len(visible) >= needed or len(raw) < fetch or fetch >= MAX_SEARCH_FETCH:
            break
        fetch = min(fetch * 2, MAX_SEARCH_FETCH)
        raw = await dav.search(clients.client, clients.creds, search_scope, term, fetch)
    return visible, fetch >= MAX_SEARCH_FETCH and len(raw) >= MAX_SEARCH_FETCH


def _as_item(entry: dict[str, Any]) -> dict[str, Any]:
    """Project one DAV entry onto the answer shape, without the fields it does not have.

    Every key is paid for in every hit of every answer, so an empty mimetype (folders have
    none) is left out instead of shipped as an empty string.
    """
    item: dict[str, Any] = {
        "path": entry["path"],
        "name": entry["name"],
        "kind": "folder" if entry["is_collection"] else "file",
        "size": entry["size"],
    }
    if entry["content_type"]:
        item["content_type"] = entry["content_type"]
    if entry["last_modified"]:
        item["modified"] = entry["last_modified"]
    if entry["fileid"]:
        item["id"] = ids.encode_file(entry["fileid"])
    return item


async def read(
    clients: NcClients,
    path: str,
    offset: int = 0,
    max_bytes: int = DEFAULT_MAX_BYTES,
    *,
    known: Mapping[str, Any] | None = None,
) -> dict:
    """Read a text file and return stable fields: path, content, size, content_type.

    ``truncated`` is true when the answer stops before the end of the file; only then is
    ``next_offset`` present, so the caller never has to guess whether it saw everything.

    A file tagged ``kein-ki``, or below a tagged folder, answers exactly like a path that
    does not exist (EXCL-01); when the tag check cannot be answered, every path gets the
    same uniform refusal (D-27-03).

    ``known`` is for Python callers only and not on the wire (``files_read`` keeps its
    schema): the entry of a file id SEARCH that the same tool call just made inside the
    sandbox scope, which already carries what the stat PROPFIND would answer (plan 27-09,
    the wall clock gap of phase 27). It replaces that PROPFIND and nothing else: the guard
    is asked and applied exactly as on the stat route. An entry that does not describe
    ``path`` is ignored and the stat runs as always.
    """
    if offset < 0:
        raise ToolError(
            message=f"offset must not be negative (got {offset}).",
            hint="Start at offset 0 and follow the next_offset from each answer.",
        )
    if max_bytes < 1 or max_bytes > HARD_MAX_BYTES:
        raise ToolError(
            message=f"max_bytes must be between 1 and {HARD_MAX_BYTES} bytes (got {max_bytes}).",
            hint=_SLICE_HINT,
        )

    target = dav.safe_path(path)

    info = await _visible_stat(clients, target, known)

    if info["is_collection"]:
        raise ToolError(
            message=f"{target} is a folder, not a file.",
            hint="Use files_list to see what is inside a folder.",
        )

    content_type = info["content_type"] or "application/octet-stream"
    if not _is_text(content_type):
        if document_detect.supported_format(content_type, target) is not None:
            hint = "Use files_read_as_markdown to read this document as Markdown."
        else:
            hint = "Use files_download to retrieve binary files in chunks."
        raise ToolError(message=f"{target} is {content_type} and not text.", hint=hint)

    size = info["size"]
    if offset > 0 and offset >= size:
        raise ToolError(
            message=f"offset {offset} is at or past the end of {target} ({size} bytes).",
            hint="Read from a smaller offset, or stop: the file has no more content.",
        )

    # A file above HARD_MAX_BYTES is not refused: the answer is the first slice, marked
    # with ``truncated`` and ``next_offset``. Refusing at offset 0 would send the model
    # into a dead end, because the registered tool has no way to shrink the window
    # other than the offset it was just denied (WR-03).
    remaining = size - offset
    if remaining > 0:
        data = await dav.get_range(
            clients.client,
            clients.creds,
            target,
            offset=offset,
            limit=min(max_bytes, remaining),
        )
    else:
        data = b""

    if remaining > 0 and not data:
        raise ToolError(
            message=f"Nextcloud returned an empty chunk before the end of {target}.",
            hint="Retry from the same offset. If the file changed, restart from offset 0.",
        )
    content, used = _decode(data, target)
    result: dict = {
        "path": target,
        "text": content,
        "size": size,
        "content_type": content_type,
        # The CAS handle of files_update. Every slice carries the same value as long as
        # the file is unchanged, so a client that read several slices can detect a
        # version change by comparing them. A ``known`` mapping of a resolver that did
        # not carry one answers with the empty string rather than a second stat.
        "etag": info.get("etag", ""),
        "truncated": offset + used < size,
    }
    if result["truncated"]:
        result["next_offset"] = offset + used
    return result


def _source_too_large(target: str, size: int | None) -> ToolError:
    """The size-cap refusal. ``None`` means the body was cut at the cap, so no size is known."""
    shown = "larger than" if size is None else f"{size} bytes, above"
    return ToolError(
        message=f"{target} is {shown} the {documents.MAX_SOURCE_BYTES} byte cap.",
        hint="Use files_download to retrieve the raw file in chunks.",
        reason=REASON_GUARD_TRIPPED,
    )


async def read_as_markdown(
    clients: NcClients,
    path: str,
    offset: int = 0,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> dict:
    """Convert one DOCX, XLSX, PPTX or PDF file to Markdown and answer a slice of it.

    Same continuation contract as :func:`read`: ``truncated`` says whether the answer stops
    early and ``next_offset`` is present only then. Offsets count characters of the Markdown.
    The whole file is downloaded and converted on every call; the server holds nothing between
    calls (D-20), and the caps in :mod:`mcp_connector.documents` bound the work.

    The ``kein-ki`` guard is asked alongside the stat, exactly as in :func:`read`: a tagged
    document answers like a path that does not exist, before its type is looked at (EXCL-01).
    """
    if offset < 0:
        raise ToolError(
            message=f"offset must not be negative (got {offset}).",
            hint="Start at offset 0 and follow the next_offset from each answer.",
        )
    if max_chars < 1 or max_chars > HARD_MAX_CHARS:
        raise ToolError(
            message=f"max_chars must be between 1 and {HARD_MAX_CHARS} (got {max_chars}).",
            hint=_SLICE_HINT,
        )

    target = dav.safe_path(path)
    info = await _visible_stat(clients, target)
    if info["is_collection"]:
        raise ToolError(
            message=f"{target} is a folder, not a file.",
            hint="Use files_list to see what is inside a folder.",
        )
    content_type = info["content_type"] or "application/octet-stream"
    if _is_text(content_type):
        raise ToolError(
            message=f"{target} is {content_type}, which is text already.",
            hint="Use files_read for text files.",
        )
    # Detect before download: an unsupported type costs one PROPFIND and no GET.
    document_detect.detect(content_type, target)
    size = int(info["size"])
    if size > documents.MAX_SOURCE_BYTES:
        raise _source_too_large(target, size)

    # The slot is taken before the GET: it bounds the worker processes and the bytes held
    # for them, so a burst of calls queues here instead of buffering a file per call.
    async with documents.slot():
        # The stat size is a claim, not a limit: the file can grow between PROPFIND and
        # GET. Ask for one byte more than the cap, so a body above it is visible and refused.
        data = await dav.get_range(
            clients.client, clients.creds, target, limit=documents.MAX_SOURCE_BYTES + 1
        )
        if len(data) > documents.MAX_SOURCE_BYTES:
            raise _source_too_large(target, None)
        converted = await documents.convert(data, content_type, target)
    markdown = converted.markdown
    length = len(markdown)
    if offset > 0 and offset >= length:
        raise ToolError(
            message=f"offset {offset} is at or past the end of the text ({length} characters).",
            hint="Read from a smaller offset, or stop: the document has no more content.",
        )
    content = markdown[offset : offset + max_chars]
    result: dict = {
        "path": target,
        "text": content,
        "content_type": content_type,
        "format": converted.format,
        "size": size,
        "markdown_length": length,
        "truncated": offset + len(content) < length,
    }
    if offset == 0 and config.files_move_enabled():
        # The handle of files_move for a document files_read refuses; see :func:`download`.
        result["etag"] = info["etag"]
    if result["truncated"]:
        result["next_offset"] = offset + len(content)
    return result


async def download(
    clients: NcClients,
    path: str,
    offset: int = 0,
    max_bytes: int = DEFAULT_DOWNLOAD_BYTES,
) -> dict[str, Any]:
    """Read one binary slice for an MCP embedded resource.

    Unlike :func:`read`, this path accepts every MIME type and never decodes the body. A
    caller can therefore assemble a file of any total size while each response stays
    bounded by :data:`HARD_DOWNLOAD_BYTES`.

    A file tagged ``kein-ki``, or below a tagged folder, answers exactly like a path that
    does not exist (EXCL-01); when the tag check cannot be answered, every path gets the
    same uniform refusal (D-27-03).
    """
    if offset < 0:
        raise ToolError(
            message=f"offset must not be negative (got {offset}).",
            hint="Start at offset 0 and follow next_offset until truncated is false.",
        )
    if max_bytes < 1 or max_bytes > HARD_DOWNLOAD_BYTES:
        raise ToolError(
            message=f"max_bytes must be between 1 and {HARD_DOWNLOAD_BYTES} bytes.",
            hint="Use the default chunk size or choose a smaller positive value.",
        )

    target = dav.safe_path(path)
    info = await _visible_stat(clients, target)

    if info["is_collection"]:
        raise ToolError(
            message=f"{target} is a folder, not a file.",
            hint="Use files_list to choose a file inside the folder.",
        )

    size = info["size"]
    if offset > 0 and offset >= size:
        raise ToolError(
            message=f"offset {offset} is at or past the end of {target} ({size} bytes).",
            hint="Use the next_offset from the previous chunk, or stop when truncated is false.",
        )

    if size == 0:
        data = b""
    else:
        requested = min(max_bytes, size - offset)
        data = await dav.get_range(
            clients.client,
            clients.creds,
            target,
            offset=offset,
            limit=requested,
        )
        data = data[:requested]

    if size > offset and not data:
        raise ToolError(
            message=f"Nextcloud returned an empty chunk before the end of {target}.",
            hint="Retry from the same offset. If it repeats, download the file in Nextcloud.",
        )

    result: dict[str, Any] = {
        "path": target,
        "size": size,
        "content_type": info["content_type"] or "application/octet-stream",
        "offset": offset,
        "bytes": len(data),
        "truncated": offset + len(data) < size,
        "content": data,
    }
    if offset == 0 and (config.files_update_attachment_enabled() or config.files_move_enabled()):
        # With the attachment or the move switch on, the first chunk carries the ETag, so a
        # binary file has a handle for files_update and files_move. Only the first: a later
        # chunk could come from a newer version, and files_update must reject a mixed download
        # instead of accepting it. With both switches off the answer has no such field.
        result["etag"] = info.get("etag", "")
    if result["truncated"]:
        result["next_offset"] = offset + len(data)
    return result


async def upload(
    clients: NcClients,
    path: str,
    content: str,
    content_type: str = DEFAULT_CONTENT_TYPE,
) -> dict:
    """Create a new text file and return path, etag and ``created``.

    There is no overwrite mode and no force flag, by design (D-03, TOOL-09). If something
    already exists at the target, Nextcloud refuses the request and the caller gets a
    conflict it can act on: pick another name.

    A destination tagged ``kein-ki``, or below a tagged folder, is refused before any
    write with the sentence of a missing parent folder (D-27-01), also for a tagged file
    under a visible parent; when the tag check cannot be answered, nothing is written
    (D-27-02). The reasoning, including the residual oracle, sits in :func:`_writable`.
    """
    if (path or "").strip().endswith("/"):
        raise ToolError(
            message=f"{path!r} names a folder, not a file.",
            hint=_FILE_TARGET_HINT,
        )

    target = dav.safe_path(path)
    if target == config.files_root():
        raise ToolError(
            message="The upload target is the root folder, not a file.",
            hint=_FILE_TARGET_HINT,
        )

    if not _CONTENT_TYPE_RE.fullmatch(content_type or ""):
        raise ToolError(
            message=f"{content_type!r} is not a plain mimetype.",
            hint=f"Use a bare type/subtype such as {DEFAULT_CONTENT_TYPE} or text/plain.",
        )

    try:
        data = content.encode("utf-8")
    except UnicodeEncodeError:
        raise ToolError(
            message="The content is not valid UTF-8 text.",
            hint="Send plain text; this tool does not upload binary content.",
        ) from None

    await _writable(clients, target)
    return await dav.put_new_file(clients.client, clients.creds, target, data, content_type)


async def create_folder(
    clients: NcClients,
    *,
    path: str,
    parents: bool = False,
) -> dict[str, Any]:
    """Create a folder, with ``parents`` also its missing parent folders, top down.

    The answer is ``path``, ``created`` and the ``id`` of the folder; with ``parents`` it
    also lists the folders this call really added as ``created_folders`` (D-31-03). A
    folder that is already there is a success with ``created`` false, and its id comes
    out of the one read that tells a folder from a file (D-31-04); a file at the path is
    a conflict.

    D-31-01: with ``parents`` the missing folders are counted from the target upwards
    before anything is written. More than :data:`MAX_NEW_FOLDERS` of them is refused with
    the counted number, and nothing is created.

    D-31-02: when a folder of the chain fails after others were created, the sentence of
    that failure stays as it is and names what this call left in place. A network failure
    counts as well (owner decision of 2026-11-12): its sentence names what was created
    and, apart from that, the one folder whose write was on the wire and whose state is
    therefore unknown, also when that was the very first write. A network failure before
    any write stays the plain httpx error.

    D-31-05: no rights pre-check, the 403 is the answer. Without ``parents`` no read goes
    out before the write at all.

    A target tagged ``kein-ki``, or below a tagged folder, is refused before any request
    with the sentence of a missing parent folder, and nothing is written while the tag
    check cannot be answered: :func:`_writable` runs first and again before every single
    write of the chain. The sandbox root is never created and never the target.

    D-31-08: a folder name with whitespace at its start or end is refused before any
    request, in every segment and with or without ``parents``. ``dav.safe_path`` trims the
    end of a path, and this tool builds a path per folder of a chain, so such a name would
    be created under another name than the one asked for (live finding of plan 31-05).
    The refusal reads the argument only and comes before the tag check, so it is the same
    for a tagged and for a free place.
    """
    target = dav.safe_path(path)
    root = config.files_root()
    if target == root:
        raise ToolError(
            message="The folder path is the root folder, which always exists.",
            hint="Name a folder below the root, for example /Projects/2026.",
        )
    padded = _padded_name(path)
    if padded is not None:
        raise _name_padded(path, padded)

    # Before any request: a PROPFIND ahead of the check would itself tell an existing
    # path from a missing one.
    await _writable(clients, target)

    if not parents:
        try:
            made = await dav.make_folder(clients.client, clients.creds, target)
        except ToolError as err:
            raise _parent_missing_of(err, target) from None
        except httpx.RequestError as exc:
            raise _cut_off(exc, target, [], chain=False) from None
        if not made["created"]:
            existing = await _existing_folder(clients, target)
            return _folder_answer(target, False, existing["fileid"])
        fileid = made["fileid"] or await _late_fileid(clients, target)
        return _folder_answer(target, True, fileid)

    missing, found = await _missing_folders(clients, target, root)
    if found is not None and not found["is_collection"]:
        raise _in_the_way(found)
    if found is not None and found["path"] == target:
        return _folder_answer(target, False, found["fileid"], [])
    if found is None and root != "/":
        # The sandbox root is only ever read. It is not this tool's to create.
        base = await _probe(clients, root, target)
        if base is None:
            raise dav.parent_missing(target)
        if not base["is_collection"]:
            raise _in_the_way(base)
    if len(missing) > MAX_NEW_FOLDERS:
        raise ToolError(
            message=(
                f"Creating {target} needs {len(missing)} new folders; one call creates "
                f"at most {MAX_NEW_FOLDERS}."
            ),
            hint="Create the upper part of the path first, then call again with the rest.",
        )

    created: list[str] = []
    fileid = ""
    for segment in reversed(missing):
        # The folder whose write is on the wire right now. Only that one can be in an
        # unknown state when the network fails.
        under_way: str | None = None
        try:
            # The target is what is checked, never the segment: every segment is an
            # ancestor of the target, so the one cached answer of this call covers it.
            await _writable(clients, target)
            under_way = segment
            made = await dav.make_folder(clients.client, clients.creds, segment)
            under_way = None
            if made["created"]:
                created.append(segment)
                fileid = made["fileid"]
            else:
                # Somebody else was faster. A folder there is fine and is not ours to list.
                fileid = (await _existing_folder(clients, segment))["fileid"]
        except ToolError as err:
            raise _with_created(_parent_missing_of(err, target), created) from None
        except httpx.RequestError as exc:
            if under_way is None and not created:
                # Nothing written and nothing on the wire: there is nothing to report
                # beyond the network failure itself.
                raise
            raise _with_created(_cut_off(exc, under_way, created, chain=True), created) from None

    made_target = bool(created) and created[-1] == target
    if made_target and not fileid:
        fileid = await _late_fileid(clients, target)
    return _folder_answer(target, made_target, fileid, created)


def _padded_name(path: str) -> str | None:
    """The first folder name of ``path`` with whitespace at its start or end, or ``None``.

    Whitespace is what ``str.strip`` removes, the very set ``dav.safe_path`` trims at the
    end of a path, so exactly the names that would be created differently are found and
    no other naming rule is made up here: a space inside a name and a dot at its end pass.
    Empty segments and ``.`` are skipped as the path guard skips them.
    """
    for segment in path.split("/"):
        if segment not in ("", ".") and segment != segment.strip():
            return segment
    return None


def _name_padded(path: str, segment: str) -> ToolError:
    """The refusal of a folder name with whitespace at its edge (D-31-08).

    Its own sentence and not ``dav.name_rejected``: Nextcloud would take such a name
    (measured on 32.0.15 and 35.0.0), it is this tool that does not. Both values are
    shown quoted, so the whitespace can be seen.
    """
    return ToolError(
        message=f"The folder name {segment!r} in {path!r} starts or ends with whitespace.",
        hint=(
            "Remove the whitespace at the start and the end of every folder name and call "
            "again; nothing was created."
        ),
    )


async def _missing_folders(
    clients: NcClients, target: str, root: str
) -> tuple[list[str], dict[str, Any] | None]:
    """Count the missing folders from ``target`` upwards, up to the first node that exists.

    Returns the missing paths bottom up and that first existing node, or ``None`` for it
    when every candidate below the root is missing. The root itself is never a candidate.
    """
    missing: list[str] = []
    candidate = target
    while dav.within(candidate, root) and candidate != root:
        node = await _probe(clients, candidate, target)
        if node is not None:
            return missing, node
        missing.append(candidate)
        candidate = dirname(candidate) or "/"
    return missing, None


async def _probe(clients: NcClients, node: str, target: str) -> dict[str, Any] | None:
    """``dav.probe_folder`` of ``node``; a refused name is reported for the ``target``."""
    try:
        return await dav.probe_folder(clients.client, clients.creds, node)
    except ToolError as err:
        if _same_error(err, dav.name_rejected(node)):
            raise dav.name_rejected(target) from None
        raise


async def _existing_folder(clients: NcClients, path: str) -> dict[str, Any]:
    """The node behind a 405 of a folder creation: a folder, or a conflict.

    Nextcloud words the 405 the same for a folder and a file, so one read decides, and
    the same read hands out the id (D-31-04).
    """
    node = await dav.probe_folder(clients.client, clients.creds, path)
    if node is None:
        raise ConflictError(
            message=f"{path} changed concurrently while the folder was created.",
            hint="List the parent folder and try again.",
        )
    if not node["is_collection"]:
        raise _in_the_way(node)
    return node


async def _late_fileid(clients: NcClients, target: str) -> str:
    """The id of a folder whose creation answer carried none, or an empty string.

    Best-effort by design: once Nextcloud accepted the write, no follow-up read may turn
    the answer into an error, or the caller would retry a write that happened.
    """
    try:
        node = await dav.probe_folder(clients.client, clients.creds, target)
    except (httpx.HTTPError, ToolError):
        return ""
    return node["fileid"] if node is not None else ""


def _file_in_the_way(path: str) -> ConflictError:
    return ConflictError(
        message=f"A file, not a folder, already exists at {path}.",
        hint="Choose another name for the folder.",
    )


def _in_the_way(node: Mapping[str, Any]) -> ConflictError:
    """The conflict of a node that is no folder, without claiming more than was read.

    D-31-09: a file Nextcloud stores has a file id, a positive number, and only then the
    sentence says "a file". Nextcloud also answers for names it keeps for itself as if
    something were there: for ``x.part`` the MKCOL answers 405 and the read a node without
    a folder type, with the id -1 on 35.0.0 and with none on 32.0.15, while the storage
    holds nothing (live finding of plan 31-05). Calling that a file would name a file
    that does not exist, so that node gets a sentence that says only what both answers
    show. A real file whose id could not be read gets it too, and it is still true.
    """
    path = str(node["path"])
    fileid = str(node.get("fileid") or "")
    if _FILE_ID.fullmatch(fileid) and int(fileid) > 0:
        return _file_in_the_way(path)
    return ConflictError(
        message=(
            f"{path} cannot be created as a folder: Nextcloud reports an entry there that "
            "is not a folder."
        ),
        hint="Choose another name, for example one that does not end in .part.",
    )


def _same_error(left: ToolError, right: ToolError) -> bool:
    return (left.message, left.hint, left.reason) == (right.message, right.hint, right.reason)


def _parent_missing_of(err: ToolError, target: str) -> ToolError:
    """Name the target, not the segment, in the refusal of a missing parent.

    The guard refuses a withheld target with ``dav.parent_missing(target)``; a real 404
    or 409 inside a chain has to be that very object, or the two could be told apart.
    """
    return dav.parent_missing(target) if err.reason == REASON_UNKNOWN_ID else err


def _with_created(err: ToolError, created: list[str]) -> ToolError:
    """Append what this call already created to the sentence of a failure (D-31-02).

    With nothing created the error comes back untouched, so it stays byte for byte the
    error of its branch.
    """
    if not created:
        return err
    kept = ", ".join(created)
    return type(err)(
        message=f"{err.message} Already created in this call and left in place: {kept}.",
        hint=err.hint,
        reason=err.reason,
    )


def _cut_off(
    exc: httpx.RequestError,
    unknown: str | None,
    created: list[str],
    *,
    chain: bool,
) -> ToolError:
    """The sentence of a network failure once a folder write went out (D-31-02).

    It keeps two things apart. ``unknown`` is the folder whose write was on the wire: the
    request may have reached Nextcloud, so nobody knows whether it exists. What this call
    created for certain is added by :func:`_with_created`; with nothing created the
    sentence says so itself. The openings and the reasons are those of the server wrapper
    for a bare httpx error, so the audit class of the call stays what it was.
    """
    if unknown is None:
        rest = "."
    else:
        rest = f" while creating {unknown}; whether that folder exists now is unknown."
        if not created:
            rest += " No other folder was created in this call."
    hint = (
        "Call again with the same path and parents=true; folders that exist are kept and "
        "only the missing ones are created."
        if chain
        else "Call again with the same path; a folder that exists is kept."
    )
    if isinstance(exc, httpx.TimeoutException):
        return ToolError(
            message=f"Nextcloud did not respond in time{rest}",
            hint=hint,
            reason=REASON_TIMEOUT,
        )
    return ToolError(
        message=f"Could not reach Nextcloud{rest}",
        hint=hint,
        reason=REASON_UNREACHABLE,
    )


def _folder_answer(
    path: str,
    created: bool,
    fileid: str,
    created_folders: list[str] | None = None,
) -> dict[str, Any]:
    """The answer shape of ``create_folder``; an id that could not be read is left out."""
    answer: dict[str, Any] = {"path": path, "created": created}
    if fileid:
        answer["id"] = ids.encode_file(fileid)
    if created_folders is not None:
        answer["created_folders"] = created_folders
    return answer


def _openai_download_url(value: str) -> str:
    """Validate a ChatGPT file-parameter URL before any network request is made."""
    raw = (value or "").strip()
    try:
        parsed = urlsplit(raw)
        port = parsed.port
    except ValueError:
        parsed = None
        port = None
    host = (parsed.hostname or "").lower() if parsed is not None else ""
    trusted_host = (
        host in _OPENAI_AZURE_HOSTS
        or host in config.attachment_hosts()
        or any(
            host == suffix or host.endswith(f".{suffix}") for suffix in _OPENAI_FILE_HOST_SUFFIXES
        )
    )
    if (
        parsed is None
        or parsed.scheme != "https"
        or not trusted_host
        or parsed.username is not None
        or parsed.password is not None
        or (port is not None and port != 443)
        or bool(parsed.fragment)
    ):
        label = host or "<missing>"
        raise ToolError(
            message=f"The attachment download host {label!r} is not an allowed ChatGPT file host.",
            hint=(
                "Attach the file to the ChatGPT message and retry the upload. An administrator "
                "can add this exact host in the MCP Connector settings or in "
                "NC_MCP_ATTACHMENT_HOSTS."
            ),
        )
    return raw


def _attachment_content_type(declared: str, response: httpx.Response) -> str:
    """Choose one bare MIME type without copying an unchecked header value to Nextcloud."""
    supplied = (declared or "").strip()
    if supplied:
        if not _CONTENT_TYPE_RE.fullmatch(supplied):
            raise ToolError(
                message=f"{supplied!r} is not a plain mimetype.",
                hint="Retry the attachment; ChatGPT should provide a bare type/subtype.",
            )
        return supplied
    header = response.headers.get("Content-Type", "").split(";", 1)[0].strip()
    return header if _CONTENT_TYPE_RE.fullmatch(header) else "application/octet-stream"


async def upload_attachment(
    clients: NcClients,
    path: str,
    download_url: str,
    file_id: str,
    mime_type: str = "",
) -> dict[str, Any]:
    """Validate ChatGPT bytes before the create-only PUT to Nextcloud.

    A bounded temporary file ensures that source-stream errors cannot leave
    partially downloaded content at the final destination.
    """
    if (path or "").strip().endswith("/"):
        raise ToolError(message=f"{path!r} names a folder, not a file.", hint=_FILE_TARGET_HINT)
    target = dav.safe_path(path)
    if target == config.files_root():
        raise ToolError(
            message="The upload target is the root folder, not a file.",
            hint=_FILE_TARGET_HINT,
        )
    if not (file_id or "").strip():
        raise ToolError(
            message="The ChatGPT attachment has no file id.",
            hint="Attach the file to ChatGPT and retry.",
        )
    source_url = _openai_download_url(download_url)
    await _writable(clients, target)
    async with _ATTACHMENT_STAGING_SEMAPHORE:
        return await _stage_attachment(clients, target, source_url, mime_type)


@asynccontextmanager
async def _staged_attachment(
    source_url: str,
    mime_type: str,
    check_bytes: Callable[[IO[bytes]], None] | None = None,
) -> AsyncGenerator[tuple[AsyncIterator[bytes], int, str]]:
    """Download one attachment into a bounded temporary file; yield (body, size, type).

    Every check runs before the first yield, so a failed download never reaches the
    caller's write to Nextcloud. ``check_bytes`` reads the staged file, in a thread, and
    raises a :class:`ToolError` when its content does not fit.
    """
    with tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b") as staged:
        seen = 0
        try:
            async with asyncio.timeout(_OPENAI_TOTAL_SECONDS):
                async with (
                    httpx.AsyncClient(
                        follow_redirects=False, timeout=_OPENAI_FILE_TIMEOUT
                    ) as source_client,
                    source_client.stream(
                        "GET", source_url, headers={"Accept-Encoding": "identity"}
                    ) as source,
                ):
                    if 300 <= source.status_code < 400:
                        raise ToolError(
                            message="The ChatGPT attachment download redirected unexpectedly.",
                            hint="Retry the original attachment.",
                        )
                    if source.status_code in (401, 403, 404):
                        raise ToolError(
                            message="The ChatGPT attachment link is unavailable or expired.",
                            hint="Retry the original attachment.",
                        )
                    if source.status_code != 200:
                        raise ToolError(
                            message=(
                                f"The attachment download failed with HTTP {source.status_code}."
                            ),
                            hint="Retry the original attachment.",
                        )
                    raw_length = source.headers.get("Content-Length", "").strip()
                    content_length = (
                        int(raw_length) if raw_length.isascii() and raw_length.isdigit() else None
                    )
                    if content_length is not None and content_length > MAX_ATTACHMENT_BYTES:
                        raise ToolError(
                            message="The attachment exceeds the maximum supported upload size.",
                            hint="Upload a smaller attachment.",
                        )
                    content_type = _attachment_content_type(mime_type, source)
                    async for chunk in source.aiter_raw():
                        seen += len(chunk)
                        if seen > MAX_ATTACHMENT_BYTES:
                            raise ToolError(
                                message="The attachment exceeds the maximum supported upload size.",
                                hint="Upload a smaller attachment.",
                            )
                        if content_length is not None and seen > content_length:
                            raise ToolError(
                                message="The attachment body is larger than its declared size.",
                                hint="Retry the original attachment.",
                            )
                        staged.write(chunk)
                    if content_length is not None and seen != content_length:
                        raise ToolError(
                            message="The attachment download ended before its declared size.",
                            hint="Retry the original attachment.",
                        )
        except TimeoutError:
            raise ToolError(
                message="The attachment download exceeded its total time limit.",
                hint="Retry with a smaller attachment.",
            ) from None
        # A failure on the way to the source (TLS, connection, a read that stalls) is about
        # the attachment and not about Nextcloud: without these two branches it reached the
        # model as "Could not reach Nextcloud" (plan 42-07, BEFUND 42-07-01). Neither text
        # names the host or the link of the attachment.
        except httpx.TimeoutException:
            raise ToolError(
                message="The source of the ChatGPT attachment did not answer in time.",
                hint="Ask the user to attach the file to the ChatGPT message again, then retry.",
                reason=REASON_TIMEOUT,
            ) from None
        except httpx.RequestError:
            raise ToolError(
                message="The ChatGPT attachment could not be downloaded from its source.",
                hint=(
                    "Ask the user to attach the file to the ChatGPT message again, then "
                    "retry; if it keeps failing, an administrator can check that this "
                    "server reaches the ChatGPT file host."
                ),
                reason=REASON_UNREACHABLE,
            ) from None

        if check_bytes is not None:
            await asyncio.to_thread(check_bytes, staged)
        staged.seek(0)

        async def body() -> AsyncIterator[bytes]:
            while True:
                chunk = await asyncio.to_thread(staged.read, 1024 * 1024)
                if not chunk:
                    return
                yield chunk

        yield body(), seen, content_type


async def _stage_attachment(
    clients: NcClients, target: str, source_url: str, mime_type: str
) -> dict[str, Any]:
    """Stage a single attachment under the process-wide disk usage guard."""
    async with _staged_attachment(source_url, mime_type) as (body, size, content_type):
        result = await dav.put_new_file_stream(
            clients.client,
            clients.creds,
            target,
            body,
            content_type,
            content_length=size,
        )
        return {**result, "bytes": size, "content_type": content_type}


def _update_conflict(target: str) -> ConflictError:
    """The one conflict sentence of the update path.

    A stale ETag, a deleted file, a tagged file and a file below a tagged folder all
    earn this same sentence: the caller re-reads and decides, and the answer reveals
    nothing about which of the four cases it was.
    """
    return ConflictError(
        message=f"The file {target!r} changed or was deleted before it could be updated.",
        hint="Re-read the file and decide whether to retry.",
    )


async def _update_preconditions(
    clients: NcClients, path: str, etag: str
) -> tuple[str, str, dict[str, Any]]:
    """Checks shared by both update paths; returns (target, normalized ETag, stat).

    The supplied ETag is validated to exactly one strong quoted validator before any
    request (SabreDAV would honour ``*``, an empty value or a list and skip the
    precondition), compared against the file's current ETag, and still sent as
    ``If-Match`` so the window between the comparison and the PUT stays covered.

    Every target the caller may not see or that does not exist answers with one and the
    same conflict sentence (D-27-01 family): a tagged file, a file below a tagged folder
    and a deleted file are deliberately indistinguishable here, so the answer carries no
    existence oracle.

    A matching ETag is not proof enough while the file's last change falls into the
    server's current second: Nextcloud keeps a file's ETag when a second write lands in the
    same second, even one of another size, and nothing else it reports tells the two
    writes apart (measured in plan 41-03). Such a target gets the same conflict sentence;
    a re-read a second later gives an ETag that is safe to use. See
    :func:`_changed_this_second`.
    """
    if (path or "").strip().endswith("/"):
        raise ToolError(
            message=f"{path!r} names a folder, not a file.",
            hint=_FILE_TARGET_HINT,
        )

    wanted = dav.normalize_etag(etag)
    target = dav.safe_path(path)

    info = await _visible_stat(clients, target, missing_as_conflict=True)

    if info["is_collection"]:
        raise ToolError(
            message=f"{target} is a folder, not a file.",
            hint="Use files_list to see what is inside a folder.",
        )

    if info["etag"] and wanted != info["etag"]:
        raise _update_conflict(target)
    if _changed_this_second(info):
        raise _update_conflict(target)
    return target, wanted, info


def _changed_this_second(info: Mapping[str, Any]) -> bool:
    """Whether the file's last change falls into the server's current second.

    Both times come from the same PROPFIND answer of Nextcloud (``getlastmodified`` and the
    ``Date`` header), so no clock of this process takes part and no request is added. A
    change stamped after the server's clock (a sync client may set a file's time) counts as
    current too. When either time is missing or unreadable the update stops with an error
    instead of writing without the check (fail-closed).
    """
    changed = _http_second(info.get("last_modified"))
    now = _http_second(info.get("server_date"))
    if changed is None or now is None:
        raise ToolError(
            message=(
                "Nextcloud did not report when the file last changed, so a second write "
                "within the same second cannot be ruled out."
            ),
            hint=(
                "Check that Nextcloud and any proxy in front of it send the Date header and "
                "the file's last-modified time, then retry."
            ),
        )
    return changed >= now


def _http_second(value: object) -> int | None:
    """An HTTP date such as ``Wed, 16 Dec 2026 07:11:42 GMT`` as whole Unix seconds."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.UTC)
    return int(parsed.timestamp())


async def update(
    clients: NcClients,
    path: str,
    content: str,
    etag: str,
) -> dict:
    """Replace an existing UTF-8 text file when its ETag still matches.

    The preconditions are those of :func:`_update_preconditions`.
    """
    target, wanted, info = await _update_preconditions(clients, path, etag)

    content_type = info["content_type"] or "application/octet-stream"
    if not _is_text(content_type):
        raise ToolError(
            message=f"{target} is {content_type} and not text.",
            hint=(
                "Send the edited file as a ChatGPT attachment in file to replace a non-text file."
                if config.files_update_attachment_enabled()
                else "files_update only replaces UTF-8 text files in v1."
            ),
        )

    try:
        data = content.encode("utf-8")
    except UnicodeEncodeError:
        raise ToolError(
            message="The content is not valid UTF-8 text.",
            hint="Send plain text; this tool does not update binary content.",
        ) from None

    if len(data) > HARD_MAX_BYTES:
        raise ToolError(
            message="The replacement content exceeds the maximum supported size.",
            hint=f"Keep the replacement at or below {HARD_MAX_BYTES} bytes.",
        )

    return await dav.update_file(
        clients.client,
        clients.creds,
        target,
        data,
        content_type,
        wanted,
        fileid=info["fileid"],
    )


async def move(clients: NcClients, path: str, folder: str, etag: str) -> dict[str, Any]:
    """Move one file into an existing folder under its own name (issue 52).

    The folder is the only thing a caller chooses, so this cannot rename. The file has to be
    the one that was read (``etag``), the folder has to exist and nothing may have the name
    there. The answer carries the new path, the old one and the ETag to move it back with.
    """
    source, target, wanted = await _move_preconditions(clients, path, folder, etag)
    return await dav.move_file(clients.client, clients.creds, source, target, wanted)


async def _move_preconditions(
    clients: NcClients, path: str, folder: str, etag: str
) -> tuple[str, str, str]:
    """Read both sides before the move; returns (source, target path, normalized ETag).

    The headers of the move protect the files. These reads protect the answer: Nextcloud
    compares the ETag first and the target name second, so with a fresh ETag its refusal
    alone would tell that a withheld target exists. Hence the fixed order here: an
    unanswered tag check stops the call before any other request, then the three reads go
    out whatever the tags say, then every conflict gets the same sentence
    (:func:`dav.move_refused`), and only then may a check speak about the source itself.

    A change in the server's current second is refused as in :func:`_update_preconditions`.
    """
    source = dav.safe_path(path)
    if path.strip().endswith("/") or source == config.files_root():
        raise ToolError(
            message=f"{path!r} names a folder, not a file.",
            hint="files_move takes one file; name the folder it should go to in folder.",
        )
    wanted = dav.normalize_etag(etag)
    into = dav.safe_path(folder)
    if into == dirname(source):
        raise ToolError(
            message=f"{source} is already in {into}.",
            hint="Name another folder; files_move does not rename.",
        )
    target = f"{into.rstrip('/')}/{basename(source)}"

    scope = await clients.exclusion.scope(clients)
    if scope.state == "unverifiable":
        raise withhold.unavailable_error()
    info, node, taken = await asyncio.gather(
        _unless_hidden(dav.stat(clients.client, clients.creds, source)),
        _unless_hidden(dav.probe_folder(clients.client, clients.creds, into)),
        _unless_hidden(dav.probe_folder(clients.client, clients.creds, target)),
    )
    if (
        info is None
        or node is None
        or not node["is_collection"]
        or taken is not None
        or scope.excludes(path=source, fileid=info["fileid"] or None)
        or scope.excludes(path=target)
        or scope.excludes(path=into, fileid=node["fileid"] or None)
    ):
        raise dav.move_refused(source)
    if info["is_collection"]:
        raise ToolError(
            message=f"{source} is a folder, not a file.",
            hint="files_move moves one file per call.",
        )
    if (info["etag"] and wanted != info["etag"]) or _changed_this_second(info):
        raise dav.move_refused(source)
    return source, target, wanted


async def _unless_hidden(read: Awaitable[dict[str, Any] | None]) -> dict[str, Any] | None:
    """The answer of ``read``, or ``None`` when Nextcloud does not show that path."""
    try:
        return await read
    except ToolError as err:
        if err.reason in (REASON_UNKNOWN_ID, REASON_PERMISSION_DENIED):
            return None
        raise


def _attachment_check(target: str, expected: str) -> Callable[[IO[bytes]], None]:
    """The check of the bytes of an attachment against the type of the existing file."""

    def check(staged: IO[bytes]) -> None:
        reason = attachment_type.mismatch(staged, expected)
        if reason is not None:
            raise ToolError(
                message=(
                    f"The attachment is not a {attachment_type.label(expected)} file: "
                    f"its bytes {reason}."
                ),
                hint=f"Attach the edited file in the same format as {target}.",
            )

    return check


async def update_attachment(
    clients: NcClients,
    path: str,
    etag: str,
    download_url: str,
    file_id: str,
    mime_type: str = "",
) -> dict:
    """Replace an existing file of a known type with a ChatGPT attachment, ETag-guarded.

    The switch ``NC_MCP_FILES_UPDATE_ATTACHMENT`` is checked first and is the reason the
    tool also refuses a ``file`` that reaches it from a client with an older schema. The ETag
    and the type of the existing file are checked before the attachment is downloaded, so a
    stale ETag or a type without a signature never costs a download. The bytes of the
    download are then compared with the type of the existing file (``attachment_type``): the
    type the attachment declares (``mime_type``) is not read. The ETag is checked again right
    before the PUT, with a fresh exclusion guard, so a tag or a change made during the
    download gives the same conflict and writes nothing. The version count that update_file
    reports is read before that last check, so no other request sits between the check and
    the PUT. The tag is not part of the HTTP precondition, so the same small residual window
    as in the text path remains between the last check and the PUT. The existing file's
    content type is kept.
    """
    if not config.files_update_attachment_enabled():
        raise ToolError(
            message="Replacing a file with an attachment is switched off.",
            hint=(
                f"An administrator can switch it on with {config.ENV_FILES_UPDATE_ATTACHMENT}. "
                "Send content to replace a text file."
            ),
        )
    if not (file_id or "").strip():
        raise ToolError(
            message="The ChatGPT attachment has no file id.",
            hint="Attach the file to ChatGPT and retry.",
        )
    source_url = _openai_download_url(download_url)
    target, wanted, info = await _update_preconditions(clients, path, etag)
    expected = _expected_attachment_type(target, info["content_type"])
    async with (
        _ATTACHMENT_STAGING_SEMAPHORE,
        # The declared type is not read: "" makes the type of the download the header's or a
        # generic one, and nothing here depends on it.
        _staged_attachment(source_url, "", _attachment_check(target, expected)) as (
            body,
            size,
            _staged_type,
        ),
    ):
        # Everything that talks to the network but the PUT comes before the last check, so
        # nothing sits between that check and the write.
        versions = await dav.count_versions(clients.client, clients.creds, info["fileid"])
        # A fresh guard: the one in clients caches the tag scope for the whole call.
        fresh = dataclasses.replace(clients, exclusion=ExclusionGuard())
        target, wanted, info = await _update_preconditions(fresh, path, etag)
        existing = info["content_type"] or "application/octet-stream"
        if _expected_attachment_type(target, existing) != expected:
            raise _update_conflict(target)
        return await dav.update_file(
            clients.client,
            clients.creds,
            target,
            body,
            existing,
            wanted,
            fileid=info["fileid"],
            content_length=size,
            versions_before=versions,
        )


def _expected_attachment_type(target: str, content_type: str) -> str:
    """The type an attachment has to have for ``target``, or a refusal naming the choices."""
    expected = attachment_type.expected_type(content_type or "", target, _is_text)
    if expected is None:
        shown = (content_type or "").split(";", 1)[0].strip() or "of unknown type"
        raise ToolError(
            message=f"{target} is {shown}, and files_update cannot replace it with an attachment.",
            hint=f"Replaceable types: {attachment_type.SUPPORTED}.",
        )
    return expected


async def upload_binary(
    clients: NcClients,
    path: str,
    content_base64: str,
    total_bytes: int,
    chunk_index: int = 1,
    upload_id: str = "",
    final: bool = False,
    content_type: str = "application/octet-stream",
) -> dict[str, Any]:
    """Upload one base64 chunk and optionally assemble a new binary file.

    Nextcloud stores the chunks in a temporary upload folder and assembles them only on the
    final call. The destination is always moved with ``Overwrite: F``, so a target that was
    created by somebody else is refused rather than replaced. The returned upload id and
    ``next_chunk`` let a caller continue after a transient connection failure without any
    state in this process.

    Every write of every chunk call first checks the destination against ``kein-ki``: a
    tagged destination, or one below a tagged folder, gets the refusal of a missing parent
    folder (D-27-01, also for a tagged file under a visible parent), and a check that
    cannot be answered stops the call without any write (D-27-02). See :func:`_writable`.
    """
    if (path or "").strip().endswith("/"):
        raise ToolError(message=f"{path!r} names a folder, not a file.", hint=_FILE_TARGET_HINT)

    target = dav.safe_path(path)
    if target == config.files_root():
        raise ToolError(
            message="The upload target is the root folder, not a file.",
            hint=_FILE_TARGET_HINT,
        )
    if total_bytes < 0:
        raise ToolError(
            message="total_bytes must not be negative.",
            hint="Send the complete byte length of the file before uploading its chunks.",
        )
    if chunk_index < 1 or chunk_index > MAX_UPLOAD_CHUNKS:
        raise ToolError(
            message=f"chunk_index must be between 1 and {MAX_UPLOAD_CHUNKS}.",
            hint="Start at chunk 1 and follow next_chunk for each continuation.",
        )
    if not _CONTENT_TYPE_RE.fullmatch(content_type or ""):
        raise ToolError(
            message=f"{content_type!r} is not a plain mimetype.",
            hint="Use a bare type/subtype such as application/pdf.",
        )

    raw_id = (upload_id or "").strip()
    if raw_id and not _UPLOAD_ID_RE.fullmatch(raw_id):
        raise ToolError(
            message="upload_id contains unsupported characters.",
            hint="Reuse the upload_id returned by the previous chunk without changing it.",
        )
    if chunk_index == 1 and not raw_id:
        raw_id = uuid.uuid4().hex
    elif chunk_index != 1 and not raw_id:
        raise ToolError(
            message="upload_id is required after the first chunk.",
            hint="Pass the upload_id returned with the previous chunk.",
        )

    encoded = (content_base64 or "").strip()
    if len(encoded) > 4 * ((HARD_UPLOAD_CHUNK_BYTES + 2) // 3):
        raise ToolError(
            message="The encoded chunk exceeds the 8 MiB decoded limit.",
            hint="Split the file into smaller chunks before base64 encoding.",
        )
    if total_bytes > HARD_UPLOAD_CHUNK_BYTES * MAX_UPLOAD_CHUNKS:
        raise ToolError(
            message="The file exceeds the maximum supported upload size.",
            hint="Use at most 10,000 chunks of 8 MiB each.",
        )
    if not final and chunk_index == MAX_UPLOAD_CHUNKS:
        raise ToolError(
            message="The last supported chunk must finalize the upload.",
            hint="Set final=true on chunk 10,000.",
        )
    try:
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError):
        raise ToolError(
            message="content_base64 is not valid base64.",
            hint="Encode the raw file bytes as standard base64 before sending the chunk.",
        ) from None

    if len(data) > HARD_UPLOAD_CHUNK_BYTES:
        raise ToolError(
            message=f"This chunk is larger than {HARD_UPLOAD_CHUNK_BYTES} bytes.",
            hint="Send at most 8 MiB of decoded bytes per call.",
        )
    if total_bytes < len(data):
        raise ToolError(
            message="total_bytes is smaller than the supplied chunk.",
            hint="Use the byte length of the complete file, not the current chunk.",
        )
    minimum_sent = (chunk_index - 1) * MIN_UPLOAD_CHUNK_BYTES + len(data)
    if minimum_sent > total_bytes or (not final and minimum_sent >= total_bytes):
        raise ToolError(
            message="The chunk number and size are inconsistent with total_bytes.",
            hint="Check the total file size and set final=true on its last chunk.",
        )
    if not final and len(data) < MIN_UPLOAD_CHUNK_BYTES:
        raise ToolError(
            message="A non-final chunk must contain at least 5 MiB.",
            hint="Use final=true for the last, smaller chunk.",
        )
    if final and chunk_index == 1 and len(data) != total_bytes:
        raise ToolError(
            message="A one-chunk upload must contain exactly total_bytes.",
            hint="Set final=true only when this chunk contains the complete file.",
        )
    if total_bytes == 0 and (chunk_index != 1 or not final or data):
        raise ToolError(
            message="An empty file must be uploaded as one empty final chunk.",
            hint="Use chunk_index=1, final=true and an empty base64 value.",
        )
    if total_bytes == 0:
        await _writable(clients, target)
        result = await dav.put_new_file(clients.client, clients.creds, target, data, content_type)
        return {
            **result,
            "upload_id": raw_id,
            "chunk_index": 1,
            "bytes": 0,
            "total_bytes": 0,
            "completed": True,
        }

    # The check guards every write of every chunk call, not only the first: a tag set
    # between two calls stops the upload at the next one. It is the destination that is
    # checked, never the temporary upload folder. One guard per tool call, so the checks
    # of one call share a single REPORT.
    if chunk_index == 1:
        await _writable(clients, target)
        await dav.start_chunked_upload(clients.client, clients.creds, target, raw_id)
    await _writable(clients, target)
    await dav.put_upload_chunk(
        clients.client,
        clients.creds,
        target,
        raw_id,
        chunk_index,
        data,
        total_bytes,
        content_type,
    )

    if not final:
        return {
            "path": target,
            "upload_id": raw_id,
            "chunk_index": chunk_index,
            "bytes": len(data),
            "total_bytes": total_bytes,
            "completed": False,
            "next_chunk": chunk_index + 1,
        }

    await _writable(clients, target)
    result = await dav.finish_chunked_upload(
        clients.client, clients.creds, target, raw_id, total_bytes
    )
    return {
        **result,
        "upload_id": raw_id,
        "chunk_index": chunk_index,
        "bytes": len(data),
        "total_bytes": total_bytes,
        "completed": True,
    }


async def _writable(clients: NcClients, target: str) -> None:
    """Refuse a write into what is tagged ``kein-ki`` like a write into a missing folder.

    D-27-01: a destination tagged itself or below a tagged folder gets exactly the refusal
    Nextcloud gives when the parent folder does not exist, from the same factory. That
    includes the edge case of a tagged file under a visible parent folder: "a file already
    exists" would confirm the file outright, while "the parent does not exist" next to a
    visible parent only tells that something is special there. Every refusal differs from
    the 201 a free name would get, so this residual oracle cannot be avoided without
    writing; one wording for all of them is the most consistent (documented in phase 29).

    D-27-02: when the check cannot be answered, nothing is written, fail-closed; an
    unchecked upload into a withheld subtree is never an option.

    No stat before the check: a PROPFIND would itself tell existing from missing.
    """
    scope = await clients.exclusion.scope(clients)
    if scope.state == "unverifiable":
        raise withhold.unavailable_error()
    if scope.excludes(path=target):
        raise dav.parent_missing(target)


async def _visible_stat(
    clients: NcClients,
    target: str,
    known: Mapping[str, Any] | None = None,
    *,
    missing_as_conflict: bool = False,
) -> dict[str, Any]:
    """``dav.stat`` of ``target``, or the error a path that does not exist would get.

    The guard is asked alongside the PROPFIND, so a tagged path costs the same requests as
    a free one. The order of the decisions is fixed: a guard that could not answer wins
    over everything, even over a 404 of the PROPFIND, so an existing and a missing path
    read the same; then the error of the PROPFIND as it would be without any tag; then the
    tag, before any check of the entry's form (folder, type, offset), because each of
    those would tell a withheld entry from a missing one.

    With a ``known`` entry of exactly this path and a file id, the PROPFIND is skipped and
    the guard alone is awaited; the decisions keep their order, only the PROPFIND error
    step has nothing to decide (T-27-92).
    """
    fileid = str(known.get("fileid") or "") if known is not None else ""
    if known is not None and known.get("path") == target and fileid:
        scope = await clients.exclusion.scope(clients)
        if scope.state == "unverifiable":
            raise withhold.unavailable_error()
        if scope.excludes(path=target, fileid=fileid):
            raise dav.not_found(target)
        return {
            "path": target,
            "is_collection": bool(known.get("is_collection")),
            "content_type": str(known.get("content_type") or ""),
            "size": int(known.get("size") or 0),
            "etag": str(known.get("etag") or ""),
            "fileid": fileid,
        }

    scope, info = await asyncio.gather(
        clients.exclusion.scope(clients),
        dav.stat(clients.client, clients.creds, target),
        return_exceptions=True,
    )
    if isinstance(scope, BaseException):
        raise scope
    if scope.state == "unverifiable":
        raise withhold.unavailable_error()
    if isinstance(info, BaseException):
        if missing_as_conflict and isinstance(info, ToolError) and info.reason == REASON_UNKNOWN_ID:
            raise _update_conflict(target) from None
        raise info
    if scope.excludes(path=target, fileid=str(info.get("fileid") or "") or None):
        if missing_as_conflict:
            # One sentence for every target the caller may not see: a tagged file, a
            # file below a tagged folder and a deleted file answer identically, so the
            # conflict carries no existence oracle (the read path answers all three
            # with "not found" for the same reason).
            raise _update_conflict(target)
        raise dav.not_found(target)
    return info


def _is_text(content_type: str) -> bool:
    base = content_type.split(";", 1)[0].strip().lower()
    return (
        base.startswith("text/")
        or base in _TEXT_TYPES
        or any(base.endswith(suffix) for suffix in _TEXT_SUFFIXES)
    )


def _decode(data: bytes, path: str) -> tuple[str, int]:
    """Decode UTF-8, tolerating a multi byte character cut by the range boundary."""
    try:
        return data.decode("utf-8"), len(data)
    except UnicodeDecodeError as exc:
        tail_cut = exc.start > 0 and exc.start >= len(data) - 3
        if tail_cut:
            try:
                return data[: exc.start].decode("utf-8"), exc.start
            except UnicodeDecodeError:
                pass
        raise ToolError(
            message=f"{path} is not valid UTF-8 text.",
            hint="Nextcloud reports this file as text, but its bytes are not UTF-8.",
        ) from None
