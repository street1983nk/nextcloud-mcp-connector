# Measuring spike: notes_update and files_move (MEAS-01)

**Status:** Part A (Notes REST API v1) written in plan 43-06 on 2026-12-25 and awaiting the owner's acceptance (line `FREIGABE teil-a` in `raw/43-freigaben.txt`). Part B (Files, the merged `files_move` from PR 95) follows in plan 43-12. This document measures nothing itself: it reads the raw lines that plans 43-01 to 43-05 and 43-25 wrote, and every number below is copied from those lines, never rounded and never derived unless the text says "derived".
**Raw protocols:** all paths `raw/...` are relative to `.planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/`. A cited line is given as `file:line` with its marker; long lines are cut after their identifying fields.
**Measurement period:** 2026-12-22 17:05 (first Notes request, M-N1, `raw/43-01-notes-etag.txt:22`) to 2026-12-25 06:00 (last lock series on Nextcloud 32, `raw/43-05-notes-fehlerfaelle.txt:481`), times as written by the measuring framework.
**Instances:**
- Nextcloud 32.0.15 (build 32.0.15.1) with Notes 5.0.2, AppAPI 32.0.0 through a `manual-install` daemon without an ExApp container (D-43-09), image `nextcloud:32.0.15-apache`, read with `occ status` and `occ app:list` (`raw/43-02-instanzen.txt:39`, `raw/43-03-notes-ifmatch.txt:43-44`).
- Nextcloud 35.0.0 (build 35.0.0.10) with Notes 6.1.0, AppAPI 35.0.0, the ExApp container of this app (image built 2026-12-22, tag equal to the registered app version), read the same way (`raw/43-01-notes-etag.txt:19-20`).
- sabre/dav 4.7.0 on both, read from `3rdparty/composer.lock` (`raw/43-02-instanzen.txt:41`, `:66`).
- Nextcloud 33 and 34 were not measured for Part A.
**Login ways:** every measurement ran twice, under AppAPI impersonation (`auth=appapi`) and with an app password of the same account (`auth=basic`), and records the comparison as a line `... GLEICH appapi_basic=<ja|nein>`. On Nextcloud 35 the ETag header was also read from inside the ExApp container against `http://caddy` (the production way); on Nextcloud 32 there is no ExApp container, so only the direct way exists there.
**Measuring framework:** `raw/43-01-messrahmen.py.txt` and its successors, each run released by its own line in `raw/43-freigaben.txt`; the lock and quota measurements of 43-25 ran with framework version `8dee649a` (`raw/43-ablauf.txt`, `PLAN 43-25 fortsetzung`).
**Test data:** throwaway notes with title prefix `p43-` and categories `p43-<random>`; every run deletes only its own data after checking the prefix (`CLEANUP ... praefix_geprueft=ja`). No raw protocol contains note content: the 412 body is only probed for a canary string (`kanarie_im_rumpf=<ja|nein>`), ETags of real objects appear shortened to 8 characters.

Nothing in this document counts as established unless a raw line under `raw/` carries it. Where a measurement is missing, the section says "not measured" and why.

### Owner decision of 2026-12-25: minimum version Nextcloud 33

`raw/43-freigaben.txt`, line `FREIGABE untergrenze-nextcloud-33 antwort=ja-weg-1 datum=2026-12-25` (commit `357568fa` on main): with the next store release Nextcloud 33 becomes the smallest supported version, because Nextcloud 32 has had no maintenance since 2026-09-10 (last version 32.0.15). The special behaviour of Nextcloud 32 under a lock (Section M-N7: the PUT waits until the lock ends, then answers 412) is not built into `notes_update`. Before plan 43-13, the lock is measured on Nextcloud 33 with a positive control.

Consequence for this document: every Nextcloud 32 result below stays recorded as a measurement, but Nextcloud 32 no longer carries the promise to issue 58. The lower edge that carries the promise is now Nextcloud 33, and for Nextcloud 33 the lock measurement (M-N7 b) is an open gap before 43-13. The other seven measurements were taken on 32 and 35; Notes 6.0.x and 6.1.x run on Nextcloud 33 (RESEARCH 1.6), the same Notes line as the measured 6.1.0 on Nextcloud 35, and RESEARCH 1.6 found the ETag and If-Match code byte-identical across 4.13.1 to 6.1.2. That is a source reading, not a measurement on 33; it is named again in "Grenzen der Messung". The appinfo, README and store texts are changed in a separate step, not in this plan.

## Decision criteria, fixed in advance

Both abort criteria are functions, not prose (43-RULES F.6). Each is fired once at a planted counterexample before its real evaluation.

**`abort_notes_if_match()`**, `raw/43-03-abbruch.py.txt` (sha256 `de8e6ff216f7c28ab2fad7a349f7bb35efa7c89cefcb72971a3ed7966d086325`), in the wording of its docstring: it "does NOT fire only when all four conditions of RESEARCH.md section 10 hold on every measured edge (instance times login way): M-N2 answered 200, the etag afterwards is a different one, the content read back is the sent one, and M-N3 answered exactly 412. Every other state fires, a missing or unreadable line included (fail closed)." An edge is the pair of one `aktuell` and one `veraltet` line with the same `nc` and `auth`; "an edge with one half missing, a duplicate with another verdict, an unreadable etag or no measured edge at all fires the criterion." The planted counterexample turns every stale PUT into a 200.

**`abort_files_move()`** belongs to Part B. RESEARCH section 10 fixes it as: not fired only when the move answers 201, the source afterwards answers 404, the destination is readable, the content is byte-identical, and M-F2 answers exactly 412 without moving. Since PR 95 was merged before the measurement, it is only a plausibility check there (43-RULES F, supplement of 2026-12-24); it is evaluated in plans 43-22 and 43-12, not here.

If `abort_notes_if_match()` fires, the promise to issue 58 is corrected towards the reporter instead of rebuilt (MEAS-01), and no line of Notes product code is written.

## Teil A: Notes REST API v1

Eight measurements M-N1 to M-N8 after RESEARCH section 10. Each subsection names the command, the expected answer, the measured result, the counter-check, the positive control and the raw lines.

### M-N1: ETag header on GET, equal to the body field

- **Command:** `GET /index.php/apps/notes/api/v1/notes/<id>` with `Accept: application/json`, response header and body recorded.
- **Expected:** header `ETag: "<hex>"` in quotes, body field `etag` the same hex value without quotes.
- **Measured, Nextcloud 35:** 200 on four runs (appapi and basic, direct and production way), `kopf_form=gequotet kopf_anzahl=1 rumpf_gequotet=nein rumpf_hex32=ja gleich=ja`, the same ETag in all four runs.
- **Measured, Nextcloud 32:** as part of 43-03 on the direct way under both logins: `kopf_form=gequotet kopf_gleich_rumpf=ja`.
- **Counter-check:** the production way (ExApp container against `http://caddy`) delivers the header unchanged; a wrong app secret gives 401 and no ETag on both ways, and the ETag is unchanged afterwards. On Nextcloud 32 the production way and the 401 check are not measured, because no ExApp container exists there (D-43-09 b).
- **Positive control:** the header comparison detects 5 of 5 falsified variants (one character changed, quotes lost, weak, suffix `-gzip`, header missing), once with invented and once with measured values; `exapp_impersonation.log` names the measuring account for exactly the two impersonated GETs.
- **Raw lines:** `raw/43-01-notes-etag.txt:23-26` (`NOTES-ETAG auth=... weg=... status=200 ... gleich=ja`), `:27` (`NOTES-ETAG GLEICH appapi_basic=ja ... etag_aller_laeufe_gleich=ja laeufe=4`), `:28` (`KONTROLLE NOTES-ETAG verfaelschter_kopf herkunft=gemessen varianten=5 erkannt=5`), `:31` (impersonation log), `:32-34` (negative control 401, ETag unchanged), `:36` (`MESSUNG M-N1 instanz=nc35 ... erwartung=erfuellt`); Nextcloud 32: `raw/43-03-notes-ifmatch.txt:46`, `:47`, `:53`.
- **What this means for NUPD-01 and NUPD-02:** `notes_read` can hand out the ETag from the header, and the body carries the same value as a fallback; the header form is the strong, quoted one that `dav.normalize_etag` expects.

### M-N2: PUT accepts the quoted ETag

- **Command:** `PUT /index.php/apps/notes/api/v1/notes/<id>` with body `{"content": "<new text>"}` and `If-Match: "<etag from M-N1>"`.
- **Expected:** 200, the body carries a new `etag`, a new GET returns the sent text byte-identical.
- **Measured:** 200 on Nextcloud 32 and 35 under both logins, `etag_verschieden=ja inhalt_neu=ja rumpf_etag_gleich_nachgelesen=ja`; the PUT answer carries no ETag header (`kopf_etag_auf_put=nein`), the new ETag comes from the body.
- **Counter-check:** the content comparison runs over the hash of the content read back with GET, not over a client field. The bare token without quotes is refused with 412 on every edge (`NOTES-IF-MATCH blank ... status=412 angenommen=nein`, pitfall 1).
- **Positive control:** the falsified-header control of M-N1 ran in the same program before the PUT (`raw/43-03-notes-ifmatch.txt:18`, `:47`).
- **Raw lines:** `raw/43-03-notes-ifmatch.txt:19`, `:25` (Nextcloud 35), `:48`, `:54` (Nextcloud 32), `NOTES-IF-MATCH aktuell nc=<n> auth=<a> status=200 etag_vorher=... etag_nachher=... inhalt_neu=ja kopf_etag_auf_put=nein`; blank token `:20`, `:26`, `:49`, `:55`; equality `:29`, `:58`; `MESSUNG M-N2-M-N3 ... erwartung=erfuellt` at `:30` and `:59`.
- **What this means for NUPD-01:** exactly one strong, quoted ETag is accepted; the tool must quote the token itself and must take the new ETag from the body of the 200.

### M-N3: PUT refuses a stale ETag

- **Command:** the same PUT again with the ETag from M-N1, now stale.
- **Expected:** 412, the note unchanged (ETag equal, content byte-identical).
- **Measured:** 412 on Nextcloud 32 and 35 under both logins, `unveraendert=ja`.
- **Counter-check:** ETag and content hash after the attempt are read over the other login way (`gegengeprueft_ueber=basic` or `=appapi`) and equal the state after M-N2.
- **Positive control:** the planted counterexample of the abort criterion (every stale PUT set to 200) fires: `ABBRUCH kontrolle=erkannt`.
- **Abort criterion:** `ABBRUCH notes_if_match=nein grund=m-n2-200-etag-gewechselt-inhalt-gesendet-m-n3-412-auf-allen-kanten`. Plan 43-06 evaluated the same function again over the whole raw set of Part A (Section "Evaluation over the whole raw set" below).
- **Raw lines:** `raw/43-03-notes-ifmatch.txt:21`, `:27`, `:50`, `:56` (`NOTES-IF-MATCH veraltet nc=<n> auth=<a> status=412 unveraendert=ja gegengeprueft_ueber=...`), `:146-147` (`ABBRUCH kontrolle=erkannt`, `ABBRUCH notes_if_match=nein`).
- **What this means for NUPD-01:** a stale ETag never overwrites a note on either edge. This is the conflict detection promised to issue 58, measured on the direct request.

### M-N4: `If-Match: *`, a missing header, and the 412 body

- **Command:** two PUTs on an existing note, once with `If-Match: *`, once without the header; separately, a PUT with a stale ETag on a note whose content carries a canary string.
- **Expected:** the star gives 412 (it never matches), the missing header gives 200 and overwrites unconditionally; the 412 body carries the full note with `content`.
- **Measured:** on Nextcloud 32 and 35 under both logins: star `status=412 ueberschrieben=nein`, no header `status=200 ueberschrieben=ja`; the 412 body `hat_content=ja kanarie_im_rumpf=ja hat_message=nein`. After the run without header the note was set back to its previous content (`wiederhergestellt ... alter_inhalt=ja`).
- **Counter-check (A5):** an artificial 412 with a full note sent in-process through `notes_client.get_note` and `ocs.parse_app_json` (httpx MockTransport, no instance): the canary appears neither in `message` nor in `hint` of the error.
- **Positive control:** the canary search finds a planted canary and finds nothing in a body without it, per instance and login; the A5 path shows the canary when it is planted in a `message` field.
- **Raw lines:** `raw/43-03-notes-ifmatch.txt:80`, `:87`, `:115`, `:122` (`KONTROLLE NOTES-412-RUMPF kanariensuche ... kontrolle=erkannt`), `:82`, `:89`, `:117`, `:124` (`NOTES-412-RUMPF nc=<n> hat_content=ja kanarie_im_rumpf=ja hat_message=nein`), `:83-85`, `:90-92`, `:118-120`, `:125-127` (`NOTES-PUT if-match-stern ... status=412`, `NOTES-PUT ohne-if-match ... status=200 ueberschrieben=ja`), `:94`, `:129` (`NOTES-PUT GLEICH appapi_basic=ja`), `:95`, `:130` (`MESSUNG M-N4-412-RUMPF ... erwartung=erfuellt`), `:139-141` (`NOTES-412-MELDUNG kanarie_in_message=nein kanarie_in_hint=nein`, control, `MESSUNG A5-MELDUNG erwartung=erfuellt`).
- **What this means for NUPD-01 and NUPD-02:** the header is mandatory, because without it Notes overwrites; the star must stay refused by `dav.normalize_etag`. The 412 body contains the whole note and must be discarded unread; the absence of a leak today is luck of the parse path (no `message` field), so 43-13 keeps a negative test for it.

### M-N5: ETag change for two writes in the same second

- **Command:** read, then two PUTs with different content as fast as possible, each with the ETag just read; server second from the `Date` header and `modified` from the body recorded; 20 runs per login and instance.
- **Expected (RESEARCH 1.3):** the ETag always changes, because the API path hashes the content itself.
- **Measured:** in 53 of 80 pairs (Date rule: 24 on Nextcloud 35, 29 on Nextcloud 32) the two writes fell into the same server second, and the ETag changed in all 53 (`davon_etag_gleich=0`); by the hash rule (same `modified`) 57 pairs, 0 with equal ETag.
- **Counter-check:** the same sequence writing the same content twice: the ETag stays equal in 12 of 12 pairs within one second by the Date rule (correction line `BERICHTIGUNG 43-04`, the earlier figure 17 of 17 counts by the `modified` rule).
- **Positive control:** the `Date` header reaches the measurement and the rule of `files._http_second` reads it, an unreadable value gives no second (`KONTROLLE NOTES-SEKUNDE date-kopf ... kontrolle=erkannt`, per instance); the evaluation function separates three planted line sets (`AUSWERTUNG A3 kontrolle=erkannt`).
- **Raw lines:** `raw/43-04-notes-sekunde.txt:24`, `:184` (Date control), `:153` (`NOTES-SEKUNDE SUMME nc=35 laeufe=40 gleiche_sekunde=24 davon_etag_gleich=0`), `:303` (`NOTES-SEKUNDE SUMME nc=32 laeufe=40 gleiche_sekunde=29 davon_etag_gleich=0`), `:154`, `:304` (`NOTES-SEKUNDE GLEICH appapi_basic=ja`), `:155`, `:305` (`MESSUNG M-N5 ... erwartung=erfuellt`), `:315-318` (`AUSWERTUNG`, `BEFUND A3 etag_wechselt_in_gleicher_sekunde=ja ... folge=vorsicht`), `:321-322` (`BERICHTIGUNG 43-04`, final `SATZ A3`).
- **What this means for NUPD-01:** the same-second check required by NUPD-01 is built in, but as an additional precaution, not a necessity as it is for `files_update`; docs and docstring say exactly that (`SATZ A3`).

### M-N6: side effects of a PUT with `title` or `category`

- **Command:** on a throwaway note that is the only file of its category, `PUT` with `content` and a new `category`; the file tree below the notes folder listed per PROPFIND before and after, as path count and hash of the sorted paths. Further cases: a second file in the folder, a sub-category, an attachment folder, a PUT with only `content`, a title collision.
- **Expected (RESEARCH 1.7):** the file moves into the new category folder, the new folder is created, the old folder is removed when it becomes empty.
- **Measured, on Nextcloud 32 and 35 under both logins:** `category` moves the file, creates the target folder, takes the attachment folder `.attachments.<id>` along and removes the emptied old folder together with an emptied parent folder (`rekursiv`); a `title` that already exists is stored with the suffix ` (2)` and the file is renamed. A PUT with only `content` leaves path, title, category and the whole tree untouched (`gleich=ja titel_gleich=ja kategorie_gleich=ja baum_gleich=ja`, same tree hash before and after).
- **Counter-check:** with a second file in the same folder the old folder stays (`alter_ordner_danach=vorhanden`): emptiness is the trigger.
- **Positive control:** the tree hash changes in every category case, so the tree comparison sees a change when there is one; the "only content" case is the A4 measurement itself.
- **Raw lines:** `raw/43-05-notes-nebenwirkung.txt:30`, `:33`, `:35`, `:37`, `:40`, `:43` (Nextcloud 35, appapi), `:45-58` (Nextcloud 35, basic), `:77-105` (Nextcloud 32), `:40`, `:55`, `:87`, `:102` (`NOTES-NUR-CONTENT ... gleich=ja ... baum_gleich=ja`), `:59`, `:106` (`NOTES-NEBENWIRKUNG GLEICH appapi_basic=ja felder=24 abweichend=keine`), `:60`, `:107` (`MESSUNG M-N6 ... erwartung=erfuellt`); summary lines `BEFUND A4 43-05` and `BEFUND 43-05-01` in `raw/43-ablauf.txt`.
- **What this means for NUPD-02 and D-43-03:** `notes_update` writes only `content`. A write with `category` removes folders inside the Notes app, where `tests/contract/test_no_destructive_calls.py` cannot see it; a write with only `content` provably does not. The new module header of `nextcloud/clients/notes.py` names exactly this.

### M-N7: read-only note, locked note, full quota

- **Command:** (a) PUT on a note in a share without write permission; (b) PUT on a note whose file is locked by a second party, wall clock around the PUT; (c) PUT with content larger than the remaining quota.
- **Expected:** (a) 403, unchanged for the owner; (b) 423 after up to four seconds (`retryIfLocked`, 5 tries, 1 s pause); (c) 507.
- **Measured (a), both instances, both logins:** 403, content hash at the owner unchanged (`beim_eigentuemer_unveraendert=ja`).
- **Measured (b), Nextcloud 35, lock via `files_lock`:** 423 after 4.4 s (appapi, `dauer_genau_s=4.430`) and 4.5 s (basic, `4.457`), nothing written.
- **Measured (b), Nextcloud 32, transactional lock by a slow upload of the owner (no `files_lock` on 32):** in 18 of 18 valid rounds (lock durations 8, 15 and 25 s, three rounds each per login) 412 instead of 423, and only after the lock ended (`art=wartet-bis-ende-der-sperre`). The PUT alone took, appapi: 8 s lock 1.4, 3.7, 0.2 s; 15 s lock 8.3, 8.5, 8.4 s; 25 s lock 18.5, 17.8, 18.4 s; basic: 8 s lock 1.3, 2.3, 2.3 s; 15 s lock 8.3, 8.3, 8.5 s; 25 s lock 17.9, 17.6, 18.1 s. The rejected PUT wrote in no round: after the upload the owner holds the 65536 bytes of the upload, not the sent content. The GET for the ETag before the PUT was not timed; from upload duration minus 2.0 s lead minus PUT it waited at least 3.5 to 5.6 s per round, derived, not measured. The cause on the side of Notes or Nextcloud is not measured; the reading in the raw line is that the file changed under the lock, so the stale If-Match answers 412.
- **Measured (c):** 507 with `geschrieben=nein` on both instances under both logins in the first valid run; on Nextcloud 32 a later run showed the default quota taking effect with a delay (BEFUND 43-25-05, its quota lines are not a valid measurement), and a separate read-only check afterwards confirms the reset (account writes, reads and removes 1024 bytes).
- **Counter-check:** (a) with write permission 200 and the owner reads exactly the sent bytes; (b) the unlocked neighbour note answers 200 in 0.3 s in the same run (Nextcloud 32: 200 in 18 of 18 rounds), and after the lock the same PUT goes through with 200 and a new hash; (c) a 1 KiB WebDAV PUT into the same account answers 507 as well.
- **Positive control:** (b) on Nextcloud 32 every round starts with an upload control (a slow upload alone must arrive with 2xx, 204 after 4.95 to 5.14 s); on Nextcloud 35 the lock was set under both logins and released by the cleanup with 200, the file writable afterwards; (c) the 1 KiB control above.
- **Raw lines:** `raw/43-05-notes-fehlerfaelle.txt:43-44`, `:49-50` (read-only Nextcloud 32), `:99-100`, `:107-108` (read-only Nextcloud 35), `:103-104`, `:111-112` (`NOTES-SPERRE nc=35 status=423 dauer_s=4.4 weg=files_lock`, `... dauer_s=4.5`, neighbour 200), `:120-123`, `:174-177` (`NOTES-KONTINGENT ... status=507 geschrieben=nein`, 1 KiB control 507), `:129` (`NOTES-FEHLERFAELLE GLEICH appapi_basic=ja nc=35 ... felder=16 abweichend=keine`), `:130` (`MESSUNG M-N7 instanz=nc35 ... erwartung=erfuellt`), `:277` (`BEFUND 43-25-03 ... status=412 ... erwartet=423`), `:305` (`BEFUND 43-25-04 notes-put-wartet-bis-zum-ende-der-sperre`), `:324` to `:463` (`NOTES-SPERRE nc=32 status=412 ... art=wartet-bis-ende-der-sperre`), `:481` (`MESSUNG M-N7 instanz=nc32 ... erwartung=abweichend`), `:494` (`REIHE 43-25 nc32 ... runden=18 gueltig=18 status=412/18 ... geschrieben_durch_put=nein/18`), `:495` (`BEFUND 43-25-05`), `:506-508`, `:514` (`NACHKONTROLLE`), `:58` (`TIMEOUT heute=30.0`), `:515` (`BEFUND A9-NOTES sperre_dauer_s=18.5 timeout_heute=30.0 reicht=ja-nur-bis-25-s-gemessen folge=pruefen-in-43-13`). Lines `:158`, `:165` are not a lock measurement (BEFUND 43-25-01 at `:197`, the upload never started).
- **Nextcloud 33:** not measured. Since the owner decision of 2026-12-25 it is the lower edge, so the lock measurement on 33 with a positive control is an open gap before 43-13.
- **What this means for NUPD-01:** on Nextcloud 35 a locked note gives a clear 423 within 4.5 s, well inside the read timeout of 30.0 s. The Nextcloud 32 behaviour (wait until the lock ends, then 412) is recorded, but by the owner decision it is not built in and does not carry the promise. 403, 423 and 507 are separate branches; 412 stays the conflict sentence. The timeout of 30.0 s is not simply raised.

### M-N8: which Notes version runs where

- **Command:** `GET /ocs/v2.php/cloud/capabilities` and `occ app:list`, on both instances.
- **Expected:** Notes 6.1.x on 35, Notes 5.0.x or 4.13.x on 32; the `api_version` capability names a 1.x.
- **Measured:** Nextcloud 32.0.15 with Notes 5.0.2, Nextcloud 35.0.0 with Notes 6.1.0, both with `api_versions=0.2,1.3,1.4`, `generation_1=ja`, capability version equal to the `occ` version. On Nextcloud 35 under both logins, `NOTES-VERSION GLEICH appapi_basic=ja`; on Nextcloud 32 only under `auth=basic`, because AppAPI was not yet registered there at the time (BEFUND 43-02, line 84). Under AppAPI on 32 M-N8 is not measured; `occ app:list` reads Notes 5.0.2 in every later run on 32.
- **Counter-check:** the product function `check_api_version` lets both measured lists pass and refuses `0.2` alone and `2.0`.
- **Positive control:** the server version from the capabilities equals the one from `occ status` (`VERSION-KONTROLLE ... gleich=ja`).
- **Raw lines:** `raw/43-02-instanzen.txt:39-43` (Nextcloud 32, `NOTES-VERSION nc=32 notes=5.0.2 api_versions=0.2,1.3,1.4 generation_1=ja auth=basic`), `:61-68` (Nextcloud 35), `:81` (`VERIFY 43-02 check_api_version`), `:82` (`BEFUND 43-02-04`: the api_version does not tell which Notes line answers), `:84` (`BEFUND 43-02 appapi-auf-nc32=nicht-hergestellt`).
- **What this means for NUPD-01:** `check_api_version` covers the generation, not the app version; the Notes line on an instance must be read from the app list when it matters.

### Evaluation over the whole raw set

Plan 43-06 ran two programs over the raw files, without an instance and without an environment file; both are kept as text copies (`raw/43-06-teil-a-check.py.txt`, `raw/43-06-abbruch-gesamt.py.txt`), their lines stand in `raw/43-06-teil-a.txt`.

- **Completeness:** for each of the eight ids M-N1 to M-N8 the check looks for the subsection in this document, with a reference to its raw file, and for at least one matching raw line; ids and raw markers are fixed in the program. Result: `VOLLSTAENDIG notes erwartet=8 in_doku=8 mit_rohzeile=8 fehlend=keine`. Positive control: the same program against a copy of this document without the subsection M-N4 reports exactly `M-N4:doku`, and against an empty raw set it finds no raw line (`VOLLSTAENDIG kontrolle=erkannt`).
- **Abort criterion:** `abort_notes_if_match()`, loaded unchanged from `raw/43-03-abbruch.py.txt` (sha256 prefix `de8e6ff2`), evaluated over all six raw files of the Notes part (1240 lines), not only over the file of 43-03. The planted counterexample (every stale PUT set to 200) fires it: `ABBRUCH kontrolle=erkannt umfang=teil-a-gesamt`. The real lines do not: `ABBRUCH notes_if_match=nein umfang=teil-a-gesamt grund=m-n2-200-etag-gewechselt-inhalt-gesendet-m-n3-412-auf-allen-kanten`. By construction the function judges the direct If-Match edges (M-N2 and M-N3); the lock behaviour is judged separately under A9 below.

**The abort criterion has not fired. The promise to issue 58 is not corrected on the basis of Part A.**

### Assumptions of the Notes part

The assumptions of RESEARCH section 9 that concern Notes. One of three words per row: belegt (supported), widerlegt (refuted), nicht-messbar (not measurable). A row with several parts carries the word of its least favourable part, as in `docs/spike-tasks.md` section 8. The same verdicts stand as `ANNAHME` lines in `raw/43-06-teil-a.txt`.

| Id | Assumption | Verdict | Evidence | Consequence |
|---|---|---|---|---|
| A1 | The ETag header of the Notes GET arrives unchanged at the connector through HaRP and the reverse proxy | belegt | `raw/43-01-notes-etag.txt:25-26`, production way on Nextcloud 35 under both logins, quoted and equal to the body; Nextcloud 32 has no production way (no ExApp container), there the direct way delivers the quoted header (`raw/43-03-notes-ifmatch.txt:46`, `:53`) | `notes_read` can hand out the header ETag; the body field is the same value |
| A2 | Under AppAPI impersonation the Notes API behaves as under the app password | belegt | every `GLEICH` line of M-N1 to M-N8 reads `appapi_basic=ja`; the one deviation, the last Nextcloud 32 run of 43-25, concerns only the four quota fields and is BEFUND 43-25-05 (delayed quota, cause unmeasured), the lock series was equal in every round; M-N8 under AppAPI on Nextcloud 32 is not measured | no special branch for the ExApp way |
| A3 | The Notes ETag changes even for two content changes in the same second | belegt | `raw/43-04-notes-sekunde.txt:318` (`BEFUND A3 ... gleiche_sekunde=53 davon_etag_gleich=0`), control 12 of 12 equal for equal content | the same-second check is an additional precaution, not a necessity |
| A4 | A PUT with only `content` leaves title, category and file path untouched | belegt | `raw/43-05-notes-nebenwirkung.txt:40`, `:55`, `:87`, `:102` (`NOTES-NUR-CONTENT ... gleich=ja ... baum_gleich=ja`), counterpart BEFUND 43-05-01 | D-43-03 carries: `notes_update` writes only `content` |
| A5 | The 412 answer of Notes does not fall into a branch of our client that turns the body into text | belegt | `raw/43-03-notes-ifmatch.txt:139-141` (`kanarie_in_message=nein kanarie_in_hint=nein`, control `erkannt`), live 412 body without `message` on both edges | the 412 body is discarded unread; 43-13 pins this with a negative test |
| A9 | A locked note answers 423, and how long the server takes for it (Notes half) | widerlegt | Nextcloud 35: 423 after 4.4 and 4.5 s (`raw/43-05-notes-fehlerfaelle.txt:103`, `:111`); Nextcloud 32: 412 instead of 423 in 18 of 18 rounds, only after the lock ended, the PUT alone up to 18.5 s at a 25 s lock, never written (`:494`, `:515`); Nextcloud 33 not measured | by the owner decision of 2026-12-25 Nextcloud 32 no longer carries the promise and its behaviour is not built in; the lock on Nextcloud 33 is an open gap before 43-13 (precondition d); the Files half of A9 belongs to Part B |

### Status matrix of Part A

One row per measurement and instance. "appapi / basic" gives the result under AppAPI impersonation and under the app password; "equal" is the `GLEICH` line of that block.

| Measurement | Instance | appapi | basic | Equal | Expected | Raw line |
|---|---|---|---|---|---|---|
| M-N1 ETag header, direct way | 35 | 200, quoted, equal to body | 200, quoted, equal to body | ja | yes | `raw/43-01-notes-etag.txt:23-24`, `:27` |
| M-N1 ETag header, production way | 35 | 200, quoted, equal to body | 200, quoted, equal to body | ja | yes | `raw/43-01-notes-etag.txt:25-27` |
| M-N1 wrong secret | 35 | 401, no ETag | (not applicable) | (not applicable) | yes | `raw/43-01-notes-etag.txt:32-33` |
| M-N1 ETag header, direct way | 32 | quoted, equal to body | quoted, equal to body | (in M-N2 block) | yes | `raw/43-03-notes-ifmatch.txt:46`, `:53` |
| M-N1 production way and wrong secret | 32 | not measured, no ExApp container | not measured | (none) | (none) | D-43-09 b |
| M-N2 current validator | 35 | 200, new ETag, content sent | 200, new ETag, content sent | ja | yes | `raw/43-03-notes-ifmatch.txt:19`, `:25`, `:29` |
| M-N2 current validator | 32 | 200, new ETag, content sent | 200, new ETag, content sent | ja | yes | `raw/43-03-notes-ifmatch.txt:48`, `:54`, `:58` |
| M-N2 bare token | 35 and 32 | 412 | 412 | ja | yes | `raw/43-03-notes-ifmatch.txt:20`, `:26`, `:49`, `:55` |
| M-N3 stale validator | 35 | 412, unchanged | 412, unchanged | ja | yes | `raw/43-03-notes-ifmatch.txt:21`, `:27` |
| M-N3 stale validator | 32 | 412, unchanged | 412, unchanged | ja | yes | `raw/43-03-notes-ifmatch.txt:50`, `:56` |
| M-N4 star | 35 and 32 | 412, not overwritten | 412, not overwritten | ja | yes | `raw/43-03-notes-ifmatch.txt:83`, `:90`, `:118`, `:125` |
| M-N4 no header | 35 and 32 | 200, overwritten | 200, overwritten | ja | yes | `raw/43-03-notes-ifmatch.txt:84`, `:91`, `:119`, `:126` |
| M-N4 412 body | 35 and 32 | content and canary, no message | content and canary, no message | ja | yes | `raw/43-03-notes-ifmatch.txt:82`, `:89`, `:117`, `:124` |
| A5 error text | in-process | canary in neither message nor hint | (not applicable) | (not applicable) | yes | `raw/43-03-notes-ifmatch.txt:139-141` |
| M-N5 same second | 35 | 13 pairs, 0 equal ETag | 11 pairs, 0 equal ETag | ja | yes | `raw/43-04-notes-sekunde.txt:93`, `:150`, `:154` |
| M-N5 same second | 32 | 14 pairs, 0 equal ETag | 15 pairs, 0 equal ETag | ja | yes | `raw/43-04-notes-sekunde.txt:239`, `:300`, `:304` |
| M-N6 category, only file | 35 and 32 | moved, old folder removed | moved, old folder removed | ja | yes | `raw/43-05-notes-nebenwirkung.txt:30`, `:45`, `:77`, `:92` |
| M-N6 only content | 35 and 32 | path, title, category, tree unchanged | path, title, category, tree unchanged | ja | yes | `raw/43-05-notes-nebenwirkung.txt:40`, `:55`, `:87`, `:102` |
| M-N7 a read-only | 35 | 403, unchanged | 403, unchanged | ja | yes | `raw/43-05-notes-fehlerfaelle.txt:99`, `:107` |
| M-N7 a read-only | 32 | 403, unchanged | 403, unchanged | ja (part) | yes | `raw/43-05-notes-fehlerfaelle.txt:43`, `:49`, `:55` |
| M-N7 b lock, files_lock | 35 | 423 after 4.4 s | 423 after 4.5 s | ja | yes | `raw/43-05-notes-fehlerfaelle.txt:103`, `:111`, `:129` |
| M-N7 b lock, transactional | 32 | 412 after lock end, 9 of 9 | 412 after lock end, 9 of 9 | same per round | no | `raw/43-05-notes-fehlerfaelle.txt:494` |
| M-N7 b lock | 33 | not measured, open before 43-13 | not measured | (none) | (none) | `FREIGABE untergrenze-nextcloud-33` |
| M-N7 c quota | 35 | 507, not written | 507, not written | ja | yes | `raw/43-05-notes-fehlerfaelle.txt:120-123` |
| M-N7 c quota, first run | 32 | 507, not written | 507, not written | ja | yes | `raw/43-05-notes-fehlerfaelle.txt:174-177` |
| M-N8 version | 35 | Notes 6.1.0, api 0.2,1.3,1.4 | Notes 6.1.0, api 0.2,1.3,1.4 | ja | yes | `raw/43-02-instanzen.txt:63-65` |
| M-N8 version | 32 | not measured, AppAPI not yet registered | Notes 5.0.2, api 0.2,1.3,1.4 | (none) | yes | `raw/43-02-instanzen.txt:40`, `:84` |

### What Part A means for the promise to issue 58

The promise to Harlekink (issue 58) is `notes_update` with safe conflict detection. Four numbers carry it, all measured on Nextcloud 32 and 35 under both logins:

- current validator: 200, new ETag in the body, content read back is the sent one (M-N2);
- stale validator: 412, note unchanged, read over the other login way (M-N3);
- bare token without quotes: refused with 412 (M-N2);
- conflict body: carries the full note with `content` and no `message` (M-N4), so it is discarded unread.

Under a lock, the Nextcloud 32 behaviour does not break the conflict detection either: in 18 of 18 rounds the stale write was refused and nothing was written. What it costs is time (up to 18.5 s for the PUT alone) and a status (412 instead of 423) that does not say "locked". By the owner decision of 2026-12-25 this behaviour is not built in, and Nextcloud 32 no longer carries the promise; the lock answer of the new lower edge, Nextcloud 33, is not measured yet.

### Open preconditions for plan 43-13

These are open points, not settled ones. The first three come from plan 43-25 as owner submissions (`raw/43-ablauf.txt`, lines `VORBEDINGUNG 43-13 a` to `c`), the fourth from the owner decision of 2026-12-25.

- **a) Timeout:** on a timeout `notes_update` reports honestly "result unclear, reload the note" and never repeats the write blindly. Reason: on Nextcloud 32 the wait of a write under a lock followed the lock duration, measured up to 25 s; a longer lock is not measured.
- **b) 412 under a lock:** on Nextcloud 32 a 412 was to be explained as "locked or changed in the meantime". By the owner decision of 2026-12-25 the Nextcloud 32 special case is not built in; whether this point is still needed depends on the Nextcloud 33 measurement in d).
- **c) Aborted PUT:** before the Notes product code, measure whether a PUT aborted by the client under a lock still writes after the lock ends, especially when the lock does not change the content. Not measured in 43-25, because every lock there changed the content and every PUT ran until its answer.
- **d) Lock on Nextcloud 33:** measure M-N7 b on Nextcloud 33 with a positive control, under both logins, before 43-13 (owner decision `FREIGABE untergrenze-nextcloud-33`). Until then the lock behaviour of the lower edge is unmeasured.

### Grenzen der Messung

Known limits, accepted on purpose or named as open:

- **ABA (known, accepted):** writing A, then B, then A again within the reading window gives the starting ETag back: on Nextcloud 32 in 4 of 4 sequences with equal `modified` (`raw/43-04-notes-sekunde.txt:241`, `:302`, `:320`). That is the price of every content hash and lets no foreign content through: the content under the ETag is the content the caller read.
- **Unreadable content (known, accepted):** `generateContentEtag` returns `''` on any error, and that empty value goes into the hash (RESEARCH 1.3). Two unreadable notes share that part; the note id stays in the hash. Not measured, because no throwaway note could be made unreadable through the framework.
- **Nextcloud 33 and 34:** not measured in Part A. The lower edge is now 33 (owner decision 2026-12-25); the lock on 33 is open (precondition d), the other measurements rest on Nextcloud 32 and 35 and on the source comparison of RESEARCH 1.6.
- **Production way on Nextcloud 32:** absent, no ExApp container exists there (D-43-09 b); the header was read on the direct way only.
- **Locks longer than 25 s, a lock that leaves the content unchanged, and a client-side abort under a lock:** not measured (precondition c).
- **The GET before the PUT under a lock** is not timed; the wait of 3.5 to 5.6 s is derived.
- **Quota on Nextcloud 32:** one run showed a delayed effect of the default quota (BEFUND 43-25-05), cause unmeasured; the valid quota lines are those of the first run.
