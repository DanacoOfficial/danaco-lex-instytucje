"""Kontrola świeżości źródeł (pkt 24) — czytanie `zrodla.tsv` bez sieci.

Odpytanie dane.gov.pl wymaga sieci i tu go nie ruszamy; sprawdzamy wyłącznie,
że parser wyłuskuje numer zbioru i stan danych z wiersza wykazu.
"""

import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "aktualizacja"))

import sprawdz_swiezosc  # noqa: E402

NAGLOWEK = "zrodlo\twydawca\tlicencja\tformat\tpozycji\tpola\tstan_danych\tpobrano\tuzycie\tadres\n"


def _tsv(tmp_path, wiersze):
    plik = tmp_path / "zrodla.tsv"
    plik.write_text(NAGLOWEK + "".join(wiersze), encoding="utf-8")
    return plik


def test_wyluskuje_numer_zbioru_i_stan(tmp_path):
    plik = _tsv(tmp_path, [
        "Katalog Podmiotów Publicznych (dane.gov.pl, zbiór 3520)\tCOI\tCC0\tCSV\t87\t"
        "pola\t2026-08-01\t2026-09-16\tkontakt\thttps://x\n",
    ])
    pozycje = sprawdz_swiezosc.pozycje_zrodel(plik)
    assert len(pozycje) == 1
    assert pozycje[0]["zbior"] == 3520
    assert pozycje[0]["stan_w_bazie"] == "2026-08-01"


def test_wiersz_bez_zbioru_pomijany(tmp_path):
    plik = _tsv(tmp_path, [
        "Strona instytucji\tInstytucja\t—\tHTML\t1\tpola\t2026-01-01\t2026-01-01\tkontakt\thttps://y\n",
    ])
    assert sprawdz_swiezosc.pozycje_zrodel(plik) == []


def test_stan_z_pobrania_gdy_brak_stanu_danych(tmp_path):
    plik = _tsv(tmp_path, [
        "Dane KAS (zbiór 222)\tMF\tCC0\tXLSX\t573\tpola\t\t2026-05-10\tkontakt\thttps://z\n",
    ])
    pozycje = sprawdz_swiezosc.pozycje_zrodel(plik)
    assert pozycje[0]["stan_w_bazie"] == "2026-05-10"
