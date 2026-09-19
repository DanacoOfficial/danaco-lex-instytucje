"""Testy pkt 9 — NIP/REGON urzędów gmin z KPP."""

import json
import os

import pytest

from gen_gminy import KARTY_9, generuj
from kpp import _rdzen_nazwy
from walidatory import nip_ok, regon_ok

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


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_kazda_wartosc_docelowa_przechodzi_cyfre_kontrolna():
    z, _ = generuj(BAZA, WYJSCIE)
    assert len(z) > 0
    for wiersz in z.wiersze:
        if wiersz["pole"] == "nip":
            assert nip_ok(wiersz["po"]), wiersz
        elif wiersz["pole"] == "regon":
            assert regon_ok(wiersz["po"]), wiersz


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_nip_i_regon_zmieniane_parami_i_ze_zrodla_kpp():
    z, _ = generuj(BAZA, WYJSCIE)
    per_karta = {}
    for w in z.wiersze:
        per_karta.setdefault(w["klucz"], set()).add(w["pole"])
        assert w["zrodlo_domena"] == "dane.gov.pl"
        assert "KPPID" in w["dowod"]
    # Korekta tożsamości zmienia NIP i REGON razem, nie w oderwaniu.
    for karta, pola in per_karta.items():
        assert pola == {"nip", "regon"}, (karta, pola)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_zestaw_zapisany_i_wczytywalny():
    generuj(BAZA, WYJSCIE)
    sciezka = os.path.join(WYJSCIE, "zestaw-p9.jsonl")
    assert os.path.exists(sciezka)
    with open(sciezka, encoding="utf-8") as f:
        for linia in f:
            json.loads(linia)


def test_zakres_27_kart():
    assert len(KARTY_9) == 27
    assert len(set(KARTY_9)) == 27
