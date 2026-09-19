"""Testy rejestru rodzajów — jedno źródło atrybutów rodzaju."""

import os
import sys

import rejestr

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))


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
    sys.path.insert(0, os.path.join(KORZEN, "kod", "korekty"))
    sys.path.insert(0, os.path.join(KORZEN, "kod", "szukaj"))
    import identyfikatory
    import taksonomia

    assert taksonomia.PRZYPISANIE is rejestr.GRUPA
    assert taksonomia.WOREK == rejestr.WOREK
    assert identyfikatory.RODZAJ_NA_TYP is rejestr.TYP_KPP
