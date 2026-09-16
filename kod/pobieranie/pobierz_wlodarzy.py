"""Pobranie organów wykonawczych gmin z wyników wyborów samorządowych 2024.

Państwowa Komisja Wyborcza udostępnia zestawienie osób wybranych na wójtów,
burmistrzów i prezydentów miast — jeden wiersz na gminę, z kodem TERYT gminy
i nazwą wybieranego organu. Zestawienie obejmuje obie tury, jest urzędowe
i pobiera się je jednym plikiem, bez odpytywania stron gmin.

Program zapisuje wynik w postaci JSON: rekord na gminę, kluczowany kodem TERYT
i opisany nazwą gminy wraz z powiatem i województwem, żeby korekta mogła dopiąć
osobę do karty także wtedy, gdy numeracja kart się zmieni.
"""

import argparse
import csv
import io
import json
import re
import urllib.request
import zipfile

ZRODLO = (
    "https://samorzad2024.pkw.gov.pl/samorzad2024/data/csv/"
    "wybrani_wojt_burmistrz_prezydent_csv.zip"
)
NAGLOWKI = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) danaco-lex-instytucje/1.0",
    "Accept": "application/zip,*/*",
}
KADENCJA = "2024"

# Pierwszy wyraz nazwy wybieranego organu rozstrzyga funkcję. Nazwy pełne bywają
# różne („Burmistrz Miasta i Gminy Sanniki”, „Prezydent m. st. Warszawy”),
# ale pierwszy wyraz jest w zestawieniu PKW zawsze jednym z trzech.
FUNKCJE = {
    "Wójt": ("Wójt", "wojt"),
    "Burmistrz": ("Burmistrz", "burmistrz"),
    "Prezydent": ("Prezydent Miasta", "prezydent miasta"),
}


def pobierz_zrodlo(adres=ZRODLO):
    """Pobiera archiwum PKW i zwraca zawartość arkusza jako tekst."""
    zadanie = urllib.request.Request(adres, headers=NAGLOWKI)
    with urllib.request.urlopen(zadanie, timeout=120) as odpowiedz:
        dane = odpowiedz.read()
    with zipfile.ZipFile(io.BytesIO(dane)) as archiwum:
        nazwa = next(n for n in archiwum.namelist() if n.lower().endswith(".csv"))
        return archiwum.read(nazwa).decode("utf-8-sig")


def _wielka_litera(wyraz):
    """Sprowadza wyraz pisany wersalikami do zapisu nazwiska."""
    return "-".join(
        "'".join(c[:1].upper() + c[1:].lower() for c in czlon.split("'"))
        for czlon in wyraz.split("-")
    )


def rozdziel_osobe(zapis):
    """Rozdziela zapis PKW „NAZWISKO Imię Imię” na nazwisko i imię."""
    czlony = zapis.split()
    nazwisko = [c for c in czlony if c == c.upper() and any(z.isalpha() for z in c)]
    imiona = czlony[len(nazwisko):]
    if not nazwisko or not imiona:
        return None, None
    return " ".join(_wielka_litera(c) for c in nazwisko), _wielka_litera(imiona[0])


def czytaj(tekst):
    """Zwraca wykaz rekordów gmin odczytanych z arkusza PKW."""
    wynik = []
    for wiersz in csv.DictReader(io.StringIO(tekst), delimiter=";"):
        zapis = (wiersz.get("Wybrany kandydat") or "").strip()
        organ = (wiersz.get("Wybierany organ") or "").strip()
        teryt = (wiersz.get("TERYT Gminy") or "").strip()
        if not zapis or not organ or not teryt:
            # Gmina bez rozstrzygnięcia — jedyny kandydat nie uzyskał wyboru.
            continue
        funkcja = FUNKCJE.get(organ.split()[0])
        nazwisko, imie = rozdziel_osobe(zapis)
        if funkcja is None or not nazwisko:
            continue
        gmina = (wiersz.get("Gmina") or "").strip()
        wynik.append(
            {
                "teryt": teryt,
                "wojewodztwo": (wiersz.get("Województwo") or "").strip(),
                "powiat": (wiersz.get("Powiat") or "").strip(),
                "gmina": re.sub(r"^(m\.|gm\.)\s*", "", gmina),
                "typ_gminy": "miejska" if gmina.startswith("m.") else "wiejska",
                "organ_pelny": organ,
                "funkcja": funkcja[0],
                "funkcja_norm": funkcja[1],
                "imie": imie,
                "nazwisko": nazwisko,
                "od_kiedy": KADENCJA,
                "zrodlo_url": ZRODLO,
            }
        )
    return wynik


def main():
    rozbior = argparse.ArgumentParser(description=__doc__)
    rozbior.add_argument("--arkusz", help="gotowy plik CSV zamiast pobrania")
    rozbior.add_argument("--wyjscie", required=True, help="plik JSON do zapisania")
    opcje = rozbior.parse_args()

    if opcje.arkusz:
        with open(opcje.arkusz, encoding="utf-8-sig") as plik:
            tekst = plik.read()
    else:
        tekst = pobierz_zrodlo()

    rekordy = czytaj(tekst)
    with open(opcje.wyjscie, "w", encoding="utf-8") as plik:
        json.dump(
            {"zrodlo_url": ZRODLO, "kadencja": KADENCJA, "gminy": rekordy},
            plik,
            ensure_ascii=False,
            indent=1,
            sort_keys=True,
        )
    print(f"{len(rekordy)} gmin zapisano do {opcje.wyjscie}")


if __name__ == "__main__":
    main()
