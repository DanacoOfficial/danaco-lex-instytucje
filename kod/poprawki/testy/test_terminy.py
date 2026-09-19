"""Testy pkt 15 — brakujące tryby w `terminy_zaskarzenia`."""

import os
import sqlite3

import pytest

from gen_terminy import POLA, TRYBY

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")


def test_kazdy_tryb_ma_komplet_pol():
    for tryb, wartosci in TRYBY.items():
        assert len(wartosci) == 6, tryb  # 5 pól + dowód
        nazwa, termin, liczony, podstawa, uwaga, dowod = wartosci
        for wartosc in (nazwa, termin, liczony, podstawa, dowod):
            assert wartosc and wartosc.strip(), tryb
        assert podstawa != "—", tryb


def test_dowod_zawiera_artykul():
    for tryb, wartosci in TRYBY.items():
        dowod = wartosci[5]
        assert "art." in dowod or "§" in dowod, tryb


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pokrywaja_dokladnie_luke_wobec_sciezek():
    c = sqlite3.connect(f"file:{BAZA}?mode=ro", uri=True)
    maja = {r[0] for r in c.execute("select tryb from terminy_zaskarzenia")}
    uzywane = {r[0] for r in c.execute("select distinct tryb from sciezki_odwolawcze")}
    c.close()
    brakujace = uzywane - maja
    assert set(TRYBY) == brakujace, (set(TRYBY) ^ brakujace)


def test_pola_zgodne_z_kolumnami():
    assert POLA == ("nazwa", "termin", "liczony_od", "podstawa_prawna", "uwaga")
