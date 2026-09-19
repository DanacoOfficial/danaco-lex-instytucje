"""Generator zestawu zmian dla pkt 17 — błędne REGON-y.

Karta niesie REGON, który nie przechodzi cyfry kontrolnej (obcięte cyfry).
Poprawną wartość ustala się ze strony instytucji; przechodzi cyfrę kontrolną
przed wpisem. Gdy wartości nie da się ustalić ze źródła (np. w Katalogu
Podmiotów Publicznych pole uszkodzone eksportem), pozycja trafia do wykazu —
nie przypisujemy numeru jednostki macierzystej (zakaz zgadywania).

Wartości i dowody w pliku wejściowym `wejscie/pkt17-regon.jsonl` (poza kodem,
K2.4). (Ustawianie `stan_na` razem z `user_version` to zakres części 2 — patrz
„Zmiany wymagane u innych".)

Uruchomienie:
    python3 kod/poprawki/gen_regon.py <baza> <katalog_wyjscia>
"""

import json
import os
import sqlite3
import sys

from walidatory import regon_ok
from zestaw import Wykaz, Zestaw


def _wczytaj(katalog):
    sciezka = os.path.join(katalog, "wejscie", "pkt17-regon.jsonl")
    with open(sciezka, encoding="utf-8") as f:
        return [json.loads(w) for w in f if w.strip()]


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(17)
    w = Wykaz(17)
    for r in _wczytaj(katalog):
        kid = r["karta"]
        row = c.execute("select regon from karty where id=?", (kid,)).fetchone()
        przed = row["regon"] if row else ""
        if r["akcja"] == "popraw":
            if not regon_ok(r["po"]):
                raise ValueError(
                    f"REGON {r['po']} dla karty {kid} nie przechodzi cyfry kontrolnej")
            z.dodaj("karty", kid, r["pole"], przed, r["po"], r["domena"],
                    r["dowod"])
        else:
            w.dodaj("karty", kid, r["pole"], przed, r["czego_szukano"],
                    uwagi=f"źródło sprawdzone: {r['domena']}")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 17: {len(z)} zmian → {sz}")
    print(f"pkt 17: {len(w)} do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
