"""Zaskarżenie czynności notariusza i komornika — dobór sądu.

Sprawdzamy trzy rzeczy, na których dobór stoi: odczyt sądu z nazwy własnej
komornika (także wtedy, gdy po nazwie miasta stoi słowo „zastępca"), zejście
po skróconym kodzie TERYT, gdy gmina ma inną cyfrę rodzaju niż obszar
właściwości, oraz to, że moduł nie dotyka kart spoza swojego zakresu.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sciezki_zawody_prawnicze as k  # noqa: E402


def _baza(tmp_path):
    b = sqlite3.connect(tmp_path / "z.db")
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT,"
        " miejscowosc TEXT, teryt_jednostki TEXT, teryt_siedziby TEXT,"
        " jednostka_nadrzedna_id INTEGER);"
        "CREATE TABLE wlasciwosc (instytucja_id INTEGER, teryt TEXT,"
        " rodzaj_obszaru TEXT, obszar TEXT);"
        "CREATE TABLE sciezki_odwolawcze (id INTEGER PRIMARY KEY,"
        " instytucja_id INTEGER, wariant INTEGER, krok INTEGER, warunek TEXT,"
        " tryb TEXT, organ_id INTEGER, organ_nazwa TEXT, podstawa_prawna TEXT,"
        " pewnosc TEXT, uwaga TEXT,"
        " UNIQUE(instytucja_id, wariant, krok, tryb));")
    b.executemany(
        "INSERT INTO karty (id, nazwa, rodzaj, miejscowosc, teryt_siedziby,"
        " jednostka_nadrzedna_id) VALUES (?,?,?,?,?,?)",
        [(1, "Sąd Rejonowy w Białymstoku", "Sądy rejonowe", "Białystok", "2061011", 3),
         (2, "Sąd Rejonowy w Piasecznie", "Sądy rejonowe", "Piaseczno", "1418043", 4),
         (3, "Sąd Okręgowy w Białymstoku", "Sądy okręgowe", "Białystok", "2061011", None),
         (4, "Sąd Okręgowy w Warszawie", "Sądy okręgowe", "Warszawa", "1465011", None),
         (5, "Komornik Sądowy przy Sądzie Rejonowym w Białymstoku zastępca Jan Nowak"
             " Kancelaria Komornicza nr I", "Komornicy sądowi", "Białystok", "", None),
         (6, "Kancelaria Notarialna Anna Kowalska", "Kancelarie notarialne",
          "Piaseczno", "1418044", None),
         (7, "Urząd Gminy Piaseczno", "Urzędy gmin", "Piaseczno", "1418044", None)])
    b.executemany("INSERT INTO wlasciwosc VALUES (?,?,?,?)",
                  [(1, "2061011", "gmina", "Białystok"),
                   (2, "1418043", "gmina", "Piaseczno")])
    b.commit()
    return b


def test_sad_komornika_z_nazwy_mimo_slowa_zastepca(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    kroki = b.execute(
        "SELECT krok, organ_nazwa FROM sciezki_odwolawcze"
        " WHERE instytucja_id = 5 ORDER BY krok").fetchall()
    assert kroki[0] == (1, "Sąd Rejonowy w Białymstoku")
    # Zażalenie idzie do okręgu nad tym rejonowym, nie do byle okręgu.
    assert kroki[1] == (2, "Sąd Okręgowy w Białymstoku")


def test_notariusz_trafia_w_okreg_mimo_innej_cyfry_rodzaju_gminy(tmp_path):
    """Kancelaria ma 1418044, obszar sądu 1418043 — ten sam Piaseczno."""
    b = _baza(tmp_path)
    k.zastosuj(b)
    assert b.execute(
        "SELECT organ_nazwa FROM sciezki_odwolawcze WHERE instytucja_id = 6"
    ).fetchone() == ("Sąd Okręgowy w Warszawie",)


def test_karty_spoza_zakresu_zostaja_nietkniete(tmp_path):
    b = _baza(tmp_path)
    k.zastosuj(b)
    assert b.execute(
        "SELECT COUNT(*) FROM sciezki_odwolawcze WHERE instytucja_id = 7").fetchone()[0] == 0


def test_bieg_powtorzony_nie_mnozy_krokow(tmp_path):
    """Łańcuch korekt bywa nanoszony ponownie — wynik ma być ten sam."""
    b = _baza(tmp_path)
    k.zastosuj(b)
    pierwsze = b.execute("SELECT COUNT(*) FROM sciezki_odwolawcze").fetchone()[0]
    k.zastosuj(b)
    assert b.execute("SELECT COUNT(*) FROM sciezki_odwolawcze").fetchone()[0] == pierwsze
