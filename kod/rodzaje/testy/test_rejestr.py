"""Testy rejestru rodzajów — jedno źródło atrybutów rodzaju.

Ścieżki do `kod/rodzaje`, `kod/korekty` i `kod/szukaj` daje `pythonpath`
w `[tool.pytest.ini_options]` (pkt 66) — bez wstawek do `sys.path`.
"""

from kod.korekty import identyfikatory
from kod.rodzaje import rejestr
from kod.korekty import taksonomia


def test_grupa_zwraca_worek_dla_rodzaju_bez_przypisania():
    assert rejestr.grupa("Nadleśnictwa") == "Środowisko i gospodarka przestrzenna"
    assert rejestr.grupa("rodzaj-którego-nie-ma") == rejestr.WOREK


def test_typ_kpp_tylko_dla_rodzajow_z_wykazu():
    assert rejestr.typ_kpp("Urzędy gmin") == "urzędy miast i gmin"
    assert rejestr.typ_kpp("Sądy rejonowe") is None


def test_mapa_zastanych_wczytuje_sie_z_pliku_konfiguracyjnego():
    mapa = rejestr.mapa_zastanych()
    assert mapa, "mapa rodzajów zastanych jest pusta"
    # Kod gałęzi dla rodzaju z drzewa i pusty dla rodzaju spoza drzewa.
    assert rejestr.tree("kancelaria_komornicza") == "rk_7"
    assert rejestr.tree("sad") == ""


def test_grupy_maja_niepuste_nazwy():
    for rodzaj, grupa in rejestr.GRUPA.items():
        assert rodzaj and grupa, "puste przypisanie rodzaj → grupa"


def test_taksonomia_i_identyfikatory_czytaja_z_rejestru():
    """Konsolidacja (pkt 74): moduły korekt nie trzymają własnych kopii."""
    assert taksonomia.PRZYPISANIE is rejestr.GRUPA
    assert taksonomia.WOREK == rejestr.WOREK
    assert identyfikatory.RODZAJ_NA_TYP is rejestr.TYP_KPP
