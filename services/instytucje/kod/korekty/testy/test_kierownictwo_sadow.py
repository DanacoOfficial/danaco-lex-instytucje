"""Testy korekty kierownictwo_sadow: wymiana wadliwego odczytu kierownictwa."""

import json
import sqlite3

import pytest

from kod.korekty import kierownictwo_sadow as k


def test_uprosc_i_znormalizuj_funkcje():
    assert k._uprosc("Zażółć") == "zazolc"
    assert k._znormalizuj_funkcje("  Prezes Sądu ") == "prezes sadu"


def test_wczytaj_odczyt_czyta_jsonl(tmp_path):
    plik = tmp_path / "a.jsonl"
    plik.write_text(json.dumps({"karta_id": 7, "nazwa": "Sąd", "osoby": []}) + "\n",
                    encoding="utf-8")
    odczyt = k.wczytaj_odczyt(str(tmp_path))
    assert odczyt == {7: {"karta_id": 7, "nazwa": "Sąd", "osoby": []}}


def test_wczytaj_odczyt_pusty_katalog(tmp_path):
    assert k.wczytaj_odczyt(str(tmp_path / "nie-ma")) == {}


def _baza():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj_zastany TEXT,"
        " tree TEXT);"
        "CREATE TABLE osoby (id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT,"
        " funkcja_norm TEXT, kieruje INTEGER, imie TEXT, nazwisko TEXT, zrodlo_url TEXT);"
    )
    baza.execute("INSERT INTO karty VALUES (100, 'Sąd Rejonowy w Kłodzku', 'sad', 'sr')")
    # Ślad wadliwego odczytu: funkcja kierownicza sądu spod adresu strony.
    baza.execute("INSERT INTO osoby(instytucja_id, funkcja, imie, nazwisko, zrodlo_url)"
                 " VALUES (100, 'Prezes Sądu', 'Wytworzył', 'Redakcja', 'http://sr.klodzko')")
    baza.commit()
    return baza


def test_slad_wadliwego_odczytu_wskazuje_wpis_spod_strony():
    baza = _baza()
    karty = k._karty_sadow(baza)
    assert k._slad_wadliwego_odczytu(baza, karty)  # niepusty — jest co wymienić


def test_zastosuj_wymienia_odczyt(monkeypatch):
    baza = _baza()
    odczyt = {100: {"nazwa": "Sąd Rejonowy w Kłodzku", "osoby": [
        {"funkcja": "Prezes Sądu", "imie": "Jan", "nazwisko": "Kowalski",
         "zrodlo_url": "http://sr.klodzko/prezes"}]}}
    monkeypatch.setattr(k, "wczytaj_odczyt", lambda katalog=None: odczyt)
    liczby = k.zastosuj(baza)
    assert liczby["usuniete"] == 1
    assert liczby["wstawione"] == 1
    osoba = baza.execute(
        "SELECT imie, nazwisko, kieruje FROM osoby WHERE instytucja_id = 100").fetchall()
    assert osoba == [("Jan", "Kowalski", 1)]


def test_zastosuj_bez_odczytu_podnosi_wyjatek(monkeypatch):
    baza = _baza()
    monkeypatch.setattr(k, "wczytaj_odczyt", lambda katalog=None: {})
    with pytest.raises(FileNotFoundError):
        k.zastosuj(baza)


def _dobry_odczyt():
    return {100: {"nazwa": "Sąd Rejonowy w Kłodzku", "osoby": [
        {"funkcja": "Prezes Sądu", "imie": "Jan", "nazwisko": "Kowalski",
         "zrodlo_url": "http://sr.klodzko/prezes"}]}}


def test_sprawdz_czysto_po_wymianie(monkeypatch):
    baza = _baza()
    monkeypatch.setattr(k, "wczytaj_odczyt", lambda katalog=None: _dobry_odczyt())
    k.zastosuj(baza)
    # Po wymianie wadliwego odczytu na urzędowy — kontrola bez zastrzeżeń.
    assert k.sprawdz(baza) == []


def test_zastosuj_powtorzony_daje_ten_sam_stan(monkeypatch):
    baza = _baza()
    monkeypatch.setattr(k, "wczytaj_odczyt", lambda katalog=None: _dobry_odczyt())
    k.zastosuj(baza)
    stan = baza.execute(
        "SELECT funkcja, imie, nazwisko, kieruje, zrodlo_url FROM osoby"
        " WHERE instytucja_id=100 ORDER BY funkcja, nazwisko").fetchall()
    # Bieg powtórzony: ślad wadliwego odczytu już zdjęty, wynik ten sam.
    k.zastosuj(baza)
    assert baza.execute(
        "SELECT funkcja, imie, nazwisko, kieruje, zrodlo_url FROM osoby"
        " WHERE instytucja_id=100 ORDER BY funkcja, nazwisko").fetchall() == stan
    assert k.sprawdz(baza) == []
