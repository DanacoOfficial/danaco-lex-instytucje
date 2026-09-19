"""Testy pkt 100 — uzupełnienie TERYT z rejestru TERC/SIMC (oba kierunki)."""

import os

import pytest

from kod.poprawki import rejestry
from kod.poprawki.gen_teryt import generuj

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"
MA_REJESTRY = os.path.isdir(rejestry.KATALOG) and any(
    n.startswith("TERC_") for n in os.listdir(rejestry.KATALOG)) if \
    os.path.isdir(rejestry.KATALOG) else False


@pytest.mark.skipif(not MA_REJESTRY, reason="brak rejestrów TERC/SIMC")
def test_terc_daje_nazwy_z_kodu():
    woj, powiat, gmina = rejestry.wczytaj_terc()
    assert woj["14"].lower() == "mazowieckie"
    assert gmina["0603122"] == "Wierzbica"        # chełmski
    assert powiat["1425"] == "radomski"


@pytest.mark.skipif(not (MA_REJESTRY and os.path.exists(BAZA)), reason="brak danych")
def test_kod_na_nazwe_i_nazwa_na_kod():
    z, w = generuj(BAZA, WYJSCIE)
    kod_nazwa = [x for x in z.wiersze if x["pole"] in ("wojewodztwo", "powiat", "gmina")]
    nazwa_kod = [x for x in z.wiersze if x["pole"] == "teryt_siedziby"]
    assert kod_nazwa, "brak kierunku kod→nazwa"
    assert nazwa_kod, "brak kierunku nazwa→kod (SIMC)"
    for x in z.wiersze:
        assert x["po"].strip()
        assert x["przed"] == ""          # tylko uzupełnianie braków
        assert "TERC" in x["dowod"] or "SIMC" in x["dowod"]
    for x in nazwa_kod:
        assert len(x["po"]) == 7 and x["po"].isdigit()


@pytest.mark.skipif(not (MA_REJESTRY and os.path.exists(BAZA)), reason="brak danych")
def test_zrodlo_nie_klamie():
    z, _ = generuj(BAZA, WYJSCIE)
    for x in z.wiersze:
        assert x["zrodlo_domena"].startswith("stat.gov.pl")
