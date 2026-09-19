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
    assert d["liczby"]["dodane"] == 1
    assert d["liczby"]["zniknione"] == 1
    assert d["liczby"]["zmienione"] == 1
    assert d["liczby"]["komorki_zmienione"] == 0
    assert d["liczby"]["osoby_zmienione"] == 0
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


def _baza_z_komorkami_osobami(sciezka, karty, komorki, osoby):
    c = sqlite3.connect(sciezka)
    kol_k = ", ".join(("id INTEGER PRIMARY KEY", *(f"{p} TEXT" for p in roznice.POLA)))
    c.execute(f"CREATE TABLE karty ({kol_k})")
    for w in karty:
        pola = ", ".join(w.keys()); znaki = ", ".join("?" for _ in w)
        c.execute(f"INSERT INTO karty ({pola}) VALUES ({znaki})", list(w.values()))
    kol_ko = ", ".join(("id INTEGER PRIMARY KEY", "instytucja_id INTEGER",
                        *(f"{p} TEXT" for p in roznice.POLA_KOMORKI)))
    c.execute(f"CREATE TABLE komorki ({kol_ko})")
    for w in komorki:
        pola = ", ".join(w.keys()); znaki = ", ".join("?" for _ in w)
        c.execute(f"INSERT INTO komorki ({pola}) VALUES ({znaki})", list(w.values()))
    kol_o = ", ".join(("id INTEGER PRIMARY KEY", "instytucja_id INTEGER",
                       *(f"{p} TEXT" for p in roznice.POLA_OSOBY)))
    c.execute(f"CREATE TABLE osoby ({kol_o})")
    for w in osoby:
        pola = ", ".join(w.keys()); znaki = ", ".join("?" for _ in w)
        c.execute(f"INSERT INTO osoby ({pola}) VALUES ({znaki})", list(w.values()))
    c.commit(); c.close()


def test_roznice_obejmuja_komorki_i_osoby(tmp_path):
    """Zarzut 9: widok zmian pokazuje też komórki (wydziały) i osoby."""
    rob = tmp_path / "rob.db"; prod = tmp_path / "prod.db"
    _baza_z_komorkami_osobami(
        prod,
        karty=[{"id": 1, "nazwa": "Sąd A"}],
        komorki=[{"id": 10, "instytucja_id": 1, "nazwa": "I Wydział", "telefon": "+48 11 111 11 11"}],
        osoby=[{"id": 100, "instytucja_id": 1, "nazwisko": "Kowalska", "funkcja": "prezes"}])
    _baza_z_komorkami_osobami(
        rob,
        karty=[{"id": 1, "nazwa": "Sąd A"}],
        komorki=[{"id": 10, "instytucja_id": 1, "nazwa": "I Wydział", "telefon": "+48 22 222 22 22"}],
        osoby=[{"id": 100, "instytucja_id": 1, "nazwisko": "Nowak", "funkcja": "prezes"}])
    d = roznice.na_slownik(roznice.policz(str(rob), str(prod)))
    assert d["liczby"]["komorki_zmienione"] == 1
    assert d["liczby"]["osoby_zmienione"] == 1
    assert d["komorki"]["zmienione"][0]["pola"]["telefon"]["po"] == "+48 22 222 22 22"
    assert d["osoby"]["zmienione"][0]["pola"]["nazwisko"]["po"] == "Nowak"


def test_liczby_stan_rowne_liczbom_zmian(tmp_path):
    """Zarzut 8: liczby z limit_wykazu=0 (pasek stanu) = liczby pełnego wykazu."""
    rob = tmp_path / "rob.db"; prod = tmp_path / "prod.db"
    _baza(prod, [{"id": 1, "nazwa": "A", "telefon": "+48 11 111 11 11"}])
    _baza(rob, [{"id": 1, "nazwa": "A", "telefon": "+48 22 222 22 22"},
                {"id": 2, "nazwa": "B"}])
    stan = roznice.policz(str(rob), str(prod), limit_wykazu=0).liczby()
    zmiany = roznice.na_slownik(roznice.policz(str(rob), str(prod)))["liczby"]
    assert stan == zmiany
    assert stan["dodane"] == 1 and stan["zmienione"] == 1
