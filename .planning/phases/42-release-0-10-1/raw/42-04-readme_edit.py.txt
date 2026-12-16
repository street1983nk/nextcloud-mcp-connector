"""Plan 42-04: README attachment facts (D-42-08) in EN/DE/FR, on bytes, CRLF kept.

Each replacement must match exactly once; the file keeps CRLF line endings.
"""

from pathlib import Path

REPO = Path("C:/Users/Student/nextcloud-mcp-connector")

EDITS = {
    "README.md": [
        (
            "  and the older doc, xls and ppt files cannot be replaced. The ETag is checked again right\n"
            "  before the write.\n",
            "  and the older doc, xls and ppt files cannot be replaced. The ETag is checked again right\n"
            "  before the write. `files_upload` also creates a new file from a ChatGPT attachment (then\n"
            "  only `path` and `file`, and the type comes from the attachment). Both tools download an\n"
            "  attachment over https only from `*.oaiusercontent.com` and three Azure Blob accounts of\n"
            "  OpenAI, named exactly (`oaisdmntprdenmarkeast`, `oaisdmntpreastus2` and\n"
            "  `oaisdmntpreastus3` under `blob.core.windows.net`). An administrator can add further exact\n"
            "  host names in the field \"Extra hosts for ChatGPT attachments\" under Administration\n"
            "  settings, Security, MCP Connector, or in `NC_MCP_ATTACHMENT_HOSTS`; both are empty by\n"
            "  default. The rules: [docs/client-setup.md](docs/client-setup.md#host-allow-list).\n",
        ),
        (
            "| `files_upload` | create-only | A new text file or any-size binary upload in base64 chunks; an existing path is refused, never overwritten |",
            "| `files_upload` | create-only | A new text file, an any-size binary upload in base64 chunks or a new file from a ChatGPT attachment; an existing path is refused, never overwritten |",
        ),
    ],
    "README.de.md": [
        (
            "  die älteren Dateien doc, xls und ppt lassen sich nicht ersetzen. Das ETag wird unmittelbar\n"
            "  vor dem Schreiben erneut geprüft.\n",
            "  die älteren Dateien doc, xls und ppt lassen sich nicht ersetzen. Das ETag wird unmittelbar\n"
            "  vor dem Schreiben erneut geprüft. `files_upload` legt außerdem eine neue Datei aus einem\n"
            "  ChatGPT-Anhang an (dann nur `path` und `file`, der Typ kommt aus dem Anhang). Beide Tools\n"
            "  laden einen Anhang nur über https von `*.oaiusercontent.com` und von drei genau benannten\n"
            "  Azure-Blob-Konten von OpenAI (`oaisdmntprdenmarkeast`, `oaisdmntpreastus2` und\n"
            "  `oaisdmntpreastus3` unter `blob.core.windows.net`). Weitere exakte Hostnamen trägt ein\n"
            "  Admin im Feld \"Extra hosts for ChatGPT attachments\" unter Administrationseinstellungen,\n"
            "  Sicherheit, MCP Connector ein oder setzt sie in `NC_MCP_ATTACHMENT_HOSTS`; beides ist ab\n"
            "  Werk leer. Die Regeln: [docs/client-setup.md](docs/client-setup.md#host-allow-list)\n"
            "  (englisch).\n",
        ),
        (
            "| `files_upload` | create-only | Eine neue Textdatei oder ein Binär-Upload beliebiger Größe in Base64-Blöcken; ein vorhandener Pfad wird abgelehnt, nie überschrieben |",
            "| `files_upload` | create-only | Eine neue Textdatei, ein Binär-Upload beliebiger Größe in Base64-Blöcken oder eine neue Datei aus einem ChatGPT-Anhang; ein vorhandener Pfad wird abgelehnt, nie überschrieben |",
        ),
    ],
    "README.fr.md": [
        (
            "  les anciens fichiers doc, xls et ppt ne sont pas remplaçables. L'ETag est revérifié juste\n"
            "  avant l'écriture.\n",
            "  les anciens fichiers doc, xls et ppt ne sont pas remplaçables. L'ETag est revérifié juste\n"
            "  avant l'écriture. `files_upload` crée aussi un nouveau fichier à partir d'une pièce jointe\n"
            "  ChatGPT (alors seulement `path` et `file`, et le type vient de la pièce jointe). Les deux\n"
            "  outils ne téléchargent une pièce jointe qu'en https depuis `*.oaiusercontent.com` et trois\n"
            "  comptes Azure Blob d'OpenAI nommés exactement (`oaisdmntprdenmarkeast`, `oaisdmntpreastus2`\n"
            "  et `oaisdmntpreastus3` sous `blob.core.windows.net`). Un administrateur peut ajouter\n"
            "  d'autres noms d'hôte exacts dans le champ « Extra hosts for ChatGPT attachments » sous\n"
            "  Paramètres d'administration, Sécurité, MCP Connector, ou dans `NC_MCP_ATTACHMENT_HOSTS` ;\n"
            "  les deux sont vides par défaut. Les règles :\n"
            "  [docs/client-setup.md](docs/client-setup.md#host-allow-list) (en anglais).\n",
        ),
        (
            "| `files_upload` | create-only | Un nouveau fichier texte ou un envoi binaire de toute taille en blocs Base64 ; un chemin existant est refusé, jamais écrasé |",
            "| `files_upload` | create-only | Un nouveau fichier texte, un envoi binaire de toute taille en blocs Base64 ou un nouveau fichier à partir d'une pièce jointe ChatGPT ; un chemin existant est refusé, jamais écrasé |",
        ),
    ],
}


def main() -> None:
    for name, edits in EDITS.items():
        path = REPO / name
        raw = path.read_bytes()
        assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n"), f"{name}: not pure CRLF"
        text = raw.decode("utf-8")
        for old, new in edits:
            old_c = old.replace("\n", "\r\n")
            new_c = new.replace("\n", "\r\n")
            count = text.count(old_c)
            assert count == 1, f"{name}: {count} matches for {old[:60]!r}"
            text = text.replace(old_c, new_c)
        out = text.encode("utf-8")
        assert out.count(b"\n") == out.count(b"\r\n")
        path.write_bytes(out)
        print(f"AENDERUNG {name} ersetzungen={len(edits)} crlf=ja")


if __name__ == "__main__":
    main()
