"""Odczyt źródła prawdy: karty z drzewa gałęzi i tabele pomocnicze.

`wczytaj(korzen, tabela)` zwraca wiersze danej tabeli w postaci słowników.
Tabela `karty` i jej dzieci powstają z plików `instytucje.jsonl` gałęzi,
`katalog` — z `katalog.json`, pozostałe — z plików `_tabele/`.
"""

import json
import os

import kodek

from uklad import DZIECI_KARTY, KATALOG, KATALOG_KARTY


def wczytaj_katalog_json(korzen):
    with open(os.path.join(korzen, "katalog.json"), encoding="utf-8") as plik:
        return json.load(plik)


def czytaj_karty(korzen):
    """Wczytuje pełne obiekty kart z plików gałęzi (pomija odesłania)."""
    dane = wczytaj_katalog_json(korzen)
    for galaz in dane["galezie"]:
        plik = os.path.join(korzen, galaz["sciezka"], "instytucje.jsonl")
        if not os.path.exists(plik):
            continue
        with open(plik, encoding="utf-8") as strumien:
            for wiersz in strumien:
                wiersz = wiersz.strip()
                if not wiersz:
                    continue
                obiekt = kodek.wczytaj_wiersz(wiersz)
                if "karta" in obiekt:
                    yield obiekt


def wczytaj(korzen, tabela):
    """Zwraca listę wierszy (słowników) danej tabeli ze źródła prawdy."""
    if tabela == KATALOG:
        return [
            {k: v for k, v in galaz.items() if k != "sciezka"}
            for galaz in wczytaj_katalog_json(korzen)["galezie"]
        ]
    dzieci_nazwy = {t for t, _ in DZIECI_KARTY}
    if tabela == "karty":
        return [obiekt["karta"] for obiekt in czytaj_karty(korzen)]
    if tabela == KATALOG_KARTY[0]:
        wynik = []
        for obiekt in czytaj_karty(korzen):
            wynik.extend(obiekt.get("galezie", []))
        return wynik
    if tabela in dzieci_nazwy:
        wynik = []
        for obiekt in czytaj_karty(korzen):
            wynik.extend(obiekt.get(tabela, []))
        return wynik
    # Tabela pomocnicza.
    plik = os.path.join(korzen, "_tabele", tabela + ".jsonl")
    if not os.path.exists(plik):
        return []
    wynik = []
    with open(plik, encoding="utf-8") as strumien:
        for wiersz in strumien:
            wiersz = wiersz.strip()
            if wiersz:
                wynik.append(kodek.wczytaj_wiersz(wiersz))
    return wynik
