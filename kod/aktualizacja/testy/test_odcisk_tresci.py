"""Znamię treści kart — bramka ma widzieć poprawkę wartości, nie tylko liczb.

Wydzielenie adresu wklejonego w nazwę zmieniło 135 kart bez ruszania liczby
wierszy; bramka odczytała to jako bieg pusty i odmówiła podmiany. Te testy
pilnują, żeby luka nie wróciła.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bramka_bazy  # noqa: E402


def _baza(nazwa):
    b = sqlite3.connect(nazwa)
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, ulica TEXT)")
    b.executemany("INSERT INTO karty VALUES (?, ?, ?)",
                  [(1, "Urząd Miasta Podzamek 28", ""), (2, "Starostwo", "Rynek 1")])
    b.commit()
    return b


def test_odcisk_lapie_zmiane_wartosci(tmp_path):
    a = _baza(tmp_path / "a.db")
    b = _baza(tmp_path / "b.db")
    assert bramka_bazy.odcisk_tresci(a) == bramka_bazy.odcisk_tresci(b)
    b.execute("UPDATE karty SET nazwa = 'Urząd Miasta', ulica = 'Podzamek 28' WHERE id = 1")
    b.commit()
    assert bramka_bazy.odcisk_tresci(a) != bramka_bazy.odcisk_tresci(b)


def test_odcisk_milczy_bez_tabeli(tmp_path):
    """Baza bez kart nie wywraca porównania — zwraca pusty znak."""
    assert bramka_bazy.odcisk_tresci(sqlite3.connect(tmp_path / "c.db")) == ""


def test_odcisk_obejmuje_warstwy_poza_kartami(tmp_path):
    """Poprawka w ścieżce odwoławczej też jest zmianą — nie tylko w kartach."""
    a, b = _baza(tmp_path / "d.db"), _baza(tmp_path / "e.db")
    for baza in (a, b):
        baza.execute("CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY,"
                     " organ_nazwa TEXT)")
        baza.execute("INSERT INTO sciezki_odwolawcze VALUES (1, 'Urząd Wojewódzki')")
        baza.commit()
    assert bramka_bazy.odcisk_tresci(a) == bramka_bazy.odcisk_tresci(b)
    b.execute("UPDATE sciezki_odwolawcze SET organ_nazwa = 'Wojewoda'")
    b.commit()
    assert bramka_bazy.odcisk_tresci(a) != bramka_bazy.odcisk_tresci(b)
