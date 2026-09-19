"""Generator dla pkt 13 — pole `zakres` właściwości.

Wiersze właściwości o `rodzaj_obszaru='zakres spraw'` (377) mają w polu `zakres`
zdanie opisowe z doklejoną na końcu tablicą JSON kategorii spraw, np.:

    „…należące do sądu gospodarczego na podstawie odrębnych ustaw
     ["cywilne", "karne", "gospodarcze"]"

Dwie usterki:
1. **Doklejona tablica JSON** — przenoszona do osobnego pola ustrukturyzowanego
   `zakres_kategorie` (część 4 dokłada kolumnę), a z `zakres` usuwana. Operacja
   maszynowa, dowód to sama treść pola.
2. **Urwane zdanie** — wszystkie 377 zaczynają się od „oraz…", brak zdania
   głównego (podmiotu). Pełną treść daje rozporządzenie Ministra Sprawiedliwości
   w sprawie przekazania rozpoznawania spraw — do ustalenia rozporządzeniem,
   więc trafia do wykazu (nie zgadujemy brzmienia).

Uruchomienie:
    python3 kod/poprawki/gen_zakres.py <baza> <katalog_wyjscia>
"""

import json
import re
import sqlite3
import sys

from zestaw import Wykaz, Zestaw

_TABLICA = re.compile(r"^(.*?)\s*(\[.*\])\s*$", re.S)


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(13)
    w = Wykaz(13)
    for r in c.execute("select instytucja_id,zakres from wlasciwosc "
                       "where rodzaj_obszaru='zakres spraw' and zakres is not null "
                       "and zakres!=''"):
        m = _TABLICA.match(r["zakres"])
        if not m:
            continue
        zdanie = m.group(1).strip()
        tablica = m.group(2)
        try:
            kategorie = json.loads(tablica)
        except json.JSONDecodeError:
            w.dodaj("wlasciwosc", r["instytucja_id"], "zakres", r["zakres"],
                    "tablica kategorii nieczytelna jako JSON — sprawdzić ręcznie")
            continue
        # 1. tablica JSON -> osobne pole ustrukturyzowane
        z.dodaj("wlasciwosc", r["instytucja_id"], "zakres_kategorie", "",
                json.dumps(kategorie, ensure_ascii=False),
                "treść pola zakres (doklejona tablica)",
                "wydzielenie tablicy kategorii spraw do pola ustrukturyzowanego",
                uwagi="rodzaj_obszaru='zakres spraw'; wymaga kolumny w schemacie "
                      "(część 4)")
        # 2. usunięcie tablicy z pola tekstowego
        z.dodaj("wlasciwosc", r["instytucja_id"], "zakres", r["zakres"], zdanie,
                "treść pola zakres", "usunięcie doklejonej tablicy JSON z pola "
                "tekstowego (treść przeniesiona do zakres_kategorie)",
                uwagi="rodzaj_obszaru='zakres spraw'")
        # 3. urwane zdanie -> wykaz (potrzebne rozporządzenie)
        if zdanie.lower().startswith("oraz"):
            w.dodaj("wlasciwosc", r["instytucja_id"], "zakres", zdanie,
                    "pełne brzmienie zdania z rozporządzenia Ministra "
                    "Sprawiedliwości (zdanie zaczyna się od 'oraz' — brak zdania "
                    "głównego); uzupełnić podmiot i początek",
                    uwagi="pkt 13: 377 urwanych zdań")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 13: {len(z)} zmian → {sz}")
    print(f"pkt 13: {len(w)} urwanych zdań do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
