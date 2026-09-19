"""Mapa Google na karcie instytucji (pkt 110).

Dane usługi niosą wyłącznie pole `mapa` — nazwę z adresem do wyszukania oraz
współrzędne. Adresy Google składa warstwa kliencka: osadzenie (Maps Embed API,
tryb miejsca, z kluczem) i „Wyznacz trasę” (oficjalny adres Map Google, bez klucza).
Klucz czytamy ze zmiennej `GOOGLE_MAPS_EMBED_KEY`, a w jej braku z pliku
`/etc/danaco/mapy-google.env`; brak klucza oznacza kartę bez mapy, bez błędu.
"""

import os
from urllib.parse import urlencode

PLIK_KLUCZA = "/etc/danaco/mapy-google.env"
ZMIENNA_KLUCZA = "GOOGLE_MAPS_EMBED_KEY"
ADRES_OSADZENIA = "https://www.google.com/maps/embed/v1/place"
ADRES_TRASY = "https://www.google.com/maps/dir/"


def pole_mapy(rekord):
    """Pole `mapa` karty: zapytanie (nazwa z adresem), szerokość, długość — albo None."""
    nazwa = (rekord.get("nazwa") or "").strip()
    if not nazwa:
        return None
    miejsce = " ".join(x for x in ((rekord.get("kod_pocztowy") or "").strip(),
                                   (rekord.get("miejscowosc") or "").strip()) if x)
    czesci = [nazwa] + [x for x in ((rekord.get("ulica") or "").strip(), miejsce) if x]
    szerokosc, dlugosc = rekord.get("szerokosc"), rekord.get("dlugosc")
    if not isinstance(szerokosc, (int, float)) or not isinstance(dlugosc, (int, float)):
        szerokosc = dlugosc = None
    if len(czesci) == 1 and szerokosc is None:
        return None
    return {"zapytanie": ", ".join(czesci), "szerokosc": szerokosc, "dlugosc": dlugosc}


def klucz_osadzenia(plik=None):
    """Klucz Maps Embed API ze zmiennej środowiska albo z pliku; None, gdy brak."""
    klucz = (os.environ.get(ZMIENNA_KLUCZA) or "").strip()
    if klucz:
        return klucz
    sciezka = plik or os.environ.get("DANACO_MAPY_GOOGLE_ENV") or PLIK_KLUCZA
    try:
        with open(sciezka, encoding="utf-8") as f:
            wiersze = f.read().splitlines()
    except OSError:
        return None
    for surowy in wiersze:
        wiersz = surowy.strip()
        if wiersz.startswith("export "):
            wiersz = wiersz[len("export "):].strip()
        nazwa, znak, wartosc = wiersz.partition("=")
        if znak and nazwa.strip() == ZMIENNA_KLUCZA:
            wartosc = wartosc.strip().strip("'\"")
            return wartosc or None
    return None


def adres_osadzenia(mapa, klucz):
    """Adres ramki Maps Embed API w trybie miejsca; None bez klucza albo bez pola mapy."""
    if not klucz or not mapa:
        return None
    parametry = {"key": klucz, "q": mapa["zapytanie"], "language": "pl"}
    if mapa.get("szerokosc") is not None:
        parametry["center"] = "%.6f,%.6f" % (mapa["szerokosc"], mapa["dlugosc"])
        parametry["zoom"] = "17"
    return ADRES_OSADZENIA + "?" + urlencode(parametry)


def adres_trasy(mapa):
    """Oficjalny adres „Wyznacz trasę” Map Google (bez klucza); None bez pola mapy."""
    if not mapa:
        return None
    return ADRES_TRASY + "?" + urlencode({"api": "1", "destination": mapa["zapytanie"]})
