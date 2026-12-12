# Entwurf: Kommentar an Excauboi auf PR #54 (Befunde der Gegenpruefung, 12.12.2026)

Thanks for the quick rebase, and the four points check out exactly as you describe them: I
measured the switched-off surface byte-identical to 0.10.0 across every switch state, your
duplicate-name refusal catches both orders including the case-folded pair, and the main part
really is inflated from its own bytes. The old 0.10.0 test suite runs against your head with
eleven expected differences and nothing else. Good work.

My counter-check then went over the whole update_attachment path with 73 files of my own
(47 hostile, 21 controls, 5 observations), and one hostile file got through, so the merge
waits for one more round:

**The local file header is never compared with the central directory.** `ZipFile.open` checks
only the file name, and the size, CRC, method and flag fields of the local header are read by
nobody: a docx whose local header declares a different uncompressed size than the central
directory (my probe: usize + 1, otherwise byte-identical to a valid file) is accepted and
written. The comment in `attachment_type.py` ("zipfile checks the local header against the
central one") promises more than `zipfile` does. This is the same two-readers class your
duplicate-name check closes, one level down: a reader that walks local headers sees other
data than one that walks the central directory. Two smaller observations share the cause:
a ZIP64 extra field only in the local header is tolerated, and so is an entry that exists
only locally, placed before the archive the end record points at. Would you compare the
local header fields (sizes, CRC, method, flags) against the central directory for the parts
you open, with the data-descriptor case (flag bit 3) handled, and decide what prepended data
before the first central entry should do?

**One more measurement, cheap to fix in the same place:** the main-part inflation calls
`decompress` with `max_length` of 64 MiB + 1 in one go, and the process peak during my
bomb probe was about twice the cap (135 MB). Inflating in bounded blocks keeps the peak
near the cap itself. The staging semaphore already serialises the check per process, so
this is about the ceiling, not about concurrency.

Everything else from my side is green, including budget (26372 of 30000) and the live
roundtrip preparation. After your push I rerun the counter-check on the new head, and it
goes into 0.10.1 as planned.
