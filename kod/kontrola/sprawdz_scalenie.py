"""Kontrola scalenia: czy baza wynikowa niesie wszystko, co niosły obie warstwy.

Porównuje liczebność tabel zastanych, pokrycie rekordów zastanych i katalogowych
kartami scalonymi oraz sprawność indeksu. Kod wyjścia 0 — bez zastrzeżeń.
"""

import argparse
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "szukaj"))
import silnik  # noqa: E402

PROBY = (
    ("sądy", "Sądy rejonowe"),
    ("komornik", "Komornicy sądowi"),
    ("wrocław", None),
    ("prokuratura rejonowa cieszyn", "Prokuratury rejonowe"),
    ("urząd skarbowy kraków", "Urzędy skarbowe"),
    ("notariusz", None),
)
CZAS_PROGOWY_S = 1.5
WARSTWA_SCALONA = (
    "katalog", "karty", "komorki", "osoby", "wlasciwosc", "rachunki", "powiazania",
    "slowa", "slowa_pelne", "karty_szukaj",
)


def liczby_tabel(sciezka):
    baza = sqlite3.connect("file:%s?mode=ro" % sciezka, uri=True)
    wynik = {}
    for nazwa in [
        w[0]
        for w in baza.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    ]:
        try:
            wynik[nazwa] = baza.execute('SELECT COUNT(*) FROM "%s"' % nazwa).fetchone()[0]
        except sqlite3.DatabaseError:
            continue
    baza.close()
    return wynik


def kontrola(sciezka_scalonej, sciezka_zastanej, sciezka_katalogowej):
    zastrzezenia = []
    wiersze = []

    przed = liczby_tabel(sciezka_zastanej)
    po = liczby_tabel(sciezka_scalonej)
    for nazwa, ile in sorted(przed.items()):
        if nazwa in WARSTWA_SCALONA or nazwa.startswith("karty_szukaj"):
            continue
        if nazwa not in po:
            zastrzezenia.append("tabela zastana zgubiona: %s" % nazwa)
        elif po[nazwa] < ile:
            zastrzezenia.append("tabela %s: było %d, jest %d" % (nazwa, ile, po[nazwa]))

    baza = silnik.polacz(sciezka_scalonej)
    kart = baza.execute("SELECT COUNT(*) FROM karty").fetchone()[0]
    z_zastanej = baza.execute("SELECT COUNT(*) FROM karty WHERE id_zastany <> ''").fetchone()[0]
    z_katalogu = baza.execute("SELECT COUNT(*) FROM karty WHERE zrodlo_id IS NOT NULL").fetchone()[0]
    wiersze += [
        ("kart w bazie scalonej", kart),
        ("kart z rekordem bazy zastanej", z_zastanej),
        ("kart z kartą drzewa katalogowego", z_katalogu),
        ("kart złożonych z obu warstw", z_zastanej + z_katalogu - kart),
        ("komórek organizacyjnych", baza.execute("SELECT COUNT(*) FROM komorki").fetchone()[0]),
        (
            "wydziałów ze wskazanym odwoławczym",
            baza.execute("SELECT COUNT(*) FROM komorki WHERE komorka_odwolawcza_id IS NOT NULL").fetchone()[0],
        ),
        ("osób funkcyjnych", baza.execute("SELECT COUNT(*) FROM osoby").fetchone()[0]),
        ("jednostek z kierownictwem", baza.execute("SELECT COUNT(DISTINCT instytucja_id) FROM osoby WHERE kieruje = 1").fetchone()[0]),
        ("jednostek z nadrzędną", baza.execute("SELECT COUNT(*) FROM karty WHERE jednostka_nadrzedna_id IS NOT NULL").fetchone()[0]),
        ("obszarów właściwości", baza.execute("SELECT COUNT(*) FROM wlasciwosc").fetchone()[0]),
        ("rodzajów katalogowych", baza.execute("SELECT COUNT(*) FROM katalog").fetchone()[0]),
        ("wpisów indeksu słownego", baza.execute("SELECT COUNT(*) FROM slowa").fetchone()[0]),
    ]

    zastana_rekordow = przed.get("jednostki", 0) + przed.get("urzedy", 0) + przed.get("izby_komornicze", 0)
    if z_zastanej != zastana_rekordow:
        zastrzezenia.append(
            "rekordów zastanych %d, kart z takim rekordem %d" % (zastana_rekordow, z_zastanej)
        )
    katalogowa = liczby_tabel(sciezka_katalogowej)
    if z_katalogu != katalogowa.get("instytucje", 0):
        zastrzezenia.append(
            "kart katalogowych %d, w bazie scalonej %d" % (katalogowa.get("instytucje", 0), z_katalogu)
        )

    osierocone = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE jednostka_nadrzedna_id IS NOT NULL AND jednostka_nadrzedna_id NOT IN (SELECT id FROM karty)"
    ).fetchone()[0]
    if osierocone:
        zastrzezenia.append("wskazań na nieistniejącą jednostkę nadrzędną: %d" % osierocone)
    bez_rodzaju = baza.execute("SELECT COUNT(*) FROM karty WHERE tree NOT IN (SELECT tree FROM katalog)").fetchone()[0]
    if bez_rodzaju:
        zastrzezenia.append("kart poza katalogiem: %d" % bez_rodzaju)

    proby = []
    for zapytanie, rodzaj in PROBY:
        poczatek = time.time()
        ile, wynik, _ = silnik.szukaj(baza, zapytanie, limit=5)
        czas = time.time() - poczatek
        proby.append((zapytanie, ile, czas))
        if ile == 0:
            zastrzezenia.append("zapytanie „%s” nie zwraca nic" % zapytanie)
        elif rodzaj and not any(w["rodzaj"] == rodzaj for w in wynik):
            zastrzezenia.append("zapytanie „%s” nie zwraca rodzaju „%s” w czołówce" % (zapytanie, rodzaj))
        if czas > CZAS_PROGOWY_S:
            zastrzezenia.append("zapytanie „%s” trwało %.2f s" % (zapytanie, czas))
    baza.close()
    return zastrzezenia, wiersze, proby


def raport(zastrzezenia, wiersze, proby, plik):
    tresc = ["# Kontrola bazy scalonej", "", "| Miara | Wartość |", "|---|---:|"]
    tresc += ["| %s | %d |" % pozycja for pozycja in wiersze]
    tresc += ["", "## Próba zapytań", "", "| Zapytanie | Trafień | Czas |", "|---|---:|---:|"]
    tresc += ["| %s | %d | %.0f ms |" % (q, ile, czas * 1000) for q, ile, czas in proby]
    tresc += ["", "## Zastrzeżenia", ""]
    tresc += ["- %s" % z for z in zastrzezenia] if zastrzezenia else ["Brak."]
    with open(plik, "w", encoding="utf-8") as wyjscie:
        wyjscie.write("\n".join(tresc) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scalona", required=True)
    parser.add_argument("--zastana", required=True)
    parser.add_argument("--katalogowa", required=True)
    parser.add_argument("--raport", required=True)
    argumenty = parser.parse_args()
    zastrzezenia, wiersze, proby = kontrola(
        argumenty.scalona, argumenty.zastana, argumenty.katalogowa
    )
    raport(zastrzezenia, wiersze, proby, argumenty.raport)
    for zastrzezenie in zastrzezenia:
        print("zastrzeżenie: %s" % zastrzezenie)
    print("kontrola scalenia: %s" % ("bez zastrzeżeń" if not zastrzezenia else "%d zastrzeżeń" % len(zastrzezenia)))
    return 1 if zastrzezenia else 0


if __name__ == "__main__":
    raise SystemExit(main())
