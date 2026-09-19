"""Testy pkt 11 — skrzynka e-Doręczeń oddziału i kontrola zgodności."""

import os
import sqlite3

import pytest

from gen_edoreczenia import ADE_OPOLE, KARTA_PRUDNIK, generuj
from kontrola_skrzynki import macierz, niezgodnosci

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


def test_macierz_z_nazwy_oddzialu():
    assert macierz("WIORiN w Opolu Oddział w Prudniku") == "WIORiN w Opolu"
    assert macierz("Sąd Rejonowy w Kole") is None


def _baza_syntetyczna():
    c = sqlite3.connect(":memory:")
    c.execute("create table karty(id integer, nazwa text, edoreczenia text)")
    c.executemany("insert into karty values(?,?,?)", [
        (1, "Inspektorat w Opolu", "AE:PL-OPOLE"),
        (2, "Inspektorat w Opolu Oddział w Prudniku", "AE:PL-POZNAN"),
        (3, "Inspektorat w Opolu Oddział w Nysie", "AE:PL-OPOLE"),
    ])
    c.commit()
    return c


def test_kontrola_wykrywa_tylko_rozny_adres():
    c = _baza_syntetyczna()
    n = niezgodnosci(c)
    assert len(n) == 1
    assert n[0][0] == 2  # oddział w Prudniku z obcym adresem


def test_kontrola_nie_rusza_row_factory():
    c = _baza_syntetyczna()
    c.row_factory = sqlite3.Row
    niezgodnosci(c)
    assert c.row_factory is sqlite3.Row


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_prudnik_dostaje_skrzynke_opola():
    z, _ = generuj(BAZA, WYJSCIE)
    assert len(z) == 1
    w = z.wiersze[0]
    assert w["klucz"] == str(KARTA_PRUDNIK)
    assert w["pole"] == "edoreczenia"
    assert w["po"] == ADE_OPOLE
    assert w["po"] != w["przed"]
