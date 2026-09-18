"""Oprawa prób warstwy HTTP: baza próbna i usługa na porcie efemerycznym.

Warstwa usługi była dotąd sprawdzana wyłącznie ręcznym curlem — 1 976 linii
bez pokrycia, w tym rozbiór parametrów, kody odpowiedzi, uwierzytelnienie
i wydanie pliku. Oprawa stawia usługę na losowym porcie nad bazą próbną, więc
próby mówią o tym samym kodzie, który stoi na produkcji, i nie dotykają ani
bazy serwowanej, ani portu 8773.
"""

import http.client
import importlib
import json
import os
import sqlite3
import sys
import threading
from pathlib import Path

import pytest

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "szukaj"))
sys.path.insert(0, str(KORZEN / "kod" / "scalanie"))
sys.path.insert(0, str(KORZEN / "kod" / "eksport"))
sys.path.insert(0, str(KORZEN / "kod" / "zasilanie"))
sys.path.insert(0, str(KORZEN / "produkcja" / "usluga"))

KARTY = (
    (1, "sr_1", "Sąd Rejonowy w Bolesławcu", "Sądy rejonowe", "Sądy i komornicy",
     "Bolesławiec", "Sądowa 1", "0201011"),
    (2, "us_1", "Urząd Skarbowy w Bolesławcu", "Urzędy skarbowe",
     "Krajowa administracja skarbowa", "Bolesławiec", "Garncarska 10", "0201011"),
    (3, "ug_1", "Urząd Gminy Ruja", "Urzędy gmin", "Administracja", "Ruja",
     "Ruja 23", "0210052"),
)


def _zbuduj_baze(sciezka):
    import scal_bazy
    from normalizacja import bez_znakow
    from wspolne import zaindeksuj

    polaczenie = sqlite3.connect(sciezka)
    polaczenie.executescript(scal_bazy.SCHEMAT)
    for ident, tree, nazwa, rodzaj, grupa, miejscowosc, ulica, teryt in KARTY:
        polaczenie.execute(
            "INSERT INTO karty(id, tree, nazwa, nazwa_norm, rodzaj, grupa, podgrupa,"
            " miejscowosc, miejscowosc_norm, ulica, teryt_siedziby, tekst)"
            " VALUES (?,?,?,?,?,?,'',?,?,?,?,'')",
            (ident, tree, nazwa, bez_znakow(nazwa), rodzaj, grupa, miejscowosc,
             bez_znakow(miejscowosc), ulica, teryt))
        polaczenie.execute(
            "INSERT INTO karty_katalog(karta_id, tree, glowna) VALUES (?,?,1)",
            (ident, tree))
        polaczenie.execute(
            "INSERT INTO katalog(tree, grupa, podgrupa, rodzaj, kolejnosc, liczba, zrodlo)"
            " VALUES (?,?,'',?,?,1,'próba')", (tree, grupa, rodzaj, ident))
    polaczenie.execute(
        "INSERT INTO wlasciwosc(instytucja_id, obszar, rodzaj_obszaru, teryt, zakres)"
        " VALUES (1, 'Bolesławiec', 'gmina', '0201011', 'sprawy cywilne')")
    polaczenie.executemany(
        "INSERT INTO metryka(klucz, wartosc) VALUES (?,?)",
        [("wydawca", "Danaco LEX"), ("prawa", "© Danaco Holding Group"),
         ("witryna", "danaco-lex.pl"), ("stan_na", "2026-09-17")])
    zaindeksuj(polaczenie)
    polaczenie.commit()
    polaczenie.close()


@pytest.fixture(scope="session")
def usluga(tmp_path_factory):
    """Usługa wyszukiwania na porcie efemerycznym; zwraca funkcję pytającą."""
    sciezka = tmp_path_factory.mktemp("usluga") / "proba.db"
    _zbuduj_baze(sciezka)
    os.environ["DANACO_SZUKAJ_DB"] = str(sciezka)
    os.environ.pop("DANACO_SZUKAJ_TOKEN", None)

    api = importlib.import_module("api_szukaj")
    importlib.reload(api)

    from http.server import ThreadingHTTPServer

    serwer = ThreadingHTTPServer(("127.0.0.1", 0), api.Obsluga)
    watek = threading.Thread(target=serwer.serve_forever, daemon=True)
    watek.start()
    port = serwer.server_address[1]

    def pytaj(sciezka_trasy, naglowki=None, metoda="GET"):
        polaczenie = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        polaczenie.request(metoda, sciezka_trasy, headers=naglowki or {})
        odpowiedz = polaczenie.getresponse()
        tresc = odpowiedz.read()
        wynik = {
            "kod": odpowiedz.status,
            "naglowki": {k.lower(): v for k, v in odpowiedz.getheaders()},
            "surowe": tresc,
        }
        try:
            wynik["tresc"] = json.loads(tresc)
        except ValueError:
            wynik["tresc"] = None
        polaczenie.close()
        return wynik

    yield pytaj
    serwer.shutdown()
    serwer.server_close()
