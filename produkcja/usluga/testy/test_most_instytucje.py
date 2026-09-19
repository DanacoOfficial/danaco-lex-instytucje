# -*- coding: utf-8 -*-
"""Most e-kancelarii rozróżnia rodzaje błędów (pkt 65).

Dotąd każdy wyjątek z wywołania API kończył się kodem 504 „przekroczony_czas",
także gdy API po prostu nie działało albo oddało śmieć. Próby podstawiają
`urlopen` różnymi awariami i sprawdzają, że most nadaje im różne kody.
"""

import http.client
import importlib
import json
import socket
import sys
import threading
import urllib.error
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "produkcja" / "usluga"))


@pytest.fixture()
def most(monkeypatch):
    import most_instytucje as m
    importlib.reload(m)
    monkeypatch.setattr(m, "TOKEN", "próbny")
    serwer = ThreadingHTTPServer(("127.0.0.1", 0), m.Obsluga)
    watek = threading.Thread(target=serwer.serve_forever, daemon=True)
    watek.start()
    port = serwer.server_address[1]

    def pytaj(czynnosc="jednostka", zapytanie="?id=1"):
        polaczenie = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        polaczenie.request("GET", "/" + czynnosc + zapytanie)
        odpowiedz = polaczenie.getresponse()
        tresc = json.loads(odpowiedz.read())
        polaczenie.close()
        return odpowiedz.status, tresc

    yield m, pytaj
    serwer.shutdown()
    serwer.server_close()


def _urlopen_rzuca(wyjatek):
    def fałszywy(*a, **k):
        raise wyjatek
    return fałszywy


def test_timeout_daje_504(most, monkeypatch):
    m, pytaj = most
    monkeypatch.setattr(m.urllib.request, "urlopen", _urlopen_rzuca(socket.timeout()))
    kod, tresc = pytaj()
    assert kod == 504 and tresc["kod"] == "przekroczony_czas"


def test_url_timeout_daje_504(most, monkeypatch):
    m, pytaj = most
    monkeypatch.setattr(m.urllib.request, "urlopen",
                        _urlopen_rzuca(urllib.error.URLError(socket.timeout())))
    kod, tresc = pytaj()
    assert kod == 504 and tresc["kod"] == "przekroczony_czas"


def test_odmowa_polaczenia_daje_502_niedostepne(most, monkeypatch):
    m, pytaj = most
    monkeypatch.setattr(m.urllib.request, "urlopen",
                        _urlopen_rzuca(urllib.error.URLError(ConnectionRefusedError())))
    kod, tresc = pytaj()
    assert kod == 502 and tresc["kod"] == "api_niedostepne"


def test_inny_blad_sieci_daje_502_blad_sieci(most, monkeypatch):
    m, pytaj = most
    monkeypatch.setattr(m.urllib.request, "urlopen",
                        _urlopen_rzuca(urllib.error.URLError("nazwa nie rozwiązana")))
    kod, tresc = pytaj()
    assert kod == 502 and tresc["kod"] == "blad_sieci"


def test_zla_tresc_api_daje_502_zla_odpowiedz(most, monkeypatch):
    m, pytaj = most

    class Odp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b"to nie jest json"

    monkeypatch.setattr(m.urllib.request, "urlopen", lambda *a, **k: Odp())
    kod, tresc = pytaj()
    assert kod == 502 and tresc["kod"] == "zla_odpowiedz_api"


def test_http_404_przenosi_nie_znaleziono(most, monkeypatch):
    m, pytaj = most

    def rzuc(*a, **k):
        import io
        raise urllib.error.HTTPError("u", 404, "brak", {},
                                     io.BytesIO(b'{"przyczyna":"nie ma rekordu"}'))

    monkeypatch.setattr(m.urllib.request, "urlopen", rzuc)
    kod, tresc = pytaj()
    assert kod == 404 and tresc["kod"] == "nie_znaleziono"
    assert tresc["przyczyna"] == "nie ma rekordu"


def test_http_429_przenosi_limit(most, monkeypatch):
    m, pytaj = most

    def rzuc(*a, **k):
        import io
        raise urllib.error.HTTPError("u", 429, "limit", {}, io.BytesIO(b"{}"))

    monkeypatch.setattr(m.urllib.request, "urlopen", rzuc)
    kod, tresc = pytaj()
    assert kod == 429 and tresc["kod"] == "limit_przekroczony"


def test_dobra_odpowiedz_przechodzi(most, monkeypatch):
    m, pytaj = most

    class Odp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"wynik": 1}'

    monkeypatch.setattr(m.urllib.request, "urlopen", lambda *a, **k: Odp())
    kod, tresc = pytaj()
    assert kod == 200 and tresc["ok"] is True and tresc["dane"] == {"wynik": 1}


# ── zarzut 4/65: most przekazuje tożsamość i czas ponowienia ────────────────
def _pytaj_z_naglowkami(m, czynnosc="jednostka", zapytanie="?id=1", naglowki=None):
    serwer = ThreadingHTTPServer(("127.0.0.1", 0), m.Obsluga)
    watek = threading.Thread(target=serwer.serve_forever, daemon=True)
    watek.start()
    port = serwer.server_address[1]
    try:
        polaczenie = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        polaczenie.request("GET", "/" + czynnosc + zapytanie, headers=naglowki or {})
        odpowiedz = polaczenie.getresponse()
        tresc = json.loads(odpowiedz.read())
        glowy = {k.lower(): v for k, v in odpowiedz.getheaders()}
        polaczenie.close()
        return odpowiedz.status, tresc, glowy
    finally:
        serwer.shutdown()
        serwer.server_close()


def test_most_przekazuje_identyfikator_czlowieka(most, monkeypatch):
    m, _ = most
    schwytane = {}

    class Odp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"wynik": 1}'

    def urlopen(zad, *a, **k):
        schwytane["naglowki"] = {k.lower(): v for k, v in zad.header_items()}
        return Odp()

    monkeypatch.setattr(m.urllib.request, "urlopen", urlopen)
    kod, _tresc, _ = _pytaj_z_naglowkami(m, naglowki={"X-Danaco-Uzytkownik": "czlowiek-9"})
    assert kod == 200
    # Most niesie identyfikator człowieka dalej do API — inaczej ruch byłby „usługowy".
    assert schwytane["naglowki"].get("x-danaco-uzytkownik") == "czlowiek-9"


def test_most_bez_naglowka_nie_dokłada_tozsamosci(most, monkeypatch):
    m, _ = most
    schwytane = {}

    class Odp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"wynik": 1}'

    def urlopen(zad, *a, **k):
        schwytane["naglowki"] = {k.lower(): v for k, v in zad.header_items()}
        return Odp()

    monkeypatch.setattr(m.urllib.request, "urlopen", urlopen)
    _pytaj_z_naglowkami(m)
    assert "x-danaco-uzytkownik" not in schwytane["naglowki"]


def test_most_przenosi_retry_after_przy_429(most, monkeypatch):
    m, _ = most

    def rzuc(*a, **k):
        import io
        raise urllib.error.HTTPError("u", 429, "limit", {"Retry-After": "42"},
                                     io.BytesIO(b'{"przyczyna":"za wiele","retry_after_s":42}'))

    monkeypatch.setattr(m.urllib.request, "urlopen", rzuc)
    kod, tresc, glowy = _pytaj_z_naglowkami(m)
    assert kod == 429 and tresc["kod"] == "limit_przekroczony"
    assert tresc["retry_after_s"] == 42
    assert glowy.get("retry-after") == "42"


def test_most_retry_after_z_samego_naglowka(most, monkeypatch):
    m, _ = most

    def rzuc(*a, **k):
        import io
        raise urllib.error.HTTPError("u", 429, "limit", {"Retry-After": "17"},
                                     io.BytesIO(b"{}"))

    monkeypatch.setattr(m.urllib.request, "urlopen", rzuc)
    kod, tresc, glowy = _pytaj_z_naglowkami(m)
    assert kod == 429 and tresc["retry_after_s"] == 17 and glowy.get("retry-after") == "17"
