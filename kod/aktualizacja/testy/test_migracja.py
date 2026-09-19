"""Test skryptu migracji układu — na kopii, nigdy na produkcji (pkt 104, K2)."""
from __future__ import annotations

import pytest
from przybory_wydania import mala_baza

import migracja_ukladu as m
import wydania


def _stary_uklad(tmp_path):
    proj = tmp_path / "kopia-projektu"
    (proj / "kod").mkdir(parents=True)
    (proj / "kod" / "api.py").write_text("print('x')\n", encoding="utf-8")
    (proj / "produkcja" / "biezaca").mkdir(parents=True)
    mala_baza(proj / "produkcja" / "biezaca" / "instytucje.db")
    (proj / "produkcja" / "usluga").mkdir(parents=True)
    (proj / "produkcja" / "usluga" / "api_instytucje.py").write_text("x\n", encoding="utf-8")
    (proj / "produkcja" / "aktualizacje").mkdir(parents=True)
    (proj / "produkcja" / "aktualizacje" / "bieg-dawny.log").write_text("log\n", encoding="utf-8")
    return proj


def test_migracja_na_kopii_daje_uklad_wydan(tmp_path):
    proj = _stary_uklad(tmp_path)
    wynik = m.wykonaj(proj, "2026-09-18")
    wyd = proj / "wydania" / "2026-09-18-01"
    assert wyd.is_dir()
    assert (wyd / "baza" / "instytucje.db").exists()
    assert (wyd / "kod" / "api.py").exists()
    assert (wyd / "kod" / "usluga" / "api_instytucje.py").exists()
    assert wydania.czytaj_manifest(wyd)["werdykt"] == "zielony"
    # Luźne pliki aktualizacji przeniesione do dziennika wydania (pkt 104).
    assert (wyd / "dziennik" / "aktualizacje-dawne" / "bieg-dawny.log").exists()
    # Wskaźnik produkcji i archiwum dawnej produkcji.
    assert (proj / "produkcja").is_symlink()
    assert (proj / "stan-dawny-produkcja").is_dir()
    assert (proj / "robocze").is_dir()
    assert wynik["wydanie"] == "2026-09-18-01"


def test_migracja_odmawia_gdy_juz_zmigrowano(tmp_path):
    proj = _stary_uklad(tmp_path)
    m.wykonaj(proj, "2026-09-18")
    with pytest.raises(SystemExit):
        m.wykonaj(proj, "2026-09-19")


def test_plan_niczego_nie_zmienia(tmp_path, monkeypatch, capsys):
    proj = _stary_uklad(tmp_path)
    monkeypatch.setattr("sys.argv", ["migracja", "--korzen", str(proj)])
    assert m.main() == 0
    assert not (proj / "wydania").exists()  # tryb planu nie tworzy wydań


def test_wykonaj_odmawia_na_glownym_katalogu(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.argv",
                        ["migracja", "--korzen", str(m.GLOWNY_KATALOG), "--wykonaj",
                         "--rozumiem-ze-to-kopia"])
    # Główny katalog istnieje; skrypt ma odmówić mimo potwierdzenia.
    assert m.main() == 2
