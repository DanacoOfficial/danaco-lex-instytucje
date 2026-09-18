"""Oczyszczanie pobranego materiału ze śladów cudzego wydawcy.

Twarde wymaganie Operatora: w zasobie nie ma prawa być odnośnika do cudzego
serwisu ani cudzej noty — ani w treści karty, ani w warstwie indeksowej.
Te próby pilnują reguły na materiale w takim kształcie, w jakim przychodzi
od wydawcy.
"""

import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "pobieranie"))

import oczysc_zrodla as oz  # noqa: E402


def test_nota_cudzego_wydawcy_znika():
    tekst = "Sąd Rejonowy w Bolesławcu\nWolters Kluwer Polska sp. z o.o.\nul. Sądowa 1"
    czysty = oz.oczysc_tekst(tekst)
    assert "Wolters" not in czysty
    assert "Sądowa 1" in czysty


def test_odnosnik_i_licznik_odwiedzin_znikaja():
    tekst = ("Urząd Gminy\nhttps://przyklad.example/instytucja/123\n"
             "www.przyklad.example\nliczba odwiedzin: 4211")
    czysty = oz.oczysc_tekst(tekst)
    assert "http" not in czysty
    assert "www." not in czysty


def test_skrypt_pomiarowy_znika():
    tekst = "Dane jednostki\nga('create', 'UA-1', 'auto');\nreszta"
    assert "ga('create'" not in oz.oczysc_tekst(tekst)


def test_tresc_merytoryczna_zostaje():
    tekst = "Prezes sądu: Jan Kowalski\nSekretariat: pokój 214"
    assert oz.oczysc_tekst(tekst) == tekst


def test_opis_zrodla_zamiast_odnosnika():
    """Pochodzenie ma być nazwane słowami, nie adresem cudzego serwisu."""
    assert oz.opis_zrodla("https://dane.gov.pl/zbior/3520") \
        == "zbiór otwarty administracji publicznej"
    assert oz.opis_zrodla("https://wybory.gov.pl/x") == "wykaz Państwowej Komisji Wyborczej"
    assert oz.opis_zrodla("https://przyklad.example") == "strona własna jednostki"
    assert oz.opis_zrodla("") == ""


def test_oczyszczenie_rekordu_zostawia_adres_jednostki():
    """Adres strony samej jednostki jest jej daną, nie cudzym odnośnikiem."""
    rekord = {"nazwa": "Urząd Gminy", "www": "https://ugruja.pl",
              "tekst": "Opis ze strony\nWolters Kluwer\nhttps://inny.example/x",
              "zrodlo_url": "https://dane.gov.pl/zbior/1"}
    wynik = dict(rekord)
    zmieniony = oz.oczysc_rekord(wynik)
    assert zmieniony is True
    assert wynik["www"] == "https://ugruja.pl"
    assert "Wolters" not in wynik["tekst"]
    assert "inny.example" not in wynik["tekst"]
