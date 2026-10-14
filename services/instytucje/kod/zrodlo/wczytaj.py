"""Odczyt źródła prawdy: karty z drzewa gałęzi, warstwa zastana i tabele pomocnicze.

`wczytaj(korzen, tabela)` zwraca wiersze danej tabeli w postaci słowników.
Karta, jej dzieci (w tym droga odwoławcza) i jej warstwa zastana powstają z plików
`instytucje.jsonl` gałęzi; `katalog` — z `katalog.json`; wiersze warstwy zastanej
bez karty — z `_tabele/zastana_bez_karty.jsonl`; pozostałe — z plików `_tabele/`.
"""

import json
import os

from kod.zrodlo import kodek

from kod.zrodlo.uklad import (
    DZIECI_KARTY, KATALOG, KATALOG_KARTY, WLASCIWOSC_RZECZOWA, ZASTANA_BEZ_KARTY,
    ZASTANA_KORZENIE, ZASTANA_OSOBY, ZASTANA_TABELE,
)

DZIECI_NAZWY = {t for t, _ in DZIECI_KARTY}


def wczytaj_katalog_json(korzen):
    with open(os.path.join(korzen, "katalog.json"), encoding="utf-8") as plik:
        return json.load(plik)


def czytaj_karty(korzen):
    """Wczytuje pełne obiekty kart z plików gałęzi (pomija odesłania).

    Czyta także gałęzie zastępcze kart bez gałęzi głównej (`_bez_galezi/`) —
    żaden pełny obiekt karty nie ginie przy odczycie (pkt 89).
    """
    dane = wczytaj_katalog_json(korzen)
    for galaz in dane["galezie"]:
        plik = os.path.join(korzen, galaz["sciezka"], "instytucje.jsonl")
        if not os.path.exists(plik):
            continue
        with open(plik, encoding="utf-8") as strumien:
            for wiersz_surowy in strumien:
                wiersz = wiersz_surowy.strip()
                if not wiersz:
                    continue
                obiekt = kodek.wczytaj_wiersz(wiersz)
                if "karta" in obiekt:
                    yield obiekt


def czytaj_zastane_bez_karty(korzen):
    """Wiersze warstwy zastanej bez karty: {tabela: [wiersze]}."""
    wynik: dict = {}
    plik = os.path.join(korzen, "_tabele", ZASTANA_BEZ_KARTY + ".jsonl")
    if not os.path.exists(plik):
        return wynik
    with open(plik, encoding="utf-8") as strumien:
        for wiersz_surowy in strumien:
            wiersz = wiersz_surowy.strip()
            if not wiersz:
                continue
            linia = kodek.wczytaj_wiersz(wiersz)
            wynik.setdefault(linia["tabela"], []).append(linia["wiersz"])
    return wynik


def _z_pliku(korzen, tabela):
    plik = os.path.join(korzen, "_tabele", tabela + ".jsonl")
    if not os.path.exists(plik):
        return []
    wynik = []
    with open(plik, encoding="utf-8") as strumien:
        for wiersz_surowy in strumien:
            wiersz = wiersz_surowy.strip()
            if wiersz:
                wynik.append(kodek.wczytaj_wiersz(wiersz))
    return wynik


def _zastana_z_kart(korzen, tabela):
    """Wiersze płaskiej tabeli warstwy zastanej złożone z bloków instytucji."""
    wynik = []
    for obiekt in czytaj_karty(korzen):
        blok = obiekt.get("zastana")
        if not blok:
            continue
        if tabela in ZASTANA_KORZENIE:
            if blok.get("tabela") == tabela:
                wynik.append(blok["wiersz"])
        elif tabela == ZASTANA_OSOBY:
            wynik.extend(blok.get(ZASTANA_OSOBY, []))
        else:
            wynik.extend(blok.get(tabela, []))
    return wynik


def wczytaj(korzen, tabela):
    """Zwraca listę wierszy (słowników) danej tabeli ze źródła prawdy."""
    if tabela == KATALOG:
        return [
            {k: v for k, v in galaz.items() if k not in ("sciezka", "bez_galezi_glowna", "bez_galezi_glownej")}
            for galaz in wczytaj_katalog_json(korzen)["galezie"]
            if not galaz.get("bez_galezi_glownej")
        ]
    if tabela == "karty":
        return [obiekt["karta"] for obiekt in czytaj_karty(korzen)]
    if tabela == KATALOG_KARTY[0]:
        wynik = []
        for obiekt in czytaj_karty(korzen):
            wynik.extend(obiekt.get("galezie", []))
        return wynik
    if tabela == WLASCIWOSC_RZECZOWA:
        wynik = []
        for obiekt in czytaj_karty(korzen):
            wynik.extend(obiekt.get(WLASCIWOSC_RZECZOWA, []))
        return wynik
    if tabela in DZIECI_NAZWY:
        wynik = []
        for obiekt in czytaj_karty(korzen):
            wynik.extend(obiekt.get(tabela, []))
        return wynik
    if tabela in ZASTANA_TABELE:
        wynik = _zastana_z_kart(korzen, tabela)
        wynik.extend(czytaj_zastane_bez_karty(korzen).get(tabela, []))
        return wynik
    return _z_pliku(korzen, tabela)
