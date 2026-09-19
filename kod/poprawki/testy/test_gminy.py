"""Testy pkt 9 — NIP/REGON urzędów gmin z KPP (karta i warstwa zastana)."""

import json
import os

import pytest

from kod.poprawki.gen_gminy import _karty, generuj
from kod.poprawki.kpp import _rdzen_nazwy
from kod.poprawki.walidatory import nip_ok, regon_ok

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


def test_rdzen_nazwy_zdejmuje_czlon_urzedu():
    assert _rdzen_nazwy("URZĄD GMINY W CZARNEJ") == "czarnej"
    assert _rdzen_nazwy("URZĄD GMINY WIERZBICA") == "wierzbica"
    assert _rdzen_nazwy("URZĄD MIASTA I GMINY W OSIEKU") == "osieku"


def test_walidatory():
    assert nip_ok("5213199092")
    assert not nip_ok("5213199091")
    assert regon_ok("000539785")
    assert not regon_ok("000539786")


def test_lista_kart_27():
    karty = _karty(WYJSCIE)
    assert len(karty) == 27
    assert len({k["karta"] for k in karty}) == 27


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_kazda_wartosc_docelowa_przechodzi_cyfre_kontrolna():
    z, _ = generuj(BAZA, WYJSCIE)
    assert len(z) > 0
    for w in z.wiersze:
        if w["pole"] == "nip":
            assert nip_ok(w["po"]), w
        elif w["pole"] == "regon":
            assert regon_ok(w["po"]), w


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_obejmuje_warstwe_zastana_urzedy():
    z, _ = generuj(BAZA, WYJSCIE)
    assert any(w["tabela"] == "urzedy" for w in z.wiersze), \
        "pkt 9 musi poprawiać też warstwę zastaną (urzedy)"
    for w in z.wiersze:
        assert w["zrodlo_domena"] == "dane.gov.pl"
        assert "KPPID" in w["dowod"]


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_zestaw_wczytywalny():
    z, _ = generuj(BAZA, WYJSCIE)
    for w in z.wiersze:
        json.loads(json.dumps(w))
        assert w["po"].strip()
