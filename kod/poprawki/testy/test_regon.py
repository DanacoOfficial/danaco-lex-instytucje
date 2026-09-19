"""Testy pkt 17 — poprawne REGON-y."""

import os

import pytest

from kod.poprawki.gen_regon import _wczytaj, generuj
from kod.poprawki.walidatory import regon_ok

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


def test_wejscie_ma_poprawe_i_wykaz():
    dane = _wczytaj(WYJSCIE)
    akcje = {r["karta"]: r["akcja"] for r in dane}
    assert akcje[8949] == "popraw"
    assert akcje[14334] == "wykaz"


def test_wartosc_docelowa_8949_przechodzi_cyfre_kontrolna():
    for r in _wczytaj(WYJSCIE):
        if r["akcja"] == "popraw":
            assert regon_ok(r["po"]), r


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_8949_poprawiony_14334_do_wykazu():
    z, w = generuj(BAZA, WYJSCIE)
    assert len(z) == 1 and z.wiersze[0]["klucz"] == "8949"
    assert z.wiersze[0]["po"] == "31161505700046"
    assert "kolo.sr.gov.pl" in z.wiersze[0]["zrodlo_domena"]
    assert any(x["klucz"] == "14334" for x in w.wiersze)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_nie_przypisuje_regonu_macierzy_do_14334():
    _, w = generuj(BAZA, WYJSCIE)
    wpis = next(x for x in w.wiersze if x["klucz"] == "14334")
    assert "471570296" not in wpis["czego_szukano"] or "nie przypisujemy" in wpis["czego_szukano"]
