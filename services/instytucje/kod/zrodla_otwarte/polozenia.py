"""Położenia katalogów — jedno miejsce zamiast ścieżek wpisanych na sztywno.

Kolejność ustalania (pierwsze, które da wynik): zmienna środowiskowa,
`kod/ustawienia.py` (część 2, gdy już istnieje), wartość domyślna liczona
od korzenia repozytorium. Dzięki temu bieg działa dziś, a po scaleniu części 2
sam podłączy się pod jej ustawienia bez zmiany kodu (kontrakt K4).
"""

import importlib
import os
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]


def _z_ustawien(nazwa):
    """Zwraca atrybut z `kod/ustawienia.py`, gdy moduł istnieje; inaczej None.

    Moduł czytany przy każdym wywołaniu (`importlib.import_module`), żeby próby
    przestawiające `kod.ustawienia` widziały bieżące położenia.
    """
    try:
        ustawienia = importlib.import_module("kod.ustawienia")
    except ImportError:
        return None
    wartosc = getattr(ustawienia, nazwa, None)
    return Path(wartosc) if wartosc is not None else None


def _polozenie(nazwa_zmiennej, atrybut, domyslne):
    z_srodowiska = os.environ.get(nazwa_zmiennej)
    if z_srodowiska:
        return Path(z_srodowiska)
    z_ustawien = _z_ustawien(atrybut)
    if z_ustawien is not None:
        return z_ustawien
    return KORZEN / domyslne


def robocze():
    """Warstwa robocza — tu powstaje wydanie; następca katalogu `wytwor/`."""
    return _polozenie("DANACO_INSTYTUCJE_KANDYDAT", "KATALOG_KANDYDATA", "kandydat")


def katalog_danych():
    """Repozytorium danych (`dane/`), poza gitem kodu."""
    return _polozenie("DANACO_INSTYTUCJE_DANE", "KATALOG_DANYCH", "dane")


def katalog_pobran():
    """Pobrania surowe — materiał roboczy biegu w `kandydat/pobrania`.

    Zapas na `kandydat/pobrania` zdjęty: katalog był pozostałością układu sprzed
    podziału kod/dane i stał się jedyną obowiązującą ścieżką, bo `dane/pobrania`
    nie powstaje (pobrania nie idą do repozytorium danych — Operator 19.09.2026).
    """
    z_srodowiska = os.environ.get("DANACO_INSTYTUCJE_POBRANIA")
    if z_srodowiska:
        return Path(z_srodowiska)
    z_ustawien = _z_ustawien("KATALOG_POBRAN")
    if z_ustawien is not None:
        return z_ustawien
    return KORZEN / "kandydat" / "pobrania"


def zrodlo_prawdy():
    """Źródło prawdy (`dane/zrodlo-prawdy`, część 4)."""
    return _polozenie("DANACO_INSTYTUCJE_ZRODLO_PRAWDY", "ZRODLO_PRAWDY",
                      "dane/zrodlo-prawdy")


def katalog_projektu():
    """Główny katalog projektu. W czasie orkiestracji pracujemy w worktree

    `<projekt>/.galezie/czesc-N`, a wytwory danych idą do `.dane-robocze`
    głównego katalogu projektu (kontrakt K2 pkt 4), nie do worktree.
    """
    if KORZEN.parent.name == ".galezie":
        return KORZEN.parents[1]
    return KORZEN


def dane_robocze_czesci():
    """Katalog wytworów pobierania, poza gitem kodu (kontrakt K2 pkt 4).

    Dawniej `.dane-kandydat/czesc-3` — katalog orkiestracji planu naprawczego,
    sprzątnięty po jej zakończeniu. Wytwory idą do warstwy roboczej `kandydat/`,
    która ma w układzie stałe miejsce (pkt 104).
    """
    z_srodowiska = os.environ.get("DANACO_INSTYTUCJE_DANE_ROBOCZE_CZ3")
    if z_srodowiska:
        return Path(z_srodowiska)
    return katalog_projektu() / "kandydat" / "pobieranie"
