# -*- coding: utf-8 -*-
"""Różnice roboczej wersji bazy wobec produkcji (pkt 49)."""

import sqlite3
import sys
from pathlib import Path

KATALOG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KATALOG))

import roznice  # noqa: E402


def _baza(sciezka, wiersze):
    c = sqlite3.connect(sciezka)
    kolumny = ", ".join(("id INTEGER PRIMARY KEY", *(f"{p} TEXT" for p in roznice.POLA)))
    c.execute(f"CREATE TABLE karty ({kolumny})")
    for w in wiersze:
        pola = ", ".join(w.keys())
        znaki = ", ".join("?" for _ in w)
        c.execute(f"INSERT INTO karty ({pola}) VALUES ({znaki})", list(w.values()))
    c.commit()
    c.close()


def test_bez_produkcji_daje_znacznik(tmp_path):
    rob = tmp_path / "rob.db"
    _baza(rob, [{"id": 1, "nazwa": "A"}])
    r = roznice.policz(str(rob), None)
    assert r.bez_produkcji is True
    assert roznice.na_slownik(r)["bez_produkcji"] is True


def test_wykrywa_dodane_zniknione_zmienione(tmp_path):
    rob = tmp_path / "rob.db"
    prod = tmp_path / "prod.db"
    _baza(prod, [
        {"id": 1, "nazwa": "Sąd A", "telefon": "+48 11 111 11 11"},
        {"id": 2, "nazwa": "Sąd B"},
    ])
    _baza(rob, [
        {"id": 1, "nazwa": "Sąd A", "telefon": "+48 22 222 22 22"},  # zmiana telefonu
        {"id": 3, "nazwa": "Sąd C"},                                  # dodana
    ])
    d = roznice.na_slownik(roznice.policz(str(rob), str(prod)))
    assert d["liczby"] == {"dodane": 1, "zniknione": 1, "zmienione": 1}
    assert d["dodane"][0]["id"] == 3
    assert d["zniknione"][0]["id"] == 2
    zm = d["zmienione"][0]
    assert zm["id"] == 1
    assert zm["pola"]["telefon"] == {"przed": "+48 11 111 11 11", "po": "+48 22 222 22 22"}


def test_puste_i_null_traktowane_jednakowo(tmp_path):
    rob = tmp_path / "rob.db"
    prod = tmp_path / "prod.db"
    _baza(prod, [{"id": 1, "nazwa": "A", "faks": ""}])
    _baza(rob, [{"id": 1, "nazwa": "A", "faks": None}])
    d = roznice.na_slownik(roznice.policz(str(rob), str(prod)))
    assert d["liczby"]["zmienione"] == 0


def test_limit_wykazu_nie_psuje_liczb(tmp_path):
    rob = tmp_path / "rob.db"
    prod = tmp_path / "prod.db"
    _baza(prod, [])
    _baza(rob, [{"id": i, "nazwa": f"K{i}"} for i in range(1, 11)])
    r = roznice.policz(str(rob), str(prod), limit_wykazu=3)
    d = roznice.na_slownik(r)
    assert d["liczby"]["dodane"] == 10       # liczba pełna
    assert len(d["dodane"]) == 3             # wykaz przycięty
