"""Zakres spraw z tabeli właściwości rzeczowej trafia na kartę (pkt 13, 14 — rozdział części 4)."""

import sqlite3
from pathlib import Path

from kod.szukaj import silnik, wydawane

SCHEMAT = Path(__file__).resolve().parents[3] / "produkcja" / "usluga" / "schemat.sql"


def _baza(sciezka):
    b = sqlite3.connect(sciezka)
    b.executescript(SCHEMAT.read_text(encoding="utf-8"))
    b.execute("INSERT INTO karty (id, nazwa, rodzaj, grupa) VALUES (1, 'Sąd Rejonowy w Testowie',"
              " 'Sądy rejonowe', 'Sądy i komornicy')")
    b.execute("INSERT INTO wlasciwosc VALUES (1, 'Testowo', 'gmina', '1401011', '')")
    b.execute("INSERT INTO wlasciwosc_rzeczowa VALUES (1, '', '', 'sprawy cywilne i karne',"
              " '[\"cywilne\", \"karne\"]')")
    b.commit()
    b.close()


def test_karta_niesie_zakres_spraw_z_tabeli_rzeczowej(tmp_path):
    sciezka = tmp_path / "b.db"
    _baza(sciezka)
    baza = silnik.polacz(sciezka)
    rekord = silnik.karta(baza, 1)
    rzeczowa = [w for w in rekord["wlasciwosc"] if w["rodzaj_obszaru"] == "zakres spraw"]
    assert rzeczowa == [{"obszar": "", "rodzaj_obszaru": "zakres spraw", "teryt": "",
                         "zakres": "sprawy cywilne i karne", "zakres_dane": ["cywilne", "karne"]}]
    assert [w["rodzaj_obszaru"] for w in rekord["wlasciwosc"]] == ["gmina", "zakres spraw"]
    wydana = wydawane.karta(rekord)
    assert wydana["wlasciwosc"][-1]["zakres_dane"] == ["cywilne", "karne"]
