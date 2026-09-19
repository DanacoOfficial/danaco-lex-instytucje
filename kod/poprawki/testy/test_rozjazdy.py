"""Testy pkt 16 — rozjazdy telefonów i e-maili między warstwami."""

import os

import pytest

from gen_rozjazdy import generuj
from telefon import rozbierz

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_zmiany_telefonu_nie_zmniejszaja_liczby_numerow():
    z, _ = generuj(BAZA, WYJSCIE)
    assert len(z) > 0
    for x in z.wiersze:
        assert x["pole"] == "telefon"
        przed = len(rozbierz(x["przed"])[0])
        po = len(rozbierz(x["po"])[0])
        assert po >= przed, x  # nigdy nie gubimy numeru (pkt 87)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_zmiany_sa_pojedynczym_numerem_z_kpp():
    z, _ = generuj(BAZA, WYJSCIE)
    for x in z.wiersze:
        assert len(rozbierz(x["po"])[0]) == 1
        assert x["zrodlo_domena"] == "dane.gov.pl (KPP)"
        assert x["po"] != x["przed"]


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_email_zawsze_do_wykazu():
    z, w = generuj(BAZA, WYJSCIE)
    assert not any(x["pole"] == "email" for x in z.wiersze)  # KPP nie ma e-maila
    assert any(x["pole"] == "email" for x in w.wiersze)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_brak_podmian_na_pustke():
    z, _ = generuj(BAZA, WYJSCIE)
    for x in z.wiersze:
        assert x["po"].strip()
