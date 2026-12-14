"""The type of an attachment is decided by its bytes (``tools/attachment_type.py``).

One test per condition of the design of pull request 54: the signature of the family the
existing file belongs to, and for a ZIP container the kind of the archive. The type the
attachment declares is not an input of these functions at all.
"""

import io
import re
import struct
import tracemalloc
import zipfile

import attachment_bytes as ab
import pytest

from mcp_connector.tools import attachment_type
from mcp_connector.tools.files import _is_text

_ODF_ORDER = (
    "are an OpenDocument file whose mimetype member is not the first one, "
    "stored and without extra field"
)


def _mismatch(data: bytes, expected: str) -> str | None:
    return attachment_type.mismatch(io.BytesIO(data), expected)


# --- the type to expect: from the existing file, then from its extension --------------------


@pytest.mark.parametrize(
    ("reported", "path", "expected"),
    [
        (ab.DOCX, "/a/report.docx", ab.DOCX),
        (ab.DOCX.upper(), "/a/report.docx", ab.DOCX),
        ("application/pdf; charset=binary", "/a/x.pdf", "application/pdf"),
        ("text/markdown", "/a/note.md", attachment_type.TEXT),
        ("application/json", "/a/data.json", attachment_type.TEXT),
        ("application/octet-stream", "/a/report.docx", ab.DOCX),
        ("", "/a/Sheet.XLSX", ab.XLSX),
        ("application/octet-stream", "/a/photo.jpeg", "image/jpeg"),
        ("application/octet-stream", "/a/notes.md", attachment_type.TEXT),
    ],
)
def test_the_expected_type_comes_from_the_existing_file(
    reported: str, path: str, expected: str
) -> None:
    assert attachment_type.expected_type(reported, path, _is_text) == expected


@pytest.mark.parametrize(
    ("reported", "path"),
    [
        ("application/zip", "/a/archive.zip"),
        ("application/x-sh", "/a/run.sh"),
        ("application/octet-stream", "/a/blob.bin"),
        ("application/octet-stream", "/a/no_extension"),
        ("", "/a/model.stl"),
        # A specific type that has no signature here is not rescued by the extension.
        ("application/vnd.ms-outlook", "/a/mail.docx"),
        # The older Office files share one signature, so they are not replaceable at all.
        ("application/msword", "/a/old.doc"),
        ("application/vnd.ms-excel", "/a/old.xls"),
        ("application/vnd.ms-powerpoint", "/a/old.ppt"),
        ("application/octet-stream", "/a/old.doc"),
        ("", "/a/old.xls"),
    ],
)
def test_an_existing_type_without_a_known_signature_has_no_expected_type(
    reported: str, path: str
) -> None:
    assert attachment_type.expected_type(reported, path, _is_text) is None


def test_the_supported_sentence_names_every_family() -> None:
    for word in ("docx", "xlsx", "pptx", "odt", "PDF", "PNG", "JPEG", "GIF", "WebP", "text"):
        assert word in attachment_type.SUPPORTED
    for old in ("doc", "xls", "ppt"):
        assert not re.search(rf"\b{old}\b", attachment_type.SUPPORTED)


# --- Office containers: the signature and then the kind of the archive ------------------------


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (ab.docx_bytes(), ab.DOCX),
        (ab.xlsx_bytes(), ab.XLSX),
        (ab.pptx_bytes(), ab.PPTX),
        (ab.odf_bytes(ab.ODT), ab.ODT),
        (ab.odf_bytes(ab.ODS), ab.ODS),
        (ab.odf_bytes(ab.ODP), ab.ODP),
    ],
)
def test_an_archive_of_the_expected_kind_passes(data: bytes, expected: str) -> None:
    assert _mismatch(data, expected) is None


def test_a_docx_over_a_docx_passes_whatever_the_attachment_declares() -> None:
    """The declared type is not an input: the same bytes pass for the same existing file."""
    assert _mismatch(ab.docx_bytes("new text"), ab.DOCX) is None


def test_an_archive_with_only_the_marker_name_is_not_a_docx() -> None:
    """A member called word/document.xml is not enough: the types file has to say so."""
    assert _mismatch(ab.docx_marker_only_bytes(), ab.DOCX) == (
        "have a [Content_Types].xml that is not an OPC types list"
    )
    assert _mismatch(ab.zip_bytes({"word/document.xml": "<d/>"}), ab.DOCX) == (
        "are a ZIP archive of another type"
    )


@pytest.mark.parametrize(
    "content_type",
    [
        "application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml",
        "application/vnd.ms-word.document.macroEnabled.main+xml",
        "text/xml",
    ],
)
def test_a_main_part_declared_as_another_content_type_is_refused(content_type: str) -> None:
    data = ab.docx_with_main_type(content_type)

    assert _mismatch(data, ab.DOCX) == "are a ZIP archive of another type"


def test_a_macro_enabled_word_file_is_not_a_docx() -> None:
    assert _mismatch(ab.docm_bytes(), ab.DOCX) == "are a ZIP archive of another type"


def test_unreadable_types_xml_is_refused() -> None:
    broken = ab.zip_bytes({"[Content_Types].xml": "<Types", "word/document.xml": "<d/>"})
    bomb = ab.zip_bytes(
        {
            "[Content_Types].xml": '<!DOCTYPE t [<!ENTITY a "aaaa">]><Types>&a;</Types>',
            "word/document.xml": "<d/>",
        }
    )

    assert _mismatch(broken, ab.DOCX) == "have an unreadable [Content_Types].xml"
    assert _mismatch(bomb, ab.DOCX) == "have an unreadable [Content_Types].xml"


def test_an_oversized_types_xml_is_refused_without_being_read_whole() -> None:
    padding = " " * (4 * 1024 * 1024 + 1)
    big = ab.zip_bytes(
        {"[Content_Types].xml": f"<Types>{padding}</Types>", "word/document.xml": "<d/>"},
        deflated=frozenset({"[Content_Types].xml"}),
    )

    assert _mismatch(big, ab.DOCX) == "have an unreadable [Content_Types].xml"


def test_a_types_list_of_a_workbook_with_thousands_of_sheets_is_read() -> None:
    """A real workbook of 7,500 sheets has a types list of about 1 MiB: the limit is above."""
    types = ab.content_types("word/document.xml", ab.DOCX + ".main+xml")
    padding = "<!--" + "x" * (2 * 1024 * 1024) + "-->"
    data = ab.zip_bytes(
        {
            "[Content_Types].xml": types.replace("</Types>", padding + "</Types>"),
            "word/document.xml": ab.word_body(),
        },
        deflated=frozenset({"[Content_Types].xml"}),
    )

    assert _mismatch(data, ab.DOCX) is None


def test_an_xlsx_over_a_docx_is_refused() -> None:
    assert _mismatch(ab.xlsx_bytes(), ab.DOCX) == "are a ZIP archive of another type"


def test_a_pptx_over_a_xlsx_is_refused() -> None:
    assert _mismatch(ab.pptx_bytes(), ab.XLSX) == "are a ZIP archive of another type"


def test_any_zip_over_a_docx_is_refused() -> None:
    assert _mismatch(ab.plain_zip_bytes(), ab.DOCX) == "are a ZIP archive of another type"


def test_an_archive_that_holds_two_office_kinds_is_refused() -> None:
    mixed = ab.zip_bytes(
        {
            "[Content_Types].xml": ab.content_types("word/document.xml", ab.DOCX + ".main+xml"),
            "word/document.xml": "<d/>",
            "xl/workbook.xml": "<w/>",
        }
    )

    assert _mismatch(mixed, ab.DOCX) == "are a ZIP archive that mixes Office types"


def test_a_pdf_over_a_docx_is_refused() -> None:
    assert _mismatch(ab.PDF_BYTES, ab.DOCX) == "do not start with a ZIP signature"


def test_text_bytes_over_a_docx_are_refused() -> None:
    assert _mismatch(ab.TEXT_BYTES, ab.DOCX) == "do not start with a ZIP signature"


def test_a_truncated_archive_with_the_zip_signature_is_refused() -> None:
    cut = ab.docx_bytes()[:40]

    assert _mismatch(cut, ab.DOCX) == "are not a readable ZIP archive"


def test_an_odt_whose_mimetype_member_says_ods_is_refused() -> None:
    assert _mismatch(ab.odf_bytes(ab.ODS), ab.ODT) == "are an OpenDocument file of another type"


def test_an_odt_template_over_an_odt_is_refused() -> None:
    """The type is compared whole, not by its prefix: .ott starts like .odt."""
    template = ab.odf_bytes(ab.ODT + "-template")

    assert _mismatch(template, ab.ODT) == "are an OpenDocument file of another type"


def test_an_odf_archive_with_a_compressed_mimetype_is_refused() -> None:
    data = ab.odf_bytes(ab.ODT, deflated=True)

    assert _mismatch(data, ab.ODT) == (_ODF_ORDER)


def test_an_odf_archive_whose_mimetype_is_not_the_first_member_is_refused() -> None:
    data = ab.odf_bytes(ab.ODT, mimetype_first=False)

    assert _mismatch(data, ab.ODT) == (_ODF_ORDER)


def test_an_odf_archive_without_a_mimetype_member_is_refused() -> None:
    assert _mismatch(ab.plain_zip_bytes(), ab.ODT) == "are a ZIP archive without a mimetype member"


def test_an_ooxml_archive_over_an_odt_is_refused() -> None:
    assert _mismatch(ab.docx_bytes(), ab.ODT) == "are a ZIP archive without a mimetype member"


def test_an_odt_over_a_docx_is_refused() -> None:
    assert _mismatch(ab.odf_bytes(ab.ODT), ab.DOCX) == "are a ZIP archive of another type"


# --- the other signatures ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (ab.PDF_BYTES, "application/pdf"),
        (ab.PNG_BYTES, "image/png"),
        (ab.JPEG_BYTES, "image/jpeg"),
        (ab.GIF_BYTES, "image/gif"),
        (b"GIF87a" + b"\x00" * 8, "image/gif"),
        (ab.WEBP_BYTES, "image/webp"),
    ],
)
def test_the_signature_of_the_expected_family_passes(data: bytes, expected: str) -> None:
    assert _mismatch(data, expected) is None


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (ab.docx_bytes(), "application/pdf"),
        (ab.PNG_BYTES, "image/jpeg"),
        (ab.JPEG_BYTES, "image/png"),
        (ab.PDF_BYTES, "image/gif"),
        (b"RIFF\x24\x00\x00\x00WAVEfmt ", "image/webp"),
        (b"", "application/pdf"),
    ],
)
def test_bytes_of_another_family_are_refused(data: bytes, expected: str) -> None:
    reason = _mismatch(data, expected)

    assert reason is not None
    assert reason.startswith("do not start with")


# --- text ----------------------------------------------------------------------------------


def test_utf_8_text_passes_for_a_text_file() -> None:
    assert _mismatch(ab.TEXT_BYTES, attachment_type.TEXT) is None


def test_an_empty_attachment_passes_for_a_text_file() -> None:
    assert _mismatch(b"", attachment_type.TEXT) is None


def test_text_that_is_not_utf_8_is_refused_for_a_text_file() -> None:
    latin_1 = "Grüße".encode("latin-1")

    assert _mismatch(latin_1, attachment_type.TEXT) == "are not valid UTF-8"


def test_text_with_a_nul_byte_is_refused_for_a_text_file() -> None:
    assert _mismatch(b"line one\x00line two", attachment_type.TEXT) == "contain a NUL byte"


def test_a_multibyte_character_cut_at_the_end_is_refused_for_a_text_file() -> None:
    assert _mismatch("ä".encode()[:1], attachment_type.TEXT) == "are not valid UTF-8"


def test_a_multibyte_character_across_the_read_block_passes() -> None:
    """The decoder keeps its state between blocks, so a character on a boundary is whole."""
    data = b"a" * (1024 * 1024 - 1) + "ä".encode() + b"tail"

    assert _mismatch(data, attachment_type.TEXT) is None


def test_a_binary_file_is_refused_for_a_text_file() -> None:
    assert _mismatch(ab.docx_bytes(), attachment_type.TEXT) is not None
    assert _mismatch(ab.PDF_BYTES + b"\x00", attachment_type.TEXT) is not None


@pytest.mark.parametrize(
    "data",
    [
        ab.PDF_BYTES,
        b"PK\x03\x04 plain ascii after",
        b"GIF89a plain ascii",
        b"GIF87a",
        ab.WEBP_BYTES,
    ],
    ids=["pdf", "zip", "gif89", "gif87", "webp"],
)
def test_a_binary_file_that_is_valid_ascii_is_refused_for_a_text_file(data: bytes) -> None:
    """A PDF made only of ASCII is valid UTF-8 without a NUL byte, and is not text."""
    data.decode("utf-8")

    assert _mismatch(data, attachment_type.TEXT) == "start with the signature of a binary file"


def test_text_that_only_mentions_a_signature_passes() -> None:
    assert _mismatch(b"The header %PDF- opens a PDF.\n", attachment_type.TEXT) is None


def test_a_nul_byte_after_the_first_read_block_is_refused_for_a_text_file() -> None:
    data = b"a" * (attachment_type._READ_BLOCK + 10) + b"\x00" + b"tail"

    assert _mismatch(data, attachment_type.TEXT) == "contain a NUL byte"


def test_latin_1_after_the_first_read_block_is_refused_for_a_text_file() -> None:
    data = b"a" * (attachment_type._READ_BLOCK + 10) + "Grüße".encode("latin-1")

    assert _mismatch(data, attachment_type.TEXT) == "are not valid UTF-8"


# --- the size of the archive is bounded before it is opened -------------------------------


def test_a_zip_with_too_many_entries_is_refused_without_being_opened(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def not_opened(*args: object, **kwargs: object) -> None:
        raise AssertionError("zipfile.ZipFile must not run for an archive over the limit")

    data = ab.many_entries_zip_bytes(attachment_type.MAX_ZIP_ENTRIES + 1)
    monkeypatch.setattr(attachment_type.zipfile, "ZipFile", not_opened)

    assert _mismatch(data, ab.DOCX) == "are a ZIP archive too large to check"
    assert _mismatch(data, ab.ODT) == "are a ZIP archive too large to check"


def test_a_zip_with_the_largest_allowed_number_of_entries_is_opened() -> None:
    data = ab.many_entries_zip_bytes(attachment_type.MAX_ZIP_ENTRIES)

    assert _mismatch(data, ab.DOCX) == "are a ZIP archive of another type"


def _end_record(entries: int, directory: int) -> bytes:
    return b"PK\x05\x06" + struct.pack("<HHHHIIH", 0, 0, entries, entries, directory, 0, 0)


def test_a_declared_central_directory_over_the_limit_is_refused_without_being_opened(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def not_opened(*args: object, **kwargs: object) -> None:
        raise AssertionError("zipfile.ZipFile must not run for an archive over the limit")

    monkeypatch.setattr(attachment_type.zipfile, "ZipFile", not_opened)
    data = b"PK\x03\x04" + b"\x00" * 26 + _end_record(3, attachment_type.MAX_CENTRAL_DIRECTORY + 1)

    assert _mismatch(data, ab.DOCX) == "are a ZIP archive too large to check"


def _zip64_locator_before(end_record: bytes) -> bytes:
    return b"PK\x06\x07" + struct.pack("<IQI", 0, 0, 1) + end_record


def test_a_zip64_locator_without_sentinels_is_refused_without_being_opened(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``zipfile`` reads a ZIP64 record whenever a locator precedes the end record, so the
    counters of the ordinary record prove nothing."""
    data = ab.docx_bytes()
    eocd_at = data.rindex(b"PK\x05\x06")
    data = data[:eocd_at] + _zip64_locator_before(data[eocd_at:])

    def not_opened(*args: object, **kwargs: object) -> None:
        raise AssertionError("zipfile.ZipFile must not run")

    monkeypatch.setattr(attachment_type.zipfile, "ZipFile", not_opened)

    assert _mismatch(data, ab.DOCX) == (
        "are a ZIP64 file, which a document of this size does not need"
    )


_ZIP64_REFUSED = "are a ZIP64 file, which a document of this size does not need"


def _end_record_with(**fields: int) -> bytes:
    values = {
        "disk": 0,
        "cd_disk": 0,
        "disk_entries": 1,
        "entries": 1,
        "cd_size": 46,
        "cd_offset": 0,
    } | fields
    return b"PK\x05\x06" + struct.pack(
        "<HHHHIIH",
        values["disk"],
        values["cd_disk"],
        values["disk_entries"],
        values["entries"],
        values["cd_size"],
        values["cd_offset"],
        0,
    )


@pytest.mark.parametrize(
    "field", ["disk", "cd_disk", "disk_entries", "entries"], ids=lambda f: f"16-bit-{f}"
)
def test_the_16_bit_sentinel_is_refused_in_each_16_bit_field(field: str) -> None:
    data = b"PK\x03\x04" + b"\x00" * 26 + _end_record_with(**{field: 0xFFFF})

    assert _mismatch(data, ab.DOCX) == _ZIP64_REFUSED


@pytest.mark.parametrize("field", ["cd_size", "cd_offset"], ids=lambda f: f"32-bit-{f}")
def test_the_32_bit_sentinel_is_refused_in_each_32_bit_field(field: str) -> None:
    data = b"PK\x03\x04" + b"\x00" * 26 + _end_record_with(**{field: 0xFFFFFFFF})

    assert _mismatch(data, ab.DOCX) == _ZIP64_REFUSED


def _docx_with_pad(pad_size: int, pad_name: str = "pad") -> bytes:
    members: dict[str, bytes | str] = {pad_name: b"x" * pad_size}
    members.update(
        {
            "[Content_Types].xml": ab.content_types("word/document.xml", ab.DOCX + ".main+xml"),
            "word/document.xml": ab.word_body(),
        }
    )
    return ab.zip_bytes(members)


def _end_fields(data: bytes) -> tuple[int, int]:
    eocd_at = data.rindex(b"PK\x05\x06")
    cd_size, cd_offset = struct.unpack("<II", data[eocd_at + 12 : eocd_at + 20])
    return cd_size, cd_offset


def test_a_valid_zip_whose_central_directory_starts_at_offset_65535_is_accepted() -> None:
    """A python-docx file really has this: 65535 is an offset like any other."""
    _, offset = _end_fields(_docx_with_pad(0))
    data = _docx_with_pad(65535 - offset)

    assert _end_fields(data)[1] == 65535
    assert _mismatch(data, ab.DOCX) is None


def test_a_valid_zip_whose_central_directory_is_65535_bytes_long_is_accepted() -> None:
    size, _ = _end_fields(_docx_with_pad(0, "p"))
    name = "p" * (1 + 65535 - size)
    data = _docx_with_pad(0, name)

    assert _end_fields(data)[0] == 65535
    assert _mismatch(data, ab.DOCX) is None


def test_a_zip64_sentinel_in_the_end_record_is_refused() -> None:
    data = b"PK\x03\x04" + b"\x00" * 26 + _end_record(0xFFFF, 0xFFFFFFFF)

    assert _mismatch(data, ab.DOCX) == (
        "are a ZIP64 file, which a document of this size does not need"
    )


def test_an_end_record_that_undercounts_the_entries_is_refused_without_being_opened(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The counter of the end record is not what ``zipfile`` goes by: 10.001 real entries
    behind a counter of 1 are still counted."""
    data = ab.many_entries_zip_bytes(attachment_type.MAX_ZIP_ENTRIES + 1)
    eocd_at = data.rindex(b"PK\x05\x06")
    liar = data[: eocd_at + 8] + struct.pack("<HH", 1, 1) + data[eocd_at + 12 :]

    def not_opened(*args: object, **kwargs: object) -> None:
        raise AssertionError("zipfile.ZipFile must not run for an archive over the limit")

    monkeypatch.setattr(attachment_type.zipfile, "ZipFile", not_opened)

    assert _mismatch(liar, ab.DOCX) == "are a ZIP archive too large to check"


def test_an_end_record_whose_counters_do_not_match_the_directory_is_refused() -> None:
    data = ab.docx_bytes()
    eocd_at = data.rindex(b"PK\x05\x06")
    liar = data[: eocd_at + 8] + struct.pack("<HH", 1, 1) + data[eocd_at + 12 :]

    assert _mismatch(liar, ab.DOCX) == "are not a readable ZIP archive"


def test_a_central_directory_header_with_a_broken_signature_is_refused_without_being_opened(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data = ab.docx_bytes()
    start = data.rindex(b"PK\x01\x02")
    broken = data[:start] + b"PX\x01\x02" + data[start + 4 :]

    def not_opened(*args: object, **kwargs: object) -> None:
        raise AssertionError("zipfile.ZipFile must not run for a broken directory")

    monkeypatch.setattr(attachment_type.zipfile, "ZipFile", not_opened)

    assert _mismatch(broken, ab.DOCX) == "are not a readable ZIP archive"


# --- XML: the parser refuses a DTD, whatever the encoding; the roots are the right ones ----


def _docx_with_types(types: bytes) -> bytes:
    return ab.zip_bytes({"[Content_Types].xml": types, "word/document.xml": ab.word_body()})


def test_a_dtd_and_an_entity_in_utf_16_are_refused() -> None:
    text = (
        '<?xml version="1.0" encoding="UTF-16"?><!DOCTYPE t [<!ENTITY a "aaaa">]>'
        f'<Types xmlns="{ab._OOXML_NS}">&a;</Types>'
    )

    assert _mismatch(_docx_with_types(text.encode("utf-16")), ab.DOCX) == (
        "have an unreadable [Content_Types].xml"
    )


def test_a_dtd_without_an_entity_is_refused() -> None:
    data = _docx_with_types(f'<!DOCTYPE Types><Types xmlns="{ab._OOXML_NS}"/>'.encode())

    assert _mismatch(data, ab.DOCX) == "have an unreadable [Content_Types].xml"


def test_a_main_part_typed_by_the_default_of_its_extension_passes() -> None:
    """OPC: without an Override for the part, the Default of its extension (in any case) counts.

    Found on a real xlsx of a generator that writes ``<Default Extension="xml" ...main+xml>``.
    """
    assert _mismatch(ab.docx_typed_by_default(), ab.DOCX) is None


def test_an_override_wins_over_the_default_of_the_extension() -> None:
    data = ab.docx_typed_by_default(override="application/xml")

    assert _mismatch(data, ab.DOCX) == "are a ZIP archive of another type"


MACRO_DOCX = "application/vnd.ms-word.document.macroEnabled.main+xml"


def test_an_override_is_found_whatever_the_case_of_its_part_name() -> None:
    """OPC compares part names without ASCII case: this Override is the one of the main part."""
    data = ab.docx_typed_by_default(override=MACRO_DOCX, part_name="/WORD/DOCUMENT.XML")

    assert _mismatch(data, ab.DOCX) == "are a ZIP archive of another type"


def test_two_overrides_for_the_main_part_are_refused() -> None:
    """Two readers could take different ones; the types file is refused instead."""
    second = f'<Override PartName="/word/document.xml" ContentType="{MACRO_DOCX}"/>'
    data = ab.docx_typed_by_default(override=ab._MAIN_DOCX, twice=second)

    assert _mismatch(data, ab.DOCX) == (
        "have a [Content_Types].xml with two entries for the main part"
    )


def test_two_defaults_for_the_extension_of_the_main_part_are_refused() -> None:
    second = f'<Default Extension="xml" ContentType="{MACRO_DOCX}"/>'
    data = ab.docx_typed_by_default(twice=second)

    assert _mismatch(data, ab.DOCX) == (
        "have a [Content_Types].xml with two entries for the main part"
    )


def test_a_types_file_whose_root_is_not_types_is_refused() -> None:
    data = _docx_with_types(f'<Other xmlns="{ab._OOXML_NS}"/>'.encode())

    assert _mismatch(data, ab.DOCX) == "have a [Content_Types].xml that is not an OPC types list"


# --- the main part of an OOXML file is XML of its type -------------------------------------


def test_a_main_part_that_is_not_xml_is_refused() -> None:
    assert _mismatch(ab.docx_with_main_part(b"not XML"), ab.DOCX) == (
        "have a word/document.xml that is not the XML of that type"
    )


def test_a_main_part_with_the_root_of_another_type_is_refused() -> None:
    workbook = '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>'

    assert _mismatch(ab.docx_with_main_part(workbook), ab.DOCX) == (
        "have a word/document.xml that is not the XML of that type"
    )


def test_a_main_part_with_a_dtd_is_refused() -> None:
    body = f"<!DOCTYPE d [<!ENTITY a 'b'>]>{ab.word_body()}"

    assert _mismatch(ab.docx_with_main_part(body), ab.DOCX) == (
        "have a word/document.xml that is not the XML of that type"
    )


def test_a_main_part_whose_root_is_beyond_the_scan_limit_is_refused() -> None:
    body = "<!--" + "x" * (64 * 1024) + "-->" + ab.word_body()

    assert _mismatch(ab.docx_with_main_part(body), ab.DOCX) is not None


def test_a_main_part_in_the_strict_namespace_passes() -> None:
    body = ab.word_body(namespace=ab.WORD_NS_STRICT)

    assert _mismatch(ab.docx_with_main_part(body), ab.DOCX) is None


# --- ODF: a manifest of the same type, and mimetype physically first -----------------------


def test_an_odf_file_without_a_manifest_is_refused() -> None:
    data = ab.odf_bytes(ab.ODT, manifest=None)

    assert _mismatch(data, ab.ODT) == "are an OpenDocument file without META-INF/manifest.xml"


def test_an_odf_manifest_that_names_another_root_type_is_refused() -> None:
    data = ab.odf_bytes(ab.ODT, manifest=ab.manifest_xml(ab.ODS))

    assert _mismatch(data, ab.ODT) == "are an OpenDocument file whose manifest names another type"


def test_an_odf_manifest_without_a_root_entry_is_refused() -> None:
    manifest = ab.manifest_xml(ab.ODT).replace('full-path="/"', 'full-path="/x"')

    assert _mismatch(ab.odf_bytes(ab.ODT, manifest=manifest), ab.ODT) == (
        "are an OpenDocument file whose manifest names another type"
    )


def test_an_odf_manifest_whose_root_is_not_manifest_is_refused() -> None:
    inner = ab.manifest_xml(ab.ODT)
    wrapped = f"<not-manifest>{inner.split('?>')[-1]}</not-manifest>"

    assert _mismatch(ab.odf_bytes(ab.ODT, manifest=wrapped), ab.ODT) == (
        "have a META-INF/manifest.xml that is not an OpenDocument manifest"
    )


def test_an_odf_file_with_only_mimetype_and_a_manifest_is_refused() -> None:
    data = ab.zip_bytes({"mimetype": ab.ODT, "META-INF/manifest.xml": ab.manifest_xml(ab.ODT)})

    assert _mismatch(data, ab.ODT) == "are an OpenDocument file without content.xml or styles.xml"


def test_an_odf_file_with_styles_xml_instead_of_content_xml_passes() -> None:
    data = ab.zip_bytes(
        {
            "mimetype": ab.ODT,
            "META-INF/manifest.xml": ab.manifest_xml(ab.ODT),
            "styles.xml": "<office:document-styles/>",
        }
    )

    assert _mismatch(data, ab.ODT) is None


def test_an_odf_manifest_with_a_dtd_is_refused() -> None:
    manifest = "<!DOCTYPE m>" + ab.manifest_xml(ab.ODT)

    assert _mismatch(ab.odf_bytes(ab.ODT, manifest=manifest), ab.ODT) == (
        "have an unreadable META-INF/manifest.xml"
    )


def test_an_odf_mimetype_with_an_extra_field_is_refused() -> None:
    data = ab.odf_bytes(ab.ODT, mimetype_extra=b"\x99\x99\x00\x00")

    assert _mismatch(data, ab.ODT) == _ODF_ORDER


# --- members of the same name, and the size of the main part --------------------------------

_SAME_NAME = "are a ZIP archive with two members of the same name"
_LIMIT = 1024 * 1024


@pytest.fixture
def small_limit(monkeypatch: pytest.MonkeyPatch) -> int:
    """The main-part limit lowered to 1 MiB so the tests need no huge archives."""
    monkeypatch.setattr(attachment_type, "MAX_MAIN_PART", _LIMIT)
    return _LIMIT


def test_a_docx_with_two_main_parts_of_the_same_name_is_refused() -> None:
    data = ab.docx_with_members(
        [("word/document.xml", ab.word_body()), ("word/document.xml", "<other/>")]
    )

    assert _mismatch(data, ab.DOCX) == _SAME_NAME


def test_member_names_are_compared_without_ascii_case() -> None:
    data = ab.zip_pairs_bytes(
        [
            ("[Content_Types].xml", ab.content_types("word/document.xml", ab.DOCX + ".main+xml")),
            ("[content_types].xml", "<Types/>"),
            ("word/document.xml", ab.word_body()),
        ]
    )

    assert _mismatch(data, ab.DOCX) == _SAME_NAME


def test_an_odt_with_two_content_parts_is_refused() -> None:
    data = ab.zip_pairs_bytes(
        [
            ("mimetype", ab.ODT),
            ("META-INF/manifest.xml", ab.manifest_xml(ab.ODT)),
            ("content.xml", "<office:document-content/>"),
            ("content.xml", "<other/>"),
        ]
    )

    assert _mismatch(data, ab.ODT) == _SAME_NAME


def test_a_docx_with_a_deflated_main_part_passes() -> None:
    data = ab.docx_with_compressed_main(ab.word_body("x" * 5000))

    assert _mismatch(data, ab.DOCX) is None


def test_a_main_part_that_declares_a_size_above_the_limit_is_refused_without_inflating(
    small_limit: int,
) -> None:
    data = ab.docx_with_main_part(ab.word_body("x" * (small_limit + 1)))

    assert _mismatch(data, ab.DOCX) == "have a word/document.xml above 1 MiB uncompressed"


def test_a_main_part_that_inflates_above_the_limit_but_declares_less_is_refused(
    small_limit: int,
) -> None:
    body = ab.word_body("x" * (small_limit + 4096)).encode()
    data = ab.docx_whose_main_part_declares(body, 4096)

    # The hole: zipfile alone reads the lie without a complaint and returns the truncated part.
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.read("word/document.xml") == body[:4096]
    assert _mismatch(data, ab.DOCX) == "have a word/document.xml above 1 MiB uncompressed"


def test_a_main_part_whose_declared_size_is_not_the_real_one_is_refused() -> None:
    body = ab.word_body().encode()
    data = ab.with_declared_size(
        ab.docx_with_compressed_main(body), "word/document.xml", len(body) + 10
    )

    assert _mismatch(data, ab.DOCX) == (
        "have a word/document.xml whose size or checksum is not the one the archive declares"
    )


def test_a_main_part_with_bytes_after_its_deflate_stream_is_refused() -> None:
    """The compressed size must end where the deflate stream ends; what follows is refused."""
    body = ab.word_body().encode()
    data = ab.docx_with_bytes_after_the_main_stream(body)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.read("word/document.xml") == body

    assert _mismatch(data, ab.DOCX) == (
        "have a word/document.xml whose compressed data does not end where the archive says"
    )


def test_a_main_part_whose_stream_is_longer_than_admitted_is_refused() -> None:
    """The compressed bytes are bounded as well as the inflated ones: a stream padded with
    blocks that inflate to almost nothing is refused before it is read."""
    body = ab.word_body().encode()
    data = ab.docx_with_raw_main_stream(ab.padded_deflate(body, 2000), body + b" " * 2000)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.read("word/document.xml") == body + b" " * 2000

    assert _mismatch(data, ab.DOCX) == (
        "have a word/document.xml whose compressed data is longer than admitted for its size"
    )


def test_a_main_part_compressed_with_bzip2_is_refused() -> None:
    data = ab.docx_with_compressed_main(ab.word_body(), zipfile.ZIP_BZIP2)

    assert (
        _mismatch(data, ab.DOCX) == "have a word/document.xml that is neither stored nor deflated"
    )


def test_an_odt_content_part_above_the_limit_is_refused(small_limit: int) -> None:
    data = ab.zip_bytes(
        {
            "mimetype": ab.ODT,
            "META-INF/manifest.xml": ab.manifest_xml(ab.ODT),
            "content.xml": "<office:document-content>"
            + "x" * small_limit
            + "</office:document-content>",
        }
    )

    assert _mismatch(data, ab.ODT) == "have a content.xml above 1 MiB uncompressed"


# --- the local headers and the layout of the file --------------------------------------------

_LOCAL_MISMATCH = "are a ZIP archive whose local headers do not match its central directory"
_OUTSIDE = "are a ZIP archive with bytes outside the entries its directory lists"
_MAIN = "word/document.xml"


def _plain_docx() -> bytes:
    return ab.docx_bytes()


def test_a_local_header_that_declares_another_size_is_refused() -> None:
    data = ab.docx_with_compressed_main(ab.word_body())
    size = zipfile.ZipFile(io.BytesIO(data)).getinfo(_MAIN).file_size

    assert _mismatch(ab.with_local_field(data, _MAIN, "usize", size + 1), ab.DOCX) == (
        _LOCAL_MISMATCH
    )


def test_a_local_header_that_declares_another_crc_is_refused() -> None:
    data = _plain_docx()

    assert _mismatch(ab.with_local_field(data, _MAIN, "crc", 0x12345678), ab.DOCX) == (
        _LOCAL_MISMATCH
    )


def test_a_local_header_that_declares_another_method_is_refused() -> None:
    data = _plain_docx()

    assert _mismatch(ab.with_local_field(data, _MAIN, "method", zipfile.ZIP_DEFLATED), ab.DOCX) == (
        _LOCAL_MISMATCH
    )


def test_a_local_header_with_other_flags_is_refused() -> None:
    data = _plain_docx()

    assert _mismatch(ab.with_local_field(data, _MAIN, "flags", 0x800), ab.DOCX) == _LOCAL_MISMATCH


def test_a_member_the_check_does_not_open_is_compared_as_well() -> None:
    data = ab.with_local_field(_plain_docx(), "_rels/.rels", "usize", 99)

    assert _mismatch(data, ab.DOCX) == _LOCAL_MISMATCH


def test_a_local_name_that_differs_from_the_central_one_is_refused() -> None:
    data = ab.with_local_name(_plain_docx(), "_rels/.rels", b"_rels/.relz")

    assert _mismatch(data, ab.DOCX) == _LOCAL_MISMATCH


def test_a_zip64_extra_field_only_in_a_local_header_is_refused() -> None:
    data = ab.docx_with_zip64_local_extra()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.read("_rels/.rels") == b"<Relationships/>"

    assert _mismatch(data, ab.DOCX) == _ZIP64_REFUSED


def test_bytes_before_the_first_entry_are_refused() -> None:
    # Junk that starts with the signature gets past the first check; any other is refused by it.
    data = b"PK\x03\x04junk" + _plain_docx()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert _MAIN in archive.namelist()

    assert _mismatch(data, ab.DOCX) == _OUTSIDE
    assert _mismatch(b"junk" + _plain_docx(), ab.DOCX) == "do not start with a ZIP signature"


def test_an_entry_that_exists_only_locally_before_the_archive_is_refused() -> None:
    other = ab.zip_bytes({"hidden.txt": "only here"})
    with zipfile.ZipFile(io.BytesIO(other)) as archive:
        local_entries = other[: archive.start_dir]
    data = local_entries + _plain_docx()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert "hidden.txt" not in archive.namelist()

    assert _mismatch(data, ab.DOCX) == _OUTSIDE


def test_a_gap_before_the_central_directory_is_refused() -> None:
    data = _plain_docx()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        start_dir = archive.start_dir
    gapped = ab.with_spliced_bytes(data, start_dir, inserted=b"gap!")
    with zipfile.ZipFile(io.BytesIO(gapped)) as archive:
        assert archive.read(_MAIN) == ab.word_body().encode()

    assert _mismatch(gapped, ab.DOCX) == _OUTSIDE


def test_a_gap_between_two_entries_is_refused() -> None:
    data = _plain_docx()
    gapped = ab.with_spliced_bytes(data, ab.end_of_member(data, "_rels/.rels"), inserted=b"gap!")
    with zipfile.ZipFile(io.BytesIO(gapped)) as archive:
        assert archive.read(_MAIN) == ab.word_body().encode()

    assert _mismatch(gapped, ab.DOCX) == _OUTSIDE


def test_a_data_descriptor_field_that_is_neither_zero_nor_the_central_value_is_refused() -> None:
    data = ab.with_local_field(ab.docx_streamed(), _MAIN, "crc", 0x12345678)

    assert _mismatch(data, ab.DOCX) == _LOCAL_MISMATCH


def test_a_data_descriptor_that_does_not_match_the_central_directory_is_refused() -> None:
    data = bytearray(ab.docx_streamed())
    descriptor = ab.end_of_member(bytes(data), _MAIN)
    assert data[descriptor : descriptor + 4] == b"PK\x07\x08"
    data[descriptor + 4] ^= 0xFF  # the CRC of the descriptor

    assert _mismatch(bytes(data), ab.DOCX) == _LOCAL_MISMATCH


def test_a_docx_written_to_a_stream_with_data_descriptors_passes() -> None:
    data = ab.docx_streamed()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert all(info.flag_bits & 0x8 for info in archive.infolist())

    assert _mismatch(data, ab.DOCX) is None


def test_a_data_descriptor_with_the_real_size_in_the_local_header_passes() -> None:
    """Some Word versions leave the real uncompressed size and zero the rest."""
    data = ab.docx_streamed()
    size = zipfile.ZipFile(io.BytesIO(data)).getinfo(_MAIN).file_size

    assert _mismatch(ab.with_local_field(data, _MAIN, "usize", size), ab.DOCX) is None


def test_a_data_descriptor_without_a_signature_passes() -> None:
    data = ab.docx_streamed()
    for name in ("[Content_Types].xml", "_rels/.rels", _MAIN):
        # Each removal moves the offsets that follow, so the end of the member is read again.
        data = ab.with_spliced_bytes(data, ab.end_of_member(data, name), removed=4)

    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.read(_MAIN) == ab.word_body().encode()
    assert _mismatch(data, ab.DOCX) is None


def test_a_valid_main_part_that_inflates_to_many_mib_passes_with_the_real_limit() -> None:
    """The inflater is called in blocks and keeps output of its own: all of it is drained."""
    data = ab.docx_with_compressed_main(ab.word_body("x" * (5 * 1024 * 1024)))

    assert _mismatch(data, ab.DOCX) is None


def test_inflating_a_bomb_above_the_limit_stays_far_below_the_limit_in_memory() -> None:
    data = ab.docx_with_inflating_bomb(65 * 1024 * 1024, declared=100_000)
    tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        result = _mismatch(data, ab.DOCX)
        _current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert result == "have a word/document.xml above 64 MiB uncompressed"
    assert peak < 16 * 1024 * 1024


# --- member names read one way, and the end record closing the file --------------------------

_AMBIGUOUS = "are a ZIP archive whose member names can be read in two ways"


def test_a_member_name_with_a_nul_byte_is_refused() -> None:
    data = ab.zip_bytes(
        {
            "[Content_Types].xml": ab.content_types("word/document.xml", ab.DOCX + ".main+xml"),
            "word/document.xmlQx": ab.word_body(),
        }
    ).replace(b"xmlQx", b"xml\x00x")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert _MAIN in archive.namelist()  # zipfile cuts the name at the NUL byte

    assert _mismatch(data, ab.DOCX) == _AMBIGUOUS


def test_a_unicode_path_record_in_the_central_directory_is_refused() -> None:
    raw = b"x.xml"
    data = ab.zip_bytes(
        {
            "[Content_Types].xml": ab.content_types("word/document.xml", ab.DOCX + ".main+xml"),
            "x.xml": ab.word_body(),
        },
        extras={"x.xml": ab.unicode_path_extra(raw, _MAIN)},
    )
    data = ab.with_extra_id_changed(data, "x.xml", "local", 0x9999)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert _MAIN in archive.namelist()  # the hole: zipfile renames the member

    assert _mismatch(data, ab.DOCX) == _AMBIGUOUS


def test_a_unicode_path_record_only_in_a_local_header_is_refused() -> None:
    data = ab.zip_bytes(
        {
            "[Content_Types].xml": ab.content_types("word/document.xml", ab.DOCX + ".main+xml"),
            "_rels/.rels": "<Relationships/>",
            "word/document.xml": ab.word_body(),
        },
        extras={"_rels/.rels": ab.unicode_path_extra(b"_rels/.rels", "other")},
    )
    data = ab.with_extra_id_changed(data, "_rels/.rels", "central", 0x9999)

    assert _mismatch(data, ab.DOCX) == _AMBIGUOUS


def test_bytes_after_the_end_record_are_refused() -> None:
    data = _plain_docx() + b"junk"
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert _MAIN in archive.namelist()

    assert _mismatch(data, ab.DOCX) == _OUTSIDE


def test_an_entry_that_exists_only_locally_after_the_end_record_is_refused() -> None:
    other = ab.zip_bytes({"hidden.txt": "only here"})
    with zipfile.ZipFile(io.BytesIO(other)) as archive:
        local_entries = other[: archive.start_dir]
    data = _plain_docx() + local_entries

    assert _mismatch(data, ab.DOCX) == _OUTSIDE


def test_a_docx_with_a_declared_zip_comment_passes() -> None:
    data = ab.with_zip_comment(_plain_docx(), b"made by a real tool")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.comment == b"made by a real tool"

    assert _mismatch(data, ab.DOCX) is None


def test_a_last_central_header_that_reads_on_into_the_end_record_is_refused() -> None:
    data = ab.with_last_central_comment_longer(_plain_docx(), 4)

    assert _mismatch(data, ab.DOCX) == "are not a readable ZIP archive"


# --- where the directory is, one disk, and deflate data that cannot be inflated ----------------


def test_a_directory_whose_offsets_are_all_shifted_together_is_refused() -> None:
    data = ab.with_directory_shifted(_plain_docx(), 4)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.read(_MAIN) == ab.word_body().encode()  # the hole: zipfile compensates

    assert _mismatch(data, ab.DOCX) == _OUTSIDE


def test_an_end_record_with_a_disk_number_above_zero_is_refused() -> None:
    assert _mismatch(ab.with_end_record_disk(_plain_docx(), 1), ab.DOCX) == (
        "are not a readable ZIP archive"
    )


def test_a_central_header_that_starts_on_another_disk_is_refused() -> None:
    data = ab.with_central_start_disk(_plain_docx(), _MAIN, 1)

    assert _mismatch(data, ab.DOCX) == "are not a readable ZIP archive"


def test_a_types_file_with_corrupt_deflate_data_is_refused_without_an_error() -> None:
    data = ab.zip_pairs_bytes(
        [
            ("[Content_Types].xml", ab.content_types("word/document.xml", ab.DOCX + ".main+xml")),
            (_MAIN, ab.word_body()),
        ],
        deflated=frozenset({"[Content_Types].xml"}),
    )
    data = ab.with_corrupt_deflate(data, "[Content_Types].xml")

    assert _mismatch(data, ab.DOCX) == "are not a readable ZIP archive"


def test_an_odf_manifest_with_corrupt_deflate_data_is_refused_without_an_error() -> None:
    data = ab.zip_bytes(
        {
            "mimetype": ab.ODT,
            "META-INF/manifest.xml": ab.manifest_xml(ab.ODT),
            "content.xml": "<office:document-content/>",
        },
        deflated=frozenset({"META-INF/manifest.xml"}),
    )
    data = ab.with_corrupt_deflate(data, "META-INF/manifest.xml")

    assert _mismatch(data, ab.ODT) == "are not a readable ZIP archive"
