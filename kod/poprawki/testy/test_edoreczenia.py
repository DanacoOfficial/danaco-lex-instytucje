"""Testy pkt 11 — dane oddziału WIORiN w Prudniku w obu warstwach."""

import os
import sqlite3

import pytest

from kod.poprawki.gen_edoreczenia import generuj
from kod.poprawki.kontrola_skrzynki import macierz, niezgodnosci

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"
ADE_OPOLE = "AE:PL-58397-32628-UGVGT-25"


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
    assert n[0][0] == 2


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_obie_warstwy_dostaja_skrzynke_opola():
    z, _ = generuj(BAZA, WYJSCIE)
    karty = [x for x in z.wiersze if x["tabela"] == "karty"]
    urzedy = [x for x in z.wiersze if x["tabela"] == "urzedy"]
    assert karty and urzedy, "pkt 11 musi poprawiać kartę i warstwę zastaną"
    ade = [x for x in z.wiersze if x["pole"] in ("edoreczenia", "ade")]
    assert all(x["po"] == ADE_OPOLE for x in ade)
    assert any(x["pole"] == "email" and "prudnik@opole.piorin.gov.pl" in x["po"]
               for x in z.wiersze)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_brak_podmian_na_pustke():
    z, _ = generuj(BAZA, WYJSCIE)
    for x in z.wiersze:
        assert x["po"].strip()
