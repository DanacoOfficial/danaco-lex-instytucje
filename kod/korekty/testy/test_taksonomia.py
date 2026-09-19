"""Testy taksonomii: rodzaje z worka trafiają do grup z rejestru rodzajów."""

import sqlite3

from kod.korekty import taksonomia as k


def _baza_worka():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, rodzaj TEXT, grupa TEXT, tree TEXT);"
        "CREATE TABLE katalog (rodzaj TEXT, grupa TEXT, tree TEXT);"
    )
    # Dwie karty rodzaju z rejestru (Nadleśnictwa → Środowisko…) i jedna
    # rodzaju bez przypisania — ta ma zostać w worku.
    baza.executemany(
        "INSERT INTO karty(id, rodzaj, grupa, tree) VALUES (?,?,?,?)",
        [
            (1, "Nadleśnictwa", k.WOREK, "t1"),
            (2, "Nadleśnictwa", k.WOREK, "t1"),
            (3, "Rodzaj Nieznany", k.WOREK, "t9"),
        ],
    )
    baza.execute("INSERT INTO katalog(rodzaj, grupa, tree) VALUES ('Nadleśnictwa', ?, 't1')",
                 (k.WOREK,))
    baza.execute("INSERT INTO katalog(rodzaj, grupa, tree) VALUES ('Rodzaj Nieznany', ?, 't9')",
                 (k.WOREK,))
    baza.commit()
    return baza


def test_przypisanie_przenosi_karty_z_worka_do_grupy():
    baza = _baza_worka()
    liczby = k.zastosuj(baza)
    assert isinstance(liczby, dict)
    assert liczby["przeniesionych"] == 2
    grupy = dict(baza.execute("SELECT id, grupa FROM karty").fetchall())
    assert grupy[1] == "Środowisko i gospodarka przestrzenna"
    assert grupy[2] == "Środowisko i gospodarka przestrzenna"
    # Rodzaj bez przypisania zostaje w worku — nie zgadujemy grupy.
    assert grupy[3] == k.WOREK


def test_sprawdz_zglasza_rodzaj_bez_grupy():
    baza = _baza_worka()
    k.zastosuj(baza)
    uwagi = k.sprawdz(baza)
    assert any("Rodzaj Nieznany" in u for u in uwagi)


def test_bieg_powtorzony_niczego_nie_psuje():
    baza = _baza_worka()
    k.zastosuj(baza)
    drugie = k.zastosuj(baza)
    # Za drugim razem nic już nie zostało w worku poza rodzajem bez przypisania.
    assert drugie["przeniesionych"] == 0
