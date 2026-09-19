"""Testy zgodności kodu z bazą przy starcie usługi (pkt 98)."""
from __future__ import annotations

from kod.aktualizacja.testy.przybory_wydania import mala_baza

from kod.aktualizacja import zgodnosc


def test_zgodne_gdy_wersje_rowne(tmp_path):
    baza = mala_baza(tmp_path / "b.db", schemat="abc")
    assert zgodnosc.sprawdz_zgodnosc(baza, oczekiwana="abc") is None


def test_niezgodne_daje_komunikat(tmp_path):
    baza = mala_baza(tmp_path / "b.db", schemat="abc")
    komunikat = zgodnosc.sprawdz_zgodnosc(baza, oczekiwana="xyz")
    assert komunikat and "nie startuje" in komunikat


def test_brak_oczekiwanej_nie_blokuje(tmp_path):
    # Poza wydaniem nie ma z czym porównać — sprawna usługa nie może wtedy paść.
    baza = mala_baza(tmp_path / "b.db")
    assert zgodnosc.sprawdz_zgodnosc(baza, oczekiwana=None) is None


def test_wymus_wychodzi_przy_niezgodnosci(tmp_path):
    import pytest
    baza = mala_baza(tmp_path / "b.db", schemat="abc")
    with pytest.raises(SystemExit) as wyj:
        zgodnosc.wymus_zgodnosc_albo_wyjdz(baza, oczekiwana="inny")
    assert wyj.value.code == 1
