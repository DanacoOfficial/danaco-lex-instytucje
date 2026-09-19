#!/usr/bin/env python3
"""Wstawia do dokumentacji faktyczne liczby z bazy.

Trzy kolejne audyty zgłaszały ten sam zarzut: README i `WYSZUKIWARKA.md`
podawały wolumen sprzed scalenia duplikatów — 24 637 kart zamiast 23 913,
7 067 osób zamiast 10 021. Liczba wpisana ręcznie rozjeżdża się przy pierwszej
korekcie, więc dokumentacja bierze je teraz z bazy, a nie z pamięci.

Liczby biorą się z dwóch źródeł. Wolumen zasobu — z bazy. Liczby kodu (moduły
korekt, testy) — z drzewa plików, bo i one bywały w dokumentacji nieaktualne
(pkt 81): README podawał „20 modułów korekt", gdy było ich trzydzieści.

Znaczniki w pliku:  <!--liczba:karty-->23 913<!--/liczba-->
Marker z zakresu bazy pobiera bazę; marker kodu (moduly-korekt, testy,
testy-korekt) liczy się z plików i nie wymaga bazy.
"""

import argparse
import os
import re
import sqlite3
import sys

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DOMYSLNA_BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")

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


def _policz_def_test(katalog):
    """Liczba funkcji testowych (`def test_`) w drzewie katalogu."""
    ile = 0
    for korzen, _, pliki in os.walk(katalog):
        for nazwa in pliki:
            if not (nazwa.startswith("test_") and nazwa.endswith(".py")):
                continue
            with open(os.path.join(korzen, nazwa), encoding="utf-8") as plik:
                ile += sum(1 for w in plik if w.lstrip().startswith("def test_"))
    return ile


def liczby_kodu(korzen):
    """Liczby wyliczane z drzewa plików, bez bazy: moduły korekt i testy."""
    katalog_korekt = os.path.join(korzen, "kod", "korekty")
    moduly = 0
    for nazwa in os.listdir(katalog_korekt):
        if not nazwa.endswith(".py") or nazwa in ("__init__.py", "nanies.py"):
            continue
        with open(os.path.join(katalog_korekt, nazwa), encoding="utf-8") as plik:
            if any(w.startswith("def zastosuj(") for w in plik):
                moduly += 1
    return {
        "moduly-korekt": moduly,
        "testy-korekt": _policz_def_test(os.path.join(katalog_korekt, "testy")),
        "testy": (_policz_def_test(os.path.join(korzen, "kod"))
                  + _policz_def_test(os.path.join(korzen, "produkcja"))),
    }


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

    wartosci = liczby_kodu(KORZEN)
    # Bazę pobieramy tylko wtedy, gdy któryś plik używa markera z jej zakresu —
    # dokumentacja samych liczb kodu odświeża się bez bazy.
    uzyte = set()
    for sciezka in argumenty.pliki:
        with open(sciezka, encoding="utf-8") as plik:
            uzyte.update(ZNACZNIK.findall(plik.read()))
    if uzyte & set(ZAPYTANIA):
        wartosci.update(liczby(argumenty.baza))
    rozjazd = [p for p in argumenty.pliki if nanies(p, wartosci, argumenty.na_sucho)]
    for nazwa, wartosc in sorted(wartosci.items()):
        print("%-16s %s" % (nazwa, spacjami(wartosc)))
    if rozjazd:
        print("\nrozjazd: %s" % ", ".join(rozjazd), file=sys.stderr)
        return 1 if argumenty.na_sucho else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
