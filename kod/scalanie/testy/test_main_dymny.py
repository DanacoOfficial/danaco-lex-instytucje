"""Test dymny scal_bazy.main() (pkt 19).

Do 19.09.2026 `main()` odwoływał się do `argumenty.zrodla`, którego parser nie
znał — trasa wywracała się przy każdym uruchomieniu i nie miała testu. Tu
budujemy minimalną warstwę katalogową i zastaną, po czym przepuszczamy je przez
`main()` i sprawdzamy, że baza powstała wraz z przedrostkami podpowiedzi (pkt 22).
"""

import json
import os
import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "scalanie"))
sys.path.insert(0, str(KORZEN / "kod" / "szukaj"))

import scal_bazy  # noqa: E402
import zbuduj_indeks  # noqa: E402


def _katalogowa(sciezka):
    baza = sqlite3.connect(sciezka)
    baza.executescript(zbuduj_indeks.SCHEMAT)
    baza.execute(
        "INSERT INTO katalog VALUES ('sr_1','Sądy i komornicy','','Sądy rejonowe',1,0)"
    )
    baza.execute(
        "INSERT INTO instytucje (id,tree,kind,zrodlo_id,nazwa,nazwa_glowna,nazwa_norm,"
        "grupa,podgrupa,rodzaj,ulica,kod_pocztowy,miejscowosc,miejscowosc_norm) "
        "VALUES (1,'sr_1','sad',101,'Sąd Rejonowy w Testowie','Sąd Rejonowy w Testowie',"
        "'sad rejonowy w testowie','Sądy i komornicy','','Sądy rejonowe','Sądowa 1',"
        "'00-001','Testowo','testowo')"
    )
    baza.commit()
    baza.close()


def _zastana(sciezka):
    baza = sqlite3.connect(sciezka)
    baza.executescript(
        """
        CREATE TABLE jednostki (id INTEGER PRIMARY KEY, rodzaj TEXT, szczebel TEXT,
            nazwa TEXT, nazwa_skrocona TEXT, ulica TEXT, nr_domu TEXT, kod_pocztowy TEXT,
            miejscowosc TEXT, wojewodztwo TEXT, telefon TEXT, faks TEXT, email TEXT,
            www TEXT, epuap TEXT, nip TEXT, regon TEXT, jednostka_nadrzedna_id INTEGER,
            zrodlo_url TEXT);
        CREATE TABLE urzedy (id INTEGER PRIMARY KEY, rodzaj TEXT, szczebel TEXT,
            kategoria TEXT, nazwa TEXT, nazwa_skrocona TEXT, ulica TEXT, nr_domu TEXT,
            kod_pocztowy TEXT, miejscowosc TEXT, wojewodztwo TEXT, powiat TEXT, gmina TEXT,
            telefon TEXT, faks TEXT, email TEXT, www TEXT, epuap TEXT, nip TEXT, regon TEXT,
            jednostka_nadrzedna_id INTEGER, zrodlo_url TEXT, teryt_siedziby TEXT, ade TEXT);
        CREATE TABLE izby_komornicze (id INTEGER PRIMARY KEY, nazwa TEXT, kod_pocztowy TEXT,
            miejscowosc TEXT, telefon TEXT, email TEXT, www TEXT, zrodlo_url TEXT);
        CREATE TABLE jednostki_identyfikatory (jednostka_id INTEGER, teryt_siedziby TEXT, ade TEXT);
        CREATE TABLE wydzialy (jednostka_id INTEGER, numer TEXT, nazwa TEXT, rodzaj_spraw TEXT,
            ulica TEXT, nr_domu TEXT, kod_pocztowy TEXT, miejscowosc TEXT, telefon TEXT,
            faks TEXT, email TEXT, przewodniczacy TEXT);
        CREATE TABLE osoby_funkcyjne (tabela TEXT, jednostka_id INTEGER, funkcja TEXT,
            tytul TEXT, imie TEXT, nazwisko TEXT, od_kiedy TEXT, telefon TEXT, email TEXT,
            zrodlo_url TEXT);
        CREATE TABLE zakres_spraw_jednostki (jednostka_id TEXT, zakres_spraw TEXT,
            rodzaje_spraw TEXT, zrodlo_url TEXT, pobrano TEXT);
        CREATE TABLE wlasciwosc_miejscowa (jednostka_id INTEGER, rodzaj_obszaru TEXT,
            nazwa_obszaru TEXT, teryt TEXT);
        CREATE TABLE urzedy_wlasciwosc_miejscowa (urzad_id INTEGER, rodzaj_obszaru TEXT,
            nazwa_obszaru TEXT, teryt TEXT);
        CREATE TABLE urzedy_rachunki (urzad_id INTEGER, rodzaj_rachunku TEXT,
            numer_rachunku TEXT, nazwa_urzedu TEXT);
        """
    )
    baza.execute(
        "INSERT INTO jednostki VALUES (1,'sad','rejonowy','Sąd Rejonowy w Testowie','',"
        "'Sądowa','1','00-001','Testowo','mazowieckie','22 111 22 33','','sr@testowo.pl',"
        "'','','1112223344','012345678',NULL,'https://testowo.sr.gov.pl')"
    )
    baza.commit()
    baza.close()


def test_main_sklada_baze(tmp_path, monkeypatch, capsys):
    kat = str(tmp_path / "katalogowa.db")
    zas = str(tmp_path / "zastana.db")
    cel = str(tmp_path / "scalona.db")
    _katalogowa(kat)
    _zastana(zas)
    monkeypatch.setattr(sys, "argv", [
        "scal_bazy.py", "--katalogowa", kat, "--zastana", zas, "--baza", cel,
        "--zrodla", "robocza/zrodla/2026-09-19-lex-drzewo",
    ])
    scal_bazy.main()
    wynik = json.loads(capsys.readouterr().out)
    assert wynik["karty"] >= 1
    assert "przedrostki_podpowiedzi" in wynik
    assert os.path.exists(cel)

    baza = sqlite3.connect(cel)
    assert baza.execute("SELECT COUNT(*) FROM karty").fetchone()[0] == wynik["karty"]
    assert baza.execute("SELECT COUNT(*) FROM przedrostki_nazw").fetchone()[0] > 0
    # `--zrodla` ustawia dzień stanu bazy (metryka `stan_na`).
    stan = baza.execute("SELECT wartosc FROM metryka WHERE klucz='stan_na'").fetchone()
    assert stan and stan[0] == "2026-09-19"


def test_main_bez_zrodel_nie_wywraca(tmp_path, monkeypatch, capsys):
    kat = str(tmp_path / "katalogowa.db")
    zas = str(tmp_path / "zastana.db")
    cel = str(tmp_path / "scalona.db")
    _katalogowa(kat)
    _zastana(zas)
    monkeypatch.setattr(sys, "argv", [
        "scal_bazy.py", "--katalogowa", kat, "--zastana", zas, "--baza", cel,
    ])
    scal_bazy.main()
    wynik = json.loads(capsys.readouterr().out)
    assert wynik["karty"] >= 1
