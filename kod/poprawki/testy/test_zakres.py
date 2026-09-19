"""Testy pkt 13 — pole zakres właściwości (tablica, urwane zdania, puste)."""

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
def test_klucz_jednoznaczny_i_kategorie():
    z, _ = generuj(BAZA, WYJSCIE)
    kategorie = [x for x in z.wiersze if x["pole"] == "zakres_kategorie"]
    zakres = [x for x in z.wiersze if x["pole"] == "zakres"]
    assert len(kategorie) == len(zakres) > 0
    for x in z.wiersze:
        klucz = json.loads(x["klucz"])  # klucz to JSON wskazujący wiersz
        assert {"instytucja_id", "rodzaj_obszaru", "obszar"} <= set(klucz)
    for x in zakres:
        assert "[" not in x["po"] and x["po"].strip()


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_urwane_zdania_uzupelnione_z_tj_2026():
    # 377 urwanych zdań uzupełnionych pełnym brzmieniem z t.j. Dz.U. 2026 poz. 492:
    # pole zakres nie zaczyna się już od „oraz", dowód niesie adres i cytat
    z, _ = generuj(BAZA, WYJSCIE)
    zakres = [x for x in z.wiersze if x["pole"] == "zakres"]
    assert zakres
    assert not any(x["po"].lower().startswith("oraz") for x in zakres)
    assert all("2026 poz. 492" in x["dowod"] for x in zakres)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_2608_pustych_opisane_bez_falszywego_zera():
    _, w = generuj(BAZA, WYJSCIE)
    puste = [x for x in w.wiersze if "2608" in x["uwagi"] or "terytorialne" in x["uwagi"]]
    assert puste, "brak opisu 2608 pustych zakresów w wykazie"
    assert any("terytorialne" in x["klucz"] for x in puste)
