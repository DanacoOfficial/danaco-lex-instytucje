"""Ścieżka odwoławcza na karcie — warianty osobno, kroki w kolejności.

Warstwa powstała, ale karta jej nie wydawała: dane leżały w bazie i widział je
wyłącznie licznik na stronie głównej. Ten test pilnuje, żeby karta je niosła.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scalanie"))

import silnik  # noqa: E402


def _baza(tmp_path):
    b = sqlite3.connect(tmp_path / "s.db")
    b.row_factory = sqlite3.Row
    b.execute(
        "CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY, instytucja_id INTEGER,"
        " wariant INTEGER, krok INTEGER, warunek TEXT, tryb TEXT, organ_id INTEGER,"
        " organ_nazwa TEXT, podstawa_prawna TEXT, pewnosc TEXT, uwaga TEXT)")
    b.executemany(
        "INSERT INTO sciezki_odwolawcze VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [(1, 7, 1, 2, None, "skarga_wsa", 5, "WSA w Krakowie", "p.p.s.a.", "z przepisu", None),
         (2, 7, 1, 1, None, "odwolanie_kpa", 4, "Wojewoda Małopolski", "k.p.a.", "z przepisu", None),
         (3, 7, 2, 1, "gdy sprawa cywilna", "powodztwo", 6, "Sąd Rejonowy", "k.c.", "z przepisu", None)])
    b.commit()
    return b


def test_warianty_i_kolejnosc_krokow(tmp_path):
    warianty = silnik.sciezka_odwolawcza(_baza(tmp_path), 7)
    assert [w["wariant"] for w in warianty] == [1, 2]
    assert [k["krok"] for k in warianty[0]["kroki"]] == [1, 2]
    assert warianty[0]["kroki"][0]["organ_nazwa"] == "Wojewoda Małopolski"
    assert warianty[1]["warunek"] == "gdy sprawa cywilna"


def test_baza_bez_warstwy_daje_pusty_wykaz(tmp_path):
    """Starsza produkcja nie ma tej tabeli — karta ma wyjść, nie wywrócić się."""
    assert silnik.sciezka_odwolawcza(sqlite3.connect(tmp_path / "p.db"), 7) == []
