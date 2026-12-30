# Measuring spike: notes_update and files_move (MEAS-01)

**Status:** Part A (Notes REST API v1) written in plan 43-06 on 2026-12-25; the owner answered `FREIGABE teil-a antwort=nacharbeit:sperrmessung-nc33` on the same day. Plan 43-29 added the new lower edge Nextcloud 33 on 2026-12-26 from the measurements of plans 43-27 and 43-28, and the owner accepted Part A and decided the preconditions for plan 43-13 on the same day (`raw/43-freigaben.txt:55-56`). Part B (Files, the merged `files_move` from PR 95) was written in plan 43-12 on 2026-12-30 from the measurements of plan 43-22; it is retrospective evidence, and the owner accepted it on the same day (`raw/43-freigaben.txt:61`). This document measures nothing itself: it reads the raw lines that plans 43-01 to 43-05, 43-22, 43-25, 43-27 and 43-28 wrote, and every number below is copied from those lines, never rounded and never derived unless the text says "derived".
**Raw protocols:** all paths `raw/...` are relative to `.planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/`. A cited line is given as `file:line` with its marker; long lines are cut after their identifying fields.
**Measurement period:** Part A 2026-12-22 17:05 (first Notes request, M-N1, `raw/43-01-notes-etag.txt:22`) to 2026-12-26 04:08 (last line of plan 43-28 with a time, `raw/43-28-notes-nc33.txt:882`), times as written by the measuring framework. The Nextcloud 32 lines end on 2026-12-25 06:00 (last lock series on Nextcloud 32, `raw/43-05-notes-fehlerfaelle.txt:481`); the Nextcloud 33 lines run from 2026-12-25 18:21 (M-N8, `raw/43-27-instanzen.txt:81`) to the end of 43-28. Part B 2026-12-30 18:18:59 to 18:24:55 (`raw/43-22-files-move.txt:2`, `:576`).
**Instances:**
- Nextcloud 32.0.15 (build 32.0.15.1) with Notes 5.0.2, AppAPI 32.0.0 through a `manual-install` daemon without an ExApp container (D-43-09), image `nextcloud:32.0.15-apache`, read with `occ status` and `occ app:list` (`raw/43-02-instanzen.txt:39`, `raw/43-03-notes-ifmatch.txt:43-44`).
- Nextcloud 33.0.12 (build 33.0.12.2) with Notes 6.1.2, AppAPI 33.0.0 through a `manual-install` daemon without an ExApp container (D-43-09 applied to 33, D-43-12), image `nextcloud:33.0.12-apache`, read with `occ status` and `occ app:list` (`raw/43-27-instanzen.txt:79-80`, `:99`, `raw/43-28-notes-nc33.txt:8`). `files_lock` 33.0.7 was installed but off for the transactional lock series and switched on exactly once afterwards (`raw/43-28-notes-nc33.txt:188`, `:351`); sabre/dav 4.7.0 (`raw/43-27-instanzen.txt:84`).
- Nextcloud 35.0.0 (build 35.0.0.10) with Notes 6.1.0, AppAPI 35.0.0, the ExApp container of this app (image built 2026-12-22, tag equal to the registered app version), read the same way (`raw/43-01-notes-etag.txt:19-20`); `files_lock` 35.0.0 on during the counter-check of 43-28 (`raw/43-28-notes-nc33.txt:569`).
- sabre/dav 4.7.0 on 32 and 35, read from `3rdparty/composer.lock` (`raw/43-02-instanzen.txt:41`, `:66`).
- Nextcloud 33 is measured for Part A (M-N1 on the direct way, M-N2, M-N3, M-N4, M-N7 a to c, M-N8, precondition c) and for Part B; Nextcloud 34 was not measured. Part B ran on 33 and 35 only, in the same versions (`raw/43-22-files-move.txt:9`, `:296`), with `files_lock` on both (`:12`, `:299`).
**Login ways:** every measurement ran twice, under AppAPI impersonation (`auth=appapi`) and with an app password of the same account (`auth=basic`), and records the comparison as a line `... GLEICH appapi_basic=<ja|nein>`. On Nextcloud 35 the ETag header was also read from inside the ExApp container against `http://caddy` (the production way); on Nextcloud 32 and 33 there is no ExApp container, so only the direct way exists there.
**Measuring framework:** `raw/43-01-messrahmen.py.txt` and its successors, each run released by its own line in `raw/43-freigaben.txt`; the lock and quota measurements of 43-25 ran with framework version `8dee649a` (`raw/43-ablauf.txt`, `PLAN 43-25 fortsetzung`). For Nextcloud 33, plan 43-26 built framework version `8e4ea63d` (instance nc33, a time limit for exactly one request, exactly one Notes PUT in the background), released by `FREIGABE lauf-mit-fassung-8e4ea63d antwort=ja datum=2026-12-25` (`raw/43-freigaben.txt:43`); plan 43-28 ran its lock series and precondition c with version `d6d54002`, which adds only the field `Upload.inhalt_sha256`, released by `FREIGABE lauf-mit-fassung-d6d54002 antwort=ja datum=2026-12-26` (`raw/43-freigaben.txt:54`).
**Test data:** throwaway notes with title prefix `p43-` and categories `p43-<random>`; every run deletes only its own data after checking the prefix (`CLEANUP ... praefix_geprueft=ja`). No raw protocol contains note content: the 412 body is only probed for a canary string (`kanarie_im_rumpf=<ja|nein>`), ETags of real objects appear shortened to 8 characters.

Nothing in this document counts as established unless a raw line under `raw/` carries it. Where a measurement is missing, the section says "not measured" and why.

### Owner decision of 2026-12-25: minimum version Nextcloud 33

`raw/43-freigaben.txt`, line `FREIGABE untergrenze-nextcloud-33 antwort=ja-weg-1 datum=2026-12-25` (commit `357568fa` on main): with the next store release Nextcloud 33 becomes the smallest supported version, because Nextcloud 32 has had no maintenance since 2026-09-10 (last version 32.0.15). The special behaviour of Nextcloud 32 under a lock (Section M-N7: the PUT waits until the lock ends, then answers 412) is not built into `notes_update`. Before plan 43-13, the lock is measured on Nextcloud 33 with a positive control.

Consequence for this document: every Nextcloud 32 result below stays recorded as an older measurement, no longer carrying the promise to issue 58 (D-43-11 c); it is not repeated. The lower edge that carries the promise is now Nextcloud 33, and Nextcloud 33 is now measured: plan 43-27 built the instance and measured M-N8, plan 43-28 measured M-N1 on the direct way, M-N2, M-N3, M-N4, M-N7 a to c and precondition c on 33 under both logins, with a counter-check of the transactional lock and of precondition c on 35 (owner scope `FREIGABE messumfang-nc33 antwort=wie-vorgeschlagen datum=2026-12-25`). M-N5 and M-N6 were not measured on 33: they are outside the owner's scope, and Nextcloud 33 runs Notes 6.1.2, the same Notes line as the measured 6.1.0 on Nextcloud 35, whose ETag and If-Match code RESEARCH 1.6 found byte-identical across 4.13.1 to 6.1.2. That is a source reading, not a measurement on 33; it is named again in "Grenzen der Messung". The appinfo, README and store texts are changed in a separate step (plan 43-24), not in this plan.

## Decision criteria, fixed in advance

Both abort criteria are functions, not prose (43-RULES F.6). Each is fired once at a planted counterexample before its real evaluation.

**`abort_notes_if_match()`**, `raw/43-03-abbruch.py.txt` (sha256 `de8e6ff216f7c28ab2fad7a349f7bb35efa7c89cefcb72971a3ed7966d086325`), in the wording of its docstring: it "does NOT fire only when all four conditions of RESEARCH.md section 10 hold on every measured edge (instance times login way): M-N2 answered 200, the etag afterwards is a different one, the content read back is the sent one, and M-N3 answered exactly 412. Every other state fires, a missing or unreadable line included (fail closed)." An edge is the pair of one `aktuell` and one `veraltet` line with the same `nc` and `auth`; "an edge with one half missing, a duplicate with another verdict, an unreadable etag or no measured edge at all fires the criterion." The planted counterexample turns every stale PUT into a 200.

**`abort_files_move()`** belongs to Part B. RESEARCH section 10 fixes it as: not fired only when the move answers 201, the source afterwards answers 404, the destination is readable, the content is byte-identical, and M-F2 answers exactly 412 without moving. Since PR 95 was merged before the measurement, it is only a plausibility check there (43-RULES F, supplement of 2026-12-24); it is evaluated in plans 43-22 and 43-12, see "Abort criterion and completeness of Part B".

If `abort_notes_if_match()` fires, the promise to issue 58 is corrected towards the reporter instead of rebuilt (MEAS-01), and no line of Notes product code is written.

## Teil A: Notes REST API v1

Eight measurements M-N1 to M-N8 after RESEARCH section 10. Each subsection names the command, the expected answer, the measured result, the counter-check, the positive control and the raw lines.

### M-N1: ETag header on GET, equal to the body field

- **Command:** `GET /index.php/apps/notes/api/v1/notes/<id>` with `Accept: application/json`, response header and body recorded.
- **Expected:** header `ETag: "<hex>"` in quotes, body field `etag` the same hex value without quotes.
- **Measured, Nextcloud 35:** 200 on four runs (appapi and basic, direct and production way), `kopf_form=gequotet kopf_anzahl=1 rumpf_gequotet=nein rumpf_hex32=ja gleich=ja`, the same ETag in all four runs.
- **Measured, Nextcloud 33:** 200 on the direct way under both logins, `kopf_form=gequotet kopf_gleich_rumpf=ja` (`raw/43-28-notes-nc33.txt:13`, `:20`), the falsified-header control `varianten=5 erkannt=5` with measured values (`:14`), `MESSUNG M-N1 instanz=nc33 auth=appapi,basic weg=direkt erwartung=erfuellt` (`:26`).
- **Measured, Nextcloud 32 (older measurement, no longer carrying the promise):** as part of 43-03 on the direct way under both logins: `kopf_form=gequotet kopf_gleich_rumpf=ja`.
- **Counter-check:** the production way (ExApp container against `http://caddy`) delivers the header unchanged; a wrong app secret gives 401 and no ETag on both ways, and the ETag is unchanged afterwards. On Nextcloud 32 and 33 the production way and the 401 check are not measured, because no ExApp container exists there (D-43-09 b, D-43-12).
- **Positive control:** the header comparison detects 5 of 5 falsified variants (one character changed, quotes lost, weak, suffix `-gzip`, header missing), once with invented and once with measured values; `exapp_impersonation.log` names the measuring account for exactly the two impersonated GETs.
- **Raw lines:** `raw/43-01-notes-etag.txt:23-26` (`NOTES-ETAG auth=... weg=... status=200 ... gleich=ja`), `:27` (`NOTES-ETAG GLEICH appapi_basic=ja ... etag_aller_laeufe_gleich=ja laeufe=4`), `:28` (`KONTROLLE NOTES-ETAG verfaelschter_kopf herkunft=gemessen varianten=5 erkannt=5`), `:31` (impersonation log), `:32-34` (negative control 401, ETag unchanged), `:36` (`MESSUNG M-N1 instanz=nc35 ... erwartung=erfuellt`); Nextcloud 33: `raw/43-28-notes-nc33.txt:13`, `:14`, `:20`, `:26`; Nextcloud 32: `raw/43-03-notes-ifmatch.txt:46`, `:47`, `:53`.
- **What this means for NUPD-01 and NUPD-02:** on the lower edge 33 and on 35, `notes_read` can hand out the ETag from the header, and the body carries the same value as a fallback; the header form is the strong, quoted one that `dav.normalize_etag` expects.

### M-N2: PUT accepts the quoted ETag

- **Command:** `PUT /index.php/apps/notes/api/v1/notes/<id>` with body `{"content": "<new text>"}` and `If-Match: "<etag from M-N1>"`.
- **Expected:** 200, the body carries a new `etag`, a new GET returns the sent text byte-identical.
- **Measured:** 200 on Nextcloud 35 and on Nextcloud 32 (older measurement, no longer carrying the promise) under both logins, `etag_verschieden=ja inhalt_neu=ja rumpf_etag_gleich_nachgelesen=ja`; the PUT answer carries no ETag header (`kopf_etag_auf_put=nein`), the new ETag comes from the body.
- **Measured, Nextcloud 33:** 200 under both logins, `etag_verschieden=ja inhalt_neu=ja rumpf_etag_gleich_nachgelesen=ja kopf_etag_auf_put=nein` (`raw/43-28-notes-nc33.txt:15`, `:21`); the bare token 412 `angenommen=nein` (`:16`, `:22`); `NOTES-IF-MATCH GLEICH appapi_basic=ja nc=33` (`:25`); `MESSUNG M-N2-M-N3 instanz=nc33 ... erwartung=erfuellt` (`:27`).
- **Counter-check:** the content comparison runs over the hash of the content read back with GET, not over a client field. The bare token without quotes is refused with 412 on every edge (`NOTES-IF-MATCH blank ... status=412 angenommen=nein`, pitfall 1).
- **Positive control:** the falsified-header control of M-N1 ran in the same program before the PUT (`raw/43-03-notes-ifmatch.txt:18`, `:47`).
- **Raw lines:** `raw/43-03-notes-ifmatch.txt:19`, `:25` (Nextcloud 35), `:48`, `:54` (Nextcloud 32), `NOTES-IF-MATCH aktuell nc=<n> auth=<a> status=200 etag_vorher=... etag_nachher=... inhalt_neu=ja kopf_etag_auf_put=nein`; blank token `:20`, `:26`, `:49`, `:55`; equality `:29`, `:58`; `MESSUNG M-N2-M-N3 ... erwartung=erfuellt` at `:30` and `:59`; Nextcloud 33: `raw/43-28-notes-nc33.txt:15-16`, `:21-22`, `:25`, `:27`.
- **What this means for NUPD-01:** on the lower edge 33 and on 35, exactly one strong, quoted ETag is accepted; the tool must quote the token itself and must take the new ETag from the body of the 200.

### M-N3: PUT refuses a stale ETag

- **Command:** the same PUT again with the ETag from M-N1, now stale.
- **Expected:** 412, the note unchanged (ETag equal, content byte-identical).
- **Measured:** 412 on Nextcloud 35 and on Nextcloud 32 (older measurement, no longer carrying the promise) under both logins, `unveraendert=ja`.
- **Measured, Nextcloud 33:** 412 under both logins, `unveraendert=ja`, read over the other login way (`raw/43-28-notes-nc33.txt:17`, `:23`); the abort criterion over the lines with `nc=33`: `ABBRUCH kontrolle=erkannt umfang=nc33` and `ABBRUCH notes_if_match=nein umfang=nc33` (`:884-885`).
- **Counter-check:** ETag and content hash after the attempt are read over the other login way (`gegengeprueft_ueber=basic` or `=appapi`) and equal the state after M-N2.
- **Positive control:** the planted counterexample of the abort criterion (every stale PUT set to 200) fires: `ABBRUCH kontrolle=erkannt`.
- **Abort criterion:** `ABBRUCH notes_if_match=nein grund=m-n2-200-etag-gewechselt-inhalt-gesendet-m-n3-412-auf-allen-kanten`. Plans 43-06 and 43-29 evaluated the same function again over the whole raw set of Part A, 43-29 with the Nextcloud 33 lines (Section "Evaluation over the whole raw set" below).
- **Raw lines:** `raw/43-03-notes-ifmatch.txt:21`, `:27`, `:50`, `:56` (`NOTES-IF-MATCH veraltet nc=<n> auth=<a> status=412 unveraendert=ja gegengeprueft_ueber=...`), `:146-147` (`ABBRUCH kontrolle=erkannt`, `ABBRUCH notes_if_match=nein`); Nextcloud 33: `raw/43-28-notes-nc33.txt:17`, `:23`, `:884-885`.
- **What this means for NUPD-01:** a stale ETag never overwrites a note on the lower edge 33, on 35, or on the older edge 32. This is the conflict detection promised to issue 58, measured on the direct request.

### M-N4: `If-Match: *`, a missing header, and the 412 body

- **Command:** two PUTs on an existing note, once with `If-Match: *`, once without the header; separately, a PUT with a stale ETag on a note whose content carries a canary string.
- **Expected:** the star gives 412 (it never matches), the missing header gives 200 and overwrites unconditionally; the 412 body carries the full note with `content`.
- **Measured:** on Nextcloud 35 and on Nextcloud 32 (older measurement, no longer carrying the promise) under both logins: star `status=412 ueberschrieben=nein`, no header `status=200 ueberschrieben=ja`; the 412 body `hat_content=ja kanarie_im_rumpf=ja hat_message=nein`. After the run without header the note was set back to its previous content (`wiederhergestellt ... alter_inhalt=ja`).
- **Measured, Nextcloud 33:** the same under both logins: star 412 `ueberschrieben=nein`, no header 200 `ueberschrieben=ja`, restored `alter_inhalt=ja` (`raw/43-28-notes-nc33.txt:31-33`, `:38-40`); 412 body `hat_content=ja kanarie_im_rumpf=ja hat_message=nein` (`:30`, `:37`), canary control `kontrolle=erkannt` (`:28`, `:35`); `NOTES-PUT GLEICH appapi_basic=ja nc=33` (`:42`); `MESSUNG M-N4-412-RUMPF instanz=nc33 ... erwartung=erfuellt` (`:43`).
- **Counter-check (A5):** an artificial 412 with a full note sent in-process through `notes_client.get_note` and `ocs.parse_app_json` (httpx MockTransport, no instance): the canary appears neither in `message` nor in `hint` of the error.
- **Positive control:** the canary search finds a planted canary and finds nothing in a body without it, per instance and login; the A5 path shows the canary when it is planted in a `message` field.
- **Raw lines:** `raw/43-03-notes-ifmatch.txt:80`, `:87`, `:115`, `:122` (`KONTROLLE NOTES-412-RUMPF kanariensuche ... kontrolle=erkannt`), `:82`, `:89`, `:117`, `:124` (`NOTES-412-RUMPF nc=<n> hat_content=ja kanarie_im_rumpf=ja hat_message=nein`), `:83-85`, `:90-92`, `:118-120`, `:125-127` (`NOTES-PUT if-match-stern ... status=412`, `NOTES-PUT ohne-if-match ... status=200 ueberschrieben=ja`), `:94`, `:129` (`NOTES-PUT GLEICH appapi_basic=ja`), `:95`, `:130` (`MESSUNG M-N4-412-RUMPF ... erwartung=erfuellt`), `:139-141` (`NOTES-412-MELDUNG kanarie_in_message=nein kanarie_in_hint=nein`, control, `MESSUNG A5-MELDUNG erwartung=erfuellt`); Nextcloud 33: `raw/43-28-notes-nc33.txt:28`, `:30-33`, `:35`, `:37-40`, `:42-43`.
- **What this means for NUPD-01 and NUPD-02:** on the lower edge 33 as on 35, the header is mandatory, because without it Notes overwrites; the star must stay refused by `dav.normalize_etag`. The 412 body contains the whole note and must be discarded unread; the absence of a leak today is luck of the parse path (no `message` field), so 43-13 keeps a negative test for it.

### M-N5: ETag change for two writes in the same second

- **Command:** read, then two PUTs with different content as fast as possible, each with the ETag just read; server second from the `Date` header and `modified` from the body recorded; 20 runs per login and instance.
- **Expected (RESEARCH 1.3):** the ETag always changes, because the API path hashes the content itself.
- **Measured:** in 53 of 80 pairs (Date rule: 24 on Nextcloud 35, 29 on Nextcloud 32) the two writes fell into the same server second, and the ETag changed in all 53 (`davon_etag_gleich=0`); by the hash rule (same `modified`) 57 pairs, 0 with equal ETag.
- **Counter-check:** the same sequence writing the same content twice: the ETag stays equal in 12 of 12 pairs within one second by the Date rule (correction line `BERICHTIGUNG 43-04`, the earlier figure 17 of 17 counts by the `modified` rule).
- **Positive control:** the `Date` header reaches the measurement and the rule of `files._http_second` reads it, an unreadable value gives no second (`KONTROLLE NOTES-SEKUNDE date-kopf ... kontrolle=erkannt`, per instance); the evaluation function separates three planted line sets (`AUSWERTUNG A3 kontrolle=erkannt`).
- **Raw lines:** `raw/43-04-notes-sekunde.txt:24`, `:184` (Date control), `:153` (`NOTES-SEKUNDE SUMME nc=35 laeufe=40 gleiche_sekunde=24 davon_etag_gleich=0`), `:303` (`NOTES-SEKUNDE SUMME nc=32 laeufe=40 gleiche_sekunde=29 davon_etag_gleich=0`), `:154`, `:304` (`NOTES-SEKUNDE GLEICH appapi_basic=ja`), `:155`, `:305` (`MESSUNG M-N5 ... erwartung=erfuellt`), `:315-318` (`AUSWERTUNG`, `BEFUND A3 etag_wechselt_in_gleicher_sekunde=ja ... folge=vorsicht`), `:321-322` (`BERICHTIGUNG 43-04`, final `SATZ A3`).
- **Nextcloud 33: not measured.** Reason: outside the owner's scope for Nextcloud 33 (`FREIGABE messumfang-nc33`, "m-n5-und-m-n6-nicht-auf-nc33"); Nextcloud 33 runs Notes 6.1.2, the same Notes line as the measured 6.1.0 on Nextcloud 35, and RESEARCH 1.6 found the ETag code byte-identical across 4.13.1 to 6.1.2 (source reading). The Nextcloud 32 rows above are an older measurement that no longer carries the promise.
- **What this means for NUPD-01:** the same-second check required by NUPD-01 is built in, but as an additional precaution, not a necessity as it is for `files_update`; docs and docstring say exactly that (`SATZ A3`). Since the check is built in anyway, the lower edge 33 needs no measurement of its own for this point to hold.

### M-N6: side effects of a PUT with `title` or `category`

- **Command:** on a throwaway note that is the only file of its category, `PUT` with `content` and a new `category`; the file tree below the notes folder listed per PROPFIND before and after, as path count and hash of the sorted paths. Further cases: a second file in the folder, a sub-category, an attachment folder, a PUT with only `content`, a title collision.
- **Expected (RESEARCH 1.7):** the file moves into the new category folder, the new folder is created, the old folder is removed when it becomes empty.
- **Measured, on Nextcloud 32 and 35 under both logins:** `category` moves the file, creates the target folder, takes the attachment folder `.attachments.<id>` along and removes the emptied old folder together with an emptied parent folder (`rekursiv`); a `title` that already exists is stored with the suffix ` (2)` and the file is renamed. A PUT with only `content` leaves path, title, category and the whole tree untouched (`gleich=ja titel_gleich=ja kategorie_gleich=ja baum_gleich=ja`, same tree hash before and after).
- **Counter-check:** with a second file in the same folder the old folder stays (`alter_ordner_danach=vorhanden`): emptiness is the trigger.
- **Positive control:** the tree hash changes in every category case, so the tree comparison sees a change when there is one; the "only content" case is the A4 measurement itself.
- **Raw lines:** `raw/43-05-notes-nebenwirkung.txt:30`, `:33`, `:35`, `:37`, `:40`, `:43` (Nextcloud 35, appapi), `:45-58` (Nextcloud 35, basic), `:77-105` (Nextcloud 32), `:40`, `:55`, `:87`, `:102` (`NOTES-NUR-CONTENT ... gleich=ja ... baum_gleich=ja`), `:59`, `:106` (`NOTES-NEBENWIRKUNG GLEICH appapi_basic=ja felder=24 abweichend=keine`), `:60`, `:107` (`MESSUNG M-N6 ... erwartung=erfuellt`); summary lines `BEFUND A4 43-05` and `BEFUND 43-05-01` in `raw/43-ablauf.txt`.
- **Nextcloud 33: not measured.** Reason: outside the owner's scope for Nextcloud 33 (`FREIGABE messumfang-nc33`, "m-n5-und-m-n6-nicht-auf-nc33"); Nextcloud 33 runs Notes 6.1.2, the same Notes line as the measured 6.1.0 on Nextcloud 35 (RESEARCH 1.6, source reading). D-43-03 does not depend on it: `notes_update` writes only `content` on every edge. The Nextcloud 32 rows above are an older measurement that no longer carries the promise.
- **What this means for NUPD-02 and D-43-03:** `notes_update` writes only `content`, on the lower edge 33 as on 35. A write with `category` removes folders inside the Notes app, where `tests/contract/test_no_destructive_calls.py` cannot see it; a write with only `content` provably does not. The new module header of `nextcloud/clients/notes.py` names exactly this.

### M-N7: read-only note, locked note, full quota

- **Command:** (a) PUT on a note in a share without write permission; (b) PUT on a note whose file is locked by a second party, wall clock around the PUT; (c) PUT with content larger than the remaining quota.
- **Expected:** (a) 403, unchanged for the owner; (b) 423 after up to four seconds (`retryIfLocked`, 5 tries, 1 s pause); (c) 507.
- **Measured (a), both instances, both logins:** 403, content hash at the owner unchanged (`beim_eigentuemer_unveraendert=ja`).
- **Measured (b), Nextcloud 35, lock via `files_lock`:** 423 after 4.4 s (appapi, `dauer_genau_s=4.430`) and 4.5 s (basic, `4.457`), nothing written.
- **Measured (b), Nextcloud 32 (older measurement, no longer carrying the promise), transactional lock by a slow upload of the owner (no `files_lock` on 32):** in 18 of 18 valid rounds (lock durations 8, 15 and 25 s, three rounds each per login) 412 instead of 423, and only after the lock ended (`art=wartet-bis-ende-der-sperre`). The PUT alone took, appapi: 8 s lock 1.4, 3.7, 0.2 s; 15 s lock 8.3, 8.5, 8.4 s; 25 s lock 18.5, 17.8, 18.4 s; basic: 8 s lock 1.3, 2.3, 2.3 s; 15 s lock 8.3, 8.3, 8.5 s; 25 s lock 17.9, 17.6, 18.1 s. The rejected PUT wrote in no round: after the upload the owner holds the 65536 bytes of the upload, not the sent content. The GET for the ETag before the PUT was not timed; from upload duration minus 2.0 s lead minus PUT it waited at least 3.5 to 5.6 s per round, derived, not measured. The cause on the side of Notes or Nextcloud is not measured; the reading in the raw line is that the file changed under the lock, so the stale If-Match answers 412.
- **Measured (c):** 507 with `geschrieben=nein` on both instances under both logins in the first valid run; on Nextcloud 32 a later run showed the default quota taking effect with a delay (BEFUND 43-25-05, its quota lines are not a valid measurement), and a separate read-only check afterwards confirms the reset (account writes, reads and removes 1024 bytes).
- **Counter-check:** (a) with write permission 200 and the owner reads exactly the sent bytes; (b) the unlocked neighbour note answers 200 in 0.3 s in the same run (Nextcloud 32: 200 in 18 of 18 rounds), and after the lock the same PUT goes through with 200 and a new hash; (c) a 1 KiB WebDAV PUT into the same account answers 507 as well.
- **Positive control:** (b) on Nextcloud 32 every round starts with an upload control (a slow upload alone must arrive with 2xx, 204 after 4.95 to 5.14 s); on Nextcloud 35 the lock was set under both logins and released by the cleanup with 200, the file writable afterwards; (c) the 1 KiB control above.
- **Raw lines:** `raw/43-05-notes-fehlerfaelle.txt:43-44`, `:49-50` (read-only Nextcloud 32), `:99-100`, `:107-108` (read-only Nextcloud 35), `:103-104`, `:111-112` (`NOTES-SPERRE nc=35 status=423 dauer_s=4.4 weg=files_lock`, `... dauer_s=4.5`, neighbour 200), `:120-123`, `:174-177` (`NOTES-KONTINGENT ... status=507 geschrieben=nein`, 1 KiB control 507), `:129` (`NOTES-FEHLERFAELLE GLEICH appapi_basic=ja nc=35 ... felder=16 abweichend=keine`), `:130` (`MESSUNG M-N7 instanz=nc35 ... erwartung=erfuellt`), `:277` (`BEFUND 43-25-03 ... status=412 ... erwartet=423`), `:305` (`BEFUND 43-25-04 notes-put-wartet-bis-zum-ende-der-sperre`), `:324` to `:463` (`NOTES-SPERRE nc=32 status=412 ... art=wartet-bis-ende-der-sperre`), `:481` (`MESSUNG M-N7 instanz=nc32 ... erwartung=abweichend`), `:494` (`REIHE 43-25 nc32 ... runden=18 gueltig=18 status=412/18 ... geschrieben_durch_put=nein/18`), `:495` (`BEFUND 43-25-05`), `:506-508`, `:514` (`NACHKONTROLLE`), `:58` (`TIMEOUT heute=30.0`), `:515` (`BEFUND A9-NOTES sperre_dauer_s=18.5 timeout_heute=30.0 reicht=ja-nur-bis-25-s-gemessen folge=pruefen-in-43-13`). Lines `:158`, `:165` are not a lock measurement (BEFUND 43-25-01 at `:197`, the upload never started). Nextcloud 33 and the counter-check on 35: `raw/43-28-notes-nc33.txt:45-49` (read-only), `:75`, `:103-108`, `:115-117` (quota), `:124`, `:196-333` and `:337` (transactional series on 33), `:351-360`, `:364`, `:370`, `:395` (`files_lock` on 33), `:380`, `:389`, `:393` (bridge), `:570-578`, `:586-723`, `:727` (transactional series on 35), `:886-891` (A3 checks and summary lines).
- **Measured, Nextcloud 33 (a):** 403 under both logins, content hash at the owner unchanged (`beim_eigentuemer_unveraendert=ja`); with write permission 200 and the owner reads exactly the sent bytes (`raw/43-28-notes-nc33.txt:45-46`, `:48-49`); `readonly_gleich=ja` (`:124`).
- **Measured, Nextcloud 33 (b), transactional lock, `files_lock` off:** in 18 of 18 valid rounds (lock durations 8, 15 and 25 s, three rounds each per login) 412 instead of 423, after 6.2 to 7.9 s, and in 12 of the 18 rounds while the upload was still running (`art=waehrend-der-sperre/12,wartet-bis-ende-der-sperre/6`); never written, unchanged 18 of 18, neighbour 200 in 18 of 18, upload control afterwards 18 of 18 (`raw/43-28-notes-nc33.txt:337`, `REIHE 43-28 nc33 ... status=412/18`). The PUT alone took, appapi: 8 s lock 6.2, 6.2, 6.5 s; 15 s lock 7.9, 6.8, 6.3 s; 25 s lock 6.2, 6.3, 6.2 s; basic: 8 s lock 6.3, 6.3, 6.3 s; 15 s lock 6.3, 6.3, 6.3 s; 25 s lock 6.3, 6.3, 6.4 s. After the upload the owner holds exactly the upload (sha256 equal in 18 of 18, `:886`). Unlike Nextcloud 32, the PUT does not wait until the lock ends (`wie_nc32=nein`). The first series of 43-28 stopped at a check of the measuring program, not at the server (BEFUND 43-28-02: a GET of the owner during the transactional lock answers 423, `:176`); it is not a valid series, and the valid series ran from the start with all 18 rounds.
- **Measured, Nextcloud 33 (b), lock via `files_lock`:** 423 after 4.4 s under both logins (`dauer_genau_s=4.397` appapi, `4.374` basic), nothing written, hash at the owner unchanged (`raw/43-28-notes-nc33.txt:364`, `:370`), `NOTES-SPERRE GLEICH appapi_basic=ja nc=33 weg=files_lock` (`:395`). A bridge of two transactional rounds with `files_lock` on gives 412 in 2 of 2, so the 412 belongs to the kind of lock, not to whether the app is on (`:393`).
- **Counter-check on Nextcloud 35 (b), transactional lock:** the same series as on 33 gives the same result: 18 of 18 valid, 412 in 18 of 18 after 6.2 to 7.9 s, 12 of them while the upload ran, never written (`raw/43-28-notes-nc33.txt:727`, `REIHE 43-28 nc35`; appapi: 8 s 6.3, 6.2, 6.2 s; 15 s 6.2, 6.3, 6.3 s; 25 s 6.3, 7.5, 6.4 s; basic: 8 s 6.3, 6.3, 6.4 s; 15 s 7.9, 7.1, 6.4 s; 25 s 6.3, 6.3, 6.3 s), sha256 equal in 18 of 18 (`:888`). With the 423 under `files_lock` from 43-25 on 35, the difference between 412 and 423 depends on the kind of lock, not on the version 33 against 35 (BEFUND 43-28-03, `:891`).
- **Measured, Nextcloud 33 (c):** in the first run the 1 KiB control under AppAPI still went through with 201 (BEFUND 43-28-01, delayed default quota, `:75`), so that run is no valid quota measurement. In the released second run the quota took effect after 0.2 s (appapi) and 0.4 s (basic) (`:103-104`), the 1 KiB control answered 507 under both logins (`:105-106`), and the Notes PUT answered 507 with `geschrieben=nein` (`:107-108`); `GLEICH-KONTINGENT appapi_basic=ja` (`:116`), `MESSUNG M-N7-C instanz=nc33 ... erwartung=erfuellt` (`:117`), reset and checked afterwards `kontingent_weg=ja` (`:115`).
- **Positive control on Nextcloud 33 and 35:** every transactional round starts with its own upload control; before the `files_lock` measurement, condition 1 ("Auflage 1") shows on both instances that a lock set by account 1 makes a WebDAV PUT of account 2 answer 423 and that the cleanup releases it (`raw/43-28-notes-nc33.txt:352-360`, `:570-578`, `AUFLAGE1 nc=<n> gesamt=erfuellt`).
- **Summary line:** `BEFUND A9-NOTES-33 nc33_transaktional=412/18 ... nc33_files_lock=423-4.4s+423-4.4s ... sperre_dauer_s=7.9 timeout_heute=30.0 reicht=ja wie_nc32=nein folge=owner-entscheid-in-43-29` (`raw/43-28-notes-nc33.txt:889`).
- **What this means for NUPD-01:** on the lower edge 33, as on 35, a note locked via `files_lock` gives a clear 423 within 4.4 s. Under a transactional lock (a running upload of the same file), 33 and 35 answer 412 after 6.2 to 7.9 s, often while the lock still stands, and the PUT never writes; that 412 does not mean the note was changed. The longest measured PUT under a lock on 33 and 35 is 7.9 s, well inside the read timeout of 30.0 s, which is not simply raised. The Nextcloud 32 behaviour (wait until the lock ends, then 412) is recorded as an older measurement; by the owner decision it is not built in and does not carry the promise. Whether `notes_update` explains a 412 as "locked or changed in the meantime" is precondition b, decided by the owner in 43-29. 403, 423 and 507 are separate branches.

### M-N8: which Notes version runs where

- **Command:** `GET /ocs/v2.php/cloud/capabilities` and `occ app:list`, on both instances.
- **Expected:** Notes 6.1.x on 35, Notes 5.0.x or 4.13.x on 32; the `api_version` capability names a 1.x.
- **Measured:** Nextcloud 32.0.15 with Notes 5.0.2, Nextcloud 35.0.0 with Notes 6.1.0, both with `api_versions=0.2,1.3,1.4`, `generation_1=ja`, capability version equal to the `occ` version. On Nextcloud 35 under both logins, `NOTES-VERSION GLEICH appapi_basic=ja`; on Nextcloud 32 only under `auth=basic`, because AppAPI was not yet registered there at the time (BEFUND 43-02, line 84). Under AppAPI on 32 M-N8 is not measured; `occ app:list` reads Notes 5.0.2 in every later run on 32. The Nextcloud 32 rows are an older measurement that no longer carries the promise.
- **Measured, Nextcloud 33:** Nextcloud 33.0.12 with Notes 6.1.2 under both logins on the direct way, `api_versions=0.2,1.3,1.4 generation_1=ja notes_gleich_occ=ja server=33.0.12` (`raw/43-27-instanzen.txt:81-82`), `NOTES-VERSION GLEICH appapi_basic=ja` (`:83`), sabre 4.7.0 (`:84`), `VERSION-KONTROLLE nc33 erwartet=33.0.12 gemessen=33.0.12 gleich=ja` (`:85`), `MESSUNG M-N8 instanz=nc33 auth=appapi,basic erwartung=erfuellt` (`:86`); every run of 43-28 reads the same versions again (`raw/43-28-notes-nc33.txt:8`, `NC-VERSION nc33 ist=33.0.12.2 notes=6.1.2`).
- **Counter-check:** the product function `check_api_version` lets both measured lists pass and refuses `0.2` alone and `2.0`.
- **Positive control:** the server version from the capabilities equals the one from `occ status` (`VERSION-KONTROLLE ... gleich=ja`).
- **Raw lines:** `raw/43-02-instanzen.txt:39-43` (Nextcloud 32, `NOTES-VERSION nc=32 notes=5.0.2 api_versions=0.2,1.3,1.4 generation_1=ja auth=basic`), `:61-68` (Nextcloud 35), `:81` (`VERIFY 43-02 check_api_version`), `:82` (`BEFUND 43-02-04`: the api_version does not tell which Notes line answers), `:84` (`BEFUND 43-02 appapi-auf-nc32=nicht-hergestellt`); Nextcloud 33: `raw/43-27-instanzen.txt:79-86`.
- **What this means for NUPD-01:** on the lower edge 33, as on 35, the Notes line is 6.1.x; `check_api_version` covers the generation, not the app version; the Notes line on an instance must be read from the app list when it matters.

### Evaluation over the whole raw set

Plan 43-06 ran two programs over the raw files, without an instance and without an environment file; both are kept as text copies (`raw/43-06-teil-a-check.py.txt`, `raw/43-06-abbruch-gesamt.py.txt`), their lines stand in `raw/43-06-teil-a.txt`. Plan 43-29 extended both for the lower edge Nextcloud 33, again without an instance and without an environment file; the extended programs are kept as `raw/43-29-teil-a-check.py.txt` and `raw/43-29-abbruch-gesamt.py.txt`, their lines stand in `raw/43-29-teil-a.txt`.

- **Completeness (43-06):** for each of the eight ids M-N1 to M-N8 the check looks for the subsection in this document, with a reference to its raw file, and for at least one matching raw line; ids and raw markers are fixed in the program. Result: `VOLLSTAENDIG notes erwartet=8 in_doku=8 mit_rohzeile=8 fehlend=keine`. Positive control: the same program against a copy of this document without the subsection M-N4 reports exactly `M-N4:doku`, and against an empty raw set it finds no raw line (`VOLLSTAENDIG kontrolle=erkannt`).
- **Completeness with Nextcloud 33 (43-29):** the same check, and in addition for each id either a bullet "Measured, Nextcloud 33" in its subsection that cites the raw file of 43-27 or 43-28, together with every Nextcloud 33 marker fixed for that id in that raw file, or, for M-N5 and M-N6, which the owner left out on 33, the sentence "Nextcloud 33: not measured" with a reason. Result: `VOLLSTAENDIG notes-33 erwartet=8 in_doku=8 nc33_rohzeile=6 nc33_grund=2 fehlend=keine mit_rohzeile_35=8`. Positive control: against a copy of this document without the Nextcloud 33 bullet in M-N2 it reports exactly `M-N2:nc33`, and against a raw set without `raw/43-28-notes-nc33.txt` it reports exactly the five ids whose Nextcloud 33 markers stand in that file, `M-N1:nc33,M-N2:nc33,M-N3:nc33,M-N4:nc33,M-N7:nc33` (`VOLLSTAENDIG kontrolle-33=erkannt`).
- **Abort criterion (43-06):** `abort_notes_if_match()`, loaded unchanged from `raw/43-03-abbruch.py.txt` (sha256 prefix `de8e6ff2`), evaluated over all six raw files of the Notes part then present (1240 lines): `ABBRUCH kontrolle=erkannt umfang=teil-a-gesamt` and `ABBRUCH notes_if_match=nein umfang=teil-a-gesamt grund=m-n2-200-etag-gewechselt-inhalt-gesendet-m-n3-412-auf-allen-kanten`.
- **Abort criterion with Nextcloud 33 (43-29):** the same function, its sha256 compared with `de8e6ff2...` before loading, over all eight raw files of the Notes part, `raw/43-27-instanzen.txt` and `raw/43-28-notes-nc33.txt` included (2233 lines). The planted counterexample over the whole set fires it, and a second counterexample planted only on the Nextcloud 33 stale lines fires it at the edge 33 itself: `ABBRUCH kontrolle=erkannt umfang=teil-a-gesamt-mit-nc33 dateien=8 zeilen=2233 grund=m-n3-status-200-statt-412-auf-nc32-appapi nur_nc33_gepflanzt=erkannt grund_nc33=m-n3-status-200-statt-412-auf-nc33-appapi quelle_sha256=de8e6ff2`. The real lines do not fire it: `ABBRUCH notes_if_match=nein umfang=teil-a-gesamt-mit-nc33 kanten=6 grund=m-n2-200-etag-gewechselt-inhalt-gesendet-m-n3-412-auf-allen-kanten kanten_namen=nc32-appapi,nc32-basic,nc33-appapi,nc33-basic,nc35-appapi,nc35-basic`.

By construction the function judges the direct If-Match edges (M-N2 and M-N3); the lock behaviour is judged separately under A9 below.

**The abort criterion has not fired, on the lower edge 33 neither. The promise to issue 58 is not corrected on the basis of Part A.**

### Assumptions of the Notes part

A1 to A5 and the Notes half of A9 stand in the one table of all thirteen assumptions, section "Assumptions A1 to A13" at the end of this document.

### Status matrix of Part A

One row per measurement and instance. "appapi / basic" gives the result under AppAPI impersonation and under the app password; "equal" is the `GLEICH` line of that block. Nextcloud 33 is the lower edge that carries the promise to issue 58, with Nextcloud 35 as the upper edge; every row for Nextcloud 32 is an older measurement, no longer carrying the promise (D-43-11), and is marked so.

| Measurement | Instance | appapi | basic | Equal | Expected | Raw line |
|---|---|---|---|---|---|---|
| M-N1 ETag header, direct way | 33 | 200, quoted, equal to body | 200, quoted, equal to body | (in M-N2 block) | yes | `raw/43-28-notes-nc33.txt:13`, `:20`, `:26` |
| M-N1 production way and wrong secret | 33 | not measured, no ExApp container | not measured | (none) | (none) | D-43-09 b, D-43-12 |
| M-N1 ETag header, direct way | 35 | 200, quoted, equal to body | 200, quoted, equal to body | ja | yes | `raw/43-01-notes-etag.txt:23-24`, `:27` |
| M-N1 ETag header, production way | 35 | 200, quoted, equal to body | 200, quoted, equal to body | ja | yes | `raw/43-01-notes-etag.txt:25-27` |
| M-N1 wrong secret | 35 | 401, no ETag | (not applicable) | (not applicable) | yes | `raw/43-01-notes-etag.txt:32-33` |
| M-N1 ETag header, direct way | 32, older measurement | quoted, equal to body | quoted, equal to body | (in M-N2 block) | yes | `raw/43-03-notes-ifmatch.txt:46`, `:53` |
| M-N1 production way and wrong secret | 32, older measurement | not measured, no ExApp container | not measured | (none) | (none) | D-43-09 b |
| M-N2 current validator | 33 | 200, new ETag, content sent | 200, new ETag, content sent | ja | yes | `raw/43-28-notes-nc33.txt:15`, `:21`, `:25` |
| M-N2 current validator | 35 | 200, new ETag, content sent | 200, new ETag, content sent | ja | yes | `raw/43-03-notes-ifmatch.txt:19`, `:25`, `:29` |
| M-N2 current validator | 32, older measurement | 200, new ETag, content sent | 200, new ETag, content sent | ja | yes | `raw/43-03-notes-ifmatch.txt:48`, `:54`, `:58` |
| M-N2 bare token | 33 | 412 | 412 | ja | yes | `raw/43-28-notes-nc33.txt:16`, `:22`, `:25` |
| M-N2 bare token | 35, and 32 as older measurement | 412 | 412 | ja | yes | `raw/43-03-notes-ifmatch.txt:20`, `:26`, `:49`, `:55` |
| M-N3 stale validator | 33 | 412, unchanged | 412, unchanged | ja | yes | `raw/43-28-notes-nc33.txt:17`, `:23`, `:25` |
| M-N3 stale validator | 35 | 412, unchanged | 412, unchanged | ja | yes | `raw/43-03-notes-ifmatch.txt:21`, `:27` |
| M-N3 stale validator | 32, older measurement | 412, unchanged | 412, unchanged | ja | yes | `raw/43-03-notes-ifmatch.txt:50`, `:56` |
| M-N4 star | 33 | 412, not overwritten | 412, not overwritten | ja | yes | `raw/43-28-notes-nc33.txt:31`, `:38`, `:42` |
| M-N4 no header | 33 | 200, overwritten | 200, overwritten | ja | yes | `raw/43-28-notes-nc33.txt:32`, `:39`, `:42` |
| M-N4 412 body | 33 | content and canary, no message | content and canary, no message | ja | yes | `raw/43-28-notes-nc33.txt:30`, `:37`, `:42` |
| M-N4 star | 35, and 32 as older measurement | 412, not overwritten | 412, not overwritten | ja | yes | `raw/43-03-notes-ifmatch.txt:83`, `:90`, `:118`, `:125` |
| M-N4 no header | 35, and 32 as older measurement | 200, overwritten | 200, overwritten | ja | yes | `raw/43-03-notes-ifmatch.txt:84`, `:91`, `:119`, `:126` |
| M-N4 412 body | 35, and 32 as older measurement | content and canary, no message | content and canary, no message | ja | yes | `raw/43-03-notes-ifmatch.txt:82`, `:89`, `:117`, `:124` |
| A5 error text | in-process | canary in neither message nor hint | (not applicable) | (not applicable) | yes | `raw/43-03-notes-ifmatch.txt:139-141` |
| M-N5 same second | 33 | not measured, outside the owner's scope | not measured | (none) | (none) | `FREIGABE messumfang-nc33` |
| M-N5 same second | 35 | 13 pairs, 0 equal ETag | 11 pairs, 0 equal ETag | ja | yes | `raw/43-04-notes-sekunde.txt:93`, `:150`, `:154` |
| M-N5 same second | 32, older measurement | 14 pairs, 0 equal ETag | 15 pairs, 0 equal ETag | ja | yes | `raw/43-04-notes-sekunde.txt:239`, `:300`, `:304` |
| M-N6 side effects | 33 | not measured, outside the owner's scope | not measured | (none) | (none) | `FREIGABE messumfang-nc33` |
| M-N6 category, only file | 35, and 32 as older measurement | moved, old folder removed | moved, old folder removed | ja | yes | `raw/43-05-notes-nebenwirkung.txt:30`, `:45`, `:77`, `:92` |
| M-N6 only content | 35, and 32 as older measurement | path, title, category, tree unchanged | path, title, category, tree unchanged | ja | yes | `raw/43-05-notes-nebenwirkung.txt:40`, `:55`, `:87`, `:102` |
| M-N7 a read-only | 33 | 403, unchanged | 403, unchanged | ja | yes | `raw/43-28-notes-nc33.txt:45`, `:48`, `:124` |
| M-N7 a read-only | 35 | 403, unchanged | 403, unchanged | ja | yes | `raw/43-05-notes-fehlerfaelle.txt:99`, `:107` |
| M-N7 a read-only | 32, older measurement | 403, unchanged | 403, unchanged | ja (part) | yes | `raw/43-05-notes-fehlerfaelle.txt:43`, `:49`, `:55` |
| M-N7 b lock, transactional, `files_lock` off | 33 | 412 after 6.2 to 7.9 s, 9 of 9, never written | 412 after 6.3 to 6.4 s, 9 of 9, never written | same per round | no (423 expected) | `raw/43-28-notes-nc33.txt:337` |
| M-N7 b lock, `files_lock` | 33 | 423 after 4.4 s | 423 after 4.4 s | ja | yes | `raw/43-28-notes-nc33.txt:364`, `:370`, `:395` |
| M-N7 b lock, transactional, bridge with `files_lock` on | 33 | 412 after 6.2 s, 1 of 1 | 412 after 6.2 s, 1 of 1 | same per round | no (423 expected) | `raw/43-28-notes-nc33.txt:393` |
| M-N7 b lock, transactional, counter-check | 35 | 412 after 6.2 to 7.5 s, 9 of 9, never written | 412 after 6.3 to 7.9 s, 9 of 9, never written | same per round | no (423 expected) | `raw/43-28-notes-nc33.txt:727` |
| M-N7 b lock, `files_lock` | 35 | 423 after 4.4 s | 423 after 4.5 s | ja | yes | `raw/43-05-notes-fehlerfaelle.txt:103`, `:111`, `:129` |
| M-N7 b lock, transactional | 32, older measurement | 412 after lock end, 9 of 9 | 412 after lock end, 9 of 9 | same per round | no | `raw/43-05-notes-fehlerfaelle.txt:494` |
| M-N7 c quota, released second run | 33 | 507, not written | 507, not written | ja | yes | `raw/43-28-notes-nc33.txt:107-108`, `:116-117` |
| M-N7 c quota, first run | 33 | 1 KiB control 201 (BEFUND 43-28-01), Notes PUT 507, not a valid measurement | 507, not written | nein | (none) | `raw/43-28-notes-nc33.txt:56-59`, `:68`, `:75` |
| M-N7 c quota | 35 | 507, not written | 507, not written | ja | yes | `raw/43-05-notes-fehlerfaelle.txt:120-123` |
| M-N7 c quota, first run | 32, older measurement | 507, not written | 507, not written | ja | yes | `raw/43-05-notes-fehlerfaelle.txt:174-177` |
| Precondition c, aborted PUT | 33 and 35 | `files_lock` released in the window: written, 3 of 3 on each instance; released after the window: not written, 3 of 3; transactional: never written, 3 of 3 | the same, 3 of 3 per variant and instance | (counted per variant) | (decision rule) | `raw/43-28-notes-nc33.txt:535-538`, `:868-871`, `:890` |
| M-N8 version | 33 | Notes 6.1.2, api 0.2,1.3,1.4 | Notes 6.1.2, api 0.2,1.3,1.4 | ja | yes | `raw/43-27-instanzen.txt:81-83`, `:86` |
| M-N8 version | 35 | Notes 6.1.0, api 0.2,1.3,1.4 | Notes 6.1.0, api 0.2,1.3,1.4 | ja | yes | `raw/43-02-instanzen.txt:63-65` |
| M-N8 version | 32, older measurement | not measured, AppAPI not yet registered | Notes 5.0.2, api 0.2,1.3,1.4 | (none) | yes | `raw/43-02-instanzen.txt:40`, `:84` |

### What Part A means for the promise to issue 58

The promise to Harlekink (issue 58) is `notes_update` with safe conflict detection. Four numbers carry it. Since the owner decision of 2026-12-25 they must hold on the lower edge Nextcloud 33 and on Nextcloud 35, and they do, under both logins:

- current validator: 200, new ETag in the body, content read back is the sent one (M-N2); Nextcloud 33 `raw/43-28-notes-nc33.txt:15`, `:21`, Nextcloud 35 `raw/43-03-notes-ifmatch.txt:19`, `:25`;
- stale validator: 412, note unchanged, read over the other login way (M-N3); Nextcloud 33 `raw/43-28-notes-nc33.txt:17`, `:23`, Nextcloud 35 `raw/43-03-notes-ifmatch.txt:21`, `:27`;
- bare token without quotes: refused with 412 (M-N2); Nextcloud 33 `raw/43-28-notes-nc33.txt:16`, `:22`, Nextcloud 35 `raw/43-03-notes-ifmatch.txt:20`, `:26`;
- conflict body: carries the full note with `content` and no `message` (M-N4), so it is discarded unread; Nextcloud 33 `raw/43-28-notes-nc33.txt:30`, `:37`, Nextcloud 35 `raw/43-03-notes-ifmatch.txt:82`, `:89`.

The same four held on Nextcloud 32; that is an older measurement and no longer carries the promise.

Under a lock, the conflict detection holds on 33 and 35 as well: under a transactional lock the write with the validator read just before the upload was refused in 18 of 18 rounds on each instance and nothing was written; under `files_lock` Nextcloud 33 answers 423 after 4.4 s. What the transactional lock costs is time (up to 7.9 s for the PUT alone) and a status (412 instead of 423) that does not say "locked". Unlike Nextcloud 32, the PUT does not wait for the end of the lock (`wie_nc32=nein`). Whether `notes_update` therefore explains a 412 as "locked or changed in the meantime" is precondition b below.

### Open preconditions for plan 43-13

These four points go explicitly into plan 43-13 (D-43-11 f). The first three come from plan 43-25 as owner submissions (`raw/43-ablauf.txt`, lines `VORBEDINGUNG 43-13 a` to `c`), the fourth from the owner decision of 2026-12-25. Their measured state after plan 43-28 is below; the owner decides on all four in plan 43-29 (line `FREIGABE vorbedingungen-43-13` in `raw/43-freigaben.txt`), and no product code is written before that line.

- **a) Timeout:** on a timeout `notes_update` reports honestly "result unclear, reload the note" and never repeats the write blindly. Measured state: precondition c shows that an aborted write can still land after the client gave up (`folge_fuer_a=notwendig`, `raw/43-28-notes-nc33.txt:890`), so a) is a necessity on 33 and 35, not only a precaution.
- **b) 412 under a lock:** the submission was to explain a 412 as "locked or changed in the meantime", not only as an ETag conflict. Measured state on Nextcloud 33: under a transactional lock (a running upload of the same file) Notes 6.1.2 answers 412 in 18 of 18 rounds after 6.2 to 7.9 s, often while the lock still stands, and never writes; under `files_lock` it answers 423 after 4.4 s (`raw/43-28-notes-nc33.txt:337`, `:364`, `:370`); Nextcloud 35 answers the same 412 in 18 of 18 rounds (`:727`). Put plainly: on the transactional lock, Nextcloud 33 gives the same status as Nextcloud 32 did, 412 instead of 423, only without waiting for the end of the lock (`wie_nc32=nein`, `BEFUND A9-NOTES-33`, `:889`). So a 412 on the lower edge does not always mean that the note was changed. The owner decides in 43-29 whether b) is built; because D-43-11 b rested on the assumption that a 412 under a lock was a Nextcloud 32 behaviour, the owner is asked about D-43-11 b as well.
- **c) Aborted PUT:** measured on 33 and 35 under both logins with the decision rule fixed before the first run (`ENTSCHEIDUNGSREGEL VORBEDINGUNG-C`, `raw/43-28-notes-nc33.txt:408`, `:741`). Result: `BEFUND VORBEDINGUNG-C nc33_files_lock=geschrieben/6 nc33_nach_fenster=nicht-geschrieben/6 nc33_transaktional=upload/6 nc35_files_lock=geschrieben/6 nc35_nach_fenster=nicht-geschrieben/6 nc35_transaktional=upload/6 gegenprobe=geschrieben-in-allen-runden abgebrochener_write_schreibt_spaeter=ja folge_fuer_a=notwendig` (`:890`). Reading by the decision rule: a PUT that the client gave up after 1.0 s under a `files_lock` lock, which leaves the content unchanged, still writes its content when the lock is released inside the retry window of Notes (released 2.15 to 2.35 s after its start), and does not write when the lock is released only after 8 s; the counter-check without abort writes in every round, so the setup sees a late write (`:534-538`, `:867-871`). Under a transactional lock the aborted PUT with the validator from before the upload never writes; the owner then holds the upload. A timeout in `notes_update` therefore does not mean that nothing was written.
- **d) Lock on Nextcloud 33 and the timeout:** measured: `BEFUND A9-NOTES-33 ... sperre_dauer_s=7.9 timeout_heute=30.0 reicht=ja wie_nc32=nein folge=owner-entscheid-in-43-29` (`raw/43-28-notes-nc33.txt:889`). The longest PUT under a lock on 33 and 35 took 7.9 s against the read timeout of 30.0 s, for locks of up to 25 s. The timeout stays 30.0 s; it is not simply raised. This line replaces `BEFUND A9-NOTES` of 43-25 as the hard condition for 43-13 (43-RULES F, supplement of 2026-12-25).

### Grenzen der Messung

Known limits, accepted on purpose or named as open:

- **ABA (known, accepted):** writing A, then B, then A again within the reading window gives the starting ETag back: on Nextcloud 32 in 4 of 4 sequences with equal `modified` (`raw/43-04-notes-sekunde.txt:241`, `:302`, `:320`). That is the price of every content hash and lets no foreign content through: the content under the ETag is the content the caller read.
- **Unreadable content (known, accepted):** `generateContentEtag` returns `''` on any error, and that empty value goes into the hash (RESEARCH 1.3). Two unreadable notes share that part; the note id stays in the hash. Not measured, because no throwaway note could be made unreadable through the framework.
- **Nextcloud 34:** not measured in Part A (D-43-11 c: no new measurement on 32 or 34). The lower edge 33 and the upper edge 35 are measured.
- **M-N5 and M-N6 on Nextcloud 33:** not measured, because they are outside the owner's scope for 33 (`FREIGABE messumfang-nc33`); they rest on the measurements on 35 (and 32 as older measurement) and on the source comparison of RESEARCH 1.6, which found the ETag code byte-identical across Notes 4.13.1 to 6.1.2; Nextcloud 33 runs Notes 6.1.2.
- **`files_lock` on Nextcloud 33 (D-43-12):** the app is not part of a default installation. It was installed but off for the transactional series and switched on exactly once for the `files_lock` measurement and the bridge (`raw/43-28-notes-nc33.txt:188`, `:351`); it stays on on that test instance. The 423 under `files_lock` therefore says what happens where `files_lock` is used; without it, the transactional lock of a running upload is the lock a user meets, and there Notes answers 412.
- **Production way on Nextcloud 32 and 33:** absent, no ExApp container exists there (D-43-09 b, D-43-12); the header was read on the direct way only. On 33 the production way rests on Nextcloud 35 (A1).
- **Locks longer than 25 s:** not measured, on any edge. A lock that leaves the content unchanged and a client-side abort under a lock are measured since 43-28 (precondition c).
- **The GET before the PUT under a lock** is not timed; on Nextcloud 32 the wait of 3.5 to 5.6 s is derived.
- **Quota:** on Nextcloud 32 one run showed a delayed effect of the default quota (BEFUND 43-25-05), cause unmeasured; the valid quota lines are those of the first run. On Nextcloud 33 the first run showed the same delay (BEFUND 43-28-01); the valid quota lines are those of the released second run, where the quota took effect after 0.2 and 0.4 s.

## Teil B: Files DAV relocation (retrospective)

`files_move` was merged before this measurement: PR 95 by jlipworth, squash `4284eab2`. This part is retrospective evidence for the merged code, not the gate MEAS-01 describes ("measure before product code"). It says whether the server answers the way the merged code assumes; it could no longer stop the code from being written (D-43-10).

**What was measured:** plan 43-22 sent the request that `dav.move_file` builds (`MOVE` on `/remote.php/dav/files/<account>/<source>` with `Destination`, `Overwrite: F` and `If-Match`, no `Depth`) from the measuring framework, not through the product function. The branch PR 95 takes for a status is read from the text of `_check_move` (`src/mcp_connector/nextcloud/clients/dav.py:1343-1373`). Running the tool itself on 33 and 35, the production way through the ExApp container included, belongs to plan 43-20.
**Edges:** Nextcloud 33.0.12 and Nextcloud 35.0.0, sabre/dav 4.7.0 on both, each under AppAPI impersonation on the direct way (`auth=appapi`) and with an app password (`auth=basic`). Files was not measured on Nextcloud 32 and will not be, because the minimum version becomes 33 (D-43-11).
**Runs:** `raw/43-22-files-move.txt` holds exactly two complete runs of 2026-12-30: Nextcloud 35 from 18:18:59 to 18:21:23 (lines 2 to 287) and Nextcloud 33 from 18:22:48 to 18:24:55 (lines 289 to 577), with framework version `d6d54002` and measuring program version 5 (`ad17f7f8`). Two earlier runs on Nextcloud 35 stopped at faults of the measuring program (BEFUND 43-22-04 and 43-22-06 in `raw/43-ablauf.txt:1365`, `:1416`); they are kept in files of their own and no number below comes from them.
**Two accounts:** account 2 moves; account 1 owns the shared folders and sets the locks. All files and folders are throwaway data with the prefix `p43-`. After every request both sides are read again, by default with GET and a content comparison.

### M-F1 Current validator

- **Command:** `MOVE` of a file in the account's own folder with `Destination` (full URL), `Overwrite: F` and `If-Match: "<etag from PROPFIND>"`.
- **Expected:** 201, source 404 afterwards, destination 200, content byte-identical, same file id; whether the ETag stays the same is an observation.
- **Measured, Nextcloud 33:** 201 under both logins, source 404, destination 200, `fileid_gleich=ja inhalt_gleich=ja etag_gleich=ja`.
- **Measured, Nextcloud 35:** the same under both logins.
- **Counter-check:** the listing of both folders over the other login way shows the file in the destination only (`nur_die_datei_im_ziel=ja`); the same request with a wrong app secret answers 401 and moves nothing.
- **Positive control:** `exapp_impersonation.log` holds exactly one line for this file and method, naming account 2 and the app.
- **Production way:** not measured in 43-22. On Nextcloud 35 the framework allows this request only on the direct way (`status=nicht-messbar ... beleg=43-20`), on Nextcloud 33 there is no ExApp container (D-43-12).
- **Raw lines:** `raw/43-22-files-move.txt:320`, `:327` (Nextcloud 33), `:33`, `:40` (Nextcloud 35), `FILES-MOVE eigen ... status=201 quelle_danach=404 ziel_danach=200`; listings `:321`, `:328`, `:34`, `:41`; impersonation `:322`, `:35`; wrong secret `:573`, `:283`; production way `:329`, `:42`; `M-F1 GLEICH ... appapi_basic=ja` `:330`, `:43`.
- **What this means for FMOV-01:** a move with the current ETag is a real move: one file, same id, same ETag. The ETag stays valid across the move.

### M-F2 Stale validator

- **Command:** read the ETag, overwrite the file with new content in a later server second, then the request of M-F1 with the old ETag; separately, the same with a source deleted before the request.
- **Expected:** 412, nothing moved, source unchanged; the deleted source gives 412 as well.
- **Measured, Nextcloud 33:** 412 under both logins, `verschoben=nein quelle_unveraendert=ja ziel_leer=ja`; deleted source 412, destination empty.
- **Measured, Nextcloud 35:** the same under both logins.
- **Counter-check:** content and status of both sides are read before and after with GET.
- **Positive control:** the same request with the fresh ETag answers 201 and moves the file, so the 412 comes from the ETag.
- **Raw lines:** stale `raw/43-22-files-move.txt:337`, `:352` (Nextcloud 33), `:50`, `:65` (Nextcloud 35); fresh `:340`, `:355`, `:53`, `:68`; deleted source `:344`, `:359`, `:57`, `:72`; `M-F2 GLEICH` `:361`, `:74`.
- **What this means for FMOV-01 and FMOV-02:** the server itself refuses a stale move, also without any check on our side. A changed and a deleted source give the same status; only the server text differs (`:338` against `:345`), and PR 95 copies no server text.

### M-F3 Occupied destination, with and without `Overwrite: F`

- **Command:** (a) the request of M-F1 onto a name that is taken; (b) the same request without the `Overwrite` header, on a throwaway pair of files.
- **Expected:** (a) 412, both sides unchanged; (b) 204, the previous destination is gone or in the trash.
- **Measured (a), Nextcloud 33:** 412 under both logins, `ueberschrieben=nein quelle_hash_gleich=ja ziel_hash_gleich=ja`.
- **Measured (a), Nextcloud 35:** the same under both logins.
- **Measured (b), both edges, app password only:** 204, destination replaced, the old destination in the trash (`papierkorb_vorher=0 papierkorb_nachher=1`).
- **Counter-check:** content hashes of both sides before and after; for (b) the trash is counted before and after.
- **Positive control:** (b) is the control of (a): the same pair is replaced as soon as the header is missing, so the header is what protects the destination.
- **Raw lines:** (a) `raw/43-22-files-move.txt:366`, `:372` (Nextcloud 33), `:79`, `:85` (Nextcloud 35), `M-F3 GLEICH` `:374`, `:87`; (b) `:380` (Nextcloud 33), `:94` (Nextcloud 35).
- **What this means for FMOV-02:** `Overwrite: F` is mandatory, and only 201 counts as success. A 204 would mean that a file was replaced; PR 95 reports it as an error.

### M-F4 Missing destination folder

- **Command:** the request of M-F1 into a folder that does not exist; then the same after creating the folder.
- **Expected:** 409, nothing moved; 201 once the folder exists.
- **Measured, Nextcloud 33:** 409 under both logins, `verschoben=nein ordner_danach=404`; 201 after creating the folder.
- **Measured, Nextcloud 35:** the same under both logins.
- **Counter-check:** the folder still answers 404 afterwards, so the server does not create it on the way.
- **Positive control:** the 201 after creating the folder.
- **Raw lines:** `raw/43-22-files-move.txt:384`, `:391` (Nextcloud 33), `:98`, `:105` (Nextcloud 35); after creating `:387`, `:394`, `:101`, `:108`; `M-F4 GLEICH` `:395`, `:109`.
- **What this means for FMOV-02:** 409 belongs on the one conflict sentence, where PR 95 has it.

### M-F5 Destination without write permission

- **Command:** (a) the request of M-F1 into a folder account 1 shares read-only (permissions 1); (b) into a folder of the other account that is not shared at all.
- **Expected:** (a) 403 or 404, nothing moved; (b) 409.
- **Measured (a), Nextcloud 33:** 403 under both logins, `verschoben=nein`, server text empty.
- **Measured (a), Nextcloud 35:** the same under both logins.
- **Counter-check:** the owner of the share sees nothing new in the folder (`neu=0`).
- **Positive control:** the same request into a share with write permission (permissions 15) answers 201, and the owner sees the file (`beim_eigentuemer=ja`).
- **M-F5b, destination in a folder that is not shared: not measured.** Reason: such a folder has no address in the namespace of the moving account, and the framework may use the id of the second account only in `shareWith` (`grund=kennung-zweites-konto-nur-in-shareWith`). In the account's own namespace the case is the missing folder of M-F4.
- **Raw lines:** (a) `raw/43-22-files-move.txt:399`, `:407` (Nextcloud 33), `:113`, `:121` (Nextcloud 35); view of the owner `:401`, `:409`, `:115`, `:123`; with write permission `:403`, `:411`, `:117`, `:125`; (b) `:412`, `:126`; `M-F5 GLEICH` `:413`, `:127`.
- **What this means for FMOV-02:** the server refuses a destination that is not writable by itself, and moves nothing. PR 95 relies on that refusal instead of checking beforehand, see "Deviations from the research design".

### M-F6 Locked source, locked destination

- **Command:** account 1 locks the source, later the destination, through `files_lock`; account 2 sends the request of M-F1; wall clock around the request.
- **Expected:** 423 in both cases, nothing moved.
- **Measured, Nextcloud 33:** 423 under both logins, nothing moved; locked source after 0.137 s twice, locked destination after 0.156 and 0.148 s.
- **Measured, Nextcloud 35:** 423 under both logins, nothing moved; locked source after 0.154 and 0.163 s, locked destination after 0.158 and 0.197 s.
- **Counter-check:** a neighbour file that is not locked moves with 201 in the same block, for each side.
- **Positive control:** before the block, a lock set by account 1 makes a write of account 2 answer 423 (`AUFLAGE1 ... ergebnis=erfuellt`); after the release the same request answers 201 for the source, and 412 instead of 423 for the destination, which is still occupied.
- **Not measured:** the transactional lock of a running upload. The Notes API answers 412 instead of 423 there (M-N7); what the Files request answers is not known.
- **Raw lines:** source `raw/43-22-files-move.txt:425`, `:460` (Nextcloud 33), `:139`, `:174` (Nextcloud 35); destination `:443`, `:478`, `:157`, `:192`; neighbours `:427`, `:445`, `:462`, `:480`, `:141`, `:159`, `:176`, `:194`; after the release `:431`, `:449`, `:466`, `:484`, `:145`, `:163`, `:180`, `:198`; `BEFUND A9-FILES ... reicht=ja` `:485`, `:199`; `M-F6 GLEICH` `:486`, `:200`; lock control `:306`, `:313`, `:19`, `:26`.
- **What this means for FMOV-01:** a lock through `files_lock` is a clear and fast 423 and has its own sentence in PR 95. The read timeout of 30.0 s is far away.

### M-F7 Full quota

- **Command:** set the default quota of the instance to 1 byte, wait until a 2 KiB write answers 507 under both logins, then the request of M-F1; reset the quota and send it again.
- **Expected:** 507 on 33 and on 35, nothing moved; 201 without the limit.
- **Measured, Nextcloud 33:** 507 under both logins, `verschoben=nein`.
- **Measured, Nextcloud 35:** the same under both logins.
- **Counter-check:** under the quota both sides are read with PROPFIND (207 for the source, 404 for the destination); after the reset GET shows the same content at the source and nothing at the destination.
- **Positive control:** the 2 KiB write answers 507 directly before the request; after the reset the same move answers 201.
- **Nextcloud 32 and 34:** not measured (D-43-11). That Nextcloud 32 lets such a move through is a source reading only (RESEARCH 2.4).
- **Raw lines:** `raw/43-22-files-move.txt:513`, `:520` (Nextcloud 33), `:225`, `:232` (Nextcloud 35); quota in effect `:507-508`, `:219-220`; write control `:511`, `:518`, `:223`, `:230`; reset `:526`, `:238`; content afterwards `:537`, `:540`, `:247`, `:250`; without the limit `:539`, `:542`, `:249`, `:252`; `M-F7 GLEICH` `:543`, `:253`.
- **What this means for FMOV-01:** the 507 branch of PR 95 is needed and says the right thing on both edges. What the same quota does to reading a file is a finding about the server, see "Limits of part B".

### M-F8 Folder with `If-Match`

- **Not measured.** Reason: no longer load-bearing. `files_move` refuses folders by itself: a trailing slash or the root before any request (`src/mcp_connector/tools/files.py:1408-1412`), an existing folder after the read and before the move (`:1440-1444`). No statement in the product or its documentation rests on the sabre reason (a folder has no ETag there, RESEARCH 2.1, source reading).

### M-F9 Renaming in the same folder

- **Not measured.** Reason: D-43-04, `files_move` moves and does not rename. The tool has no parameter for a name and refuses the source's own folder before any request (`src/mcp_connector/tools/files.py:1415-1420`).

### M-F10 Form of the `Destination` header and the sabre version

- **Command:** the request of M-F1 with `Destination` (a) as a full URL, (b) as a path only, (c) as a URL with a foreign host; the sabre version read from `3rdparty/composer.lock`.
- **Expected:** as measured for CalDAV: 201 for all three, only the path counts.
- **Measured, Nextcloud 33:** 201 for all three under both logins, the file lies at the given path of the same instance; sabre 4.7.0.
- **Measured, Nextcloud 35:** the same under both logins; sabre 4.7.0.
- **Counter-check:** after each request the file is looked up at the given path of the instance (`ziel=p43-z/...`).
- **Positive control:** the source of each request is gone and the content at the destination is the one that was written.
- **Raw lines:** `raw/43-22-files-move.txt:547`, `:551`, `:555`, `:559`, `:563`, `:567` (Nextcloud 33), `:257`, `:261`, `:265`, `:269`, `:273`, `:277` (Nextcloud 35); `SABRE nc=33 version=4.7.0` `:568`, `SABRE nc=35 version=4.7.0` `:278`; `M-F10 GLEICH` `:569`, `:279`; first read in `raw/43-27-instanzen.txt:84` and `raw/43-02-instanzen.txt:66`.
- **What this means for FMOV-01:** PR 95 always sends form (a). A proxy that changes the host does not send a file elsewhere.

Not measured, because the tool cannot produce them: destination equal to the source, destination below the source (both would need a folder or the source's own folder, refused at `src/mcp_connector/tools/files.py:1408-1419`), a request without `Destination`, and any `Depth` header (`tests/contract/test_no_destructive_calls.py` reports a fourth header).

## Status matrix of Part B

Lifted from the 82 `MATRIX` lines of `raw/43-22-files-move.txt:580-661`, not measured again. Each row stands for both edges and both logins, which agree in every case; `belegt-ohne-kopf` ran once per edge, with the app password. "Branch" is the protocol word for what `_check_move` of PR 95 does with the status: `erfolg` (success), `laut-204` (error that names the 204), `konfliktsatz` (the one conflict sentence), `sperrsatz` (locked), `speichersatz` (not enough space), `ausgang-offen` (outcome unknown). Every line reads `gleich=ja`: branch, source and destination are as expected.

| Case | Marker | Status on 33 | Status on 35 | Source afterwards | Destination afterwards | Moved | Branch in PR 95 | Raw lines |
|---|---|---|---|---|---|---|---|---|
| M-F1 current validator | `eigen` | 201 | 201 | gone | new | yes | `erfolg` | `:621`, `:622` (33), `:580`, `:581` (35) |
| M-F2 stale validator | `if-match-veraltet` | 412 | 412 | unchanged | unchanged | no | `konfliktsatz` | `:623`, `:626` (33), `:582`, `:585` (35) |
| M-F2 fresh validator, control | `if-match-frisch` | 201 | 201 | gone | new | yes | `erfolg` | `:624`, `:627` (33), `:583`, `:586` (35) |
| M-F2 source deleted before the request | `quelle-weg` | 412 | 412 | gone, before the request already | still empty | no | `konfliktsatz` | `:625`, `:628` (33), `:584`, `:587` (35) |
| M-F3 occupied destination, `Overwrite: F` | `belegt-overwrite-f` | 412 | 412 | unchanged | unchanged | no | `konfliktsatz` | `:629`, `:630` (33), `:588`, `:589` (35) |
| M-F3 occupied destination, no `Overwrite` | `belegt-ohne-kopf` | 204 | 204 | gone | replaced | yes | `laut-204` | `:631` (33), `:590` (35) |
| M-F4 destination folder missing | `ziel-ordner-fehlt` | 409 | 409 | unchanged | unchanged | no | `konfliktsatz` | `:632`, `:634` (33), `:591`, `:593` (35) |
| M-F4 folder created, control | `ziel-ordner-angelegt` | 201 | 201 | gone | new | yes | `erfolg` | `:633`, `:635` (33), `:592`, `:594` (35) |
| M-F5 share without write permission | `ziel-ro` | 403 | 403 | unchanged | unchanged | no | `konfliktsatz` | `:636`, `:638` (33), `:595`, `:597` (35) |
| M-F5 share with write permission, control | `ziel-rw` | 201 | 201 | gone | new | yes | `erfolg` | `:637`, `:639` (33), `:596`, `:598` (35) |
| M-F6 source locked | `sperre-quelle` | 423 | 423 | unchanged | unchanged | no | `sperrsatz` | `:640`, `:646` (33), `:599`, `:605` (35) |
| M-F6 unlocked neighbour of the source, control | `nachbar-quelle` | 201 | 201 | gone | new | yes | `erfolg` | `:641`, `:647` (33), `:600`, `:606` (35) |
| M-F6 lock on the source released, control | `geloest-quelle` | 201 | 201 | gone | new | yes | `erfolg` | `:642`, `:648` (33), `:601`, `:607` (35) |
| M-F6 destination locked | `sperre-ziel` | 423 | 423 | unchanged | unchanged | no | `sperrsatz` | `:643`, `:649` (33), `:602`, `:608` (35) |
| M-F6 unlocked neighbour of the destination, control | `nachbar-ziel` | 201 | 201 | gone | new | yes | `erfolg` | `:644`, `:650` (33), `:603`, `:609` (35) |
| M-F6 lock on the destination released, still occupied | `geloest-ziel` | 412 | 412 | unchanged | unchanged | no | `konfliktsatz` | `:645`, `:651` (33), `:604`, `:610` (35) |
| M-F7 quota used up | `kontingent` | 507 | 507 | unchanged | unchanged | no | `speichersatz` | `:652`, `:653` (33), `:611`, `:612` (35) |
| M-F7 no quota, control | `kontingent-unbegrenzt` | 201 | 201 | gone | new | yes | `erfolg` | `:654`, `:655` (33), `:613`, `:614` (35) |
| M-F10 `Destination` as full URL | `destination-voll` | 201 | 201 | gone | new | yes | `erfolg` | `:656`, `:659` (33), `:615`, `:618` (35) |
| M-F10 `Destination` as path | `destination-pfad` | 201 | 201 | gone | new | yes | `erfolg` | `:657`, `:660` (33), `:616`, `:619` (35) |
| M-F10 `Destination` with foreign host | `destination-fremder-host` | 201 | 201 | gone | new | yes | `erfolg` | `:658`, `:661` (33), `:617`, `:620` (35) |

The one conflict sentence (`konfliktsatz`) was reached by the measured statuses 403, 409 and 412. `dav.py:1356` maps 403, 404, 409 and 412 to it; a 404 never came, because a missing source answers 412 as soon as `If-Match` is sent. The 404 stays as a precaution. No measured status took the branch `ausgang-offen`. A wrong app secret answers 401 (`raw/43-22-files-move.txt:573`, `:283`); that is a login error and no row of this matrix.

### What Part B means for the promise to issue 52

Four numbers carry the promise to budachst (issue 52), a move that never works on a changed file and never replaces one. On Nextcloud 33 and 35, under both logins:

- current validator: 201, the same file at the destination (M-F1);
- stale validator: 412, nothing moved (M-F2);
- occupied destination with `Overwrite: F`: 412, both files unchanged (M-F3);
- the same without the header: 204, the destination replaced (M-F3, app password only), which is why the header is always sent and 204 is never a success.

## Deviations from the research design

The research (RESEARCH 4.3) asked for two checks before the request that the merged code does not make, or not in every case. Both are kept, owner decision 2026-12-30 (`raw/43-freigaben.txt:61`).

1. **No check beforehand whether the destination folder is writable.** RESEARCH 4.3 point 3 asks for it. PR 95 reads the folder only for existence and type (`src/mcp_connector/tools/files.py:1426-1440`, `dav.probe_folder`) and leaves the permission to the server.
   - What the server does: 403, nothing moved, nothing new at the owner (`raw/43-22-files-move.txt:399`, `:407`, `:113`, `:121`; `:401`, `:409`, `:115`, `:123`).
   - What the user sees: the one conflict sentence, whose hint names "the target folder is missing or not writable" among the possible reasons (`src/mcp_connector/nextcloud/clients/dav.py:1273-1287`; test `tests/unit/test_files_move.py:167`, live `tests/integration/test_files_move_live.py:172-207`).
   - Why there is no data risk: the refusal comes before anything is written, and a check beforehand could not replace it, since a permission can change in between. A check would not improve the answer either: all conflicts share one sentence on purpose (FMOV-02). Folder creation follows the same rule since phase 31 (D-31-05, "no rights pre-check, the 403 is the answer").
2. **The ETag comparison before the request is skipped when the PROPFIND answer of the source carries no ETag** (`src/mcp_connector/tools/files.py:1445`, `info["etag"] and ...`; `files_update` does the same at `:1289`).
   - What the server does: it compares `If-Match` by itself and answers 412 to a stale one, nothing moved (`raw/43-22-files-move.txt:337`, `:352`, `:50`, `:65`). The measured requests went out without any check of ours, so they show exactly this second line of defence.
   - How it could happen: not seen. The measuring program asked for the ETag of a file 84 times in the two runs and stops when it is missing; it never was. Nextcloud always builds the property (RESEARCH 2.1, source reading). It would take a server or proxy that drops it between the read of the caller, who needs an ETag to call the tool at all, and the move. The answer without an ETag itself is not measured.
   - Why there is no data risk: the caller's ETag is still required, still normalized and still sent. A file for which the server has no ETag cannot match and is refused with 412 (RESEARCH 2.1, source reading).

## Limits of part B

- **Retrospective:** see the first paragraph of Teil B. A different result would have been a finding against merged code, not a reason to build it differently from the start.
- **Request, not tool:** the framework sent the requests; the tool `files_move` itself ran neither on 33.0.12 nor on 35.0.0 here. The mapping of a status to its sentence rests on the source text and the unit tests. Plan 43-20 runs the tool, on 35 also through the ExApp container.
- **One request without `Overwrite`:** a deliberate single case, once per edge in the runs that count, only with the app password and only on throwaway files. On Nextcloud 35 the discarded first run had sent one as well, so 35 received two in total; the second had its own owner release (`FREIGABE 43-22-zweiter-aufruf-ohne-overwrite-nc35`).
- **sabre version:** 4.7.0 on both edges (`SABRE nc=33`, `SABRE nc=35`). The check of the `Depth` header that sabre 4.7.1 added does not apply there; PR 95 sends no `Depth` header, so it would pass that check too (RESEARCH 2.5, source reading).
- **Locks:** only `files_lock`, not the lock of a running upload (M-F6).
- **Not measured at all:** Nextcloud 32 and 34, M-F5b, M-F8, M-F9.

### Finding about the server: a full quota on Nextcloud 35 also blocks reading

`BEFUND 43-22-05` and `BEFUND 43-22-08`, both `art=server` (`raw/43-ablauf.txt:1366`, `:1492`), with the observation `43-22-07` (`:1482`). No promise of PR 95 is touched.

- **Measured:** with the quota used up, a GET of the account's own file answers 503 on Nextcloud 35 and 200 on Nextcloud 33, under both logins (`raw/43-22-files-move.txt:228`, `:235` against `:516`, `:523`); a write answers 507 on both directly afterwards. PROPFIND still works on both: 207 for the same file (`:224`, `:231`, `:512`, `:519`). So on 35 the properties of the file can be read, its content cannot. After the reset the content is unchanged.
- **Cause, source reading only:** the quota wrapper of 34.0.0 and 35.0.0 refuses to open a file in any mode when no space is left; 33.0.12 and the branch `stable35` exempt reading (`BEFUND 43-22-05`). Nextcloud 34 was not measured.
- **What the tools tell a user then** (read in the code, not run against an instance):

| Tool | What it does | What the user reads |
|---|---|---|
| `files_move` | reads both sides with PROPFIND only (`tools/files.py:1425-1429`), sends the request, gets 507; nothing is moved | "Not enough space in Nextcloud to move ..." with "Free up quota in Nextcloud and try again." (`dav.py:1363-1367`) |
| `files_update` | checks the file with PROPFIND only (`tools/files.py:1274-1292`), sends the write; a 507 writes nothing | "Not enough space in Nextcloud for ..." with the same hint (`dav.py:1005-1009`). Measured is the 507 for a new 2 KiB file, not for replacing an existing one |
| `files_read`, `files_download`, `files_read_as_markdown` | read the content with GET (`dav.get_range`), get 503 | "Nextcloud reported a server error (503) for ..." with "This is a problem on the Nextcloud side. Retry later or check its log." (`dav.py:1520-1524`) |

- **Consequence:** the two writing tools name the real reason. But both need an ETag, which only the three reading tools hand out, and those fail on Nextcloud 35 for every file that is not empty; `files_list` returns no ETag. Someone whose quota is already full and who has no ETag yet meets the message about a server error first, which does not mention the quota, and waiting does not help until space is freed. No file is lost or changed. This is recorded as an observation; no product code was changed for it.

## Abort criterion and completeness of Part B

Plan 43-12 ran two programs over the raw files, without an instance and without an environment file; text copies are `raw/43-12-teil-b-check.py.txt` and `raw/43-12-abbruch-files-gesamt.py.txt`, their lines stand in `raw/43-12-teil-b.txt`.

- **Completeness:** for each of the ten ids M-F1 to M-F10 the subsection must exist; for a measured id every fixed raw line of both edges and both logins must stand in the raw file exactly once and be cited by its line number in the subsection; an id that was not measured must give a reason. Result: `VOLLSTAENDIG files erwartet=10 in_doku=10 gemessen=8 nicht_gemessen_mit_grund=2 fehlend=keine`, and with the eight Notes ids, checked by the unchanged program of 43-29, `VOLLSTAENDIG gesamt erwartet=18 in_doku=18`. Positive control: copies without M-F6, without M-F10, without the reason in M-F9, without one line number in M-F4, and a raw set without the quota lines of 33 are each reported with exactly that gap.
- **Abort criterion:** `abort_files_move()`, loaded unchanged from `raw/43-22-abbruch-files.py.txt` (sha256 prefix `9763df3a`), fires at every planted counterexample and at one planted only on the edge 33. Over the real lines: `ABBRUCH files_move=nein umfang=teil-b-gesamt grund=m-f1-201-m-f2-412-m-f3-412-auf-33-und-35-unter-beiden-anmeldewegen`.

**The abort criterion has not fired. The promise to issue 52 is not corrected on the basis of Part B.** Since the code was merged first, this is a plausibility check, not a gate.

## Assumptions A1 to A13

All assumptions of RESEARCH section 9 in one table. One of three words per row: belegt (supported), widerlegt (refuted), nicht-messbar (not measurable). A row with several parts carries the word of its least favourable part, as in `docs/spike-tasks.md` section 8. "Edges" names the instances the verdict rests on; Nextcloud 32 is an older measurement that no longer carries the promise.

A1 to A5 and the Notes half of A9 were judged in plan 43-29 with the lower edge Nextcloud 33 and are unchanged; the same verdicts stand as `ANNAHME` lines in `raw/43-29-teil-a.txt` (the verdicts of 43-06 stand in `raw/43-06-teil-a.txt`). A6 to A13 were judged in plan 43-12 (`ANNAHME` lines in `raw/43-12-teil-b.txt`); A9 is one row for both halves.

| Id | Assumption | Verdict | Edges | Evidence | Consequence |
|---|---|---|---|---|---|
| A1 | The ETag header of the Notes GET arrives unchanged at the connector through HaRP and the reverse proxy | belegt | 35 | `raw/43-01-notes-etag.txt:25-26`, production way on Nextcloud 35 under both logins, quoted and equal to the body; Nextcloud 33 and 32 have no production way (no ExApp container), so A1 stays on the production way of 35; on 33 the direct way delivers the quoted header equal to the body (`raw/43-28-notes-nc33.txt:13`, `:20`), on 32 as well (`raw/43-03-notes-ifmatch.txt:46`, `:53`) | `notes_read` can hand out the header ETag; the body field is the same value |
| A2 | Under AppAPI impersonation the Notes API behaves as under the app password | belegt | 32, 33, 35 | on 33 the `GLEICH` lines of M-N2/M-N3, M-N4 and the `files_lock` lock read `appapi_basic=ja` (`raw/43-28-notes-nc33.txt:25`, `:42`, `:395`), the transactional series on 33 and 35 are equal per round, and the read-only and released quota lines are equal (`:116`, `:124`); the one deviation on 33, the first quota run, concerns only the quota fields and is BEFUND 43-28-01 (delayed default quota, as BEFUND 43-25-05 on 32); on 32 and 35 as judged in 43-06 | no special branch for the ExApp way |
| A3 | The Notes ETag changes even for two content changes in the same second | belegt | 32, 35 | `raw/43-04-notes-sekunde.txt:318` (`BEFUND A3 ... gleiche_sekunde=53 davon_etag_gleich=0`), control 12 of 12 equal for equal content; not measured on 33 (outside the owner's scope, same Notes line 6.1.x as on 35, RESEARCH 1.6) | the same-second check is an additional precaution, not a necessity, and is built in on every edge |
| A4 | A PUT with only `content` leaves title, category and file path untouched | belegt | 32, 35 | `raw/43-05-notes-nebenwirkung.txt:40`, `:55`, `:87`, `:102` (`NOTES-NUR-CONTENT ... gleich=ja ... baum_gleich=ja`), counterpart BEFUND 43-05-01; not measured on 33 (outside the owner's scope, same Notes line as on 35) | D-43-03 carries: `notes_update` writes only `content` |
| A5 | The 412 answer of Notes does not fall into a branch of our client that turns the body into text | belegt | 32, 33, 35 | live 412 body with `content` and without `message` on 33 (`raw/43-28-notes-nc33.txt:30`, `:37`), 35 and 32; in-process `raw/43-03-notes-ifmatch.txt:139-141` (`kanarie_in_message=nein kanarie_in_hint=nein`, control `erkannt`) | the 412 body is discarded unread; 43-13 pins this with a negative test |
| A6 | `If-Match` on a Files move behaves as in CalDAV: current 201, stale 412, nothing moved | belegt | 33, 35 | M-F1 and M-F2 under both logins (`raw/43-22-files-move.txt:320`, `:327`, `:33`, `:40`; `:337`, `:352`, `:50`, `:65`) | the promise to issue 52 holds as built in PR 95 |
| A7 | An occupied destination with `Overwrite: F` answers 412 and leaves both sides unchanged | belegt | 33, 35 | M-F3 (`raw/43-22-files-move.txt:366`, `:372`, `:79`, `:85`); without the header 204 and replaced (`:380`, `:94`) | the header is mandatory and 204 is never a success |
| A8 | A missing destination folder answers 409 | belegt | 33, 35 | M-F4 (`raw/43-22-files-move.txt:384`, `:391`, `:98`, `:105`) | 409 belongs to the one conflict sentence, as in PR 95 |
| A9 | A locked note, a locked source or a locked destination answers 423, and how long the server takes for it | widerlegt | 32, 33, 35 | Notes half, refuted: under `files_lock` 423 on 33 after 4.4 s under both logins (`raw/43-28-notes-nc33.txt:364`, `:370`) and on 35 after 4.4 and 4.5 s (`raw/43-05-notes-fehlerfaelle.txt:103`, `:111`); under the transactional lock of a running upload 412 instead of 423 on 33 and 35 in 18 of 18 rounds each, after 6.2 to 7.9 s, often while the lock still stands, never written, `wie_nc32=nein` (`raw/43-28-notes-nc33.txt:337`, `:727`, `:889`); on 32 (older measurement) 412 only after the lock ended, up to 18.5 s (`raw/43-05-notes-fehlerfaelle.txt:494`, `:515`); longest PUT under a lock on 33 and 35 7.9 s against the timeout of 30.0 s. Files half, supported as far as measured: under `files_lock` 423 for source and destination on 33 and 35 under both logins after less than 0.2 s (`raw/43-22-files-move.txt:425`, `:443`, `:460`, `:478`, `:139`, `:157`, `:174`, `:192`); the lock of a running upload was not measured for Files | a 412 on the lower edge does not always mean a changed note; the owner decided on it with precondition b (`raw/43-freigaben.txt:56`); the timeout of 30.0 s holds; for `files_move` a 423 under `files_lock` has its own sentence and comes long before the timeout |
| A10 | On 33 to 35 a move without enough free space answers 507, on 32 it does not | nicht-messbar | 33, 35 | the part for 33 and 35 is supported: 507 under both logins, nothing moved (M-F7, `raw/43-22-files-move.txt:513`, `:520`, `:225`, `:232`); the part for 32 and the edge 34 were not measured (D-43-11), so the row carries the word of that part | the 507 branch of PR 95 is needed on both edges that carry the promise; what 32 does no longer matters for the product once the minimum version is 33 |
| A11 | ETag and file id survive the Files move | belegt | 33, 35 | M-F1, `fileid_gleich=ja etag_gleich=ja` under both logins (`raw/43-22-files-move.txt:320`, `:327`, `:33`, `:40`) | the ETag read before the move stays valid after it |
| A12 | Nextcloud 32 is available or can be built as a measuring instance | belegt | 32 | `raw/43-02-instanzen.txt:39` (`NC-VERSION nc32 ist=32.0.15.1`), used in Part A; the lower edge 33 was built in 43-27 (`raw/43-27-instanzen.txt:79`) | not needed for Files any more (D-43-11): the lower edge of Part B is 33 |
| A13 | The test instances run sabre/dav 4.7.0 or 4.7.1, not something older from a distribution package | belegt | 32, 33, 35 | 4.7.0 on all three (`raw/43-02-instanzen.txt:41`, `:66`, `raw/43-27-instanzen.txt:84`), confirmed for Part B (`raw/43-22-files-move.txt:568`, `:278`) | the findings belong to sabre 4.7.0; the `Depth` check of 4.7.1 does not apply |
