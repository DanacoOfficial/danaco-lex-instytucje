"""Testy korekty slownik_asystenta: opisy spraw wnoszone do bazy z markera."""

import sqlite3

import slownik_asystenta as k


def _baza(rodzaj="Urzędy gmin"):
    baza = sqlite3.connect(":memory:")
    baza.execute("CREATE TABLE katalog (rodzaj TEXT)")
    baza.execute("INSERT INTO katalog VALUES (?)", (rodzaj,))
    baza.commit()
    return baza


def test_zastosuj_wnosi_opisy_i_liczy_luki():
    baza = _baza()
    liczby = k.zastosuj(baza)
    assert liczby["opisow"] == len(k.OPISY)
    assert liczby["rodzajow_w_katalogu"] == 1
    assert liczby["bez_opisu"] == 0
    # Tablica opisy_rodzajow powstała i niesie opis rodzaju z katalogu.
    wiersz = baza.execute(
        "SELECT sprawy FROM opisy_rodzajow WHERE rodzaj = 'Urzędy gmin'").fetchone()
    assert wiersz is not None and wiersz[0]


def test_zastosuj_zglasza_rodzaj_bez_opisu():
    baza = _baza(rodzaj="Rodzaj Nieistniejący W Słowniku")
    liczby = k.zastosuj(baza)
    assert liczby["bez_opisu"] == 1
    uwagi = k.sprawdz(baza)
    assert any("bez opisu" in u for u in uwagi)


def test_zastosuj_powtorzony_daje_ten_sam_wynik():
    baza = _baza()
    pierwszy = k.zastosuj(baza)
    drugi = k.zastosuj(baza)
    assert pierwszy == drugi
    # Rodzaj z katalogu ma opis — nie ma zastrzeżenia „bez opisu". (Opisów spoza
    # katalogu jest wiele, bo baza testowa niesie jeden rodzaj — to nie wada.)
    assert not any("bez opisu" in u for u in k.sprawdz(baza))
