#!/usr/bin/env python3
"""Wstawia do dokumentacji faktyczne liczby z bazy.

Trzy kolejne audyty zgłaszały ten sam zarzut: README i `WYSZUKIWARKA.md`
podawały wolumen sprzed scalenia duplikatów — 24 637 kart zamiast 23 913,
7 067 osób zamiast 10 021. Liczba wpisana ręcznie rozjeżdża się przy pierwszej
korekcie, więc dokumentacja bierze je teraz z bazy, a nie z pamięci.

Znaczniki w pliku:  <!--liczba:karty-->23 913<!--/liczba-->
"""

import argparse
import os
import re
import sqlite3
import sys

DOMYSLNA_BAZA = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "produkcja", "biezaca", "instytucje.db",
)

ZAPYTANIA = {
    "karty": "SELECT COUNT(*) FROM karty",
    "komorki": "SELECT COUNT(*) FROM komorki",
    "osoby": "SELECT COUNT(*) FROM osoby",
    "rodzaje": "SELECT COUNT(*) FROM katalog",
    "z-kierownictwem": "SELECT COUNT(DISTINCT instytucja_id) FROM osoby",
    "z-nadrzedna": "SELECT COUNT(*) FROM karty WHERE jednostka_nadrzedna_id IS NOT NULL",
    "wlasciwosc": "SELECT COUNT(*) FROM wlasciwosc",
    "powiazania": "SELECT COUNT(*) FROM powiazania",
    "slowa": "SELECT COUNT(*) FROM slowa",
    # Puste pole bywa pustym napisem, nie NULL-em — stąd `IFNULL(TRIM(...))`.
    "zastane": "SELECT COUNT(*) FROM karty WHERE IFNULL(TRIM(id_zastany),'') <> ''"
               " AND IFNULL(TRIM(tree),'') = ''",
    "z-drzewa": "SELECT COUNT(*) FROM karty WHERE IFNULL(TRIM(tree),'') <> ''"
                " AND IFNULL(TRIM(id_zastany),'') = ''",
    "zlozone": "SELECT COUNT(*) FROM karty WHERE IFNULL(TRIM(tree),'') <> ''"
               " AND IFNULL(TRIM(id_zastany),'') <> ''",
}

ZNACZNIK = re.compile(r"<!--liczba:([a-z-]+)-->.*?<!--/liczba-->", re.S)


def spacjami(liczba):
    """Zapis z odstępem co trzy cyfry, jak w polskiej typografii: 23 913."""
    return f"{liczba:,}".replace(",", " ")


def liczby(sciezka_bazy):
    baza = sqlite3.connect(f"file:{sciezka_bazy}?mode=ro", uri=True)
    try:
        return {n: baza.execute(z).fetchone()[0] for n, z in ZAPYTANIA.items()}
    finally:
        baza.close()


def nanies(sciezka, wartosci, na_sucho):
    with open(sciezka, encoding="utf-8") as plik:
        tresc = plik.read()
    nieznane = []

    def podmien(dopasowanie):
        nazwa = dopasowanie.group(1)
        if nazwa not in wartosci:
            nieznane.append(nazwa)
            return dopasowanie.group(0)
        return "<!--liczba:%s-->%s<!--/liczba-->" % (nazwa, spacjami(wartosci[nazwa]))

    nowa = ZNACZNIK.sub(podmien, tresc)
    if nieznane:
        raise SystemExit("nieznany znacznik w %s: %s" % (sciezka, ", ".join(nieznane)))
    if nowa != tresc and not na_sucho:
        with open(sciezka, "w", encoding="utf-8") as plik:
            plik.write(nowa)
    return nowa != tresc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pliki", nargs="+")
    parser.add_argument("--baza", default=DOMYSLNA_BAZA)
    parser.add_argument("--na-sucho", action="store_true",
                        help="nic nie zapisuje; kod 1, gdy coś jest nieaktualne")
    argumenty = parser.parse_args()

    wartosci = liczby(argumenty.baza)
    rozjazd = [p for p in argumenty.pliki if nanies(p, wartosci, argumenty.na_sucho)]
    for nazwa, wartosc in sorted(wartosci.items()):
        print("%-16s %s" % (nazwa, spacjami(wartosc)))
    if rozjazd:
        print("\nrozjazd: %s" % ", ".join(rozjazd), file=sys.stderr)
        return 1 if argumenty.na_sucho else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
