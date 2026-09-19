"""Testy pkt 15 — brakujące tryby w `terminy_zaskarzenia`."""

import os
import sqlite3

import pytest

from kod.poprawki.gen_terminy import POLA, _wczytaj, generuj

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"


def test_kazdy_tryb_ma_akt_i_dosowny_cytat():
    for r in _wczytaj(WYJSCIE):
        assert r["akt"].startswith(("ustawa", "rozporządzenie")), r["tryb"]
        assert "Dz.U." in r["akt"], r["tryb"]
        c = r["cytat"]
        assert "„" in c and ("art." in c.lower() or "§" in c), r["tryb"]


def test_poprawione_podstawy_prawne():
    dane = {r["tryb"]: r for r in _wczytaj(WYJSCIE)}
    assert dane["skarga_do_sadu_penitencjarnego"]["podstawa_prawna"] == "art. 7 § 3 k.k.w."
    assert "art. 83 § 1" in dane["zazalenie_notariusz"]["podstawa_prawna"]
    assert "k.p.c." not in dane["zazalenie_notariusz"]["podstawa_prawna"]
    # dla odmowy przyjęcia mandatu nie ma terminu 7 dni
    zad = dane["zadanie_skierowania_wniosku_o_ukaranie"]
    assert "nie dotyczy" in zad["termin"]
    assert "art. 97 § 2" in zad["podstawa_prawna"]


def test_generuje_55_zmian_keyowanych_po_tryb():
    z = generuj(WYJSCIE)
    assert len(z) == 11 * len(POLA)
    for w in z.wiersze:
        assert w["tabela"] == "terminy_zaskarzenia"
        assert w["po"].strip()
        assert "Dz.U." in w["dowod"]


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pokrywaja_dokladnie_luke_wobec_sciezek():
    c = sqlite3.connect(f"file:{BAZA}?mode=ro", uri=True)
    maja = {r[0] for r in c.execute("select tryb from terminy_zaskarzenia")}
    uzywane = {r[0] for r in c.execute("select distinct tryb from sciezki_odwolawcze")}
    c.close()
    tryby = {r["tryb"] for r in _wczytaj(WYJSCIE)}
    assert tryby == (uzywane - maja)
