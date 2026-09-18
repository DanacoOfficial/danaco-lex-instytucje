"""Kontrola dubletów: wskazuje pary do przejrzenia, nigdy ich nie scala.

Rozróżnienie jest tu całą treścią modułu. Dwie jednostki pod jednym adresem
o zbliżonej nazwie są w tej bazie normalne (centrum pomocy rodzinie i zespół
orzekania w jednym budynku), więc kontrola ma je pokazać człowiekowi, a nie
usunąć za niego.
"""

import sqlite3
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "kontrola"))
sys.path.insert(0, str(KORZEN / "kod" / "korekty"))

import dublety  # noqa: E402


def _baza(tmp_path):
    sciezka = tmp_path / "d.db"
    b = sqlite3.connect(sciezka)
    b.executescript(
        "CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, nazwa_norm TEXT,"
        " miejscowosc TEXT, miejscowosc_norm TEXT, ulica TEXT, rodzaj TEXT,"
        " telefon TEXT DEFAULT '', email TEXT DEFAULT '', www TEXT DEFAULT '',"
        " nip TEXT DEFAULT '', regon TEXT DEFAULT '', tabela_zastana TEXT DEFAULT '');")
    b.executemany(
        "INSERT INTO karty (id, nazwa, nazwa_norm, miejscowosc, miejscowosc_norm,"
        " ulica, rodzaj, telefon, nip, regon) VALUES (?,?,?,?,?,?,?,?,?,?)",
        [(1, "Urząd Gminy Ruja", "urzad gminy ruja", "Ruja", "ruja", "Ruja 23",
          "Urzędy gmin", "+48 76 858 04 11", "6911003023", "000544290"),
         (2, "Urząd Gminy Ruja", "urzad gminy ruja", "Ruja", "ruja", "Ruja 23",
          "Urzędy gmin", "+48 76 858 04 11", "6911003023", "000544290"),
         # Dwie różne jednostki pod jednym adresem — kontrola ma je pokazać,
         # ale z oceną, która nie każe ich scalać.
         (3, "Powiatowe Centrum Pomocy Rodzinie", "powiatowe centrum pomocy rodzinie",
          "Będzin", "bedzin", "Krasickiego 17", "Powiatowe Centra Pomocy Rodzinie",
          "+48 32 267 81 08", "6252121110", "276291785"),
         (4, "Zespół do Spraw Orzekania o Niepełnosprawności",
          "zespol do spraw orzekania o niepelnosprawnosci", "Będzin", "bedzin",
          "Krasickiego 17", "Powiatowe zespoły do spraw orzekania o stopniu"
          " niepełnosprawności", "+48 32 268 07 62", "6252369479", "241285180")])
    b.commit()
    b.close()
    return sciezka


def test_kontrola_nie_rusza_bazy(tmp_path):
    """Sprawdzenie ma być bezpieczne: po biegu ta sama liczba kart."""
    sciezka = _baza(tmp_path)
    dublety.zbadaj(str(sciezka))
    b = sqlite3.connect(sciezka)
    assert b.execute("SELECT COUNT(*) FROM karty").fetchone()[0] == 4


def test_para_o_tych_samych_identyfikatorach_jest_wskazana(tmp_path):
    znaleziska = dublety.zbadaj(str(_baza(tmp_path)))
    pary = {z["karty"] for z in znaleziska}
    assert (1, 2) in pary
    para = next(z for z in znaleziska if z["karty"] == (1, 2))
    assert para["pewnosc"]
    assert para["nazwa"] == "Urząd Gminy Ruja"


def test_raport_jest_tekstem_do_przejrzenia(tmp_path):
    tresc = dublety.raport(dublety.zbadaj(str(_baza(tmp_path))))
    assert "Urząd Gminy Ruja" in tresc
    assert isinstance(tresc, str)
