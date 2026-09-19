"""Testy formatów kanonicznych i warty (pkt 101)."""

import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from formaty import (
    czy_kanoniczny_email, czy_kanoniczny_nip, czy_kanoniczny_regon,
    czy_kanoniczny_telefon, czy_kanoniczny_teryt, warta_formatow,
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


def test_email_kanoniczny():
    assert czy_kanoniczny_email("boi@srodmiescie.waw.sr.gov.pl")
    assert czy_kanoniczny_email("poczta@aw.gov.pl; media@aw.gov.pl")
    assert not czy_kanoniczny_email("wrocław@komornik.pl")     # polska litera
    assert not czy_kanoniczny_email("gmina@osielsko.p")        # obcięta końcówka
    assert not czy_kanoniczny_email("mailto:x@y.pl")           # przedrostek
    assert not czy_kanoniczny_email("")


def test_warta_wszystkie_tabele_i_email(tmp_path):
    # Warta bada karty, komórki, osoby i warstwę zastaną — także e-mail (pkt 101).
    baza = sqlite3.connect(tmp_path / "b.db")
    baza.execute(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, telefon TEXT, faks TEXT, email TEXT, "
        "nip TEXT, regon TEXT, teryt_siedziby TEXT, teryt_jednostki TEXT)"
    )
    baza.execute("INSERT INTO karty VALUES (1,'+48 22 270 70 69','','biuro@x.pl','5213199092','','0264011','')")
    baza.execute("INSERT INTO karty VALUES (2,'(22) 270-70-69','','zły-mail','521-319','','','')")
    baza.execute("CREATE TABLE komorki (id INTEGER PRIMARY KEY, telefon TEXT, faks TEXT, email TEXT)")
    baza.execute("INSERT INTO komorki VALUES (1,'22 111','','')")
    baza.execute("CREATE TABLE osoby (id INTEGER PRIMARY KEY, telefon TEXT, email TEXT)")
    baza.execute("INSERT INTO osoby VALUES (1,'','osoba@x.pl')")
    baza.commit()
    wynik = warta_formatow(baza)
    assert wynik["niezgodne"].get("karty.telefon") == 1
    assert wynik["niezgodne"].get("karty.nip") == 1
    assert wynik["niezgodne"].get("karty.email") == 1
    assert wynik["niezgodne"].get("komorki.telefon") == 1
    assert "osoby.telefon" not in wynik["niezgodne"]   # puste pomijamy
    assert wynik["razem"] == 4
