# -*- coding: utf-8 -*-
"""Biała lista pól wydawanych użytkownikowi oraz identyfikatory publiczne.

Dwie zasady Operatora (19.09.2026) spotykają się tutaj, tuż przed wyjściem
odpowiedzi z usługi:

* **Biała lista pól (pkt 54).** Na produkcji użytkownik widzi wyłącznie pola
  użytkowe. Nie widzi pól wewnętrznych (`nazwa_norm`, `id_zastany`, `tekst`…)
  ani **żadnych opisów pochodzenia danych i tekstów licencyjnych**
  (`zrodla`, `zrodlo_polozenia`, `zrodlo_url`, `telefon_zrodlowy`). Znak wydawcy
  zostaje. Jedyny wyjątek od zakazu pochodzenia: pole domeny źródła dla stopki.
* **Stopka źródła (pkt 102).** Usługa wydaje jedno pole `zrodlo_domena` —
  domenę **źródła instytucjonalnego** danych kontaktowych karty (strona
  instytucji albo oficjalny rejestr), nigdy serwisu pośredniczącego. Dopóki
  bieg (część 3) nie zapisze źródła instytucjonalnego przy wartościach, pole
  jest puste — stopka staje się obowiązkowa od pierwszej aktualizacji
  (27.12.2026), a zgadywanie domeny z pośrednika byłoby wprost zakazane.
* **Identyfikatory niekolejne (pkt 58).** Każdy identyfikator karty wychodzący
  z usługi jest zamieniany na publiczny (`identyfikatory.publiczny`), żeby
  skrypt nie przeszedł kolejnych numerów.
"""

import contextlib
from urllib.parse import urlsplit

import identyfikatory

# Pola skrócone wydawane w wyniku wyszukiwania i w podpowiedziach. Zbiór
# zamknięty — nowe pole techniczne nie wycieknie, bo nie ma go na liście.
POLA_WYNIKU = frozenset({
    "id", "nazwa", "nazwa_skrocona", "grupa", "podgrupa", "rodzaj",
    "ulica", "kod_pocztowy", "miejscowosc", "wojewodztwo", "powiat", "gmina",
    "telefon", "faks", "email", "www", "epuap", "edoreczenia",
    "nip", "regon", "teryt_siedziby",
    "szerokosc", "dlugosc", "dokladnosc_polozenia", "odleglosc_km",
})

# Pola skalarne pełnej karty. Struktury zagnieżdżone (komórki, osoby,
# właściwość, podstawy prawne, ścieżka odwoławcza, powiązania, rachunki) oraz
# znak wydawcy przechodzą osobno, poniżej.
POLA_KARTY = POLA_WYNIKU | frozenset({
    "rachunki", "uwagi", "potwierdzono",
})

# Znak wydawcy — wymaganie stałe, zostaje na karcie mimo zakazu pochodzenia.
POLA_WYDAWCY = frozenset({"wydawca", "prawa", "witryna", "produkt", "stan_na"})

# Struktury zagnieżdżone pełnej karty — przepuszczane w całości, z zamianą
# identyfikatorów wewnątrz nich.
STRUKTURY_KARTY = (
    "komorki", "osoby", "kierownictwo", "wlasciwosc", "podstawy_prawne",
    "sciezka_odwolawcza", "powiazania", "jednostki_podlegle",
    "jednostka_nadrzedna", "rachunki_wykaz",
)

# Klucze niosące identyfikator karty — zamieniane na publiczny przy wyjściu
# i odczytywane jako publiczne przy wejściu.
KLUCZE_ID = ("id", "cel_id", "organ_id", "jednostka_nadrzedna_id",
             "jednostka_odwolawcza_id", "komorka_odwolawcza_id")


def domena(url):
    """Sama domena z adresu — bez schematu, ścieżki i „www."."""
    if not url:
        return ""
    adres = str(url).strip()
    if "//" not in adres:
        adres = "//" + adres
    host = (urlsplit(adres).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _publiczny(wartosc):
    if wartosc is None:
        return None
    with contextlib.suppress(ValueError, TypeError):
        return identyfikatory.publiczny(int(wartosc))
    return None


def _zewnetrznie(obiekt):
    """Zamienia identyfikatory na publiczne w słowniku albo liście — w miejscu."""
    if isinstance(obiekt, dict):
        for klucz, wartosc in list(obiekt.items()):
            if klucz in KLUCZE_ID and isinstance(wartosc, int):
                obiekt[klucz] = _publiczny(wartosc)
            else:
                _zewnetrznie(wartosc)
    elif isinstance(obiekt, list):
        for element in obiekt:
            _zewnetrznie(element)
    return obiekt


def wynik(wiersz):
    """Wiersz wyniku wyszukiwania oczyszczony do białej listy, z publicznym id."""
    oczyszczony = {k: w for k, w in wiersz.items() if k in POLA_WYNIKU}
    if "id" in oczyszczony:
        oczyszczony["id"] = _publiczny(oczyszczony["id"])
    return oczyszczony


def wyniki(wiersze):
    return [wynik(w) for w in wiersze]


def karta(rekord):
    """Pełna karta oczyszczona do białej listy, ze stopką źródła i publicznymi id.

    Znak wydawcy i struktury zagnieżdżone przechodzą; pola wewnętrzne i opisy
    pochodzenia (poza domeną stopki) są odcięte.
    """
    wydawane = {k: w for k, w in rekord.items() if k in POLA_KARTY or k in POLA_WYDAWCY}
    for nazwa in STRUKTURY_KARTY:
        if nazwa in rekord:
            wydawane[nazwa] = rekord[nazwa]
    # Stopka źródła: domena źródła instytucjonalnego, gdy bieg ją zapisał.
    # `zrodlo_url` to dziś serwis pośredniczący — nie wolno go pokazać (pkt 102).
    wydawane["zrodlo_domena"] = domena(rekord.get("zrodlo_domena"))
    return _zewnetrznie(wydawane)


def eksport(wiersze):
    """Wiersze wykazu do CSV: białą listą, z publicznym id i kolumną `zrodlo`.

    Kolumna `zrodlo` ma tę samą ochronę co stopka karty (pkt 50, 102): niesie
    domenę źródła instytucjonalnego, a nie serwis pośredniczący; dopóki bieg jej
    nie zapisze, jest pusta.
    """
    oczyszczone = []
    for wiersz in wiersze:
        wpis = {k: w for k, w in wiersz.items() if k in POLA_WYNIKU}
        if "id" in wpis:
            wpis["id"] = _publiczny(wpis["id"])
        wpis["zrodlo"] = domena(wiersz.get("zrodlo_domena"))
        oczyszczone.append(wpis)
    return oczyszczone


def wewnetrzny_id(publiczny_id):
    """Numer wewnętrzny z identyfikatora publicznego; `ValueError` przy złym wpisie."""
    return identyfikatory.wewnetrzny(publiczny_id)
