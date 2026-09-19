"""Generator dla pkt 18 — scalenie duplikatów i porządek `urzedy.klucz`.

Trzy wytwory:

1. **`dedup-p18.jsonl`** — grupy wierszy o identycznej treści w `powiazania` i
   `rachunki` do scalenia do jednego wiersza (treść zachowana). Komórki i
   właściwość nie mają wierszy identycznych co do treści — nie ma czego scalać
   bez utraty treści; kolizje klucza naturalnego (ta sama para klucza, różna
   treść) idą do wykazu, bo wymagają decyzji przed założeniem UNIQUE.

2. **`zestaw-p18.jsonl`** — `urzedy.klucz`: uzupełnienie 82 pustych (klucz wg
   konwencji `rodzaj|nazwa|miejscowość`) i rozróżnienie kluczy zdublowanych dla
   urzędów różnych (różny TERYT) przez dołożenie TERYT do klucza (pkt 10, 18).

3. **`wykaz-p18.jsonl`** — prawdziwe duplikaty urzędów (ten sam klucz i ten sam
   TERYT) do scalenia oraz kolizje klucza naturalnego w komórkach i właściwości.

Uruchomienie:
    python3 kod/poprawki/gen_dublety.py <baza> <katalog_wyjscia>
"""

import json
import os
import sqlite3
import sys

from kpp import norm
from zestaw import Wykaz, Zestaw

# tabela -> kolumny pełnej treści (identyczność = duplikat do scalenia)
EXACT = {
    "powiazania": ["instytucja_id", "cel_id", "rola", "cel_nazwa"],
    "rachunki": ["instytucja_id", "rodzaj_rachunku", "numer", "opis"],
}
# tabela -> (klucz naturalny, kolumny treści) do wykrycia kolizji klucza
KOLIZJE = {
    "komorki": (["instytucja_id", "numer"],
                ["nazwa", "rodzaj_spraw", "telefon", "email", "przewodniczacy"]),
    "wlasciwosc": (["instytucja_id", "teryt"], ["obszar", "rodzaj_obszaru", "zakres"]),
}


def _dedup(c):
    """Grupy identycznych wierszy do scalenia."""
    wynik = []
    for tabela, kol in EXACT.items():
        kc = ",".join(kol)
        for r in c.execute(f"select {kc}, count(*) n from {tabela} "
                           f"group by {kc} having n>1").fetchall():
            r = dict(r)
            n = r.pop("n")
            wynik.append({"tabela": tabela, "klucz_naturalny": r,
                          "liczba_wierszy": n,
                          "akcja": "scal do jednego wiersza (treść identyczna)"})
    return wynik


def _urzedy_klucz(c, z, w):
    """Uzupełnia puste klucze i rozróżnia zdublowane po TERYT."""
    for r in c.execute("select id,rodzaj,nazwa,miejscowosc,teryt_siedziby "
                       "from urzedy where klucz is null or klucz=''"):
        klucz = f"{r['rodzaj']}|{norm(r['nazwa'])}|{norm(r['miejscowosc'])}"
        z.dodaj("urzedy", r["id"], "klucz", "", klucz,
                "konwencja klucza urzedy (rodzaj|nazwa|miejscowość)",
                f"klucz zbudowany z pól urzędu: {r['nazwa']}, {r['miejscowosc']}",
                uwagi="uzupełnienie pustego klucza (pkt 18)")
    # zdublowane klucze
    grupy = c.execute("select klucz from urzedy where klucz is not null and "
                      "klucz!='' group by klucz having count(*)>1").fetchall()
    for g in grupy:
        rows = c.execute("select id,klucz,teryt_siedziby,nazwa,miejscowosc "
                         "from urzedy where klucz=?", (g["klucz"],)).fetchall()
        teryty = {x["teryt_siedziby"] for x in rows}
        if len(teryty) == len(rows) and "" not in teryty and None not in teryty:
            # różne urzędy — rozróżnij klucz TERYT-em
            for x in rows:
                z.dodaj("urzedy", x["id"], "klucz", x["klucz"],
                        f"{x['klucz']}|{x['teryt_siedziby']}",
                        "rozróżnienie imienniczek TERYT-em",
                        f"urząd {x['nazwa']} ({x['miejscowosc']}, TERYT "
                        f"{x['teryt_siedziby']}) — klucz nazwy kolidował z inną gminą",
                        uwagi="pkt 10/18: dołożenie TERYT do klucza")
        else:
            for x in rows:
                w.dodaj("urzedy", x["id"], "klucz", x["klucz"],
                        f"prawdopodobny duplikat: ten sam klucz i TERYT "
                        f"({x['teryt_siedziby']}) — scalić do jednego urzędu; "
                        f"{x['nazwa']}, {x['miejscowosc']}",
                        uwagi="scalenie duplikatu urzędu (pkt 18)")


def _kolizje(c, w):
    for tabela, (klucz, _tresc) in KOLIZJE.items():
        kc = ",".join(klucz)
        for r in c.execute(f"select {kc}, count(*) n from {tabela} "
                           f"where {klucz[-1]} is not null group by {kc} "
                           f"having n>1").fetchall():
            r = dict(r)
            n = r.pop("n")
            w.dodaj(tabela, json.dumps(r, ensure_ascii=False), "+".join(klucz),
                    f"{n} wierszy o tym samym kluczu naturalnym, różna treść",
                    "rozstrzygnąć przed założeniem UNIQUE: czy to różne pozycje "
                    "(zostają), czy warianty jednej (scalić bez utraty treści)")


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(18)
    w = Wykaz(18)
    dedup = _dedup(c)
    _urzedy_klucz(c, z, w)
    _kolizje(c, w)
    c.close()
    os.makedirs(katalog, exist_ok=True)
    sciezka_dedup = os.path.join(katalog, "dedup-p18.jsonl")
    with open(sciezka_dedup, "w", encoding="utf-8") as f:
        for d in dedup:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    return z, w, dedup, sciezka_dedup


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w, dedup, sd = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 18: {len(z)} zmian klucza urzedy → {sz}")
    print(f"pkt 18: {len(dedup)} grup identycznych wierszy → {sd}")
    print(f"pkt 18: {len(w)} pozycji do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
