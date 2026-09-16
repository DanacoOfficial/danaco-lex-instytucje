"""Oprawa testów korekt: baza syntetyczna z kilkunastu kart.

Ścieżki odwoławcze rozstrzygają się terytorialnie, więc baza testowa musi mieć
prawdziwe kody TERYT i prawdziwe wpisy właściwości — inaczej sprawdzałaby coś
innego niż moduł robi na produkcji. Wszystko poniżej dotyczy Małopolski:
powiat krakowski (1206), miasto Kraków (1261) i jeden powiat spoza obszaru
kolegium krakowskiego, żeby dało się sprawdzić także przypadek bez przypisania.
"""

import os
import sqlite3
import sys

import pytest

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(KORZEN, "kod", "korekty"))

# id, nazwa, rodzaj, teryt jednostki, powiat, województwo
KARTY = (
    (1, "Urząd Gminy Zabierzów", "Urzędy gmin", "1206082", "krakowski", "małopolskie"),
    (2, "Urząd Miasta Krakowa", "Urzędy miast na prawach powiatu", "1261011", "Kraków",
     "małopolskie"),
    (3, "Urząd Skarbowy Kraków-Krowodrza", "Urzędy skarbowe", "1261011", "Kraków",
     "małopolskie"),
    (4, "Powiatowy Inspektorat Nadzoru Budowlanego w Krakowie",
     "Powiatowe inspektoraty nadzoru budowlanego", "1206011", "krakowski", "małopolskie"),
    (5, "Urząd Stanu Cywilnego w Zabierzowie", "Urzędy stanu cywilnego", "1206082",
     "krakowski", "małopolskie"),
    (6, "Powiatowy Urząd Pracy w Krakowie - Filia bez adresu",
     "Powiatowe Urzędy Pracy - filie", "", "", ""),
    (10, "Samorządowe Kolegium Odwoławcze w Krakowie", "Samorządowe kolegia odwoławcze",
     "1261011", "Kraków", "małopolskie"),
    # Kolegium warszawskie tylko po to, by powiat siedziby sądów krajowych nie
    # zostawał bez przypisania — moduł uznaje taki powiat za lukę i słusznie.
    (9, "Samorządowe Kolegium Odwoławcze w Warszawie", "Samorządowe kolegia odwoławcze",
     "1465011", "Warszawa", "mazowieckie"),
    (11, "Wojewódzki Sąd Administracyjny w Krakowie", "Sądy Administracyjne", "1261011",
     "Kraków", "małopolskie"),
    (12, "Naczelny Sąd Administracyjny", "Naczelny Sąd Administracyjny", "1465011",
     "Warszawa", "mazowieckie"),
    (13, "Izba Administracji Skarbowej w Krakowie", "Izby administracji skarbowej",
     "1261011", "Kraków", "małopolskie"),
    (14, "Wojewódzki Inspektorat Nadzoru Budowlanego w Krakowie",
     "Wojewódzkie Inspektoraty Nadzoru Budowlanego", "1261011", "Kraków", "małopolskie"),
    (15, "Małopolski Urząd Wojewódzki w Krakowie", "Urząd wojewódzki", "1261011", "Kraków",
     "małopolskie"),
    (20, "Sąd Rejonowy dla Krakowa-Krowodrzy", "Sądy rejonowe", "1261011", "Kraków",
     "małopolskie"),
    (21, "Sąd Okręgowy w Krakowie", "Sądy okręgowe", "1261011", "Kraków", "małopolskie"),
    (22, "Sąd Najwyższy", "Sąd Najwyższy", "1465011", "Warszawa", "mazowieckie"),
)

# instytucja, kod województwa — właściwość, po której moduł znajduje organ terenowy
WLASCIWOSC = ((11, "12"), (13, "12"), (14, "12"), (15, "12"))

POWIAZANIA = ((20, 21, "jednostka odwoławcza", "Sąd Okręgowy w Krakowie"),)

SCHEMAT = """
CREATE TABLE karty (
    id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT, powiat TEXT, wojewodztwo TEXT,
    teryt_jednostki TEXT, teryt_siedziby TEXT, jednostka_nadrzedna_id INTEGER
);
CREATE TABLE wlasciwosc (
    instytucja_id INTEGER, obszar TEXT, rodzaj_obszaru TEXT, teryt TEXT, zakres TEXT
);
CREATE TABLE powiazania (
    instytucja_id INTEGER, cel_id INTEGER, rola TEXT, cel_nazwa TEXT
);
"""


@pytest.fixture
def baza(tmp_path):
    polaczenie = sqlite3.connect(tmp_path / "proba.db")
    polaczenie.executescript(SCHEMAT)
    for kartoteka, nazwa, rodzaj, teryt, powiat, wojewodztwo in KARTY:
        polaczenie.execute(
            "INSERT INTO karty(id, nazwa, rodzaj, powiat, wojewodztwo, teryt_jednostki,"
            " teryt_siedziby) VALUES (?,?,?,?,?,?,?)",
            (kartoteka, nazwa, rodzaj, powiat, wojewodztwo, teryt, teryt),
        )
    for instytucja, kod in WLASCIWOSC:
        polaczenie.execute(
            "INSERT INTO wlasciwosc(instytucja_id, obszar, rodzaj_obszaru, teryt, zakres)"
            " VALUES (?, 'małopolskie', 'województwo', ?, '')",
            (instytucja, kod),
        )
    polaczenie.executemany(
        "INSERT INTO powiazania(instytucja_id, cel_id, rola, cel_nazwa) VALUES (?,?,?,?)",
        POWIAZANIA,
    )
    polaczenie.commit()
    return polaczenie
