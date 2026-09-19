"""Jeden plik DDL (pkt 36): schemat.sql == schemat bazy z zbuduj_baze.

Pusta baza z `produkcja/usluga/schemat.sql` ma dokładnie ten sam kształt (tabele,
kolumny, indeksy, widoki) co baza zbudowana ze źródła prawdy — oba tory budują
z jednego pliku DDL. Baza z zbuduj_baze niesie też `schemat_wersja` w metryce.
"""

import os
import sqlite3
import sys

KATALOG_KODU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KATALOG_KODU)
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "scalanie"))
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "szukaj"))

from buduj import SCIEZKA_SCHEMATU, zbuduj_baze
from test_round_trip import _syntetyczna_baza
from wypis_zrodla import wypisz


def _pusta_ze_schematu(sciezka):
    baza = sqlite3.connect(sciezka)
    with open(SCIEZKA_SCHEMATU, encoding="utf-8") as plik:
        baza.executescript(plik.read())
    return baza


def _tabele(baza):
    return sorted(
        n for (n,) in baza.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    )


def _kolumny(baza, tabela):
    return [(w[1], w[2], w[3], w[5]) for w in baza.execute("PRAGMA table_info('%s')" % tabela)]


def _obiekty(baza, typ):
    return sorted(n for (n,) in baza.execute(
        "SELECT name FROM sqlite_master WHERE type=? AND name NOT LIKE 'sqlite_%'", (typ,)))


def test_schemat_sql_zgodny_z_zbuduj_baze(tmp_path):
    zrodlowa = str(tmp_path / "syntetyczna.db")
    _syntetyczna_baza(zrodlowa)
    korzen = str(tmp_path / "zrodlo-prawdy")
    wypisz(zrodlowa, korzen)
    cel = str(tmp_path / "zbudowana.db")
    zbuduj_baze(korzen, cel)

    pusta = _pusta_ze_schematu(str(tmp_path / "pusta.db"))
    zbud = sqlite3.connect(cel)

    assert _tabele(pusta) == _tabele(zbud)
    for tabela in _tabele(pusta):
        assert _kolumny(pusta, tabela) == _kolumny(zbud, tabela), tabela
    assert _obiekty(pusta, "index") == _obiekty(zbud, "index")
    assert _obiekty(pusta, "view") == _obiekty(zbud, "view")


def test_wiezy_spelnione_na_bazie_ze_zrodla(tmp_path):
    # Docelowe więzy z DDL (FK, NOT NULL, CHECK — pkt 34) są spełnione na bazie
    # zbudowanej ze źródła: FK bez sierot, właściwość rozdzielona zgodnie z CHECK.
    zrodlowa = str(tmp_path / "syntetyczna.db")
    _syntetyczna_baza(zrodlowa)
    korzen = str(tmp_path / "zrodlo-prawdy")
    wypisz(zrodlowa, korzen)
    cel = str(tmp_path / "zbudowana.db")
    zbuduj_baze(korzen, cel)
    b = sqlite3.connect(cel)
    assert b.execute("PRAGMA foreign_key_check").fetchall() == []
    assert b.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    # CHECK rozdziału właściwości: miejscowa nie trzyma „zakres spraw".
    assert b.execute(
        "SELECT count(*) FROM wlasciwosc WHERE IFNULL(rodzaj_obszaru,'')='zakres spraw'"
    ).fetchone()[0] == 0
    # CHECK pola ustrukturyzowanego: `zakres_dane` to tablica JSON albo NULL.
    assert b.execute(
        "SELECT count(*) FROM wlasciwosc_rzeczowa "
        "WHERE zakres_dane IS NOT NULL AND substr(zakres_dane,1,1)<>'['"
    ).fetchone()[0] == 0
    # NOT NULL na kluczu dziecka egzekwowany przez DDL (wstawienie NULL odrzucone).
    import pytest  # noqa: PLC0415
    with pytest.raises(sqlite3.IntegrityError):
        b.execute("INSERT INTO komorki(instytucja_id, nazwa) VALUES (NULL, 'x')")


def test_zbuduj_baze_zapisuje_wersje_schematu(tmp_path):
    zrodlowa = str(tmp_path / "syntetyczna.db")
    _syntetyczna_baza(zrodlowa)
    korzen = str(tmp_path / "zrodlo-prawdy")
    wypisz(zrodlowa, korzen)
    cel = str(tmp_path / "zbudowana.db")
    zbuduj_baze(korzen, cel)
    zbud = sqlite3.connect(cel)
    wersja = zbud.execute("SELECT wartosc FROM metryka WHERE klucz='schemat_wersja'").fetchone()
    assert wersja and wersja[0]
