"""Położenia katalogów — jedno miejsce zamiast ścieżek wpisanych na sztywno.

Kolejność ustalania (pierwsze, które da wynik): zmienna środowiskowa,
`kod/ustawienia.py` (część 2, gdy już istnieje), wartość domyślna liczona
od korzenia repozytorium. Dzięki temu bieg działa dziś, a po scaleniu części 2
sam podłączy się pod jej ustawienia bez zmiany kodu (kontrakt K4).
"""

import os
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]


def _z_ustawien(nazwa):
    """Zwraca atrybut z `kod/ustawienia.py`, gdy moduł istnieje; inaczej None.

    `kod/ustawienia.py` powstaje w części 2. Repozytorium nie jest pakietem,
    więc szukamy modułu `ustawienia` z katalogiem `kod/` na ścieżce.
    """
    katalog_kod = str(KORZEN / "kod")
    if katalog_kod not in sys.path:
        sys.path.insert(0, katalog_kod)
    try:
        import importlib

        ustawienia = importlib.import_module("ustawienia")
    except Exception:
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
    return _polozenie("DANACO_INSTYTUCJE_ROBOCZE", "ROBOCZE", "robocze")


def katalog_danych():
    """Repozytorium danych (`dane/`), poza gitem kodu."""
    return _polozenie("DANACO_INSTYTUCJE_DANE", "KATALOG_DANYCH", "dane")


def katalog_pobran():
    """Pobrania surowe. Dopóki `dane/pobrania` nie istnieje — `robocza/zrodla`."""
    z_srodowiska = os.environ.get("DANACO_INSTYTUCJE_POBRANIA")
    if z_srodowiska:
        return Path(z_srodowiska)
    z_ustawien = _z_ustawien("KATALOG_POBRAN")
    if z_ustawien is not None:
        return z_ustawien
    dane = katalog_danych() / "pobrania"
    return dane if dane.exists() else KORZEN / "robocza" / "zrodla"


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
    """Katalog wytworów tej części, poza gitem kodu (kontrakt K2 pkt 4)."""
    z_srodowiska = os.environ.get("DANACO_INSTYTUCJE_DANE_ROBOCZE_CZ3")
    if z_srodowiska:
        return Path(z_srodowiska)
    return katalog_projektu() / ".dane-robocze" / "czesc-3"
