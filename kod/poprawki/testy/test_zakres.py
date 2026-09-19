"""Testy pkt 13 — wydzielenie tablicy JSON z pola zakres."""

import json
import os

import pytest

from gen_zakres import _TABLICA, generuj

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


def test_rozdziela_zdanie_i_tablice():
    m = _TABLICA.match('oraz rozpoznający sprawy ["cywilne", "karne"]')
    assert m.group(1).strip() == "oraz rozpoznający sprawy"
    assert json.loads(m.group(2)) == ["cywilne", "karne"]


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_kazdy_wiersz_daje_pole_kategorie_i_oczyszczony_zakres():
    z, w = generuj(BAZA, WYJSCIE)
    kategorie = [x for x in z.wiersze if x["pole"] == "zakres_kategorie"]
    zakres = [x for x in z.wiersze if x["pole"] == "zakres"]
    assert len(kategorie) == len(zakres) > 0
    for x in kategorie:
        assert json.loads(x["po"])  # poprawna lista JSON
        assert x["przed"] == ""
    for x in zakres:
        assert "[" not in x["po"]  # tablica usunięta
        assert x["po"].strip()


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_urwane_zdania_ida_do_wykazu():
    _, w = generuj(BAZA, WYJSCIE)
    assert len(w) > 0
    for x in w.wiersze:
        assert "rozporząd" in x["czego_szukano"].lower() or "sprawdzić" in x["czego_szukano"]
