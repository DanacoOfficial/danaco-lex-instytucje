"""Wody Polskie, prokuratura, ARiMR i zakłady karne — cztery różne drogi.

Najważniejsze do sprawdzenia: prokuratura ma dwie drogi w dwóch wariantach,
a nadzór wodny świadomie nie dostaje żadnej — przypisania nadzór → zlewnia
baza nie ma, a zgadywanie po województwie dałoby wskazanie nieprawdziwe.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sciezki_pozostale_organy as k  # noqa: E402


def _baza(tmp_path):
    b = sqlite3.connect(tmp_path / "p.db")
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " teryt_jednostki TEXT, teryt_siedziby TEXT, jednostka_nadrzedna_id INTEGER);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, teryt TEXT);"
        "CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY,"
        " instytucja_id INTEGER, wariant INTEGER, krok INTEGER, warunek TEXT,"
        " tryb TEXT, organ_id INTEGER, organ_nazwa TEXT, podstawa_prawna TEXT,"
        " pewnosc TEXT, uwaga TEXT, UNIQUE(instytucja_id, wariant, krok, tryb));")
    b.executemany(
        "INSERT INTO karty (id, nazwa, rodzaj, teryt_siedziby,"
        " jednostka_nadrzedna_id) VALUES (?,?,?,?,?)",
        [(1, "Sąd Okręgowy w Olsztynie", "Sądy okręgowe", "2862011", None),
         (2, "Sąd Rejonowy w Barczewie", "Sądy rejonowe", "2814013", None),
         (3, "Prokuratura Okręgowa w Olsztynie", "Prokuratury okręgowe", "2862011", None),
         (4, "Prokuratura Rejonowa w Barczewie", "Prokuratury rejonowe", "2814013", 3),
         (5, "Zakład Karny w Barczewie", "Zakłady karne", "2814013", None),
         (6, "Państwowe Gospodarstwo Wodne Wody Polskie", "Urzędy centralne",
          "1465011", None),
         (7, "Regionalny Zarząd Gospodarki Wodnej w Olsztynie",
          "Jednostki Wód Polskich", "2862011", None),
         (8, "Zarząd Zlewni w Olsztynie", "Jednostki Wód Polskich", "2862011", None),
         (9, "Nadzór Wodny w Barczewie", "Jednostki Wód Polskich", "2814013", None)])
    b.executemany("INSERT INTO wlasciwosc VALUES (?,?)",
                  [(1, "2814013"), (1, "2862011"), (2, "2814013")])
    b.commit()
    return b


def test_prokuratura_ma_dwie_drogi_w_dwoch_wariantach(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    warianty = b.execute(
        "SELECT wariant, organ_nazwa FROM sciezki_odwolawcze"
        " WHERE instytucja_id = 4 ORDER BY wariant").fetchall()
    assert warianty == [(1, "Prokuratura Okręgowa w Olsztynie"),
                        (2, "Sąd Rejonowy w Barczewie")]


def test_zaklad_karny_trafia_do_sadu_penitencjarnego(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    assert b.execute(
        "SELECT organ_nazwa FROM sciezki_odwolawcze WHERE instytucja_id = 5"
    ).fetchone() == ("Sąd Okręgowy w Olsztynie",)


def test_zlewnia_idzie_do_regionu_a_region_do_prezesa(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    assert b.execute(
        "SELECT organ_nazwa FROM sciezki_odwolawcze WHERE instytucja_id = 8"
    ).fetchone() == ("Regionalny Zarząd Gospodarki Wodnej w Olsztynie",)
    assert b.execute(
        "SELECT organ_nazwa FROM sciezki_odwolawcze WHERE instytucja_id = 7"
    ).fetchone() == ("Państwowe Gospodarstwo Wodne Wody Polskie",)


def test_nadzor_wodny_swiadomie_bez_sciezki(tmp_path):
    """Zlewnie biegną wzdłuż rzek — przypisanie po województwie byłoby zmyśleniem."""
    b = _baza(tmp_path)
    k.zastosuj(b)
    assert b.execute(
        "SELECT COUNT(*) FROM sciezki_odwolawcze WHERE instytucja_id = 9").fetchone()[0] == 0


def test_oddzial_celny_idzie_do_izby_swojego_wojewodztwa(tmp_path):
    b = _baza(tmp_path)
    b.executemany(
        "INSERT INTO karty (id, nazwa, rodzaj, teryt_siedziby) VALUES (?,?,?,?)",
        [(10, "Izba Administracji Skarbowej w Olsztynie",
          "Izby administracji skarbowej", "2862011"),
         (11, "Oddział Celny w Barczewie", "Oddziały celne", "2814013")])
    b.commit()
    k.zastosuj(b)
    assert b.execute(
        "SELECT organ_nazwa FROM sciezki_odwolawcze WHERE instytucja_id = 11"
    ).fetchone() == ("Izba Administracji Skarbowej w Olsztynie",)
