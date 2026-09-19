"""Testy pkt 17 — poprawne REGON-y."""

import os

import pytest

from gen_regon import POPRAWKI, generuj
from walidatory import regon_ok

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


def test_poprawne_regony_przechodza_cyfre_kontrolna():
    for kid, (regon, _, _) in POPRAWKI.items():
        assert regon_ok(regon), (kid, regon)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_zastane_regony_byly_bledne():
    import sqlite3
    c = sqlite3.connect(f"file:{BAZA}?mode=ro", uri=True)
    for kid in POPRAWKI:
        stary = c.execute("select regon from karty where id=?", (kid,)).fetchone()[0]
        assert not regon_ok(stary), (kid, stary)
    c.close()


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_generuje_dwie_zmiany():
    z = generuj(BAZA, WYJSCIE)
    assert len(z) == 2
    for w in z.wiersze:
        assert w["pole"] == "regon"
        assert regon_ok(w["po"])
        assert w["dowod"]
