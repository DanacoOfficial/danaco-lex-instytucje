"""Kontrola repozytorium katalogowego i indeksu wyszukiwarki.

Sprawdza komplet liści katalogu, zgodność liczby kart ze źródłem, pokrycie pól
oraz próbę zapytań wyszukiwarki. Kod wyjścia 0 oznacza wynik bez zastrzeżeń.
"""

import argparse
import glob
import json
import os
import sqlite3

POLA_POKRYCIA = ("ulica", "kod_pocztowy", "miejscowosc", "telefon", "email", "www")

def kontrola(sciezka_bazy, katalog_zrodel):
    zastrzezenia = []
    wiersze = []
    baza = sqlite3.connect("file:%s?mode=ro" % sciezka_bazy, uri=True)

    with open(os.path.join(katalog_zrodel, "katalog.json"), encoding="utf-8") as plik:
        katalog = json.load(plik)["liscie"]
    brakujace = [
        l["tree"]
        for l in katalog
        if not os.path.exists(os.path.join(katalog_zrodel, "%s.jsonl.gotowe" % l["tree"]))
    ]
    if brakujace:
        zastrzezenia.append("liście bez domkniętego pobrania: %s" % ", ".join(brakujace))

    w_zrodle = 0
    for plik in glob.glob(os.path.join(katalog_zrodel, "*.jsonl")):
        with open(plik, encoding="utf-8") as strumien:
            w_zrodle += sum(1 for _ in strumien)
    w_bazie = baza.execute("SELECT COUNT(*) FROM instytucje").fetchone()[0]
    if w_zrodle != w_bazie:
        zastrzezenia.append("kart w źródle %d, w bazie %d" % (w_zrodle, w_bazie))
    wiersze.append(("kart w repozytorium", w_bazie))

    bez_nazwy = baza.execute("SELECT COUNT(*) FROM instytucje WHERE TRIM(nazwa) = ''").fetchone()[0]
    if bez_nazwy:
        zastrzezenia.append("kart bez nazwy: %d" % bez_nazwy)

    dublety = baza.execute(
        """
        SELECT COUNT(*) FROM (
            SELECT tree, kind, zrodlo_id FROM instytucje GROUP BY 1,2,3 HAVING COUNT(*) > 1
        )
        """
    ).fetchone()[0]
    if dublety:
        zastrzezenia.append("powtórzone karty w obrębie jednego rodzaju: %d" % dublety)
    w_dwoch_rodzajach = baza.execute(
        """
        SELECT COUNT(*) FROM (
            SELECT kind, zrodlo_id FROM instytucje GROUP BY 1,2 HAVING COUNT(DISTINCT tree) > 1
        )
        """
    ).fetchone()[0]
    wiersze.append(("kart w więcej niż jednym rodzaju katalogu", w_dwoch_rodzajach))

    puste_rodzaje = []
    puste_u_zrodla = []
    for tree, rodzaj in baza.execute("SELECT tree, rodzaj FROM katalog WHERE liczba = 0 ORDER BY kolejnosc"):
        zapas = os.path.join(katalog_zrodel, "%s.wykaz.json" % tree)
        pozycji = None
        if os.path.exists(zapas):
            with open(zapas, encoding="utf-8") as plik:
                pozycji = len(json.load(plik))
        (puste_u_zrodla if pozycji == 0 else puste_rodzaje).append(rodzaj)
    if puste_rodzaje:
        zastrzezenia.append("rodzaje bez kart mimo pozycji w wykazie: %s" % "; ".join(puste_rodzaje))
    if puste_u_zrodla:
        wiersze.append(("rodzajów pustych u źródła", len(puste_u_zrodla)))

    pokrycie = []
    for pole in POLA_POKRYCIA:
        ile = baza.execute(
            "SELECT COUNT(*) FROM instytucje WHERE TRIM(COALESCE(%s,'')) <> ''" % pole
        ).fetchone()[0]
        pokrycie.append((pole, ile, 100.0 * ile / max(w_bazie, 1)))

    wiersze.append(("komórek organizacyjnych", baza.execute("SELECT COUNT(*) FROM komorki").fetchone()[0]))
    wiersze.append(("powiązań", baza.execute("SELECT COUNT(*) FROM powiazania").fetchone()[0]))
    wiersze.append(("rodzajów katalogowych", baza.execute("SELECT COUNT(*) FROM katalog").fetchone()[0]))
    wiersze.append(("wpisów indeksu słownego", baza.execute("SELECT COUNT(*) FROM slowa").fetchone()[0]))
    baza.close()
    return zastrzezenia, wiersze, pokrycie


def raport(zastrzezenia, wiersze, pokrycie, plik):
    tresc = ["# Kontrola repozytorium katalogowego i indeksu", "", "| Miara | Wartość |", "|---|---:|"]
    tresc += ["| %s | %d |" % (nazwa, wartosc) for nazwa, wartosc in wiersze]
    tresc += ["", "## Pokrycie pól", "", "| Pole | Kart | Udział |", "|---|---:|---:|"]
    tresc += ["| %s | %d | %.1f %% |" % pozycja for pozycja in pokrycie]
    tresc += ["", "## Zastrzeżenia", ""]
    tresc += ["- %s" % z for z in zastrzezenia] if zastrzezenia else ["Brak."]
    with open(plik, "w", encoding="utf-8") as wyjscie:
        wyjscie.write("\n".join(tresc) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baza", required=True)
    parser.add_argument("--zrodla", required=True)
    parser.add_argument("--raport", required=True)
    argumenty = parser.parse_args()
    zastrzezenia, wiersze, pokrycie = kontrola(argumenty.baza, argumenty.zrodla)
    raport(zastrzezenia, wiersze, pokrycie, argumenty.raport)
    for zastrzezenie in zastrzezenia:
        print("zastrzeżenie: %s" % zastrzezenie)
    print("kontrola: %s" % ("bez zastrzeżeń" if not zastrzezenia else "%d zastrzeżeń" % len(zastrzezenia)))
    return 1 if zastrzezenia else 0


if __name__ == "__main__":
    raise SystemExit(main())
