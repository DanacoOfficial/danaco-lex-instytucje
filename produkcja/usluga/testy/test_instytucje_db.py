# -*- coding: utf-8 -*-
"""Wydzielenie norm() i zabezpieczenie schematu na bazie serwowanej (pkt 73)."""

import os
import sys
import tempfile
from pathlib import Path

import pytest

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "produkcja" / "usluga"))

import instytucje_db as m  # noqa: E402
import normy  # noqa: E402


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
