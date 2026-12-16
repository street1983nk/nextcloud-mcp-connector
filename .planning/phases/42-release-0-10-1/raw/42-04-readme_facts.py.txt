"""Plan 42-04: README facts against the wire (in-memory client) and the bundle registry.

Measures, each state in a fresh interpreter: tool names with no switch, with each switch
alone and with all switches (switch list from scripts/check_tool_budget.py via the AST),
and bundle_names(). Then reads the three READMEs as text: the tool table names, the bundle
list under "Switching tool bundles off" (and its translations, found by the backticked
bundle lines), and every "<n> tools/Werkzeuge/outils" number.
Positive control (--kontrolle): a README copy with one table row removed and one bundle
line removed must be reported as a mismatch.
"""

import ast
import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path("C:/Users/Student/nextcloud-mcp-connector")
READMES = ("README.md", "README.de.md", "README.fr.md")


def switches() -> tuple[str, ...]:
    tree = ast.parse((REPO / "scripts" / "check_tool_budget.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "SWITCHES" for t in node.targets
        ):
            return tuple(ast.literal_eval(node.value))
    raise SystemExit("SWITCHES not found")


async def _one() -> dict:
    from mcp import Client

    from mcp_connector.server import bundle_names, mcp

    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.list_tools()
    return {"tools": sorted(t.name for t in result.tools), "bundles": list(bundle_names())}


def child(on: tuple[str, ...], sw: tuple[str, ...]) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in sw and k != "NC_MCP_DISABLED_TOOLS"}
    env["PYTHONUTF8"] = "1"
    env.update(dict.fromkeys(on, "on"))
    done = subprocess.run(
        ["uv", "run", "--no-sync", "python", os.path.abspath(__file__), "--one"],
        capture_output=True, text=True, encoding="utf-8", env=env, cwd=str(REPO),
        timeout=300, check=False,
    )
    if done.returncode != 0:
        raise SystemExit(f"child failed: {done.stderr[-2000:]}")
    return json.loads(done.stdout.strip().splitlines()[-1])


def readme_table(text: str) -> list[str]:
    return re.findall(r"^\| `([a-z_]+)` \|", text, flags=re.M)


def readme_bundles(text: str) -> list[str]:
    return re.findall(r"^  - `([a-z]+)` ?: `", text, flags=re.M)


def readme_numbers(text: str) -> list[tuple[int, str]]:
    found = []
    for no, line in enumerate(text.splitlines(), 1):
        for m in re.finditer(r"\b(\d{2})\b(?= (?:tools|Werkzeuge|outils)\b)|\b(\d{2})\b(?= (?:with|mit|avec|when|lorsque|wenn))", line):
            found.append((no, m.group(0)))
    return found


def check(texts: dict[str, str], wire_all: list[str], bundles: list[str]) -> bool:
    ok = True
    for name, text in texts.items():
        table = readme_table(text)
        tb = readme_bundles(text)
        t_ok = sorted(table) == sorted(wire_all) and len(table) == len(set(table))
        b_ok = sorted(tb) == sorted(bundles)
        ok = ok and t_ok and b_ok
        print(f"README {name} tabelle={len(table)} draht_alle={len(wire_all)} gleich={'ja' if t_ok else 'nein'} "
              f"fehlt={sorted(set(wire_all) - set(table)) or '-'} zuviel={sorted(set(table) - set(wire_all)) or '-'}")
        print(f"README {name} buendel={len(tb)} registry={len(bundles)} gleich={'ja' if b_ok else 'nein'} liste={','.join(tb)}")
        nums = readme_numbers(text)
        print(f"README-ZAHLEN {name} stellen={len(nums)} werte={','.join(f'{n}@{v}' for n, v in nums)}")
    return ok


def main(kontrolle: bool) -> None:
    sw = switches()
    std = child((), sw)
    parts = []
    for s in sw:
        got = child((s,), sw)
        parts.append(f"{s}:{len(got['tools'])}")
    alle = child(sw, sw)
    print(f"DRAHT standard={len(std['tools'])} alle={len(alle['tools'])} je_schalter=" + " ".join(parts))
    print(f"DRAHT bundles={len(std['bundles'])} " + ",".join(std["bundles"]))
    texts = {n: (REPO / n).read_text(encoding="utf-8") for n in READMES}
    if kontrolle:
        t = texts["README.md"]
        t = re.sub(r"^\| `files_list` \|.*\n", "", t, count=1, flags=re.M)
        t = re.sub(r"^  - `mail`: `mail_browse`\r?\n", "", t, count=1, flags=re.M)
        texts = {"README.md(kontrolle)": t}
    ok = check(texts, alle["tools"], std["bundles"])
    print(f"ERGEBNIS gleich={'ja' if ok else 'nein'}")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--one":
        print(json.dumps(asyncio.run(_one()), sort_keys=True))
    else:
        main(arg == "--kontrolle")
