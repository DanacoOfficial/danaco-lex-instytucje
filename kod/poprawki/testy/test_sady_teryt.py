"""Testy pkt 12 — TERYT obszarów właściwości sądów."""

import json
import os

import pytest

from gen_sady_teryt import KODY, POPRAWKI, generuj

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


def test_siedem_kodow():
    assert len(KODY) == 7


def test_poprawki_srodmiescie_maja_wlasciwe_delegatury():
    assert POPRAWKI[("1465108", 8832)][0] == "1261059"
    assert POPRAWKI[("1465108", 8833)][0] == "1061059"


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_zmiany_tylko_dla_srodmiescia_i_niepuste():
    z, w = generuj(BAZA, WYJSCIE)
    assert len(z) == 2
    for x in z.wiersze:
        assert x["pole"] == "teryt"
        assert x["po"] in ("1261059", "1061059")
        assert x["po"] != x["przed"]
        # klucz to poprawny JSON naturalnego klucza
        json.loads(x["klucz"])
    assert len(w) > 0
