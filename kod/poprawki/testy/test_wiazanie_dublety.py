"""Testy pkt 10 (wiązanie gmin) i pkt 18 (duplikaty, klucz urzedy)."""

import os
import sqlite3

import pytest

import gen_dublety
import gen_wiazanie

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
WYJSCIE = "/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5"

WOJ = {"02": "dolnośląskie", "04": "kujawsko-pomorskie", "06": "lubelskie",
       "08": "lubuskie", "10": "łódzkie", "12": "małopolskie", "14": "mazowieckie",
       "16": "opolskie", "18": "podkarpackie", "20": "podlaskie", "22": "pomorskie",
       "24": "śląskie", "26": "świętokrzyskie", "28": "warmińsko-mazurskie",
       "30": "wielkopolskie", "32": "zachodniopomorskie"}


def test_pos10_dziewiec_kart_i_format():
    assert len(gen_wiazanie.TERYT_KART) == 9
    for kid, (teryt, _, _) in gen_wiazanie.TERYT_KART.items():
        assert len(teryt) == 7 and teryt.isdigit(), (kid, teryt)


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pos10_nowy_teryt_zgodny_z_wojewodztwem_karty():
    c = sqlite3.connect(f"file:{BAZA}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    for kid, (teryt, _, _) in gen_wiazanie.TERYT_KART.items():
        woj = c.execute("select wojewodztwo from karty where id=?", (kid,)).fetchone()["wojewodztwo"]
        assert WOJ[teryt[:2]] == woj, (kid, teryt, woj)
    c.close()


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pos18_klucze_niepuste_i_rozne_od_zastanych():
    z, w, dedup, _ = gen_dublety.generuj(BAZA, WYJSCIE)
    assert len(z) > 0
    for wiersz in z.wiersze:
        assert wiersz["pole"] == "klucz"
        assert wiersz["po"].strip()
        assert wiersz["po"] != wiersz["przed"]


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pos18_dedup_dotyczy_identycznej_tresci():
    _, _, dedup, _ = gen_dublety.generuj(BAZA, WYJSCIE)
    assert len(dedup) > 0
    for d in dedup:
        assert d["tabela"] in ("powiazania", "rachunki")
        assert d["liczba_wierszy"] >= 2


@pytest.mark.skipif(not os.path.exists(BAZA), reason="brak kopii bazy")
def test_pos18_rozroznienie_dodaje_teryt_do_klucza():
    z, _, _, _ = gen_dublety.generuj(BAZA, WYJSCIE)
    rozr = [x for x in z.wiersze if "dołożenie TERYT" in x["uwagi"]]
    for x in rozr:
        assert x["po"].startswith(x["przed"] + "|")
