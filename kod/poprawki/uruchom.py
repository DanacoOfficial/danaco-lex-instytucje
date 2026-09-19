"""Uruchamia wszystkie generatory części 5 i waliduje wytworzone zestawy zmian.

Zestawy i wykazy trafiają do katalogu danych roboczych części 5 (poza gitem
kodu). Walidacja pilnuje kontraktu K4: komplet pól, brak podmian na wartość
pustą, poprawny JSON.

    python3 kod/poprawki/uruchom.py [<baza>] [<katalog_wyjscia>]
"""

import json
import os
import sys

import gen_edoreczenia
import gen_dublety
import gen_gminy
import gen_regon
import gen_rozjazdy
import gen_sady_teryt
import gen_telefon
import gen_terminy
import gen_teryt
import gen_wiazanie
import gen_zakres

BAZA_DOMYSLNA = ("/danaco/projekty/danaco-lex-instytucje/.galezie/czesc-5/"
                 "produkcja/biezaca/instytucje.db")
WYJSCIE_DOMYSLNE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"

POLA_ZMIANY = {"id_zmiany", "tabela", "klucz", "pole", "przed", "po",
               "zrodlo_domena", "dowod", "ustalono", "autor", "uwagi"}


def _waliduj(katalog):
    bledy = []
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.startswith("zestaw-") or not nazwa.endswith(".jsonl"):
            continue
        with open(os.path.join(katalog, nazwa), encoding="utf-8") as f:
            for i, linia in enumerate(f, 1):
                try:
                    w = json.loads(linia)
                except json.JSONDecodeError as e:
                    bledy.append(f"{nazwa}:{i} zły JSON: {e}")
                    continue
                brak = POLA_ZMIANY - set(w)
                if brak:
                    bledy.append(f"{nazwa}:{i} brak pól {brak}")
                if not str(w.get("po", "")).strip():
                    bledy.append(f"{nazwa}:{i} pusta wartość docelowa")
                if not str(w.get("dowod", "")).strip():
                    bledy.append(f"{nazwa}:{i} brak dowodu")
    return bledy


def main():
    baza = sys.argv[1] if len(sys.argv) > 1 else BAZA_DOMYSLNA
    katalog = sys.argv[2] if len(sys.argv) > 2 else WYJSCIE_DOMYSLNE
    licz = {}
    for poz, wywolanie in [
        (9, lambda: gen_gminy.generuj(baza, katalog)),
        (10, lambda: gen_wiazanie.generuj(baza, katalog)),
        (11, lambda: gen_edoreczenia.generuj(baza, katalog)),
        (12, lambda: gen_sady_teryt.generuj(baza, katalog)),
        (13, lambda: gen_zakres.generuj(baza, katalog)),
        (16, lambda: gen_rozjazdy.generuj(baza, katalog)),
        (17, lambda: (gen_regon.generuj(baza, katalog), None)),
        (100, lambda: gen_teryt.generuj(baza, katalog)),
        (101, lambda: gen_telefon.generuj(baza, katalog)),
    ]:
        wynik = wywolanie()
        z = wynik[0]
        w = wynik[1] if len(wynik) > 1 else None
        z.zapisz(katalog)
        if w is not None:
            w.zapisz(katalog)
        licz[poz] = (len(z), len(w) if w else 0)
    # pkt 15 (bez bazy) i pkt 18 (własne wytwory)
    gen_terminy.generuj(katalog).zapisz(katalog)
    licz[15] = (55, 0)
    zz, ww, dedup, _ = gen_dublety.generuj(baza, katalog)
    zz.zapisz(katalog)
    ww.zapisz(katalog)
    licz[18] = (len(zz), len(ww))

    bledy = _waliduj(katalog)
    for poz in sorted(licz):
        zmian, wykaz = licz[poz]
        print(f"  pkt {poz:>3}: zmian={zmian:>5}  wykaz={wykaz:>5}")
    if bledy:
        print("\nBŁĘDY WALIDACJI:")
        for b in bledy[:50]:
            print("  ", b)
        return 1
    print("\nwalidacja: wszystkie zestawy zgodne z kontraktem K4")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
