"""Piastun zamiast urzędu — przepisujemy tylko kształty przesądzone ustawą."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import organ_nie_urzad as k  # noqa: E402


def test_urzad_wojewodzki_daje_wojewode():
    assert k.organ("Mazowiecki Urząd Wojewódzki w Warszawie") == "Wojewoda Mazowiecki"
    assert k.organ("Kujawsko-Pomorski Urząd Wojewódzki w Bydgoszczy") == \
        "Wojewoda Kujawsko-Pomorski"


def test_izba_i_stacja_dostaja_piastuna_z_siedziba():
    assert k.organ("Izba Administracji Skarbowej we Wrocławiu") == \
        "Dyrektor Izby Administracji Skarbowej we Wrocławiu"
    assert k.organ("Wojewódzka Stacja Sanitarno-Epidemiologiczna w Łodzi") == \
        "Państwowy Wojewódzki Inspektor Sanitarny w Łodzi"


def test_kolegium_i_sad_zostaja_nietkniete():
    """Tam organem jest sam podmiot kolegialny — nie ma czego przepisywać."""
    assert k.organ("Samorządowe Kolegium Odwoławcze w Kielcach") == ""
    assert k.organ("Naczelny Sąd Administracyjny") == ""
    assert k.organ("organu nie ustalono") == ""


def test_siedziba_po_we_i_bez_siedziby():
    """„we Wrocławiu" i nazwa bez miasta — oba kształty muszą przejść."""
    assert k.organ("Dolnośląski Urząd Wojewódzki we Wrocławiu") == "Wojewoda Dolnośląski"
    assert k.organ("Wojewódzki Inspektorat Weterynarii") == "Wojewódzki Lekarz Weterynarii"
    assert k.organ("Wojewódzki Inspektorat Weterynarii z Siedzibą w Krośnie") == \
        "Wojewódzki Lekarz Weterynarii w Krośnie"
