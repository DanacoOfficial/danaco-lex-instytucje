"""Generator zestawu zmian dla pkt 11 — adres e-Doręczeń oddziału WIORiN w Prudniku.

Karta 15122 (WIORiN w Opolu, Oddział w Prudniku) niosła skrzynkę WIORiN w
Poznaniu (AE:PL-53318-22866-EWISC-25) — dane przemieszane między inspektoratami.
Oddział korzysta ze skrzynki inspektoratu wojewódzkiego; poprawny adres to
skrzynka WIORiN w Opolu (AE:PL-58397-32628-UGVGT-25), potwierdzona na stronie
inspektoratu (gov.pl/web/wiorin-opole/kontakt).

Dodatkowo uruchamia kontrolę zgodności skrzynki (kontrola_skrzynki.py) i zapisuje
pozostałe niezgodności do wykazu do weryfikacji — nie zmienia ich, bo część
instytucji (ZUS, NBP, GDDKiA) nadaje oddziałom własne skrzynki, a to wymaga
sprawdzenia instytucja po instytucji.

Uruchomienie:
    python3 kod/poprawki/gen_edoreczenia.py <baza> <katalog_wyjscia>
"""

import sqlite3
import sys

from kontrola_skrzynki import niezgodnosci
from zestaw import Wykaz, Zestaw

KARTA_PRUDNIK = 15122
ADE_OPOLE = "AE:PL-58397-32628-UGVGT-25"


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(11)
    r = c.execute("select edoreczenia from karty where id=?",
                  (KARTA_PRUDNIK,)).fetchone()
    z.dodaj("karty", KARTA_PRUDNIK, "edoreczenia", r["edoreczenia"], ADE_OPOLE,
            "gov.pl/web/wiorin-opole",
            "strona WIORiN w Opolu (gov.pl/web/wiorin-opole/kontakt): ADE "
            "AE:PL-58397-32628-UGVGT-25; oddziały korzystają ze skrzynki "
            "inspektoratu wojewódzkiego; zastana skrzynka należała do WIORiN "
            "w Poznaniu",
            uwagi="oddział przejmuje skrzynkę inspektoratu wojewódzkiego")
    w = Wykaz(11)
    for kid, ade, idm, adem in niezgodnosci(c):
        if kid == KARTA_PRUDNIK:
            continue
        naz = c.execute("select nazwa from karty where id=?", (kid,)).fetchone()["nazwa"]
        w.dodaj("karty", kid, "edoreczenia", ade,
                f"czy oddział '{naz}' ma własną skrzynkę, czy powinien mieć "
                f"skrzynkę macierzy (karta {idm}: {adem}); sprawdzić na stronie "
                "instytucji / w bazie adresów elektronicznych",
                uwagi="kontrola zgodności skrzynki wykryła różnicę")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 11: {len(z)} zmian → {sz}")
    print(f"pkt 11: {len(w)} niezgodności skrzynek do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
