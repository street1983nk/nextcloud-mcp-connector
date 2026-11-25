"""Minimal files of the types ``files_update`` knows, made in the test and never committed.

A helper module of the tests, not a test: ``attachment_type`` decides by bytes, so the tests
need bytes of the right and of the wrong kind. Archives are made with ``zipfile``: an OOXML one
holds the ``[Content_Types].xml`` that names its main part and the part itself, an
OpenDocument one holds ``mimetype`` first and stored, as the format asks.
"""

import io
import struct
import warnings
import zipfile
import zlib

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
ODT = "application/vnd.oasis.opendocument.text"
ODS = "application/vnd.oasis.opendocument.spreadsheet"
ODP = "application/vnd.oasis.opendocument.presentation"

_OOXML_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
_MAIN_DOCX = DOCX + ".main+xml"
_MAIN_XLSX = XLSX + ".main+xml"
_MAIN_PPTX = PPTX + ".main+xml"


def zip_bytes(
    members: dict[str, bytes | str],
    *,
    deflated: frozenset[str] = frozenset(),
    extras: dict[str, bytes] | None = None,
) -> bytes:
    """A ZIP archive of ``members`` in the order given, stored unless named in ``deflated``."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name, data in members.items():
            kind = zipfile.ZIP_DEFLATED if name in deflated else zipfile.ZIP_STORED
            info = zipfile.ZipInfo(name)
            info.extra = (extras or {}).get(name, b"")
            archive.writestr(info, data, compress_type=kind)
    return buffer.getvalue()


def zip_pairs_bytes(
    members: list[tuple[str, bytes | str]],
    *,
    deflated: frozenset[str] = frozenset(),
    methods: dict[str, int] | None = None,
) -> bytes:
    """A ZIP archive of ``members`` in the order given, where a name may come twice.

    ``zip_bytes`` takes a dict and cannot repeat a name; ``zipfile`` warns about the second
    entry of a name, which is the point here, so the warning is swallowed. A member is stored
    unless it is in ``deflated`` or has a compression method in ``methods``.
    """
    buffer = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
            for name, data in members:
                kind = (methods or {}).get(
                    name, zipfile.ZIP_DEFLATED if name in deflated else zipfile.ZIP_STORED
                )
                archive.writestr(zipfile.ZipInfo(name), data, compress_type=kind)
    return buffer.getvalue()


def docx_with_members(members: list[tuple[str, bytes | str]]) -> bytes:
    """A docx whose parts are ``members`` (a name may repeat), types file included first."""
    types = ("[Content_Types].xml", content_types("word/document.xml", _MAIN_DOCX))
    return zip_pairs_bytes([types, *members])


def docx_with_compressed_main(body: str | bytes, method: int = zipfile.ZIP_DEFLATED) -> bytes:
    """A docx whose main part is compressed with ``method`` (deflate by default)."""
    return zip_pairs_bytes(
        [
            ("[Content_Types].xml", content_types("word/document.xml", _MAIN_DOCX)),
            ("_rels/.rels", "<Relationships/>"),
            ("word/document.xml", body),
        ],
        methods={"word/document.xml": method},
    )


def _central_header_at(data: bytes, name: str) -> int:
    """Where the central directory header of member ``name`` starts."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        position = archive.start_dir
    encoded = name.encode()
    while True:
        position = data.index(b"PK\x01\x02", position)
        if data[position + 46 : position + 46 + len(encoded)] == encoded:
            return position
        position += 4


def with_declared_size(data: bytes, name: str, size: int, crc: int | None = None) -> bytes:
    """``data`` with the uncompressed size (and the CRC, when given) of ``name`` rewritten.

    Both the local header and the central directory are patched, as a file that lies about
    its size would do; the compressed bytes stay as they were.
    """
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        local = archive.getinfo(name).header_offset
    patched = bytearray(data)
    central = _central_header_at(data, name)
    struct.pack_into("<I", patched, local + 22, size)
    struct.pack_into("<I", patched, central + 24, size)
    if crc is not None:
        struct.pack_into("<I", patched, local + 14, crc)
        struct.pack_into("<I", patched, central + 16, crc)
    return bytes(patched)


def docx_whose_main_part_declares(body: bytes, declared: int) -> bytes:
    """A docx whose deflated main part inflates to ``body`` but declares ``declared`` bytes.

    With ``declared`` below the real size the CRC is the one of the first ``declared`` bytes,
    which is what ``zipfile`` reads and checks; the archive then reads as the truncated part.
    """
    data = docx_with_compressed_main(body)
    return with_declared_size(data, "word/document.xml", declared, zlib.crc32(body[:declared]))


def raw_deflate(body: bytes) -> bytes:
    """The raw deflate stream of ``body``, without zlib header or trailer."""
    packer = zlib.compressobj(9, zlib.DEFLATED, -zlib.MAX_WBITS)
    return packer.compress(body) + packer.flush()


def padded_deflate(body: bytes, pads: int) -> bytes:
    """A raw deflate stream of ``body`` plus ``pads`` spaces, each flushed into blocks of its own.

    Every pad costs several compressed bytes for one byte of output, so the stream is far
    longer than any deflater would write for what it inflates to.
    """
    packer = zlib.compressobj(9, zlib.DEFLATED, -zlib.MAX_WBITS)
    stream = packer.compress(body)
    for _ in range(pads):
        stream += packer.compress(b" ") + packer.flush(zlib.Z_FULL_FLUSH)
    return stream + packer.flush()


def docx_with_raw_main_stream(stream: bytes, body: bytes) -> bytes:
    """A docx whose main part is the raw deflate ``stream``, declared with the size and CRC of
    ``body``. Written stored and relabelled as deflated, so the stream is taken as it is.
    """
    data = zip_bytes(
        {
            "[Content_Types].xml": content_types("word/document.xml", _MAIN_DOCX),
            "_rels/.rels": "<Relationships/>",
            "word/document.xml": stream,
        }
    )
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        local = archive.getinfo("word/document.xml").header_offset
    patched = bytearray(data)
    central = _central_header_at(data, "word/document.xml")
    struct.pack_into("<H", patched, local + 8, zipfile.ZIP_DEFLATED)
    struct.pack_into("<H", patched, central + 10, zipfile.ZIP_DEFLATED)
    return with_declared_size(bytes(patched), "word/document.xml", len(body), zlib.crc32(body))


def docx_with_bytes_after_the_main_stream(body: bytes, extra: bytes = b"tail") -> bytes:
    """A docx whose deflated main part is followed by ``extra`` inside its compressed size:
    ``zipfile`` stops at the end of the stream and reads ``body``; the rest no reader inflates.
    """
    return docx_with_raw_main_stream(raw_deflate(body) + extra, body)


def content_types(part: str, content_type: str) -> str:
    """A ``[Content_Types].xml`` that names ``part`` as ``content_type``."""
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Types xmlns="{_OOXML_NS}">'
        '<Default Extension="rels" '
        'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        f'<Override PartName="/{part}" ContentType="{content_type}"/>'
        "</Types>"
    )


def docx_typed_by_default(
    override: str | None = None,
    *,
    part_name: str = "/word/document.xml",
    twice: str = "",
) -> bytes:
    """A docx whose types file gives ``.xml`` the main type by a ``Default``.

    Some generators write it so: the main part takes its type from the extension, which OPC
    allows when no ``Override`` names the part. With ``override``, an ``Override`` for the main
    part names that type as well, and the ``Override`` is the one that counts.
    """
    named = f'<Override PartName="{part_name}" ContentType="{override}"/>' if override else ""
    named += twice
    types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Types xmlns="{_OOXML_NS}">'
        '<Default Extension="rels" '
        'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        f'<Default Extension="XML" ContentType="{_MAIN_DOCX}"/>'
        f"{named}</Types>"
    )
    return zip_bytes(
        {
            "[Content_Types].xml": types,
            "_rels/.rels": "<Relationships/>",
            "word/document.xml": word_body(),
        }
    )


def _ooxml(part: str, content_type: str, body: str | bytes) -> bytes:
    return zip_bytes(
        {
            "[Content_Types].xml": content_types(part, content_type),
            "_rels/.rels": "<Relationships/>",
            part: body,
        }
    )


WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
WORD_NS_STRICT = "http://purl.oclc.org/ooxml/wordprocessingml/main"
MANIFEST_NS = "urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"


def word_body(text: str = "edited", namespace: str = WORD_NS) -> str:
    """The main part of a docx: a ``document`` root in ``namespace``."""
    return (
        f'<w:document xmlns:w="{namespace}">'
        f"<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>"
    )


def docx_bytes(text: str = "edited") -> bytes:
    return _ooxml("word/document.xml", _MAIN_DOCX, word_body(text))


def docx_with_main_part(body: str | bytes) -> bytes:
    """A docx whose types file is right and whose main part is ``body``."""
    return _ooxml("word/document.xml", _MAIN_DOCX, body)


def xlsx_bytes() -> bytes:
    return _ooxml(
        "xl/workbook.xml",
        _MAIN_XLSX,
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheets/></workbook>',
    )


def pptx_bytes() -> bytes:
    return _ooxml(
        "ppt/presentation.xml",
        _MAIN_PPTX,
        '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
    )


def docx_marker_only_bytes() -> bytes:
    """The old test fixture: the marker member and an empty ``[Content_Types].xml``."""
    return zip_bytes({"[Content_Types].xml": "<Types/>", "word/document.xml": "<w:document/>"})


def docx_with_main_type(content_type: str) -> bytes:
    """A docx whose main part is declared as ``content_type`` (a template, a macro type)."""
    return _ooxml("word/document.xml", content_type, word_body())


def docm_bytes() -> bytes:
    """A macro-enabled Word file: the same parts, the macro content type."""
    return docx_with_main_type("application/vnd.ms-word.document.macroEnabled.main+xml")


def manifest_xml(media_type: str) -> str:
    """A ``META-INF/manifest.xml`` whose root file entry has ``media_type``."""
    return (
        f'<manifest:manifest xmlns:manifest="{MANIFEST_NS}" manifest:version="1.3">'
        f'<manifest:file-entry manifest:full-path="/" manifest:media-type="{media_type}"/>'
        '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
        "</manifest:manifest>"
    )


def odf_bytes(
    mimetype: str,
    *,
    deflated: bool = False,
    mimetype_first: bool = True,
    manifest: str | None = "",
    mimetype_extra: bytes = b"",
) -> bytes:
    """An OpenDocument file as the format asks: ``mimetype`` first, stored, without extra
    field, then a manifest naming the same type. ``manifest`` is the text of the manifest
    (None leaves it out, the default builds one for ``mimetype``)."""
    members: dict[str, bytes | str] = {"content.xml": "<office:document-content/>"}
    if manifest is not None:
        members["META-INF/manifest.xml"] = manifest or manifest_xml(mimetype)
    if mimetype_first:
        members = {"mimetype": mimetype, **members}
    else:
        members["mimetype"] = mimetype
    return zip_bytes(
        members,
        deflated=frozenset({"mimetype"}) if deflated else frozenset(),
        extras={"mimetype": mimetype_extra} if mimetype_extra else None,
    )


def plain_zip_bytes() -> bytes:
    """A valid ZIP of no document type at all."""
    return zip_bytes({"notes.txt": "hello", "data/list.csv": "a,b\n"})


def many_entries_zip_bytes(entries: int) -> bytes:
    """A real ZIP of ``entries`` empty members: a docx's marker first, then the rest."""
    members: dict[str, bytes | str] = {"word/document.xml": ""}
    members.update({f"f/{number}": "" for number in range(entries - 1)})
    return zip_bytes(members)


PDF_BYTES = b"%PDF-1.7\n1 0 obj\n<< >>\nendobj\n%%EOF\n"
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 16
GIF_BYTES = b"GIF89a" + b"\x00" * 16
WEBP_BYTES = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 16
TEXT_BYTES = "# Titel\nZeile mit Umlaut: äöü\n".encode()
