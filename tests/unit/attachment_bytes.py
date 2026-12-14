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


_LOCAL_FIELDS = {
    "flags": (6, "<H"),
    "method": (8, "<H"),
    "crc": (14, "<I"),
    "csize": (18, "<I"),
    "usize": (22, "<I"),
}


def with_local_field(data: bytes, name: str, field: str, value: int) -> bytes:
    """``data`` with one field of the LOCAL header of ``name`` rewritten, central intact.

    ``field`` is one of ``flags``, ``method``, ``crc``, ``csize`` and ``usize``. This is a file
    whose local header says one thing and whose directory another.
    """
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        local = archive.getinfo(name).header_offset
    offset, fmt = _LOCAL_FIELDS[field]
    patched = bytearray(data)
    struct.pack_into(fmt, patched, local + offset, value)
    return bytes(patched)


def with_local_name(data: bytes, name: str, other: bytes) -> bytes:
    """``data`` with the file name in the LOCAL header of ``name`` replaced by ``other``
    (the same length), central directory intact."""
    assert len(other) == len(name.encode())
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        local = archive.getinfo(name).header_offset
    patched = bytearray(data)
    patched[local + 30 : local + 30 + len(other)] = other
    return bytes(patched)


def with_spliced_bytes(data: bytes, at: int, removed: int = 0, inserted: bytes = b"") -> bytes:
    """``data`` with ``removed`` bytes at ``at`` replaced by ``inserted``, and every offset that
    pointed at or past the change (central directory entries, end record) moved to match, so
    the result is a consistent ZIP file whose entries no longer fill it exactly."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        start_dir = archive.start_dir
        headers = [(_central_header_at(data, info.filename), info) for info in archive.infolist()]
    delta = len(inserted) - removed
    patched = bytearray(data)
    for central, info in headers:
        if info.header_offset >= at + removed:
            struct.pack_into("<I", patched, central + 42, info.header_offset + delta)
    eocd_at = data.rindex(b"PK\x05\x06")
    assert start_dir >= at + removed
    struct.pack_into("<I", patched, eocd_at + 16, start_dir + delta)
    return bytes(patched[:at]) + inserted + bytes(patched[at + removed :])


def end_of_member(data: bytes, name: str) -> int:
    """Where the compressed data of ``name`` ends, that is where its descriptor would start."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        info = archive.getinfo(name)
    name_length, extra_length = struct.unpack_from("<HH", data, info.header_offset + 26)
    return info.header_offset + 30 + name_length + extra_length + info.compress_size


class _WriteOnly:
    """A file that can only be written: ``zipfile`` then uses data descriptors (bit 3)."""

    def __init__(self) -> None:
        self.buffer = io.BytesIO()

    def write(self, data: bytes) -> int:
        return self.buffer.write(data)

    def flush(self) -> None:
        pass


def docx_streamed() -> bytes:
    """A docx written to a stream that cannot seek: every local header has bit 3 set, with
    CRC and sizes at zero, and a data descriptor with its signature follows each member."""
    sink = _WriteOnly()
    with zipfile.ZipFile(sink, "w", zipfile.ZIP_DEFLATED) as archive:  # type: ignore[arg-type]
        archive.writestr("[Content_Types].xml", content_types("word/document.xml", _MAIN_DOCX))
        archive.writestr("_rels/.rels", "<Relationships/>")
        archive.writestr("word/document.xml", word_body())
    return sink.buffer.getvalue()


def docx_with_zip64_local_extra() -> bytes:
    """A docx whose member ``_rels/.rels`` has a ZIP64 extra field in its local header only."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        archive.writestr("[Content_Types].xml", content_types("word/document.xml", _MAIN_DOCX))
        with archive.open("_rels/.rels", "w", force_zip64=True) as member:
            member.write(b"<Relationships/>")
        archive.writestr("word/document.xml", word_body())
    return buffer.getvalue()


def docx_with_inflating_bomb(inflated: int, declared: int) -> bytes:
    """A docx whose deflated main part inflates to ``inflated`` bytes of ``x`` and declares
    ``declared``. Compressed in blocks of 1 MiB, so the test does not hold ``inflated`` bytes."""
    packer = zlib.compressobj(9, zlib.DEFLATED, -zlib.MAX_WBITS)
    block = b"x" * (1024 * 1024)
    stream = b""
    left = inflated
    while left > 0:
        stream += packer.compress(block[: min(left, len(block))])
        left -= len(block)
    stream += packer.flush()
    return docx_with_raw_main_stream(stream, b"x" * declared)


def unicode_path_extra(raw_name: bytes, unicode_name: str) -> bytes:
    """An Info-ZIP Unicode Path extra record (0x7075): version 1, the CRC-32 of the raw name,
    the UTF-8 name. ``zipfile`` takes the name from it when the CRC is the one of the raw name."""
    payload = struct.pack("<BI", 1, zlib.crc32(raw_name)) + unicode_name.encode()
    return struct.pack("<HH", 0x7075, len(payload)) + payload


def with_extra_id_changed(data: bytes, name: str, where: str, new_id: int) -> bytes:
    """``data`` with the id of the first extra record of ``name`` changed in its ``local`` or
    ``central`` header only, so that record exists on one side of the file."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        info = next(entry for entry in archive.infolist() if entry.orig_filename == name)
        local = info.header_offset
    patched = bytearray(data)
    if where == "local":
        name_length = struct.unpack_from("<H", data, local + 26)[0]
        at = local + 30 + name_length
    else:
        central = _central_header_at(data, info.orig_filename)
        at = central + 46 + struct.unpack_from("<H", data, central + 28)[0]
    struct.pack_into("<H", patched, at, new_id)
    return bytes(patched)


def with_zip_comment(data: bytes, comment: bytes) -> bytes:
    """``data`` with ``comment`` as the comment of the end record, declared and present."""
    eocd_at = data.rindex(b"PK\x05\x06")
    patched = bytearray(data)
    struct.pack_into("<H", patched, eocd_at + 20, len(comment))
    return bytes(patched) + comment


def with_last_central_comment_longer(data: bytes, extra: int) -> bytes:
    """``data`` whose last central directory header declares a comment ``extra`` bytes longer
    than it has, so that it reads on into the end record."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        last = archive.infolist()[-1].orig_filename
    central = _central_header_at(data, last)
    patched = bytearray(data)
    length = struct.unpack_from("<H", data, central + 32)[0]
    struct.pack_into("<H", patched, central + 32, length + extra)
    return bytes(patched)


def with_directory_shifted(data: bytes, shift: int) -> bytes:
    """``data`` whose end record and every central header declare offsets ``shift`` bytes past
    where the directory and the entries are; no byte moves. ``zipfile`` compensates (it takes
    the difference as data put before the archive, here a negative amount) and finds every
    member where it is, while a reader that follows the declared offsets lands elsewhere."""
    patched = bytearray(data)
    end = data.rindex(b"PK\x05\x06")
    size, offset = struct.unpack_from("<II", data, end + 12)
    struct.pack_into("<I", patched, end + 16, offset + shift)
    position = offset
    while position < offset + size:
        name, extra, comment = struct.unpack_from("<HHH", data, position + 28)
        local = struct.unpack_from("<I", data, position + 42)[0]
        struct.pack_into("<I", patched, position + 42, local + shift)
        position += 46 + name + extra + comment
    return bytes(patched)


def with_end_record_disk(data: bytes, disk: int) -> bytes:
    """``data`` whose end record says this is disk number ``disk``."""
    patched = bytearray(data)
    struct.pack_into("<H", patched, data.rindex(b"PK\x05\x06") + 4, disk)
    return bytes(patched)


def with_central_start_disk(data: bytes, name: str, disk: int) -> bytes:
    """``data`` whose central header of ``name`` says the entry starts on disk ``disk``."""
    patched = bytearray(data)
    struct.pack_into("<H", patched, _central_header_at(data, name) + 34, disk)
    return bytes(patched)


def with_corrupt_deflate(data: bytes, name: str) -> bytes:
    """``data`` with the first compressed byte of ``name`` set to 0xFF, an invalid deflate
    block; sizes, CRC and both headers stay as they were."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        info = archive.getinfo(name)
    name_length, extra_length = struct.unpack_from("<HH", data, info.header_offset + 26)
    patched = bytearray(data)
    patched[info.header_offset + 30 + name_length + extra_length] = 0xFF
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
