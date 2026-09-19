"""Testy pkt 12 — TERYT obszarów właściwości sądów (obie warstwy)."""

import json
import os

import pytest

from kod.poprawki.gen_sady_teryt import _wczytaj, generuj

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


def test_wejscie_ma_dziewiec_wlasciwosci_i_srodmiescie():
    dane = _wczytaj(WYJSCIE)
    wl = [r for r in dane if r["tabela"] == "wlasciwosc"]
    wm = [r for r in dane if r["tabela"] == "wlasciwosc_miejscowa"]
    assert len(wl) == 11  # 9 nowych + 2 Śródmieścia
    assert len(wm) == 2   # warstwa zastana Kraków/Łódź
    kody = {r["teryt_po"] for r in wl}
    assert {"1261059", "1061059", "2261011", "1406083", "3064049"} <= kody


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_zmiany_niepuste_klucz_jednoznaczny():
    z, w = generuj(BAZA, WYJSCIE)
    assert len(z) == 13
    warstwy = {x["tabela"] for x in z.wiersze}
    assert warstwy == {"wlasciwosc", "wlasciwosc_miejscowa"}
    for x in z.wiersze:
        assert x["pole"] == "teryt"
        assert x["po"].strip() and x["po"] != x["przed"]
        if x["tabela"] == "wlasciwosc":
            json.loads(x["klucz"])  # klucz jednoznaczny (JSON)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pozostale_sady_rejonowe_do_wykazu():
    _, w = generuj(BAZA, WYJSCIE)
    # wykaz może zawierać nierozstrzygnięte sądy rejonowe (kolizja nazw)
    for x in w.wiersze:
        assert "TERC" in x["czego_szukano"] or "rozporządzeni" in x["czego_szukano"]
