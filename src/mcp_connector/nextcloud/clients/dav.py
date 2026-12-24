"""WebDAV client: SEARCH, PROPFIND, ranged GET, create-only file uploads,
and create-only folder creation (MKCOL without a body).

The ordinary file write is a PUT that carries ``If-None-Match: *``. Large binary uploads use
Nextcloud's private chunk directory and one final MOVE with ``Overwrite: F``; that MOVE only
assembles a new file and can never replace an existing target. The other MOVE is
:func:`move_file`, which relocates one unchanged file to a free name. No tool exposes delete,
copy, rename, property editing, or an overwrite mode. The precondition is evaluated by Nextcloud in
the same request, which is why this client does no PROPFIND probe before a create-only PUT.

Status handling follows two rules from the research: never repeat a failed
authentication (Nextcloud counts failures per source IP and slows down every user of the
server afterwards), and never let a redirect pass silently (the auth header would go to a
foreign host or vanish).
"""

import asyncio
import hashlib
import re
from collections.abc import AsyncIterable, Sequence
from posixpath import dirname
from typing import Any, Literal
from urllib.parse import quote, unquote, urlsplit

import httpx
from lxml import etree

from ... import config, ids
from ...errors import (
    REASON_PERMISSION_DENIED,
    REASON_TIMEOUT,
    REASON_UNKNOWN_ID,
    REASON_UNREACHABLE,
    ConflictError,
    ToolError,
)
from ..credentials import Credentials
from . import xml

DAV_FILES_PREFIX = "/remote.php/dav/files/"
DAV_UPLOADS_PREFIX = "/remote.php/dav/uploads/"

#: Digits, and only ASCII ones. ``str.isdigit`` also accepts a superscript two and an
#: Arabic-Indic digit, and neither is a file id Nextcloud ever handed out. This is the
#: backstop behind ``provider_map._DIGITS`` (review finding WR-02): the one lookup that
#: takes an identifier straight from a model refuses the same set on both layers.
_DIGITS = re.compile(r"[0-9]+")

#: The search endpoint is the DAV root, not the files path: Nextcloud's search backend
#: reports an empty arbiter path, so every other target answers 405.
DAV_ROOT_PATH = "/remote.php/dav/"

#: How many file ids one SEARCH of ``paths_of_fileids`` asks for. Nextcloud refuses a
#: query with more than 100 operators (see ``build_search_body``); a block costs one
#: ``d:or`` plus one ``d:eq`` per id, so 50 ids stay well below that limit.
FILEID_BLOCK = 50

_NOT_FOUND_HINT = "List the parent folder first to get the exact spelling of the path."
_PARENT_HINT = (
    "Create the missing folder first, in Nextcloud or with files_create_folder where that "
    "tool is offered (parents=true creates the whole chain), and check that no file stands "
    "in the path."
)


def not_found(path: str) -> ToolError:
    """The error of a path Nextcloud does not know: a 404 on a read.

    The one source of this sentence (D-27-01). A real 404 and an entry the exclusion
    guard withholds answer with the same object, so the two cannot be told apart; the
    paired tests of phase 28 compare them byte for byte.
    """
    return ToolError(
        message=f"File not found: {path}.",
        hint=_NOT_FOUND_HINT,
        reason=REASON_UNKNOWN_ID,
    )


def parent_missing(path: str) -> ToolError:
    """The error of an upload whose parent folder is missing: a 404 or 409 on a write.

    The one source of this sentence (D-27-01), shared by the create-only PUT, the chunked
    upload and every upload the exclusion guard refuses, for the same reason as
    :func:`not_found`.
    """
    parent = dirname(path) or "/"
    return ToolError(
        message=f"The parent folder {parent} of {path} does not exist.",
        hint=_PARENT_HINT,
        reason=REASON_UNKNOWN_ID,
    )


def name_rejected(path: str) -> ToolError:
    """The error of a folder name Nextcloud does not accept: a 400 on a folder request.

    The one source of this sentence, shared by the MKCOL and by the read that counts the
    missing folders of a chain, where an invalid name answers 400 before anything exists.
    """
    return ToolError(
        message=f"Nextcloud does not accept the folder name in {path}.",
        hint=(
            "Avoid reserved names such as .htaccess, a backslash, a trailing space or "
            "dot, and very long names."
        ),
    )


_STAT_PROPS = (
    f"{{{xml.DAV}}}getcontentlength",
    f"{{{xml.DAV}}}getcontenttype",
    f"{{{xml.DAV}}}getlastmodified",
    f"{{{xml.DAV}}}getetag",
    f"{{{xml.DAV}}}resourcetype",
    f"{{{xml.OC}}}fileid",
    f"{{{xml.OC}}}permissions",
)

#: The two properties folder creation reads, and nothing else: is there a folder, and
#: which id does it have. No rights pre-check, the 403 is the answer (D-31-05).
_PROBE_PROPS = (
    f"{{{xml.DAV}}}resourcetype",
    f"{{{xml.OC}}}fileid",
)

#: Selected for every search hit. Only queryable properties may appear in the comparison,
#: but any property may be selected, which is why the size and the type are in here.
_SEARCH_PROPS = (
    f"{{{xml.DAV}}}displayname",
    f"{{{xml.DAV}}}getcontenttype",
    f"{{{xml.DAV}}}getlastmodified",
    f"{{{xml.DAV}}}getcontentlength",
    f"{{{xml.DAV}}}getetag",
    f"{{{xml.DAV}}}resourcetype",
    f"{{{xml.OC}}}fileid",
)

#: A folder listing additionally reports the recursive folder size and the permission
#: string, so a caller sees what it may do with an entry before it tries.
_LIST_PROPS = (
    *_SEARCH_PROPS,
    f"{{{xml.OC}}}size",
    f"{{{xml.OC}}}permissions",
)

_PATH_HINT = (
    "Use an absolute path inside the user's own files, for example /Docs/notes.md. "
    "Parent references and backslashes are not accepted."
)

_TERM_HINT = "Give at least one word from the file or folder name, for example 'budget'."


def safe_path(path: str) -> str:
    """Return a normalised absolute path or raise (threat T-01-09, path traversal).

    Runs before any request is built, so an unsafe path never reaches Nextcloud.
    """
    raw = (path or "").strip()
    if not raw:
        raise ToolError(message="No path was given.", hint=_PATH_HINT)
    if "\\" in raw:
        raise ToolError(
            message=f"The path {raw!r} contains a backslash.",
            hint=_PATH_HINT,
        )
    if any(ord(char) < 32 or ord(char) == 127 for char in raw):
        raise ToolError(
            message="The path contains a control character.",
            hint=_PATH_HINT,
        )

    segments: list[str] = []
    for segment in raw.split("/"):
        if segment in ("", "."):
            continue
        if segment == "..":
            raise ToolError(
                message=f"The path {raw!r} points outside the user's files.",
                hint=_PATH_HINT,
            )
        segments.append(segment)
    requested = "/" + "/".join(segments)
    root = config.files_root()
    if root == "/":
        return requested
    # A configured root becomes the virtual `/` for agents: `/scan.pdf` means a file below
    # the bound directory, while its explicit absolute spelling remains accepted as well.
    if within(requested, root):
        return requested
    return root if requested == "/" else f"{root}{requested}"


def files_url(creds: Credentials, path: str) -> str:
    """Build the WebDAV URL of a file in the user's own home."""
    user = quote(creds.account, safe="")
    return f"{creds.base_url}{DAV_FILES_PREFIX}{user}{quote(safe_path(path), safe='/')}"


def _stat_body() -> bytes:
    """Build the PROPFIND body with lxml; never with an f-string (threat T-01-11)."""
    root = etree.Element(
        f"{{{xml.DAV}}}propfind",
        nsmap={"d": xml.DAV, "oc": xml.OC, "nc": xml.NC},
    )
    prop = etree.SubElement(root, f"{{{xml.DAV}}}prop")
    for name in _STAT_PROPS:
        etree.SubElement(prop, name)
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


async def stat(client: httpx.AsyncClient, creds: Credentials, path: str) -> dict:
    """Read the metadata of one entry: size, mimetype, etag, fileid, permissions."""
    target = safe_path(path)
    response = await client.request(
        "PROPFIND",
        files_url(creds, target),
        headers={"Depth": "0", "Content-Type": "application/xml"},
        content=_stat_body(),
        auth=creds.auth(),
    )
    _check(response, target)

    entries = xml.parse_multistatus(response.content)
    if not entries:
        raise ToolError(
            message=f"Nextcloud returned no properties for {target}.",
            hint="Ask the user to check the path in Nextcloud, then try again.",
        )
    props = entries[0][1]
    resourcetype = props.get(f"{{{xml.DAV}}}resourcetype", "")
    return {
        "path": target,
        "size": int(props.get(f"{{{xml.DAV}}}getcontentlength") or 0),
        "content_type": props.get(f"{{{xml.DAV}}}getcontenttype", ""),
        "last_modified": props.get(f"{{{xml.DAV}}}getlastmodified", ""),
        "etag": props.get(f"{{{xml.DAV}}}getetag", ""),
        "fileid": props.get(f"{{{xml.OC}}}fileid", ""),
        "permissions": props.get(f"{{{xml.OC}}}permissions", ""),
        "is_collection": f"{{{xml.DAV}}}collection" in resourcetype,
        # The server's clock at this answer, the reference for last_modified (ETAG-01).
        "server_date": response.headers.get("date", ""),
    }


def _probe_body() -> bytes:
    """Build the lean PROPFIND body of :func:`probe_folder` with lxml (threat T-01-11)."""
    root = etree.Element(
        f"{{{xml.DAV}}}propfind",
        nsmap={"d": xml.DAV, "oc": xml.OC},
    )
    prop = etree.SubElement(root, f"{{{xml.DAV}}}prop")
    for name in _PROBE_PROPS:
        etree.SubElement(prop, name)
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


#: The body of the one 500 that is a refused name and no outage (see ``_is_blocked_name``).
_SABRE = "http://sabredav.org/ns"
_BLOCKED_EXCEPTION = r"OCP\Files\ForbiddenException"
_BLOCKED_MESSAGE = "Invalid path"


def _is_blocked_name(response: httpx.Response) -> bool:
    """Whether a 500 is Nextcloud refusing to read a name of its block list.

    Measured live on 35.0.0 (plan 31-05): a PROPFIND on ``.htaccess`` does not answer 400
    like the MKCOL does, the storage throws and sabre passes it on as a 500 with exactly
    this exception and the message ``Invalid path: <path>``. Read as a server error, the
    caller would be told to retry a name that never works. Only that one body counts: any
    other 500, and a body that cannot be parsed, stays the server error it is. Nothing of
    the body reaches a message.
    """
    if response.status_code != 500 or not response.content:
        return False
    try:
        root = xml.parse_root(response.content)
    except ToolError:
        return False
    exception = (root.findtext(f"{{{_SABRE}}}exception") or "").strip()
    message = (root.findtext(f"{{{_SABRE}}}message") or "").strip()
    return exception == _BLOCKED_EXCEPTION and message.startswith(_BLOCKED_MESSAGE)


async def probe_folder(
    client: httpx.AsyncClient,
    creds: Credentials,
    path: str,
) -> dict[str, Any] | None:
    """Read whether a node exists and is a folder, plus its file id; ``None`` when missing.

    The read of folder creation, kept apart from :func:`stat` for two reasons. It asks for
    the node type and the id only: no rights pre-check, the 403 is the answer (D-31-05).
    And it names the answers a chain of missing folders meets and ``_check`` has no
    sentence for: 409 is a node below a file and counts as missing like a 404, 400 is a
    name Nextcloud refuses before anything exists, and so is the 500 of a blocked name
    (:func:`_is_blocked_name`).
    """
    target = safe_path(path)
    response = await client.request(
        "PROPFIND",
        files_url(creds, target),
        headers={"Depth": "0", "Content-Type": "application/xml"},
        content=_probe_body(),
        auth=creds.auth(),
    )
    if response.status_code in (404, 409):
        return None
    if response.status_code == 400 or _is_blocked_name(response):
        raise name_rejected(target)
    _check(response, target)

    entries = xml.parse_multistatus(response.content)
    if not entries:
        raise ToolError(
            message=f"Nextcloud returned no properties for {target}.",
            hint="Ask the user to check the path in Nextcloud, then try again.",
        )
    props = entries[0][1]
    return {
        "path": target,
        "is_collection": f"{{{xml.DAV}}}collection" in props.get(f"{{{xml.DAV}}}resourcetype", ""),
        "fileid": props.get(f"{{{xml.OC}}}fileid", ""),
    }


async def get_range(
    client: httpx.AsyncClient,
    creds: Credentials,
    path: str,
    offset: int = 0,
    limit: int | None = None,
) -> bytes:
    """GET a file, optionally only the byte window ``[offset, offset+limit)``.

    A server or proxy may ignore the Range header and answer 200 with the whole body.
    In that case the window is cut out locally: returning the full body would flood the
    context window and make the caller's ``truncated``/``next_offset`` bookkeeping lie
    about the slice it asked for (WR-05).
    """
    target = safe_path(path)
    headers: dict[str, str] = {}
    if offset > 0 or limit is not None:
        end = "" if limit is None else str(offset + limit - 1)
        headers["Range"] = f"bytes={offset}-{end}"

    # Bound memory even when a proxy ignores Range. Discard the prefix and stop reading
    # once the requested window has arrived rather than buffering the complete file.
    headers["Accept-Encoding"] = "identity"
    async with client.stream(
        "GET", files_url(creds, target), headers=headers, auth=creds.auth()
    ) as response:
        _check(response, target)
        content_range = response.headers.get("Content-Range")
        if response.status_code == 206 and content_range:
            match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+|\*)", content_range)
            if (
                match is None
                or int(match[1]) != offset
                or int(match[2]) < offset
                or (limit is not None and int(match[2]) >= offset + limit)
            ):
                raise ToolError(
                    message="Nextcloud returned a different byte range than requested.",
                    hint="Retry the same offset; check the proxy if this repeats.",
                )
        skip = offset if response.status_code == 200 else 0
        result = bytearray()
        async for chunk in response.aiter_bytes(chunk_size=64 * 1024):
            if skip:
                consumed = min(skip, len(chunk))
                skip -= consumed
                chunk = chunk[consumed:]
            remaining = None if limit is None else limit - len(result)
            result.extend(chunk if remaining is None else chunk[:remaining])
            if limit is not None and len(result) >= limit:
                break
        return bytes(result)


def search_scope(creds: Credentials, folder: str = "/") -> str:
    """Return the search scope: the configured sandbox, or one folder below it.

    The scope is never built from a parameter alone. The user segment comes from the auth
    channel and the folder part runs through :func:`safe_path` first, so a search cannot
    reach into another account or outside ``NC_MCP_FILES_ROOT`` (threat T-01-32).

    The user segment is ``creds.account``, the Nextcloud user id and not the login name
    (issue 60), and it is quoted like everywhere else in this package (WR-10). This was the
    single place that wrote it into a path unquoted, which was harmless while the value
    came from the environment and stopped being harmless in the ExApp mode, where it comes
    out of ``AUTHORIZATION-APP-API``: a slash or a dot segment in the user id would have
    produced a scope outside the caller's own home. Nextcloud forbids a slash in a user
    id, so the chain hung on a promise of a foreign component; a space, which Nextcloud
    does allow, already produced two different spellings of the same path in one request.

    The XML text around it stays unescaped on purpose: the verified example in the
    Nextcloud documentation writes the plain path, and lxml escapes whatever XML needs.
    """
    target = safe_path(folder)
    suffix = "" if target == "/" else target
    return f"/files/{quote(creds.account, safe='')}{suffix}"


def build_search_body(
    scope: str,
    term: str,
    limit: int,
    props: Sequence[str] = _SEARCH_PROPS,
) -> bytes:
    """Build the basicsearch body of a name search; with lxml, never with a string.

    Two things in here are not cosmetic. The term becomes element *text*, so an ampersand
    or an angle bracket in a model generated query is escaped by lxml instead of closing a
    tag (threat T-01-30). And the limit is always written: without it Nextcloud silently
    caps at 100 results, which would make a truncated answer indistinguishable from a
    complete one.

    The query tree stays flat, one comparison, no matter how long the term is. Nextcloud
    refuses a query with more than 100 operators, and a tree built from user input is the
    only way to get near that number.
    """
    needle = (term or "").strip()
    if not needle:
        raise ToolError(message="The search term is empty.", hint=_TERM_HINT)
    if limit < 1:
        raise ToolError(
            message=f"The result limit must be at least 1 (got {limit}).",
            hint="Leave the limit out to use the default.",
        )

    root = etree.Element(
        f"{{{xml.DAV}}}searchrequest",
        nsmap={"d": xml.DAV, "oc": xml.OC, "nc": xml.NC},
    )
    basic = etree.SubElement(root, f"{{{xml.DAV}}}basicsearch")

    select = etree.SubElement(basic, f"{{{xml.DAV}}}select")
    prop = etree.SubElement(select, f"{{{xml.DAV}}}prop")
    for name in props:
        etree.SubElement(prop, name)

    from_element = etree.SubElement(basic, f"{{{xml.DAV}}}from")
    scope_element = etree.SubElement(from_element, f"{{{xml.DAV}}}scope")
    href = etree.SubElement(scope_element, f"{{{xml.DAV}}}href")
    href.text = scope
    depth = etree.SubElement(scope_element, f"{{{xml.DAV}}}depth")
    depth.text = "infinity"

    where = etree.SubElement(basic, f"{{{xml.DAV}}}where")
    like = etree.SubElement(where, f"{{{xml.DAV}}}like")
    like_prop = etree.SubElement(like, f"{{{xml.DAV}}}prop")
    etree.SubElement(like_prop, f"{{{xml.DAV}}}displayname")
    literal = etree.SubElement(like, f"{{{xml.DAV}}}literal")
    # The percent signs are the wildcards of the search itself. A term that contains one
    # widens the match; it cannot leave the comparison, because Nextcloud binds the
    # literal as a query parameter.
    literal.text = f"%{needle}%"

    etree.SubElement(basic, f"{{{xml.DAV}}}orderby")

    limit_element = etree.SubElement(basic, f"{{{xml.DAV}}}limit")
    nresults = etree.SubElement(limit_element, f"{{{xml.DAV}}}nresults")
    nresults.text = str(limit)

    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


def build_fileid_body(scope: str, fileid: str, props: Sequence[str] = _SEARCH_PROPS) -> bytes:
    """Build the basicsearch body that turns a file id back into a path.

    ``oc:fileid`` is a queryable property of the Nextcloud search backend, verified against
    a running Nextcloud 34: one SEARCH answers what a recursive PROPFIND would need a walk
    of the whole home directory for.

    The id becomes element text, so lxml escapes it, and the caller has already refused
    anything that is not a number. Two guards for one value is cheap here: this is the one
    lookup that takes an identifier straight from a model.
    """
    number = (fileid or "").strip()
    if not _DIGITS.fullmatch(number):
        shown = ids.shown_value(fileid)
        raise ToolError(
            message=(
                f"{shown} is not a numeric Nextcloud file id."
                if shown is not None
                else "The given id is not a numeric Nextcloud file id."
            ),
            hint="Use an id from a search tool, for example file:4711.",
        )
    return _fileids_body(scope, [number], props)


def build_fileids_body(
    scope: str, fileids: Sequence[str], props: Sequence[str] = _SEARCH_PROPS
) -> bytes:
    """Build the basicsearch body that turns several file ids into paths with one SEARCH.

    The comparison is one ``d:or`` over one ``d:eq`` per id, and ``nresults`` is the
    number of ids. One id is the body of :func:`build_fileid_body` exactly, without a
    one-armed ``d:or``. Every id has to be ASCII digits (``ValueError`` otherwise); the
    caller keeps a block at :data:`FILEID_BLOCK` ids, below the operator limit.
    """
    if not fileids:
        raise ValueError("build_fileids_body needs at least one file id")
    for fileid in fileids:
        if not _DIGITS.fullmatch(fileid):
            raise ValueError(f"{fileid!r} is not a numeric Nextcloud file id")
    if len(fileids) == 1:
        return build_fileid_body(scope, fileids[0], props)
    return _fileids_body(scope, fileids, props)


def _fileids_body(scope: str, numbers: Sequence[str], props: Sequence[str]) -> bytes:
    """The shared lxml body of both file id lookups; ``numbers`` are checked digits."""
    root = etree.Element(
        f"{{{xml.DAV}}}searchrequest",
        nsmap={"d": xml.DAV, "oc": xml.OC, "nc": xml.NC},
    )
    basic = etree.SubElement(root, f"{{{xml.DAV}}}basicsearch")

    select = etree.SubElement(basic, f"{{{xml.DAV}}}select")
    prop = etree.SubElement(select, f"{{{xml.DAV}}}prop")
    for name in props:
        etree.SubElement(prop, name)

    from_element = etree.SubElement(basic, f"{{{xml.DAV}}}from")
    scope_element = etree.SubElement(from_element, f"{{{xml.DAV}}}scope")
    href = etree.SubElement(scope_element, f"{{{xml.DAV}}}href")
    href.text = scope
    depth = etree.SubElement(scope_element, f"{{{xml.DAV}}}depth")
    depth.text = "infinity"

    where = etree.SubElement(basic, f"{{{xml.DAV}}}where")
    parent = where if len(numbers) == 1 else etree.SubElement(where, f"{{{xml.DAV}}}or")
    for number in numbers:
        equals = etree.SubElement(parent, f"{{{xml.DAV}}}eq")
        eq_prop = etree.SubElement(equals, f"{{{xml.DAV}}}prop")
        etree.SubElement(eq_prop, f"{{{xml.OC}}}fileid")
        literal = etree.SubElement(equals, f"{{{xml.DAV}}}literal")
        literal.text = number

    etree.SubElement(basic, f"{{{xml.DAV}}}orderby")

    limit_element = etree.SubElement(basic, f"{{{xml.DAV}}}limit")
    nresults = etree.SubElement(limit_element, f"{{{xml.DAV}}}nresults")
    nresults.text = str(len(numbers))

    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


async def find_by_fileid(
    client: httpx.AsyncClient,
    creds: Credentials,
    fileid: str,
) -> dict[str, Any] | None:
    """Return the entry of one file id inside the user's own home, or ``None``.

    ``None`` and not an exception: a file id that belongs to no file is an ordinary
    outcome (the file was deleted, or it lives in a share this account lost), and the
    caller words that better than this layer could.

    The scope is the user's own home, so an id from another account resolves to nothing
    here even before Nextcloud applies its own permission check.
    """
    response = await client.request(
        "SEARCH",
        f"{creds.base_url}{DAV_ROOT_PATH}",
        headers={"Content-Type": "text/xml"},
        content=build_fileid_body(search_scope(creds), fileid),
        auth=creds.auth(),
    )
    _check(response, f"the file with id {fileid}")
    entries = parse_entries(response.content, creds)
    return entries[0] if entries else None


async def paths_of_fileids(
    client: httpx.AsyncClient,
    creds: Credentials,
    fileids: Sequence[str],
) -> dict[str, str]:
    """Map file ids onto absolute home paths, one SEARCH per block of ids.

    An id that is missing from the result lies outside ``NC_MCP_FILES_ROOT`` or no longer
    exists: the search scope is the sandbox, and ``parse_entries`` drops every href
    outside it on top. Ids Nextcloud answers without having been asked are ignored.

    Every id must be ASCII digits; anything else raises ``ValueError`` before a request
    goes out. Duplicates are asked once, blocks of :data:`FILEID_BLOCK` ids run in
    parallel, and a failing block raises for the whole call: the callers treat that as
    "not verifiable" and withhold, never as "not found". Nothing is cached, the answer
    belongs to this call (contract gate: three module caches, no more).
    """
    for fileid in fileids:
        if not _DIGITS.fullmatch(fileid):
            raise ValueError(f"{fileid!r} is not a numeric Nextcloud file id")
    wanted = list(dict.fromkeys(fileids))
    if not wanted:
        return {}

    scope = search_scope(creds)
    blocks = [wanted[start : start + FILEID_BLOCK] for start in range(0, len(wanted), FILEID_BLOCK)]
    answers = await asyncio.gather(*(_search_fileids(client, creds, scope, b) for b in blocks))

    asked = set(wanted)
    return {
        entry["fileid"]: entry["path"]
        for entries in answers
        for entry in entries
        if entry["fileid"] in asked
    }


async def entries_of_fileids(
    client: httpx.AsyncClient,
    creds: Credentials,
    fileids: Sequence[str],
) -> dict[str, dict[str, Any] | None]:
    """Map file ids onto their full entries, one SEARCH per block of ids (plan 27-09).

    The batch form of :func:`find_by_fileid`, for a caller that needs several of them in
    one tool call (the file excerpts of one ``prepare_context`` bundle). Same checks as
    :func:`paths_of_fileids` (ASCII digits or ``ValueError`` before any request, duplicates
    asked once, blocks of :data:`FILEID_BLOCK`), same scope as the single lookup, so the
    sandbox holds in the query and again in the path check below.

    The answer has three states per id, and the difference is load bearing:

    * an entry: the first response Nextcloud gave for that id, exactly the one
      :func:`find_by_fileid` returns (``entries[0]``);
    * ``None``: the id is certainly not there. Either the first response for it lies
      outside the home or ``NC_MCP_FILES_ROOT``, or the block came back with fewer
      responses than ``nresults``, so nothing was cut off and a missing id is missing;
    * absent: not known. A block that filled its ``nresults`` may have lost an id to a
      doubled entry of another one, which the single lookup with ``nresults`` 1 would
      still have found; the caller has to ask that id on its own.

    Nothing is cached, the answer belongs to this call (E3, D-25-05); a failing block
    raises for the whole call.
    """
    for fileid in fileids:
        if not _DIGITS.fullmatch(fileid):
            raise ValueError(f"{fileid!r} is not a numeric Nextcloud file id")
    wanted = list(dict.fromkeys(fileids))
    if not wanted:
        return {}

    scope = search_scope(creds)
    blocks = [wanted[start : start + FILEID_BLOCK] for start in range(0, len(wanted), FILEID_BLOCK)]
    answers = await asyncio.gather(
        *(_search_fileid_entries(client, creds, scope, b) for b in blocks)
    )
    found: dict[str, dict[str, Any] | None] = {}
    for answer in answers:
        found.update(answer)
    return found


async def _search_fileid_entries(
    client: httpx.AsyncClient,
    creds: Credentials,
    scope: str,
    block: Sequence[str],
) -> dict[str, dict[str, Any] | None]:
    """One SEARCH of :func:`entries_of_fileids`, read response by response."""
    response = await client.request(
        "SEARCH",
        f"{creds.base_url}{DAV_ROOT_PATH}",
        headers={"Content-Type": "text/xml"},
        content=build_fileids_body(scope, block),
        auth=creds.auth(),
    )
    _check(response, "the searched file ids")
    responses = xml.parse_multistatus(response.content)
    home = _home_prefix(creds)
    asked = set(block)
    found: dict[str, dict[str, Any] | None] = {}
    for href, props in responses:
        fileid = props.get(f"{{{xml.OC}}}fileid", "")
        if fileid not in asked or fileid in found:
            continue
        path = _home_path_of(href, home)
        found[fileid] = _entry(path, props) if path is not None and in_files_root(path) else None
    if len(responses) < len(block):
        for fileid in block:
            found.setdefault(fileid, None)
    return found


async def _search_fileids(
    client: httpx.AsyncClient,
    creds: Credentials,
    scope: str,
    block: Sequence[str],
) -> list[dict[str, Any]]:
    """One SEARCH of ``paths_of_fileids``: one block of checked ids inside ``scope``."""
    response = await client.request(
        "SEARCH",
        f"{creds.base_url}{DAV_ROOT_PATH}",
        headers={"Content-Type": "text/xml"},
        content=build_fileids_body(scope, block),
        auth=creds.auth(),
    )
    _check(response, "the searched file ids")
    return parse_entries(response.content, creds)


def _list_body() -> bytes:
    """Build the PROPFIND body of a folder listing; with lxml, never with a string."""
    root = etree.Element(
        f"{{{xml.DAV}}}propfind",
        nsmap={"d": xml.DAV, "oc": xml.OC, "nc": xml.NC},
    )
    prop = etree.SubElement(root, f"{{{xml.DAV}}}prop")
    for name in _LIST_PROPS:
        etree.SubElement(prop, name)
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


async def search(
    client: httpx.AsyncClient,
    creds: Credentials,
    scope: str,
    term: str,
    limit: int,
) -> list[dict[str, Any]]:
    """Search names below ``scope`` and return the stable entry shape, one request.

    ``text/xml`` and not ``application/xml``: that is the content type the Nextcloud
    documentation uses for SEARCH, and the search backend is the pickier of the two paths.
    """
    response = await client.request(
        "SEARCH",
        f"{creds.base_url}{DAV_ROOT_PATH}",
        headers={"Content-Type": "text/xml"},
        content=build_search_body(scope, term, limit),
        auth=creds.auth(),
    )
    _check(response, scope)
    return parse_entries(response.content, creds)


async def propfind_children(
    client: httpx.AsyncClient,
    creds: Credentials,
    path: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """List one folder with Depth 1 and return ``(the folder itself, its children)``.

    Depth 1 answers with the collection *and* its direct children, so the entry of the
    folder itself has to be dropped from the listing. It is matched by path rather than by
    position: the answer is a set of responses, and relying on the first one being the
    parent is an assumption the protocol does not make.

    The folder entry is returned instead of being thrown away, because the caller needs it
    to tell a file from a folder without a second request: Depth 1 on a file answers with
    that file alone, which would otherwise look like an empty folder.
    """
    target = safe_path(path)
    response = await client.request(
        "PROPFIND",
        files_url(creds, target),
        headers={"Depth": "1", "Content-Type": "application/xml"},
        content=_list_body(),
        auth=creds.auth(),
    )
    _check(response, target)

    entries = parse_entries(response.content, creds)
    itself = next((entry for entry in entries if entry["path"] == target), None)
    if itself is None:
        raise ToolError(
            message=f"Nextcloud returned no properties for {target}.",
            hint="Ask the user to check the path in Nextcloud, then try again.",
        )
    children = [entry for entry in entries if entry["path"] != target]
    return itself, children


def parse_entries(body: str | bytes, creds: Credentials) -> list[dict[str, Any]]:
    """Map a Multi-Status onto file entries, dropping everything outside the user's home.

    A href that does not sit below this user's files directory is not an answer to any
    question this client asks, so it is skipped instead of turned into a path that would
    later be sent back to Nextcloud.
    """
    home = _home_prefix(creds)
    entries: list[dict[str, Any]] = []
    for href, props in xml.parse_multistatus(body):
        path = _home_path_of(href, home)
        if path is None or not in_files_root(path):
            continue
        entries.append(_entry(path, props))
    return entries


def home_entries(body: str | bytes, creds: Credentials) -> list[tuple[str | None, dict[str, str]]]:
    """Map a Multi-Status onto ``(path, props)`` pairs, one per ``d:response``, unfiltered.

    Built for the answer of a ``REPORT oc:filter-files``: a tagged ancestor above
    ``NC_MCP_FILES_ROOT`` has to take effect on everything below it, so unlike
    ``parse_entries`` nothing is dropped by the sandbox here.

    Nothing is dropped silently either. A href that does not map onto this user's home,
    or whose path carries a backslash, a control character or a dot segment, comes back
    with the path ``None``. The caller has to turn that into "not verifiable" and never
    into an empty set, because a set with a hole in it would read as "nothing tagged".
    A ``ToolError`` from an unparsable body is left to the caller as well.
    """
    home = _home_prefix(creds)
    entries: list[tuple[str | None, dict[str, str]]] = []
    for href, props in xml.parse_multistatus(body):
        path = _home_path_of(href, home)
        if path is not None and not _plain_path(path):
            path = None
        entries.append((path, props))
    return entries


def within(path: str, root: str) -> bool:
    """The one segment rule of this project: is ``path`` the root or below it?

    Shared by the sandbox (``NC_MCP_FILES_ROOT``) and the exclusion guard (EXCL-02), so
    both draw the same boundary: ``/A/kein`` covers ``/A/kein/x`` but not ``/A/keine``.
    """
    return root == "/" or path == root or path.startswith(root + "/")


def in_files_root(path: str) -> bool:
    """Check a returned absolute path without remapping it into the virtual root."""
    return _plain_path(path) and within(path, config.files_root())


def _plain_path(path: str) -> bool:
    """Refuse backslashes, control characters, dot segments and empty segments.

    The empty segment (``//``) is a string check on purpose (IN-03): a split into
    segments would also see one in ``/`` itself, which is the one valid path that has it.
    """
    if "\\" in path or any(ord(char) < 32 or ord(char) == 127 for char in path):
        return False
    if "//" in path:
        return False
    return not any(part in (".", "..") for part in path.split("/"))


def _home_prefix(creds: Credentials) -> str:
    """The decoded path of this user's files directory, the prefix every href must carry.

    Nextcloud writes the user id into every href, so this is ``creds.account`` and not the
    login name (issue 60). Unquoted on purpose: :func:`_home_path_of` compares against the
    href decoded segment by segment, and a quoted id would miss every id with a space.
    """
    return f"{urlsplit(creds.base_url).path.rstrip('/')}{DAV_FILES_PREFIX}{creds.account}"


def _home_path_of(href: str, home: str) -> str | None:
    """Return the path inside the user's home, or ``None`` if the href is somewhere else.

    The href is decoded one segment at a time (IN-02). Decoding the whole path at once
    would turn ``A%2Fkein``, one folder whose name contains a slash, into the two
    segments ``A`` and ``kein`` and so move the segment boundary that the sandbox and the
    exclusion guard both rely on. A segment that decodes to a slash or a NUL is therefore
    refused outright; since no decoded segment carries a slash after that, every slash of
    the joined path is a real separator of the href.
    """
    segments = [unquote(segment) for segment in urlsplit(href).path.split("/")]
    if any("/" in segment or "\x00" in segment for segment in segments):
        return None
    raw = "/".join(segments)
    if not raw.startswith(home):
        return None
    rest = raw[len(home) :]
    if rest and not rest.startswith("/"):
        # "alicexyz" starts with "alice" but is a different account.
        return None
    return rest.rstrip("/") or "/"


def _entry(path: str, props: dict[str, str]) -> dict[str, Any]:
    """One stable dict per file or folder. Missing properties become empty, never None."""
    resourcetype = props.get(f"{{{xml.DAV}}}resourcetype", "")
    raw_size = props.get(f"{{{xml.DAV}}}getcontentlength") or props.get(f"{{{xml.OC}}}size") or ""
    return {
        "path": path,
        "name": props.get(f"{{{xml.DAV}}}displayname") or path.rsplit("/", 1)[-1] or "/",
        "is_collection": f"{{{xml.DAV}}}collection" in resourcetype,
        "size": int(raw_size) if raw_size.isdigit() else 0,
        "content_type": props.get(f"{{{xml.DAV}}}getcontenttype", ""),
        "last_modified": props.get(f"{{{xml.DAV}}}getlastmodified", ""),
        "etag": props.get(f"{{{xml.DAV}}}getetag", ""),
        "fileid": props.get(f"{{{xml.OC}}}fileid", ""),
        "permissions": props.get(f"{{{xml.OC}}}permissions", ""),
    }


async def put_new_file(
    client: httpx.AsyncClient,
    creds: Credentials,
    path: str,
    data: bytes,
    content_type: str,
) -> dict:
    """PUT a file that must not exist yet and return path, etag and ``created``.

    ``X-NC-WebDAV-AutoMkcol`` is deliberately not set: creating a missing parent folder is
    a second write that is not part of the tool contract, and a silent one at that.
    """
    target = safe_path(path)
    response = await client.put(
        files_url(creds, target),
        content=data,
        headers={"If-None-Match": "*", "Content-Type": content_type},
        auth=creds.auth(),
    )
    _check_write(response, target)
    return {
        "path": target,
        "etag": response.headers.get("etag", ""),
        "created": True,
    }


async def put_new_file_stream(
    client: httpx.AsyncClient,
    creds: Credentials,
    path: str,
    data: AsyncIterable[bytes],
    content_type: str,
    content_length: int | None = None,
) -> dict:
    """Stream a create-only PUT without buffering the complete file in this process."""
    target = safe_path(path)
    # The headers stay one literal dict so the no-destructive-calls gate can read the
    # If-None-Match precondition straight off this call site.
    length = {} if content_length is None else {"Content-Length": str(content_length)}
    response = await client.put(
        files_url(creds, target),
        content=data,
        headers={"If-None-Match": "*", "Content-Type": content_type, **length},
        auth=creds.auth(),
    )
    _check_write(response, target)
    return {
        "path": target,
        "etag": response.headers.get("etag", ""),
        "created": True,
    }


#: Exactly one strong quoted validator. SabreDAV's precondition check skips an empty
#: ``If-Match`` entirely and honours ``*`` and comma lists, so anything but this shape
#: would silently disarm the compare-and-swap the update tool advertises.
_STRONG_ETAG = re.compile(r'^"[^",\s]+"$')


def normalize_etag(etag: str) -> str:
    """Return ``etag`` as the one strong quoted validator it must name, or refuse it.

    A bare token (the form a client copies out of a JSON answer) is quoted; everything
    else that SabreDAV would treat as more or less than one strong ETag, such as ``*``,
    an empty value, a weak ``W/`` validator or a comma list, is refused before any
    request leaves this process.
    """
    value = (etag or "").strip()
    if re.fullmatch(r'[^",\s]+', value) and value != "*" and not value.startswith("W/"):
        value = f'"{value}"'
    if not _STRONG_ETAG.fullmatch(value) or value.startswith('"W/'):
        raise ToolError(
            message=f"{etag!r} is not one strong ETag.",
            hint=(
                "Pass the exact etag value the read returned. Empty values, *, weak "
                "W/ validators and lists are refused."
            ),
        )
    return value


def _check_update(response: httpx.Response, path: str) -> None:
    """Translate responses to an ETag-protected file update."""
    status = response.status_code

    if status in (404, 412):
        raise ConflictError(
            message=f"The file {path!r} changed or was deleted before it could be updated.",
            hint="Re-read the file and decide whether to retry.",
        )

    if status in (200, 204):
        return

    if status == 403:
        raise ToolError(
            message=f"No permission to write to {path}.",
            hint="Ask the user to check the share permissions of the file in Nextcloud.",
            reason=REASON_PERMISSION_DENIED,
        )
    if status == 423:
        raise ToolError(
            message=f"{path} is locked in Nextcloud.",
            hint="Wait until the other client releases the lock and read the file again.",
        )
    if status == 507:
        raise ToolError(
            message=f"Not enough space in Nextcloud for {path}.",
            hint="Free up quota in Nextcloud and try again.",
        )

    _check(response, path)
    raise ToolError(
        message=f"Nextcloud answered the update of {path} with an unexpected status {status}.",
        hint="Check the Nextcloud log for that request.",
    )


def versions_url(creds: Credentials, fileid: int | str) -> str:
    """Build the DAV URL of the version listing of one file."""
    user = quote(creds.account, safe="")
    return f"{creds.base_url}/remote.php/dav/versions/{user}/versions/{fileid}"


async def count_versions(
    client: httpx.AsyncClient,
    creds: Credentials,
    fileid: int | str,
) -> int | None:
    """Count the entries of the DAV version listing, or ``None`` when it cannot be read.

    The listing names the collection itself and already holds one entry for the current
    content, so a bare count proves nothing about history on its own; the update compares
    the count before and after its PUT instead. Best-effort by design: a disabled
    files_versions app or an unsupported storage backend must not turn a successful
    update into a failure.
    """
    if not fileid:
        return None
    try:
        response = await client.request(
            "PROPFIND",
            versions_url(creds, fileid),
            headers={"Depth": "1", "Content-Type": "application/xml"},
            content=_stat_body(),
            auth=creds.auth(),
        )
        if response.status_code != 207:
            return None
        return max(len(xml.parse_multistatus(response.content)) - 1, 0)
    except (httpx.HTTPError, ToolError, ValueError, etree.LxmlError):
        return None


async def update_file(
    client: httpx.AsyncClient,
    creds: Credentials,
    path: str,
    data: bytes | AsyncIterable[bytes],
    content_type: str,
    etag: str,
    fileid: int | str = "",
    content_length: int | None = None,
    versions_before: Literal["count"] | int | None = "count",
) -> dict:
    """Replace an existing file only when its ETag still matches ``etag``.

    ``etag`` arrives already normalized (:func:`normalize_etag`). A streamed ``data``
    needs ``content_length``. ``versions_before`` is the count :func:`count_versions` gave
    before the caller's last check; the default reads it here, right before the PUT.
    Everything after the PUT is best-effort reporting: once
    Nextcloud accepted the write, no follow-up read may turn the answer into an error,
    or the caller would retry a write that happened.
    """
    target = safe_path(path)
    if isinstance(data, bytes):
        size = len(data)
    elif content_length is None:
        raise ValueError("content_length is required when data is a stream")
    else:
        size = content_length
    before = (
        await count_versions(client, creds, fileid)
        if versions_before == "count"
        else versions_before
    )
    # One literal dict, so the no-destructive-calls gate reads If-Match off this call.
    length = {} if isinstance(data, bytes) else {"Content-Length": str(size)}
    response = await client.put(
        files_url(creds, target),
        content=data,
        headers={"If-Match": etag, "Content-Type": content_type, **length},
        auth=creds.auth(),
    )
    _check_update(response, target)
    after = await count_versions(client, creds, fileid)
    versioned = after > before if before is not None and after is not None else None
    new_etag = response.headers.get("oc-etag", "") or response.headers.get("etag", "")
    return {
        "path": target,
        "etag": new_etag,
        "size": size,
        "versioned": versioned,
    }


def uploads_url(creds: Credentials, upload_id: str, part: str | None = None, *, path: str) -> str:
    """Isolate connector uploads by sandbox and destination, including on retries.

    Caller-controlled ids never name a browser's existing temporary upload directory.
    Changing the destination or configured root selects a different staging directory.
    """
    user = quote(creds.account, safe="")
    identity = "\x00".join((config.files_root(), safe_path(path), upload_id))
    folder = "nc-mcp-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()
    suffix = "" if part is None else f"/{quote(part, safe='')}"
    return f"{creds.base_url}{DAV_UPLOADS_PREFIX}{user}/{folder}{suffix}"


async def start_chunked_upload(
    client: httpx.AsyncClient,
    creds: Credentials,
    path: str,
    upload_id: str,
) -> None:
    """Create the temporary folder used by Nextcloud's chunk-upload protocol."""
    target = safe_path(path)
    response = await client.request(
        "MKCOL",
        uploads_url(creds, upload_id, path=target),
        headers={"Destination": files_url(creds, target)},
        auth=creds.auth(),
    )
    if response.status_code == 405:
        # A retry after an uncertain first response may find the folder already present. The
        # upload id is random or caller-owned, and all actual writes remain create-only.
        return
    _check_chunk_response(response, target)


#: The ``oc-fileid`` header of a created node: the file id padded to eight digits, followed
#: by the instance id (measured in phase 30: ``00023274oclxpo7v8s2m``). It is never the bare
#: ``oc:fileid`` property, so a value without the instance part is not a match.
_OC_FILEID = re.compile(r"([0-9]+)(oc[0-9a-z]+)")


def fileid_from_header(value: str) -> str:
    """Return the file id inside an ``oc-fileid`` header, or an empty string."""
    match = _OC_FILEID.fullmatch((value or "").strip())
    return str(int(match.group(1))) if match else ""


async def make_folder(
    client: httpx.AsyncClient,
    creds: Credentials,
    path: str,
) -> dict[str, Any]:
    """Create one folder that must not exist yet and return ``created`` and ``fileid``.

    The request carries no body and no headers of its own: a body without an XML type
    would earn a 415, and the gate over this module counts exactly this call form. A 405
    means that something already sits at the path; Nextcloud words it the same for a
    folder and a file, so it is no error here and the caller reads the node to decide.
    """
    target = safe_path(path)
    response = await client.request("MKCOL", files_url(creds, target), auth=creds.auth())
    if response.status_code == 405:
        return {"created": False, "fileid": ""}
    _check_mkcol(response, target)
    return {
        "created": True,
        "fileid": fileid_from_header(response.headers.get("oc-fileid", "")),
    }


def _check_mkcol(response: httpx.Response, path: str) -> None:
    """Translate the answer to a folder creation; every measured status has its own branch.

    405 is not in here on purpose, see :func:`make_folder`. No server text is copied into
    a message: the 403 of a share, an ACL and a read-only storage carry an empty one.
    """
    status = response.status_code
    if status == 201:
        return
    if status == 403:
        raise ToolError(
            message=f"No permission to create a folder at {path}.",
            hint=(
                "The share, group folder or storage does not allow creating folders there; "
                "ask its owner for the create permission."
            ),
            reason=REASON_PERMISSION_DENIED,
        )
    if status == 400:
        raise name_rejected(path)
    if status in (404, 409):
        raise parent_missing(path)
    if status == 423:
        raise ToolError(
            message=f"{path} is locked in Nextcloud.",
            hint="Wait until the other client releases the lock, then try again.",
        )
    if status == 507:
        raise ToolError(
            message=f"Not enough space in Nextcloud to create {path}.",
            hint="Free up quota in Nextcloud and try again.",
        )
    if 300 <= status < 400 or status in (401, 429) or status >= 500:
        # Redirect, rejected credentials, rate limit and server errors keep the one
        # sentence each that every other DAV call of this module gives them.
        _check(response, path)
    raise ToolError(
        message=f"Nextcloud answered creating the folder {path} with status {status}.",
        hint="Check the Nextcloud log for that request; the folder was probably not created.",
    )


async def put_upload_chunk(
    client: httpx.AsyncClient,
    creds: Credentials,
    path: str,
    upload_id: str,
    chunk_index: int,
    data: bytes,
    total_size: int,
    content_type: str,
) -> None:
    """Store one chunk in Nextcloud's temporary upload folder."""
    target = safe_path(path)
    response = await client.put(
        uploads_url(creds, upload_id, f"{chunk_index:05d}", path=target),
        content=data,
        headers={
            "Destination": files_url(creds, target),
            "OC-Total-Length": str(total_size),
            "Content-Type": content_type,
        },
        auth=creds.auth(),
    )
    _check_chunk_response(response, target)


async def finish_chunked_upload(
    client: httpx.AsyncClient,
    creds: Credentials,
    path: str,
    upload_id: str,
    total_size: int,
) -> dict:
    """Assemble the temporary chunks into a new file without allowing replacement."""
    target = safe_path(path)
    response = await client.request(
        "MOVE",
        f"{uploads_url(creds, upload_id, path=target)}/.file",
        headers={
            "Destination": files_url(creds, target),
            "OC-Total-Length": str(total_size),
            "Overwrite": "F",
        },
        auth=creds.auth(),
    )
    # As with a direct PUT, only 201 proves that this was a new destination. A 204
    # means the server ignored Overwrite: F and must not be reported as a safe create.
    if response.status_code in (200, 204):
        _check_write(response, target)
    _check_chunk_response(response, target)
    return {
        "path": target,
        "etag": response.headers.get("etag", ""),
        "created": True,
    }


def move_refused(source: str) -> ConflictError:
    """The one sentence of every conflict of a file move.

    A changed or missing source, a missing or closed target folder, an occupied name and a
    tagged path on either side all read the same, so the answer does not tell what lies in
    a folder the caller may not see. That is why it names the source only.
    """
    return ConflictError(
        message=f"The file {source!r} was not moved.",
        hint=(
            "It changed or is gone since it was read, the target folder is missing or not "
            "writable, or a file of that name is already there. Read the file again and list "
            "the target folder, then decide."
        ),
    )


async def move_file(
    client: httpx.AsyncClient,
    creds: Credentials,
    source: str,
    target: str,
    etag: str,
) -> dict[str, Any]:
    """Relocate one file that still carries ``etag`` to a free path, never replacing one.

    ``If-Match`` keeps a file that changed since the read where it is, ``Overwrite: F``
    keeps whatever already has the target name. One request, no second attempt, and no
    ``Depth`` header: sabre refuses every value but its own default.
    """
    etag = normalize_etag(etag)
    origin, target = safe_path(source), safe_path(target)
    try:
        response = await client.request(
            "MOVE",
            files_url(creds, origin),
            headers={
                "Destination": files_url(creds, target),
                "Overwrite": "F",
                "If-Match": etag,
            },
            auth=creds.auth(),
        )
    except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout):
        raise  # The request never left, so nothing about the outcome is open.
    except httpx.TimeoutException:
        raise ToolError(
            message=f"Outcome unknown: Nextcloud did not answer the move of {origin}.",
            hint=_LOOK_IN_BOTH_FOLDERS,
            reason=REASON_TIMEOUT,
        ) from None
    except httpx.RequestError:
        raise ToolError(
            message=f"Outcome unknown: Nextcloud did not answer the move of {origin}.",
            hint=_LOOK_IN_BOTH_FOLDERS,
            reason=REASON_UNREACHABLE,
        ) from None
    _check_move(response, origin)
    return {
        "path": target,
        "from": origin,
        "etag": response.headers.get("oc-etag", "") or response.headers.get("etag", ""),
    }


_LOOK_IN_BOTH_FOLDERS = (
    "Call files_list on both folders to see where the file is now before you try again."
)


def _check_move(response: httpx.Response, source: str) -> None:
    """Only 201 is a success. No server text is copied: it tells the conflicts apart."""
    status = response.status_code
    if status == 201:
        return
    if status == 204:
        raise ToolError(
            message=f"Nextcloud reports that moving {source} replaced an existing file (204).",
            hint=(
                "This server sends Overwrite: F and expects a refusal instead. Report this "
                "instance: it does not honour the header."
            ),
        )
    if status in (403, 404, 409, 412):
        raise move_refused(source)
    if status == 423:
        raise ToolError(
            message=f"{source} or its target folder is locked in Nextcloud; nothing was moved.",
            hint="Wait until the other client releases the lock, then read the file again.",
        )
    if status == 507:
        raise ToolError(
            message=f"Not enough space in Nextcloud to move {source}.",
            hint="Free up quota in Nextcloud and try again.",
        )
    if 300 <= status < 400 or status in (401, 429):
        _check(response, source)
    raise ToolError(
        message=f"Nextcloud answered the move of {source} with {status}; the outcome is not known.",
        hint=_LOOK_IN_BOTH_FOLDERS,
    )


def _check_chunk_response(response: httpx.Response, path: str) -> None:
    """Translate a chunk request response while preserving create-only semantics."""
    status = response.status_code
    if status in (200, 201, 204):
        return
    if status == 412:
        raise ConflictError(
            message=f"A file already exists at {path}.",
            hint="The upload path must not exist yet. Choose a different name.",
        )
    if status == 403:
        raise ToolError(
            message=f"No permission to write to {path}.",
            hint="Ask the user to check the share permissions of the target folder in Nextcloud.",
            reason=REASON_PERMISSION_DENIED,
        )
    if status in (404, 409):
        raise parent_missing(path)
    if status == 413:
        raise ToolError(
            message=f"Nextcloud refused the upload of {path} as too large.",
            hint="Upload smaller chunks or check the Nextcloud server's upload limits.",
        )
    if status == 423:
        raise ToolError(
            message=f"{path} is locked in Nextcloud.",
            hint="Wait until the other client releases the lock, or choose another name.",
        )
    if status == 507:
        raise ToolError(
            message=f"Not enough space in Nextcloud for {path}.",
            hint="Free up quota in Nextcloud and try again.",
        )
    _check(response, path)
    raise ToolError(
        message=(
            f"Nextcloud answered the chunk upload of {path} with an unexpected status {status}."
        ),
        hint="Check the Nextcloud log for that request; the file was not created.",
    )


def _check_write(response: httpx.Response, path: str) -> None:
    """Translate the answer to a create-only PUT. 412 is the expected refusal, not a bug."""
    status = response.status_code
    if status == 201:
        return
    if status in (200, 204):
        # sabre answers 204 when a PUT *replaced* an existing file. Reaching this line means
        # the instance ignored the precondition, so the no-overwrite promise does not hold
        # there. Say so loudly instead of reporting a successful create.
        raise ToolError(
            message=(
                f"Nextcloud reports that the upload replaced an existing file at {path} "
                f"(status {status})."
            ),
            hint=(
                "This server sends If-None-Match: * and expects a refusal instead. Report "
                "this instance: it does not honour the precondition."
            ),
        )
    if status == 412:
        raise ConflictError(
            message=f"A file already exists at {path}.",
            hint="The upload path must not exist yet. Choose a different name.",
        )
    if status == 403:
        raise ToolError(
            message=f"No permission to write to {path}.",
            hint="Ask the user to check the share permissions of the target folder in Nextcloud.",
            # Why the identifier sits at the status branches only: see the docstring of
            # ``_status_error`` in ``ocs.py`` (D-17).
            reason=REASON_PERMISSION_DENIED,
        )
    if status in (404, 409):
        raise parent_missing(path)
    if status == 405:
        raise ToolError(
            message=f"{path} cannot be written to; there is already a folder at that path.",
            hint="Choose a file name that is free, for example inside that folder.",
        )
    if status == 413:
        raise ToolError(
            message=f"Nextcloud refused the upload of {path} as too large.",
            hint="Split the content into smaller files.",
        )
    if status == 423:
        raise ToolError(
            message=f"{path} is locked in Nextcloud.",
            hint="Wait until the other client releases the lock, or choose another name.",
        )
    if status == 507:
        raise ToolError(
            message=f"Not enough space in Nextcloud for {path}.",
            hint="Free up quota in Nextcloud and try again.",
        )
    _check(response, path)
    raise ToolError(
        message=f"Nextcloud answered the upload of {path} with an unexpected status {status}.",
        hint="Check the Nextcloud log for that request; the file was probably not created.",
    )


def app_password_rejected() -> ToolError:
    """The error of a 401. Public for the exclusion guard, whose requests come first."""
    return ToolError(
        message="Nextcloud rejected the app password.",
        hint=(
            "Generate a new app password in Nextcloud under Settings, Security, "
            "Devices and sessions, then restart the MCP server."
        ),
    )


def _check(response: httpx.Response, path: str) -> None:
    """Translate a Nextcloud status into message plus hint. No retry, ever."""
    status = response.status_code
    if status in (200, 206, 207):
        return
    if 300 <= status < 400:
        raise ToolError(
            message=f"Nextcloud answered the request for {path} with a redirect ({status}).",
            hint=config.REDIRECT_HINT,
        )
    if status == 401:
        raise app_password_rejected()
    if status == 403:
        raise ToolError(
            message=f"No permission to read {path}.",
            hint="Ask the owner of the share for read permission in Nextcloud.",
            reason=REASON_PERMISSION_DENIED,
        )
    if status == 404:
        raise not_found(path)
    if status == 416:
        raise ToolError(
            message=f"The requested byte range of {path} is not available.",
            hint="Read the file again from offset 0 and follow next_offset.",
        )
    if status == 429:
        raise ToolError(
            message="Nextcloud is rate limiting this server.",
            hint="Wait about a minute before the next call; do not repeat it immediately.",
        )
    if status >= 500:
        raise ToolError(
            message=f"Nextcloud reported a server error ({status}) for {path}.",
            hint="This is a problem on the Nextcloud side. Retry later or check its log.",
        )
    raise ToolError(
        message=f"Nextcloud answered with an unexpected status {status} for {path}.",
        hint="Retry once; if it persists, check the Nextcloud log for that request.",
    )
