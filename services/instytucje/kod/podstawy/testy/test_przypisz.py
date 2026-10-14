"""Zapis podstaw prawnych do bazy: wiązanie po nazwie, luki i akt nie w mocy."""

from kod.podstawy import przypisz_podstawy
import pytest
from kod.podstawy.testy.przybory_podstaw import AKT_PROKURATURY, AKT_SADY, AKT_SKARBOWE

METRYKI = {
    "DU/2026/492": {
        "title": "Obwieszczenie w sprawie ustalenia siedzib i obszarów właściwości sądów",
        "displayAddress": "Dz.U. 2026 poz. 492", "year": 2026, "pos": 492,
        "promulgation": "2026-04-09", "status": "obowiązujący", "inForce": "IN_FORCE",
        "references": {"Tekst jednolity dla aktu": [{"id": "DU/2018/2548"}]},
    },
    "DU/2026/351": {
        "title": "Obwieszczenie w sprawie siedzib i obszarów właściwości prokuratur",
        "displayAddress": "Dz.U. 2026 poz. 351", "year": 2026, "pos": 351,
        "promulgation": "2026-03-17", "status": "obowiązujący", "inForce": "IN_FORCE",
        "references": {},
    },
    "DU/2024/785": {
        "title": "Obwieszczenie w sprawie utworzenia wojewódzkich sądów administracyjnych",
        "displayAddress": "Dz.U. 2024 poz. 785", "year": 2024, "pos": 785,
        "promulgation": "2024-05-24", "status": "uchylony", "inForce": "NOT_IN_FORCE",
        "references": {},
    },
    "DU/2022/361": {
        "title": "Obwieszczenie w sprawie terytorialnego zasięgu działania",
        "displayAddress": "Dz.U. 2022 poz. 361", "year": 2022, "pos": 361,
        "promulgation": "2022-02-11", "status": "obowiązujący", "inForce": "IN_FORCE",
        "references": {},
    },
    "DU/2026/395": {
        "title": "Rozporządzenie zmieniające rozporządzenie w sprawie zasięgu działania",
        "displayAddress": "Dz.U. 2026 poz. 395", "year": 2026, "pos": 395,
        "promulgation": "2026-03-24", "entryIntoForce": "2026-03-25",
        "status": "obowiązujący", "inForce": "IN_FORCE", "references": {},
    },
}

TEKSTY = {
    "DU/2026/492": AKT_SADY,
    "DU/2026/351": AKT_PROKURATURY,
    "DU/2022/361": AKT_SKARBOWE,
    "DU/2026/395": (
        "§ 1. W rozporządzeniu (Dz. U. z 2022 r. poz. 361) w załączniku nr 2 lp. 301 "
        "otrzymuje brzmienie: 301 Naczelnik Urzędu Skarbowego w Końskich powiat konecki"
    ),
}


@pytest.fixture
def bez_sieci(monkeypatch):
    """Podstawia treść i metrykę aktu w miejsce wywołań do API ELI i Tiki."""
    monkeypatch.setattr(przypisz_podstawy.eli, "metadane",
                        lambda eli_id, *_, **__: METRYKI[eli_id])
    monkeypatch.setattr(przypisz_podstawy.eli, "tekst",
                        lambda eli_id, *_, **__: przypisz_podstawy.eli.ujednolic(TEKSTY[eli_id]))


def test_karta_dostaje_akt_wraz_z_jednostka_redakcyjna(baza, bez_sieci):
    przypisz_podstawy.przypisz(baza, "/nieistotne", pobrano="2026-09-16")
    wiersz = baza.execute(
        "SELECT eli, jednostka_redakcyjna, zakres, data_wejscia_w_zycie, zrodlo_daty,"
        " tekst_jednolity_dla FROM podstawy_prawne WHERE instytucja_id = 1"
    ).fetchone()
    assert wiersz == ("DU/2026/492", "§ 3", "siedziba i obszar właściwości",
                      "2019-01-01", "treść aktu", "DU/2018/2548")


def test_data_z_api_ma_pierwszenstwo_przed_trescia(baza, bez_sieci):
    przypisz_podstawy.przypisz(baza, "/nieistotne")
    wiersz = baza.execute(
        "SELECT data_wejscia_w_zycie, zrodlo_daty FROM podstawy_prawne"
        " WHERE instytucja_id = 6 AND eli = 'DU/2026/395'"
    ).fetchone()
    assert wiersz == ("2026-03-25", "API ELI")


def test_akt_nie_w_mocy_nie_wchodzi_do_bazy(baza, bez_sieci):
    sprawozdanie = przypisz_podstawy.przypisz(baza, "/nieistotne")
    assert baza.execute(
        "SELECT COUNT(*) FROM podstawy_prawne WHERE eli = 'DU/2024/785'"
    ).fetchone()[0] == 0
    pominiete = [a for a in sprawozdanie["akty"] if a.get("pominieto")]
    assert [a["eli"] for a in pominiete] == ["DU/2024/785"]


def test_skrot_w_nazwie_miejscowosci_nie_rozrywa_powiazania(baza, bez_sieci):
    przypisz_podstawy.przypisz(baza, "/nieistotne")
    assert baza.execute(
        "SELECT nazwa_w_akcie FROM podstawy_prawne WHERE instytucja_id = 5"
    ).fetchone()[0] == "Prokuratura Rejonowa w Nakle n. Notecią"


def test_karta_niewymieniona_w_akcie_zostaje_bez_podstawy(baza, bez_sieci):
    sprawozdanie = przypisz_podstawy.przypisz(baza, "/nieistotne")
    assert baza.execute(
        "SELECT COUNT(*) FROM podstawy_prawne WHERE instytucja_id = 8"
    ).fetchone()[0] == 0
    assert "Sąd Rejonowy w Koszalinie" in sprawozdanie["luki"]["DU/2026/492"]


def test_powtorne_uruchomienie_nie_mnozy_wierszy(baza, bez_sieci):
    przypisz_podstawy.przypisz(baza, "/nieistotne")
    pierwsze = baza.execute("SELECT COUNT(*) FROM podstawy_prawne").fetchone()[0]
    przypisz_podstawy.przypisz(baza, "/nieistotne")
    assert baza.execute("SELECT COUNT(*) FROM podstawy_prawne").fetchone()[0] == pierwsze
