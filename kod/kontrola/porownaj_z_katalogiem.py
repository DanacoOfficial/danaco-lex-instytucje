"""Porównanie repozytorium katalogowego z bazą zastaną instytucji.

Zestawia karty pobrane wedle drzewa katalogowego z rekordami bazy odpytywanej
(`jednostki`, `urzedy`). Dopasowanie po nazwie sprowadzonej do postaci bez
znaków diakrytycznych i bez form pobocznych, z miejscowością jako rozjemcą.
Wynik: raport pokrycia rodzajami oraz wykaz kart bez odpowiednika.
"""

import argparse
import json
import os
import re
import sqlite3
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "szukaj"))
from normalizacja import bez_znakow  # noqa: E402

SZUM = re.compile(r"\b(w|we|dla|z|siedziba|siedziba|im|imienia|nr)\b")


def klucz_nazwy(nazwa, miejscowosc=""):
    tekst = bez_znakow("%s %s" % (nazwa or "", miejscowosc or ""))
    tekst = re.sub(r"[^a-z0-9 ]+", " ", tekst)
    tekst = SZUM.sub(" ", tekst)
    czlony = sorted(set(tekst.split()))
    return " ".join(czlony)


def wczytaj_zastane(sciezka):
    baza = sqlite3.connect("file:%s?mode=ro" % sciezka, uri=True)
    zastane = {}
    for tabela in ("jednostki", "urzedy"):
        for nazwa, miejscowosc, rodzaj in baza.execute(
            "SELECT nazwa, miejscowosc, rodzaj FROM %s" % tabela
        ):
            zastane.setdefault(klucz_nazwy(nazwa, miejscowosc), []).append(
                {"tabela": tabela, "nazwa": nazwa, "miejscowosc": miejscowosc, "rodzaj": rodzaj}
            )
    baza.close()
    return zastane


def porownaj(sciezka_katalogu, sciezka_zastanej):
    zastane = wczytaj_zastane(sciezka_zastanej)
    baza = sqlite3.connect("file:%s?mode=ro" % sciezka_katalogu, uri=True)
    baza.row_factory = sqlite3.Row
    rodzaje = {}
    bez_odpowiednika = []
    for wiersz in baza.execute(
        "SELECT id, nazwa, nazwa_glowna, miejscowosc, rodzaj, grupa, tree FROM instytucje ORDER BY id"
    ):
        pozycja = rodzaje.setdefault(
            wiersz["tree"],
            {"rodzaj": wiersz["rodzaj"], "grupa": wiersz["grupa"], "kart": 0, "dopasowanych": 0},
        )
        pozycja["kart"] += 1
        if klucz_nazwy(wiersz["nazwa_glowna"] or wiersz["nazwa"], wiersz["miejscowosc"]) in zastane:
            pozycja["dopasowanych"] += 1
        else:
            bez_odpowiednika.append(dict(wiersz))
    baza.close()
    return rodzaje, bez_odpowiednika, len(zastane)


def raport(rodzaje, bez_odpowiednika, zastanych, plik):
    kart = sum(r["kart"] for r in rodzaje.values())
    dopasowanych = sum(r["dopasowanych"] for r in rodzaje.values())
    wiersze = [
        "# Kontrola pokrycia — repozytorium katalogowe wobec bazy zastanej",
        "",
        "| Miara | Wartość |",
        "|---|---|",
        "| kart w repozytorium katalogowym | %d |" % kart,
        "| kluczy nazw w bazie zastanej | %d |" % zastanych,
        "| kart z odpowiednikiem w bazie zastanej | %d (%.1f %%) |"
        % (dopasowanych, 100.0 * dopasowanych / max(kart, 1)),
        "| kart bez odpowiednika | %d |" % len(bez_odpowiednika),
        "",
        "## Pokrycie wedle rodzaju katalogowego",
        "",
        "| Grupa | Rodzaj | Kart | Z odpowiednikiem | Bez |",
        "|---|---|---:|---:|---:|",
    ]
    for pozycja in sorted(rodzaje.values(), key=lambda p: (p["grupa"], p["rodzaj"])):
        wiersze.append(
            "| %s | %s | %d | %d | %d |"
            % (
                pozycja["grupa"],
                pozycja["rodzaj"],
                pozycja["kart"],
                pozycja["dopasowanych"],
                pozycja["kart"] - pozycja["dopasowanych"],
            )
        )
    with open(plik, "w", encoding="utf-8") as wyjscie:
        wyjscie.write("\n".join(wiersze) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--katalog", required=True)
    parser.add_argument("--zastana", required=True)
    parser.add_argument("--raport", required=True)
    parser.add_argument("--wykaz", default="")
    argumenty = parser.parse_args()
    rodzaje, bez_odpowiednika, zastanych = porownaj(argumenty.katalog, argumenty.zastana)
    raport(rodzaje, bez_odpowiednika, zastanych, argumenty.raport)
    if argumenty.wykaz:
        with open(argumenty.wykaz, "w", encoding="utf-8") as plik:
            for rekord in bez_odpowiednika:
                plik.write(json.dumps(rekord, ensure_ascii=False) + "\n")
    print(
        "kart %d, z odpowiednikiem %d, bez %d"
        % (
            sum(r["kart"] for r in rodzaje.values()),
            sum(r["dopasowanych"] for r in rodzaje.values()),
            len(bez_odpowiednika),
        )
    )


if __name__ == "__main__":
    main()
