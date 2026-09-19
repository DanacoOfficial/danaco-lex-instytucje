"""Testy pkt 16 — rozjazdy między warstwami."""

import os

import pytest

from kod.poprawki.gen_rozjazdy import generuj
from kod.poprawki.telefon import rozbierz

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_zmiany_telefonu_pojedynczy_numer_z_kpp():
    z, _ = generuj(BAZA, WYJSCIE)
    tel = [x for x in z.wiersze if x["pole"] == "telefon"]
    assert tel
    for x in tel:
        assert len(rozbierz(x["po"])[0]) == 1
        assert len(rozbierz(x["po"])[0]) >= len(rozbierz(x["przed"])[0])
        assert x["zrodlo_domena"] == "dane.gov.pl (KPP)"


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_osoba_kierujaca_sn_zweryfikowana():
    z, _ = generuj(BAZA, WYJSCIE)
    sn = [x for x in z.wiersze if x["tabela"] in ("osoby", "osoby_funkcyjne")
          and x["klucz"] in ("10044", "3972")]
    assert sn, "brak zweryfikowanej poprawki osoby kierującej SN"
    naz = [x for x in sn if x["pole"] == "nazwisko"]
    assert all(x["po"] == "Kapiński" for x in naz)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_email_ustalony_ze_strony_kontaktowej():
    # adres ustalony ze strony kontaktowej → zmiana z URL i cytatem;
    # rozjazd bez ustalonego adresu → wykaz ze wskazaniem strony kontaktowej
    z, w = generuj(BAZA, WYJSCIE)
    mail_z = [x for x in z.wiersze if x["pole"] == "email"]
    assert mail_z, "brak zmian e-mail ustalonych ze stron kontaktowych"
    for x in mail_z:
        assert "@" in x["po"]
        assert x["zrodlo_domena"].startswith("http")
        assert "strona kontaktowa" in x["dowod"].lower()
    mail_w = [x for x in w.wiersze if x["pole"] == "email"]
    assert mail_w
    assert all("strona kontaktowa" in x["czego_szukano"].lower() for x in mail_w)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_osoby_kierujace_objete_wykazem():
    # rachunki są zgodne między warstwami (0 rozjazdów) — pkt 16 obejmuje je w
    # kodzie, ale nie ma czego zgłaszać; osoby kierujące mają rozjazdy → wykaz
    _, w = generuj(BAZA, WYJSCIE)
    assert any(x["tabela"] == "osoby" for x in w.wiersze)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_brak_podmian_na_pustke():
    z, _ = generuj(BAZA, WYJSCIE)
    for x in z.wiersze:
        assert x["po"].strip()
