"""Generator zestawu zmian dla pkt 11 — dane oddziału WIORiN w Prudniku.

Karta 15122 (WIORiN w Opolu, Oddział w Prudniku) i jej wiersz warstwy zastanej
(urzedy/107442) niosły skrzynkę e-Doręczeń i adres www WIORiN w Poznaniu — dane
przemieszane między inspektoratami. Poprawka obejmuje obie warstwy (WYMAGANIA-STALE
2.2): skrzynkę e-Doręczeń, adres www i adres e-mail oddziału. Wartości ustalone ze
strony inspektoratu (gov.pl/web/wiorin-opole/oddzialy-kontakt).

Dodatkowo kontrola zgodności skrzynki (kontrola_skrzynki.py) wypisuje pozostałe
niezgodności oddział↔macierz do wykazu — nie zmienia ich, bo część instytucji
(ZUS, NBP, GDDKiA) nadaje oddziałom własne skrzynki.

Wartości w pliku wejściowym `wejscie/pkt11-edoreczenia.jsonl` (poza kodem, K2.4).

Uruchomienie:
    python3 kod/poprawki/gen_edoreczenia.py <baza> <katalog_wyjscia>
"""

import json
import os
import sqlite3
import sys

from kontrola_skrzynki import niezgodnosci
from zestaw import Wykaz, Zestaw


def _wczytaj(katalog):
    sciezka = os.path.join(katalog, "wejscie", "pkt11-edoreczenia.jsonl")
    with open(sciezka, encoding="utf-8") as f:
        return [json.loads(w) for w in f if w.strip()]


def _dodaj_jesli_inne(z, tabela, klucz, pole, przed, po, domena, dowod):
    if po and (przed or "") != po:
        z.dodaj(tabela, klucz, pole, przed, po, domena, dowod, uwagi="pkt 11")


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(11)
    karty_objete = set()
    for r in _wczytaj(katalog):
        kid = r["karta"]
        karty_objete.add(kid)
        k = c.execute("select edoreczenia,www,email from karty where id=?",
                      (kid,)).fetchone()
        if k:
            _dodaj_jesli_inne(z, "karty", kid, "edoreczenia", k["edoreczenia"],
                              r["edoreczenia"], r["domena"], r["dowod"])
            _dodaj_jesli_inne(z, "karty", kid, "www", k["www"], r["www"],
                              r["domena"], r["dowod"])
            _dodaj_jesli_inne(z, "karty", kid, "email", k["email"], r["email"],
                              r["domena"], r["dowod"])
        uid = r.get("urzad")
        if uid:
            u = c.execute("select ade,www,email from urzedy where id=?",
                          (uid,)).fetchone()
            if u:
                _dodaj_jesli_inne(z, "urzedy", uid, "ade", u["ade"],
                                  r["edoreczenia"], r["domena"], r["dowod"])
                _dodaj_jesli_inne(z, "urzedy", uid, "www", u["www"], r["www"],
                                  r["domena"], r["dowod"])
                _dodaj_jesli_inne(z, "urzedy", uid, "email", u["email"],
                                  r["email"], r["domena"], r["dowod"])
    w = Wykaz(11)
    for kid, ade, idm, adem in niezgodnosci(c):
        if kid in karty_objete:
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
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
