# -*- coding: utf-8 -*-
"""Wydzielenie norm() i zabezpieczenie schematu na bazie serwowanej (pkt 73)."""

import os
import sys
import tempfile
from pathlib import Path

import pytest

KORZEN = Path(__file__).resolve().parents[3]

from produkcja.usluga import instytucje_db as m
from produkcja.usluga import normy


def test_norm_wydzielony_i_zgodny():
    # norm dostępny z modułu wspólnego i wciąż z instytucje_db (zgodność wstecz).
    assert m.norm is normy.norm
    assert normy.norm("Łódź Śródmieście") == "lodz srodmiescie"
    assert normy.norm(None) == ""


def _nowa_baza(path):
    return m.BazaInstytucji(path)


def test_schemat_zaklada_sie_na_pustej_bazie():
    p = os.path.join(tempfile.mkdtemp(), "nowa.db")
    b = _nowa_baza(p)
    try:
        assert b.polaczenie.execute("SELECT COUNT(*) FROM jednostki").fetchone()[0] == 0
    finally:
        b.zamknij()


def test_odmowa_schematu_na_bazie_zasilonej():
    p = os.path.join(tempfile.mkdtemp(), "zasilona.db")
    b = _nowa_baza(p)
    b.zapisz_jednostke({"rodzaj": "sad", "szczebel": "rejonowy", "nazwa": "Sąd Testowy",
                        "zrodlo_url": "https://x", "pobrano": m.teraz()})
    b.zatwierdz()
    b.zamknij()
    # Ponowne otwarcie z domyślnym inicjuj=True musi odmówić — to jest ochrona
    # przed wykonaniem schematu na bazie w użyciu.
    with pytest.raises(m.BazaSerwowanaError):
        m.BazaInstytucji(p)


def test_wymus_pozwala_na_swiadoma_migracje():
    p = os.path.join(tempfile.mkdtemp(), "migracja.db")
    b = _nowa_baza(p)
    b.zapisz_jednostke({"rodzaj": "sad", "szczebel": "rejonowy", "nazwa": "Sąd Testowy",
                        "zrodlo_url": "https://x", "pobrano": m.teraz()})
    b.zatwierdz()
    b.zamknij()
    b2 = m.BazaInstytucji(p, inicjuj=False)
    try:
        b2.utworz_schemat(wymus=True)  # nie podnosi wyjątku
        assert b2.polaczenie.execute("SELECT COUNT(*) FROM jednostki").fetchone()[0] == 1
    finally:
        b2.zamknij()


def test_istniejaca_baza_ze_schematem_otwiera_sie_bez_wyjatku():
    """Baza z tabelami, jeszcze nie zasilona: DDL (bez `IF NOT EXISTS`) nie idzie drugi raz."""
    p = os.path.join(tempfile.mkdtemp(), "istniejaca.db")
    _nowa_baza(p).zamknij()
    b = m.BazaInstytucji(p)
    try:
        slownik = b.polaczenie.execute(
            "SELECT COUNT(*) FROM slownik_wlasciwosci_rzeczowej").fetchone()[0]
        assert slownik == len(m.WLASCIWOSC_RZECZOWA)
        indeksy = {w[1] for w in b.polaczenie.execute(
            "PRAGMA index_list('slownik_wlasciwosci_rzeczowej')")}
        assert "ux_slownik_rzeczowej_kod" in indeksy
    finally:
        b.zamknij()


def test_nowy_wiersz_ma_id_w_schemacie_wiernym_produkcji():
    """`id` w `schemat.sql` nie jest aliasem rowid — zapis nadaje je jawnie."""
    p = os.path.join(tempfile.mkdtemp(), "id.db")
    b = _nowa_baza(p)
    try:
        bieg = b.zacznij_bieg("proba")
        jid = b.zapisz_jednostke({"rodzaj": "sad", "szczebel": "rejonowy",
                                  "nazwa": "Sąd Testowy", "zrodlo_url": "https://x",
                                  "pobrano": m.teraz()}, bieg)
        b.zakoncz_bieg(bieg)
        assert b.polaczenie.execute(
            "SELECT COUNT(*) FROM jednostki WHERE id = ?", (jid,)).fetchone()[0] == 1
        assert b.polaczenie.execute(
            "SELECT nowe FROM biegi_aktualizacji WHERE id = ?", (bieg,)).fetchone()[0] in (1, "1")
    finally:
        b.zamknij()
