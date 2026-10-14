"""Testy korekty hierarchia_i_teryt: zwierzchnictwo sądów i tożsamość terytorialna."""

import sqlite3

from kod.korekty import hierarchia_i_teryt as k


def _baza():
    baza = sqlite3.connect(":memory:")
    baza.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " jednostka_nadrzedna_id INTEGER, teryt_siedziby TEXT, teryt_jednostki TEXT,"
        " gmina TEXT, powiat TEXT, wojewodztwo TEXT);"
        "CREATE TABLE powiazania (instytucja_id INTEGER, cel_id INTEGER, rola TEXT,"
        " UNIQUE(instytucja_id, cel_id, rola));"
    )
    return baza


def test_zastosuj_podpina_garnizon_i_apelacje():
    baza = _baza()
    baza.execute("INSERT INTO karty(id, nazwa, rodzaj) VALUES"
                 " (1, 'Wojskowy Sąd Okręgowy w Poznaniu', 'Wojskowe sądy okręgowe')")
    baza.execute("INSERT INTO karty(id, nazwa, rodzaj) VALUES"
                 " (2, 'Wojskowy Sąd Garnizonowy w Poznaniu', 'Wojskowe sądy garnizonowe')")
    baza.execute("INSERT INTO karty(id, nazwa, rodzaj) VALUES (3, 'Sąd Najwyższy', 'Sąd Najwyższy')")
    baza.execute("INSERT INTO karty(id, nazwa, rodzaj) VALUES"
                 " (4, 'Sąd Apelacyjny w Poznaniu', 'Sądy apelacyjne')")
    baza.commit()
    liczby = k.zastosuj(baza)
    assert liczby["sady_wojskowe_podpiete"] == 1
    # Pod Sąd Najwyższy trafiają i sąd apelacyjny, i wojskowy sąd okręgowy.
    assert liczby["apelacje_podpiete"] == 2
    assert baza.execute(
        "SELECT jednostka_nadrzedna_id FROM karty WHERE id = 2").fetchone()[0] == 1
    assert baza.execute(
        "SELECT jednostka_nadrzedna_id FROM karty WHERE id = 4").fetchone()[0] == 3
    assert baza.execute(
        "SELECT jednostka_nadrzedna_id FROM karty WHERE id = 1").fetchone()[0] == 3
    # Powiązania odwoławcze: garnizon→okręg, apelacja→SN, okręg wojskowy→SN.
    assert baza.execute(
        "SELECT COUNT(*) FROM powiazania WHERE rola = 'jednostka odwoławcza'").fetchone()[0] == 3


def test_zastosuj_uzupelnia_teryt_miasta_i_gmine():
    baza = _baza()
    # Miasto na prawach powiatu: powiat >= 61, gmina miejska (ostatnia cyfra 1).
    baza.execute("INSERT INTO karty(id, nazwa, rodzaj, teryt_siedziby) VALUES"
                 " (1, 'Urząd Miasta Krakowa', 'Urzędy miast na prawach powiatu', '1261011')")
    # Urząd gminy bez nazwy gminy, ale z kodem — nazwę bierze od karty wzorcowej.
    baza.execute("INSERT INTO karty(id, nazwa, rodzaj, teryt_jednostki, gmina, powiat,"
                 " wojewodztwo) VALUES (2, 'USC Zabierzów', 'Urzędy stanu cywilnego',"
                 " '1206082', 'Zabierzów', 'krakowski', 'małopolskie')")
    baza.execute("INSERT INTO karty(id, nazwa, rodzaj, teryt_jednostki, gmina) VALUES"
                 " (3, 'Urząd Gminy Zabierzów', 'Urzędy gmin', '1206082', '')")
    baza.commit()
    liczby = k.zastosuj(baza)
    assert liczby["teryt_jednostki_miast"] == 1
    assert baza.execute(
        "SELECT teryt_jednostki FROM karty WHERE id = 1").fetchone()[0] == "1261011"
    assert liczby["gmina_uzupelniona"] == 1
    assert baza.execute("SELECT gmina FROM karty WHERE id = 3").fetchone()[0] == "Zabierzów"


def test_zastosuj_powtorzony_nic_nie_zmienia():
    baza = _baza()
    baza.execute("INSERT INTO karty(id, nazwa, rodzaj) VALUES (3, 'Sąd Najwyższy', 'Sąd Najwyższy')")
    baza.execute("INSERT INTO karty(id, nazwa, rodzaj) VALUES"
                 " (4, 'Sąd Apelacyjny w Poznaniu', 'Sądy apelacyjne')")
    baza.commit()
    k.zastosuj(baza)
    assert k.zastosuj(baza)["apelacje_podpiete"] == 0
    assert isinstance(k.sprawdz(baza), list)
