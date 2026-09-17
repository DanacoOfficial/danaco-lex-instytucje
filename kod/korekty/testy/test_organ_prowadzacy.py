"""Organ prowadzący — dowiązanie po nazwie, a gdy jej brak, po kodzie TERYT.

Kolumny `gmina` i `powiat` bywają przy karcie puste; kod TERYT siedziby mówi
wtedy to samo, tylko liczbami. Bez tego wejścia 448 jednostek zostawało bez
zwierzchnika mimo kompletu danych w bazie.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import organ_prowadzacy as k  # noqa: E402


def _baza(tmp_path):
    b = sqlite3.connect(tmp_path / "g.db")
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " gmina TEXT, powiat TEXT, teryt_jednostki TEXT, teryt_siedziby TEXT,"
        " jednostka_nadrzedna_id INTEGER);"
        "CREATE TABLE powiazania (instytucja_id INTEGER, cel_id INTEGER,"
        " rola TEXT, cel_nazwa TEXT);")
    b.executemany(
        "INSERT INTO karty (id, nazwa, rodzaj, gmina, powiat, teryt_jednostki,"
        " teryt_siedziby, jednostka_nadrzedna_id) VALUES (?,?,?,?,?,?,?,?)",
        [(1, "Urząd Gminy Ruja", "Urzędy gmin", "Ruja", "legnicki", "", "0210052", None),
         (2, "Starostwo Powiatowe w Legnicy", "Starostwa powiatowe", "",
          "legnicki", "", "0210011", None),
         # Karta bez nazwy gminy — dowiązanie musi pójść po kodzie.
         (3, "Gminny Ośrodek Pomocy Społecznej", "Ośrodki pomocy społecznej",
          "", "", "", "0210052", None),
         (4, "Powiatowe Centrum Pomocy Rodzinie", "Powiatowe Centra Pomocy Rodzinie",
          "", "", "", "0210011", None)])
    b.commit()
    return b


def test_dowiazanie_po_teryt_gdy_brak_nazwy_gminy(tmp_path):
    b = _baza(tmp_path)
    liczby = k.zastosuj(b)
    assert liczby["z_teryt"] == 2
    assert b.execute(
        "SELECT jednostka_nadrzedna_id FROM karty WHERE id = 3").fetchone() == (1,)
    assert b.execute(
        "SELECT jednostka_nadrzedna_id FROM karty WHERE id = 4").fetchone() == (2,)


def test_bieg_powtorzony_nie_zmienia_wyniku(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    assert k.zastosuj(b)["z_teryt"] == 0
