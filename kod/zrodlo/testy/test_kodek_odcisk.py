"""Testy kodeka JSON i odcisku treści."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import kodek
from odcisk import odcisk_wierszy


def test_kodek_odwraca_bajty():
    wiersz = {"a": 1, "blob": b"\x00\x01\xff", "t": "łąka"}
    odczytany = kodek.wczytaj_wiersz(kodek.zapisz(wiersz))
    assert odczytany == wiersz
    assert isinstance(odczytany["blob"], bytes)


def test_kodek_kanoniczny_niezalezny_od_kolejnosci_kluczy():
    assert kodek.kanoniczny({"b": 1, "a": 2}) == kodek.kanoniczny({"a": 2, "b": 1})


def test_odcisk_niezalezny_od_kolejnosci_wierszy():
    a = [{"id": 1, "v": "x"}, {"id": 2, "v": "y"}]
    b = [{"id": 2, "v": "y"}, {"id": 1, "v": "x"}]
    assert odcisk_wierszy(a) == odcisk_wierszy(b)


def test_odcisk_czuly_na_wartosc():
    a = [{"id": 1, "v": "x"}]
    b = [{"id": 1, "v": "z"}]
    assert odcisk_wierszy(a) != odcisk_wierszy(b)


def test_odcisk_niesie_liczbe_wierszy():
    assert odcisk_wierszy([{"id": 1}]).endswith(":1")
    assert odcisk_wierszy([]).endswith(":0")
