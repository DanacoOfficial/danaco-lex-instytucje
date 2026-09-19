#!/usr/bin/env python3
"""Krok układu drzewa pobrań (pkt 89) — narzędzie procedury podziału kod/dane.

Przenosi pobrania z płaskiego `robocza/zrodla/<data>-<źródło>/` do układu drzewa
`pobrania/<grupa>/[<podgrupa>/]<rodzaj>/<źródło>/<data>/`. Grupę i rodzaj gałęzi
drzewa bierze z `katalog.json` (tree → grupa, rodzaj). Plik ogólnokrajowy albo
indeks, którego nie da się przypisać do gałęzi, idzie do
`pobrania/_calosc/<źródło>/<data>/` — oryginał nietknięty (pkt 89).

Wypisuje pary `<ścieżka źródłowa>\\t<ścieżka docelowa>` — orkiestrator wykonuje
`git mv`. Mapę tree→(grupa,rodzaj) czyta z ZWYKŁEGO blobu w repozytorium
źródłowym (nie ze wskaźnika LFS w repozytorium danych).

Użycie: uklad_drzewa.py <repo_danych> <repo_źródłowe> [<ref_z_katalogiem>]
"""
import json
import re
import subprocess
import sys
import unicodedata

REPO = sys.argv[1]
KORZEN = sys.argv[2] if len(sys.argv) > 2 else REPO
REF = sys.argv[3] if len(sys.argv) > 3 else "HEAD"
KATALOG_REF = f"{REF}:robocza/zrodla/2026-09-16-lex-drzewo/katalog.json"

# Źródło słowne dla dat-katalogów spoza drzewa wi.lex.pl.
ZRODLO = {
    "lex-drzewo": "wi-lex-drzewo",
    "kierownictwo": "strony-sadow",
    "eli": "eli-akty",
    "geokodowanie": "prg-gugik",
    "wlodarze": "pkw-wybory",
    "rozbudowa": "rozbudowa-zbiory",
}


def slug(tekst):
    # ł/Ł nie rozkłada się przez NFD na literę + znak łączący, więc bez tej
    # podmiany „służby" dawało „suzby", a „główny" — „gowny".
    tekst = tekst.replace("ł", "l").replace("Ł", "L")
    tekst = unicodedata.normalize("NFD", tekst).encode("ascii", "ignore").decode()
    tekst = re.sub(r"[^A-Za-z0-9]+", "-", tekst).strip("-").lower()
    return tekst or "inne"


def mapa_tree():
    """tree → (grupa, rodzaj) z katalog.json repozytorium źródłowego."""
    tresc = subprocess.run(
        ["git", "-C", KORZEN, "show", KATALOG_REF], capture_output=True, text=True
    ).stdout
    drzewo = json.loads(tresc)["drzewo"]
    out = {}

    def zejdz(node, grupa):
        grupa = grupa or node["nazwa"]
        if node.get("tree"):
            out[node["tree"]] = (grupa, node["nazwa"])
        for dziecko in node.get("dzieci", []):
            zejdz(dziecko, grupa)

    for top in drzewo:
        zejdz(top, "")
    return out


def sledzone():
    wynik = subprocess.run(
        ["git", "-C", REPO, "ls-files", "robocza/zrodla"], capture_output=True, text=True
    )
    return [w for w in wynik.stdout.splitlines() if w]


def main():
    tmap = mapa_tree()
    for sciezka in sledzone():
        dop = re.match(r"robocza/zrodla/(\d{4}-\d{2}-\d{2})-([^/]+)/(.+)", sciezka)
        if not dop:
            continue
        data, zrodlo_dir, reszta = dop.groups()
        stem = reszta.split(".")[0]
        if zrodlo_dir == "lex-drzewo" and stem in tmap:
            grupa, rodzaj = tmap[stem]
            cel = f"pobrania/{slug(grupa)}/{slug(rodzaj)}/wi-lex-drzewo/{data}/{reszta}"
        elif zrodlo_dir == "lex-drzewo":
            cel = f"pobrania/_calosc/wi-lex-drzewo/{data}/{reszta}"
        else:
            # Źródła spoza drzewa wi.lex.pl (kierownictwo, ELI, geokodowanie,
            # włodarze, rozbudowa) to zbiory ogólnokrajowe — nie da się ich
            # przypisać do gałęzi, więc idą do _calosc/<źródło>/<data>/.
            zrodlo = ZRODLO.get(zrodlo_dir, slug(zrodlo_dir))
            cel = f"pobrania/_calosc/{zrodlo}/{data}/{reszta}"
        print(f"{sciezka}\t{cel}")


if __name__ == "__main__":
    main()
