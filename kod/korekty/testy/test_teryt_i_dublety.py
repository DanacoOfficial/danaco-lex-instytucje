"""Testy korekty teryt_i_dublety: tożsamość terytorialna i brak wykazu TERYT."""

import sqlite3

import pytest

import teryt_i_dublety as k


def test_bez_ogonkow_i_zgodne_pole():
    assert k._bez_ogonkow("Zabłocie Świętej") == "zablocie swietej"
    assert k._zgodne_pole("a", "") is True
    assert k._zgodne_pole("a", "a") is True
    assert k._zgodne_pole("a", "b") is False


def test_ta_sama_nazwa_dopuszcza_miejscownik():
    assert k._ta_sama_nazwa("zabierzow", "zabierzowie") is True
    assert k._ta_sama_nazwa("krakow", "wroclaw") is False


def test_rozbior_nazwy_wydziela_trzon_i_teryt():
    trzon, rodzaje, woj, powiat = k._rozbior_nazwy(
        "Urząd Gminy Zabierzów (małopolskie, krakowski)")
    assert trzon == "zabierzow"
    assert "2" in rodzaje  # gmina wiejska dopuszczalna
    assert woj == "malopolskie"
    assert powiat == "krakowski"


def test_najnowszy_zwraca_none_dla_pustego_katalogu(tmp_path):
    assert k._najnowszy(str(tmp_path), k.WZORZEC_TERC) is None


def test_wykaz_brak_gdy_nie_ma_plikow(tmp_path):
    with pytest.raises(k.Wykaz.Brak):
        k.Wykaz(katalog=str(tmp_path))


def test_zastosuj_bez_wykazu_pomija(tmp_path, monkeypatch):
    monkeypatch.setattr(k, "KATALOG_WYKAZU", str(tmp_path))
    baza = sqlite3.connect(":memory:")
    baza.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, rodzaj TEXT,"
                 " teryt_siedziby TEXT, miejscowosc TEXT)")
    baza.commit()
    liczby = k.zastosuj(baza)
    assert liczby.get("pominiety") == 1
    assert "brak wykazu TERYT" in liczby["powod"]
