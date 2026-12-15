# Eingang kleiner Befunde fuer Phase 41

## B-41-docx-rest (14.12.2026, aus 40-04)
tests/integration/test_files_roundtrip.py:324 (seit PR #54) laesst je Lauf eine
docx im Testkonto liegen, meldet aber rest=0. Niedrig, kein Sicherheitsproblem.
Owner-Entscheid 14.12.: in Phase 41 selbst fixen, Beitragenden nicht behelligen.
Beleg: raw/40-04-live-nc34.txt der Phase 40; 40-SECURITY.md T-40-23 berichtigt.

## B-41-anhang-hosts (15.12.2026, Issues #88 und #89)
ChatGPT liefert Anhaenge aus regionalen Azure-Konten oaisdmntpr<region>.blob.
core.windows.net; eingebaut ist nur denmarkeast (#17). Gemeldet und extern
korroboriert (webcodex-Doku, Unraid-App): eastus2 (#88, AppAPI) und eastus3
(#89, stdio). Owner-Entscheid 15.12. (a+b+c): (a) Admin-Einstellung mit
EXAKTEN zusaetzlichen HTTPS-Hosts, strikte Defaults, KEIN Wildcard (Azure-
Kontennamen sind frei registrierbar, URL kommt vom unvertrauten Client);
(b) eastus2+eastus3 in die eingebaute Liste; (c) files_upload/files_update-
Beschreibung: Attachment-Modus nimmt nur path+file, content_type kommt aus
dem Anhang (#89 zeigt beide Client-Verwirrungen). Ziel 0.10.1.
