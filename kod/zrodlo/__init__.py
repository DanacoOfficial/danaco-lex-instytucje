"""Źródło prawdy Danaco LEX — instytucje (pkt 89, 90, 96).

Jedyne źródło prawdy to wersjonowane pliki danych ułożone wedle drzewa
katalogowego. Baza produkcyjna, podgląd i obie usługi są wyłącznie pochodną
budowaną z tych plików (WYMAGANIA-STALE.md 2.1). Ten pakiet daje interfejs K4:

    wczytaj(tabela)                        -> list[dict]
    zbuduj_baze(cel, rewizja=None)         -> Path
    zastosuj_zestaw(sciezka, kto, powod)   -> rewizja
    odcisk(tabela)                         -> str

Wszystkie działają na katalogu źródła prawdy. Katalog bierze się z ustawień
(`kod.ustawienia.ZRODLO_PRAWDY`, część 2: `dane/zrodlo-prawdy` w katalogu danych,
zmienna `DANACO_INSTYTUCJE_DANE`). Ścieżek nie wpisujemy na sztywno (K4).
"""

import importlib

from kod.zrodlo.odcisk import odcisk as _odcisk
from kod.zrodlo.odcisk import odcisk_tabeli, odcisk_wierszy
from kod.zrodlo.wczytaj import wczytaj as _wczytaj

__all__ = [
    "korzen", "wczytaj", "zbuduj_baze", "zastosuj_zestaw", "odcisk",
    "wypisz", "odcisk_tabeli", "odcisk_wierszy",
]

# Podmoduły z własnym wywołaniem (`python3 -m kod.zrodlo.buduj`, `.zestaw`,
# `.wypis_zrodla`) wczytujemy dopiero przy użyciu. Wczytane tu z góry byłyby już
# w `sys.modules`, zanim runpy wykona je jako `__main__` — moduł biegłby dwa razy,
# z ostrzeżeniem runpy (układ pakietowy, pkt 66). `wczytaj` i `odcisk` zostają
# wczytane z góry: nie mają wywołania, a ich nazwy są zarazem nazwami funkcji
# poniżej, które muszą przesłonić podmoduł.
_LENIWE = {"wypisz": "kod.zrodlo.wypis_zrodla"}


def __getattr__(nazwa):
    modul = _LENIWE.get(nazwa)
    if modul is None:
        raise AttributeError("module 'kod.zrodlo' has no attribute %r" % nazwa)
    return getattr(importlib.import_module(modul), nazwa)


def korzen():
    """Katalog źródła prawdy z ustawień (K4).

    Ustawienia czytane przy każdym wywołaniu — próby i drugi serwer przestawiają je
    zmienną środowiska i przeładowaniem modułu ustawień.
    """
    return str(importlib.import_module("kod.ustawienia").ZRODLO_PRAWDY)


def wczytaj(tabela):
    return _wczytaj(korzen(), tabela)


def zbuduj_baze(cel, rewizja=None):
    return importlib.import_module("kod.zrodlo.buduj").zbuduj_baze(korzen(), cel, rewizja)


def zastosuj_zestaw(sciezka_zestawu, zatwierdzajacy, powod):
    modul = importlib.import_module("kod.zrodlo.zestaw")
    rewizja, _ = modul.zastosuj_zestaw(korzen(), sciezka_zestawu, zatwierdzajacy, powod)
    return rewizja


def odcisk(tabela):
    return _odcisk(korzen(), tabela)
