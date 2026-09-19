"""Dedup i UNIQUE tabel scalonych (pkt 18) oraz wersja schematu (pkt 36)."""

import sqlite3
import sys
from pathlib import Path

import pytest

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "scalanie"))
sys.path.insert(0, str(KORZEN / "kod" / "szukaj"))

import scal_bazy  # noqa: E402


def _baza(tmp_path):
    b = sqlite3.connect(tmp_path / "s.db")
    b.executescript(scal_bazy.SCHEMAT)
    return b


def test_dedup_usuwa_dokladne_dublety(tmp_path):
    b = _baza(tmp_path)
    b.executemany("INSERT INTO powiazania VALUES (?,?,?,?)", [
        (1, 2, "jednostka odwoławcza", "Sąd Okręgowy"),
        (1, 2, "jednostka odwoławcza", "Sąd Okręgowy"),  # dokładny dubel
        (1, 3, "obszar zbieżny", "Prokuratura"),
    ])
    b.executemany("INSERT INTO rachunki VALUES (?,?,?,?)", [
        (1, "dochody", "1234", ""),
        (1, "dochody", "1234", ""),  # dokładny dubel
    ])
    usuniete = scal_bazy.scal_dublety_i_zaloz_unique(b)
    assert usuniete["powiazania"] == 1
    assert usuniete["rachunki"] == 1
    assert b.execute("SELECT COUNT(*) FROM powiazania").fetchone()[0] == 2
    assert b.execute("SELECT COUNT(*) FROM rachunki").fetchone()[0] == 1


def test_unique_broni_przed_ponownym_dublem(tmp_path):
    b = _baza(tmp_path)
    b.execute("INSERT INTO powiazania VALUES (1,2,'rola','nazwa')")
    scal_bazy.scal_dublety_i_zaloz_unique(b)
    with pytest.raises(sqlite3.IntegrityError):
        b.execute("INSERT INTO powiazania VALUES (1,2,'rola','nazwa')")


def test_dedup_zachowuje_rozne_wiersze(tmp_path):
    b = _baza(tmp_path)
    b.executemany("INSERT INTO powiazania VALUES (?,?,?,?)", [
        (1, 2, "rola", "A"), (1, 2, "rola", "B"), (1, None, "rola", "C"),
    ])
    scal_bazy.scal_dublety_i_zaloz_unique(b)
    assert b.execute("SELECT COUNT(*) FROM powiazania").fetchone()[0] == 3


def test_wersja_schematu_w_metryce(tmp_path):
    b = _baza(tmp_path)
    scal_bazy.zasil_metryke(b)
    wersja = b.execute("SELECT wartosc FROM metryka WHERE klucz='schemat_wersja'").fetchone()
    assert wersja and wersja[0] == scal_bazy.WERSJA_SCHEMATU
