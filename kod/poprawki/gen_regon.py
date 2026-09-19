"""Generator zestawu zmian dla pkt 17 — dwa błędne REGON-y.

Dwie karty niosą REGON, który nie przechodzi cyfry kontrolnej (obcięte wiodące
zera / obcięta wartość). Poprawne wartości ustalono z BIP instytucji; każda
przechodzi cyfrę kontrolną przed wpisem. (Ustawianie `stan_na` razem z
`user_version` to zakres części 2 — patrz „Zmiany wymagane u innych".)

Uruchomienie:
    python3 kod/poprawki/gen_regon.py <baza> <katalog_wyjscia>
"""

import sqlite3
import sys

from walidatory import regon_ok
from zestaw import Zestaw

# karta -> (poprawny REGON, domena, dowód)
POPRAWKI = {
    8949: ("000323950", "kolo.sr.gov.pl",
           "BIP Sądu Rejonowego w Kole (gov.pl/web/bip/sad-rejonowy-w-kole): "
           "REGON 000323950, NIP 6661054125; zastane '31161513' nie przechodzi "
           "cyfry kontrolnej"),
    14334: ("471570296", "gov.pl/web/psse-zgierz",
            "BIP PSSE w Zgierzu (gov.pl/web/psse-zgierz/kontakt3): REGON "
            "471570296, NIP 7321694719; zastane '4715713' nie przechodzi cyfry "
            "kontrolnej (ta sama wartość na karcie bazowej 14333)"),
}


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(17)
    for kid, (regon, domena, dowod) in POPRAWKI.items():
        if not regon_ok(regon):
            raise ValueError(f"REGON {regon} dla karty {kid} nie przechodzi cyfry kontrolnej")
        r = c.execute("select regon from karty where id=?", (kid,)).fetchone()
        przed = r["regon"] if r else ""
        z.dodaj("karty", kid, "regon", przed, regon, domena, dowod)
    c.close()
    return z


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    print(f"pkt 17: {len(z)} zmian → {sz}")
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
