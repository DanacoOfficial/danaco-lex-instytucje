"""Oczyszczenie pobranego materiału z odnośników i znaków obcego wydawcy.

Materiał źródłowy idzie do repozytorium, więc nie może nieść cudzych adresów
ani cudzych not — tak samo jak baza. Program zdejmuje je z pobranych kart,
zostawiając treść, z której baza powstaje.
"""

import argparse
import glob
import json
import os
import re

NOTA = re.compile(r"\n*\s*Copyright\s*©[^\n]*\n?", re.I)
LICZNIK = re.compile(r"\(function\(i,s,o,g,r,a,m\).*", re.S)
SKRYPT = re.compile(r"(?:\$\(document\)\.ready|ga\('create'|GoogleAnalyticsObject).*", re.S)
WYDAWCA = re.compile(r"(?i)wolters\s*kluwer[^\n]*\n?")
NAWIGACJA = re.compile(r"^\s*powrót do listy instytucji\s*\n?", re.I)
ADRES_SIECIOWY = re.compile(r"https?:?//+\S*|\bwww\.[^\s,;\"]+", re.I)


def oczysc_tekst(tekst):
    czysty = LICZNIK.sub("", tekst or "")
    czysty = SKRYPT.sub("", czysty)
    czysty = NOTA.sub("\n", czysty)
    czysty = WYDAWCA.sub("", czysty)
    czysty = NAWIGACJA.sub("", czysty)
    czysty = ADRES_SIECIOWY.sub("", czysty)
    return re.sub(r"\n{3,}", "\n\n", czysty).strip()


def opis_zrodla(adres):
    """Słowny opis pochodzenia zamiast odnośnika."""
    niski = (adres or "").lower()
    if "pkw.gov.pl" in niski or "wybory.gov.pl" in niski:
        return "wykaz Państwowej Komisji Wyborczej"
    if "dane.gov.pl" in niski:
        return "zbiór otwarty administracji publicznej"
    if "stat.gov.pl" in niski or "teryt" in niski:
        return "wykaz TERYT"
    if "lex.pl" in niski:
        return "wykaz instytucji publicznych"
    if niski.startswith("http"):
        return "strona własna jednostki"
    return adres or ""


def oczysc_rekord(rekord):
    """Zdejmuje odnośniki i noty; adres strony jednostki zostaje — to jej dana."""
    zmieniony = False
    if rekord.get("tekst"):
        czysty = oczysc_tekst(rekord["tekst"])
        if czysty != rekord["tekst"]:
            rekord["tekst"] = czysty
            zmieniony = True
    if isinstance(rekord.get("zrodlo_url"), str) and rekord["zrodlo_url"].startswith("http"):
        rekord["zrodlo_url"] = opis_zrodla(rekord["zrodlo_url"])
        zmieniony = True
    for osoba in rekord.get("osoby") or []:
        if isinstance(osoba.get("zrodlo_url"), str) and osoba["zrodlo_url"].startswith("http"):
            osoba["zrodlo_url"] = opis_zrodla(osoba["zrodlo_url"])
            zmieniony = True
    if isinstance(rekord.get("www"), str) and rekord["www"].startswith("http") and "osoby" in rekord:
        # W wykazie kierownictwa adres strony służył wyłącznie do odczytu,
        # nie jest daną jednostki — na karcie stoi własne pole `www`.
        rekord["www"] = ""
        zmieniony = True
    for komorka in rekord.get("komorki") or []:
        if komorka.get("tekst"):
            czysty = oczysc_tekst(komorka["tekst"])
            if czysty != komorka["tekst"]:
                komorka["tekst"] = czysty
                zmieniony = True
    return zmieniony


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zrodla", required=True, help="katalog pobrania")
    argumenty = parser.parse_args()

    plikow = 0
    rekordow = 0
    for sciezka in sorted(glob.glob(os.path.join(argumenty.zrodla, "*.json"))):
        with open(sciezka, encoding="utf-8") as plik:
            try:
                dane = json.load(plik)
            except ValueError:
                continue
        if isinstance(dane, dict):
            dane = [dane]
        if not isinstance(dane, list):
            continue
        zmian = sum(1 for rekord in dane if isinstance(rekord, dict) and oczysc_rekord(rekord))
        if zmian:
            with open(sciezka, "w", encoding="utf-8") as plik:
                json.dump(dane, plik, ensure_ascii=False)
            plikow += 1
            rekordow += zmian

    for sciezka in sorted(glob.glob(os.path.join(argumenty.zrodla, "*.jsonl"))):
        with open(sciezka, encoding="utf-8") as plik:
            wiersze = plik.readlines()
        wyjscie = []
        zmian = 0
        for wiersz in wiersze:
            rekord = json.loads(wiersz)
            if oczysc_rekord(rekord):
                zmian += 1
            wyjscie.append(json.dumps(rekord, ensure_ascii=False) + "\n")
        if zmian:
            with open(sciezka, "w", encoding="utf-8") as plik:
                plik.writelines(wyjscie)
            plikow += 1
            rekordow += zmian
    print(json.dumps({"plików": plikow, "rekordów": rekordow}, ensure_ascii=False))


if __name__ == "__main__":
    main()
