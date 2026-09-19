"""Round-trip na małej bazie syntetycznej: wypis → budowa → równość treści.

Test nie wymaga kopii produkcji. Buduje bazę o schemacie potoku (scal_bazy),
wpisuje kilka kart z dziećmi, wypisuje do źródła prawdy i odbudowuje, po czym
sprawdza, że treść każdej tabeli merytorycznej się zgadza.
"""

import os
import sqlite3
import sys

KATALOG_KODU = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KATALOG_KODU)
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "scalanie"))
sys.path.insert(0, os.path.join(KATALOG_KODU, "..", "szukaj"))

import scal_bazy
from buduj import zbuduj_baze
from odcisk import odcisk_tabeli
from wypis_zrodla import wypisz


def _syntetyczna_baza(sciezka):
    baza = sqlite3.connect(sciezka)
    baza.executescript(scal_bazy.SCHEMAT)
    baza.execute(
        "INSERT INTO katalog VALUES ('sr_1','Sądy i komornicy','','Sądy rejonowe',1,0,'drzewo katalogowe')"
    )
    baza.execute(
        "INSERT INTO katalog VALUES ('pr_2','Prokuratury','','Prokuratury rejonowe',2,0,'drzewo katalogowe')"
    )
    karty = [
        (1, "sr_1", "sad", "Sąd Rejonowy w Testowie", "Testowo", "1112223344"),
        (2, "sr_1", "sad", "Sąd Rejonowy w Przykładach", "Przykłady", "5556667788"),
        (3, "pr_2", "prokuratura", "Prokuratura Rejonowa w Testowie", "Testowo", ""),
    ]
    for ident, tree, rodzaj_zastany, nazwa, miejsc, nip in karty:
        baza.execute(
            "INSERT INTO karty(id,tree,rodzaj_zastany,nazwa,nazwa_glowna,nazwa_norm,"
            "grupa,rodzaj,miejscowosc,miejscowosc_norm,nip) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (ident, tree, rodzaj_zastany, nazwa, nazwa,
             scal_bazy.bez_znakow(nazwa), "Sądy i komornicy", "Sądy rejonowe",
             miejsc, scal_bazy.bez_znakow(miejsc), nip),
        )
        baza.execute("INSERT INTO karty_katalog VALUES (?,?,1)", (ident, tree))
    baza.execute(
        "INSERT INTO komorki VALUES (1,1,'I','I Wydział Cywilny','i wydzial cywilny',"
        "'cywilny','cywilne','','','Testowo','','','','','',NULL,NULL,NULL,'drzewo katalogowe')"
    )
    baza.execute(
        "INSERT INTO osoby VALUES (1,1,'Prezes','prezes',1,'','Jan','Kowalski','','','','')"
    )
    baza.execute(
        "INSERT INTO wlasciwosc VALUES (1,'Testowo','gmina','1401011','')"
    )
    scal_bazy.zindeksuj(baza)
    scal_bazy.zbuduj_przedrostki(baza)
    baza.execute("ANALYZE")
    baza.commit()
    baza.close()


def test_round_trip_rownosc(tmp_path):
    zrodlowa = str(tmp_path / "syntetyczna.db")
    _syntetyczna_baza(zrodlowa)
    korzen = str(tmp_path / "zrodlo-prawdy")
    wypisz(zrodlowa, korzen)
    odbudowana = str(tmp_path / "odbudowana.db")
    zbuduj_baze(korzen, odbudowana)

    a = sqlite3.connect(zrodlowa)
    b = sqlite3.connect(odbudowana)
    tabele = sorted(
        n for (n,) in a.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    )
    rozne = []
    for t in tabele:
        if odcisk_tabeli(a, t) != odcisk_tabeli(b, t):
            rozne.append(t)
    assert rozne == [], "tabele różne po round-trip: %s" % rozne


def test_karta_w_wielu_galeziach_zapisana_raz(tmp_path):
    zrodlowa = str(tmp_path / "syntetyczna.db")
    _syntetyczna_baza(zrodlowa)
    baza = sqlite3.connect(zrodlowa)
    baza.execute("INSERT INTO karty_katalog VALUES (1,'pr_2',0)")  # karta 1 też w pr_2
    baza.commit()
    baza.close()
    korzen = str(tmp_path / "zrodlo-prawdy")
    wypisz(zrodlowa, korzen)
    odbudowana = str(tmp_path / "odbudowana.db")
    zbuduj_baze(korzen, odbudowana)
    b = sqlite3.connect(odbudowana)
    a = sqlite3.connect(zrodlowa)
    assert odcisk_tabeli(a, "karty_katalog") == odcisk_tabeli(b, "karty_katalog")
    # Pełny obiekt karty leży raz (w gałęzi głównej), w drugiej — odesłanie.
    assert odcisk_tabeli(a, "karty") == odcisk_tabeli(b, "karty")
