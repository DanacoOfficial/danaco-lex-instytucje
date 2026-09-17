"""Ubezpieczenia, orzekanie o niepełnosprawności i drogi — dobór organu.

Trzy rzeczy pod kontrolą: odwołanie od decyzji ZUS idzie do sądu okręgowego
właściwego dla siedziby jednostki, zespół powiatowy dostaje zespół wojewódzki
swojego województwa, a zarząd drogi — który w bazie nie ma ani jednego kodu
TERYT — trafia do kolegium przez kod odczytany z miejscowości.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sciezki_ubezpieczenia_i_orzekanie as k  # noqa: E402


def _baza(tmp_path):
    b = sqlite3.connect(tmp_path / "u.db")
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " miejscowosc TEXT, teryt_jednostki TEXT, teryt_siedziby TEXT);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, teryt TEXT);"
        "CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY,"
        " instytucja_id INTEGER, wariant INTEGER, krok INTEGER, warunek TEXT,"
        " tryb TEXT, organ_id INTEGER, organ_nazwa TEXT, podstawa_prawna TEXT,"
        " pewnosc TEXT, uwaga TEXT,"
        " UNIQUE(instytucja_id, wariant, krok, tryb));")
    b.executemany(
        "INSERT INTO karty (id, nazwa, rodzaj, miejscowosc, teryt_jednostki,"
        " teryt_siedziby) VALUES (?,?,?,?,?,?)",
        [(1, "Sąd Okręgowy w Rzeszowie", "Sądy okręgowe", "Rzeszów", "", "1863011"),
         (2, "Samorządowe Kolegium Odwoławcze w Rzeszowie",
          "Samorządowe kolegia odwoławcze", "Rzeszów", "", "1863011"),
         (3, "Wojewódzki Zespół do Spraw Orzekania o Niepełnosprawności"
             " w Województwie Podkarpackim",
          "Powiatowe zespoły do spraw orzekania o stopniu niepełnosprawności",
          "Rzeszów", "", "1863011"),
         (4, "Inspektorat ZUS w Dębicy",
          "Zakład Ubezpieczeń Społecznych – jednostki terytorialne", "Dębica",
          "", "1803011"),
         (5, "Powiatowy Zespół do Spraw Orzekania o Niepełnosprawności w Dębicy",
          "Powiatowe zespoły do spraw orzekania o stopniu niepełnosprawności",
          "Dębica", "", "1803011"),
         # Zarząd drogi bez kodu TERYT — jak w zasobie, gdzie nie ma go żaden.
         (6, "Zarząd Dróg Powiatowych w Dębicy", "Zarządy dróg powiatowych",
          "Dębica", "", ""),
         (7, "Starostwo Powiatowe w Dębicy", "Starostwa powiatowe", "Dębica",
          "", "1803011")])
    b.executemany("INSERT INTO wlasciwosc VALUES (?,?)",
                  [(1, "1803011"), (1, "1863011"), (2, "1803011"), (2, "1863011")])
    b.commit()
    return b


def test_zus_idzie_do_sadu_okregowego(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    assert b.execute(
        "SELECT organ_nazwa, pewnosc FROM sciezki_odwolawcze"
        " WHERE instytucja_id = 4 AND krok = 1").fetchone() \
        == ("Sąd Okręgowy w Rzeszowie", "z przepisu")


def test_zespol_powiatowy_dostaje_wojewodzki_swojego_wojewodztwa(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    kroki = b.execute(
        "SELECT krok, organ_nazwa FROM sciezki_odwolawcze"
        " WHERE instytucja_id = 5 ORDER BY krok").fetchall()
    assert kroki[0][1].startswith("Wojewódzki Zespół")
    assert kroki[1][1] == "Sąd Okręgowy w Rzeszowie"


def test_zespol_wojewodzki_nie_dostaje_wlasnej_sciezki(tmp_path):
    """Jego orzeczenie zaskarża się do sądu, co widnieje przy zespole powiatowym."""
    b = _baza(tmp_path)
    k.zastosuj(b)
    assert b.execute(
        "SELECT COUNT(*) FROM sciezki_odwolawcze WHERE instytucja_id = 3").fetchone()[0] == 0


def test_zarzad_drogi_bez_teryt_trafia_przez_miejscowosc(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    assert b.execute(
        "SELECT organ_nazwa FROM sciezki_odwolawcze WHERE instytucja_id = 6"
    ).fetchone() == ("Samorządowe Kolegium Odwoławcze w Rzeszowie",)
