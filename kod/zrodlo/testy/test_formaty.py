"""Testy formatów kanonicznych i warty (pkt 101)."""

import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from formaty import (
    czy_kanoniczny_nip, czy_kanoniczny_regon, czy_kanoniczny_telefon,
    czy_kanoniczny_teryt, warta_formatow,
)


def test_telefon_kanoniczny():
    assert czy_kanoniczny_telefon("+48 22 270 70 69")       # stacjonarny
    assert czy_kanoniczny_telefon("+48 660 558 097")        # komórkowy
    assert czy_kanoniczny_telefon("+48 22 270 70 69 wew. 12")
    assert czy_kanoniczny_telefon("+48 22 270 70 69; +48 660 558 097")


def test_telefon_niekanoniczny():
    assert not czy_kanoniczny_telefon("(22) 270-70-69")
    assert not czy_kanoniczny_telefon("22 270 70 69")       # bez +48
    assert not czy_kanoniczny_telefon("+48 22 270 70 69, +48 660 558 097")  # zły rozdzielnik
    assert not czy_kanoniczny_telefon("")


def test_identyfikatory():
    assert czy_kanoniczny_nip("5213199092")
    assert not czy_kanoniczny_nip("521-319-90-92")
    assert czy_kanoniczny_regon("012345678")
    assert czy_kanoniczny_regon("01234567800001")
    assert not czy_kanoniczny_regon("12345")
    assert czy_kanoniczny_teryt("0264011")
    assert not czy_kanoniczny_teryt("264011")


def test_warta_wskazuje_niezgodne_pomija_puste(tmp_path):
    baza = sqlite3.connect(tmp_path / "b.db")
    baza.execute(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, telefon TEXT, faks TEXT, "
        "nip TEXT, regon TEXT, teryt_siedziby TEXT, teryt_jednostki TEXT)"
    )
    baza.execute("INSERT INTO karty VALUES (1,'+48 22 270 70 69','','5213199092','','0264011','')")
    baza.execute("INSERT INTO karty VALUES (2,'(22) 270-70-69','','521-319','','','')")
    baza.commit()
    wynik = warta_formatow(baza)
    assert wynik["niezgodne"].get("telefon") == 1
    assert wynik["niezgodne"].get("nip") == 1
    assert wynik["razem"] == 2
    assert all(p["id"] == 2 for p in wynik["przyklady"])
