"""Służby i inspekcje — organ wyższego stopnia to odpowiednik wojewódzki.

Pole jednostki nadrzędnej niesie w bazie organ prowadzący albo krajowy, nie
odwoławczy, dlatego odpowiednik wojewódzki dobiera się po kodzie województwa.
Nadleśnictwo jest wyjątkiem — jego dyrekcja regionalna stoi w polu jednostki
nadrzędnej i nie pokrywa się z województwem.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "szukaj"))

import sciezki_sluzby_i_inspekcje as k  # noqa: E402


def _baza(tmp_path):
    b = sqlite3.connect(tmp_path / "s.db")
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " teryt_jednostki TEXT, teryt_siedziby TEXT, jednostka_nadrzedna_id INTEGER);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, teryt TEXT,"
        " rodzaj_obszaru TEXT);"
        "CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY,"
        " instytucja_id INTEGER, wariant INTEGER, krok INTEGER, warunek TEXT,"
        " tryb TEXT, organ_id INTEGER, organ_nazwa TEXT, podstawa_prawna TEXT,"
        " pewnosc TEXT, uwaga TEXT, UNIQUE(instytucja_id, wariant, krok, tryb));")
    b.executemany(
        "INSERT INTO karty (id, nazwa, rodzaj, teryt_jednostki, teryt_siedziby,"
        " jednostka_nadrzedna_id) VALUES (?,?,?,?,?,?)",
        [(1, "Wojewódzki Inspektorat Weterynarii w Krakowie",
          "Inspektoraty weterynarii", "", "1261011", 4),
         (2, "Inspekcja Weterynaryjna Powiatowy Inspektorat Weterynarii w Bochni",
          "Inspektoraty weterynarii", "", "1202011", 4),
         (3, "Wojewódzki Sąd Administracyjny w Krakowie", "Sądy Administracyjne",
          "", "1261011", None),
         (4, "Główny Inspektorat Weterynarii", "Urzędy centralne", "", "1465011", None),
         (5, "Naczelny Sąd Administracyjny", "Naczelny Sąd Administracyjny",
          "", "1465011", None),
         (6, "Regionalna Dyrekcja Lasów Państwowych w Krakowie",
          "Regionalne Dyrekcje Lasów Państwowych", "", "", None),
         (7, "Nadleśnictwo Dębica", "Nadleśnictwa", "", "1803011", 6),
         (8, "Straż Miejska w Bochni", "Straże gminne i miejskie", "", "1202011", None),
         (9, "Sąd Rejonowy w Bochni", "Sądy rejonowe", "", "1202011", None)])
    b.executemany("INSERT INTO wlasciwosc VALUES (?,?,?)",
                  [(3, "1200000", "województwo"), (9, "1202011", "gmina")])
    b.commit()
    return b


def test_powiatowy_inspektorat_idzie_do_wojewodzkiego_nie_do_glownego(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    kroki = b.execute(
        "SELECT krok, organ_nazwa FROM sciezki_odwolawcze"
        " WHERE instytucja_id = 2 ORDER BY krok").fetchall()
    assert kroki[0][1] == "Wojewódzki Inspektorat Weterynarii w Krakowie"
    assert kroki[1][1] == "Wojewódzki Sąd Administracyjny w Krakowie"
    assert kroki[2][1] == "Naczelny Sąd Administracyjny"


def test_szczebel_wojewodzki_idzie_do_krajowego(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    assert b.execute(
        "SELECT organ_nazwa FROM sciezki_odwolawcze"
        " WHERE instytucja_id = 1 AND krok = 1").fetchone() \
        == ("Główny Inspektorat Weterynarii",)


def test_nadlesnictwo_bierze_dyrekcje_z_jednostki_nadrzednej(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    assert b.execute(
        "SELECT organ_nazwa FROM sciezki_odwolawcze"
        " WHERE instytucja_id = 7 AND krok = 1").fetchone() \
        == ("Regionalna Dyrekcja Lasów Państwowych w Krakowie",)


def test_straz_gminna_dostaje_sad_nie_droge_administracyjna(tmp_path):
    """Straż nie wydaje decyzji — jej rozstrzygnięciem jest mandat."""
    b = _baza(tmp_path)
    k.zastosuj(b)
    wiersz = b.execute(
        "SELECT organ_nazwa, warunek, podstawa_prawna FROM sciezki_odwolawcze"
        " WHERE instytucja_id = 8").fetchone()
    assert wiersz[0] == "Sąd Rejonowy w Bochni"
    assert "mandat" in wiersz[1]
    assert wiersz[2] == "art. 99 k.p.w."
