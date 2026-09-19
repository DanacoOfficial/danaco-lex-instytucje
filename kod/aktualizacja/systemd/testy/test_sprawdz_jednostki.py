# -*- coding: utf-8 -*-
"""Warta porównania jednostek systemd repo ↔ /etc (pkt 61)."""

import os
import sys
from pathlib import Path

KATALOG_MODULU = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KATALOG_MODULU))

import sprawdz_jednostki as s  # noqa: E402


def _zapisz(sciezka: Path, tresc: str):
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    sciezka.write_text(tresc, encoding="utf-8")


def test_wykrywa_zgodnosc_brak_i_rozjazd(tmp_path):
    repo = tmp_path / "repo"
    etc = tmp_path / "etc"
    # api.service zgodny; drop-in nie wdrożony; szukaj rozjechany.
    _zapisz(repo / "danaco-instytucje-api.service", "A\n")
    _zapisz(etc / "danaco-instytucje-api.service", "A\n")
    _zapisz(repo / "danaco-instytucje-api.service.d/pamiec.conf", "MEM\n")
    _zapisz(repo / "danaco-instytucje-szukaj.service.wzor", "NOWY\n")
    _zapisz(etc / "danaco-instytucje-szukaj.service", "STARY\n")

    lista = s.roznice(str(repo), str(etc))
    wg_celu = {os.path.basename(r.plik_etc): r.rodzaj for r in lista}
    # api zgodny — nie ma go na liście różnic
    assert "danaco-instytucje-api.service" not in [os.path.basename(r.plik_etc) for r in lista]
    assert wg_celu["pamiec.conf"] == "brak_w_etc"
    assert wg_celu["danaco-instytucje-szukaj.service"] == "rozna_tresc"


def test_wykrywa_pozostalosc_przed_procesami(tmp_path):
    repo = tmp_path / "repo"
    etc = tmp_path / "etc"
    _zapisz(repo / "danaco-instytucje-api.service", "A\n")
    _zapisz(etc / "danaco-instytucje-api.service", "A\n")
    _zapisz(etc / "danaco-instytucje-szukaj.service.przed-procesami", "STARE\n")
    lista = s.roznice(str(repo), str(etc))
    assert any(r.rodzaj == "pozostalosc" and "przed-procesami" in r.plik_etc for r in lista)


def test_wszystko_zgodne_daje_pusto(tmp_path):
    repo = tmp_path / "repo"
    etc = tmp_path / "etc"
    _zapisz(repo / "danaco-instytucje-api.service", "A\n")
    _zapisz(etc / "danaco-instytucje-api.service", "A\n")
    assert s.roznice(str(repo), str(etc)) == []
