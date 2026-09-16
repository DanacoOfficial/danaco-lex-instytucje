# -*- coding: utf-8 -*-
"""API wyszukiwarki instytucji — osobna usługa nad własną bazą indeksu.

Silnik jest odrębny od API repozytorium (`api_instytucje.py`, port 8772): ma
własny indeks słowny, własne trasy i własny port, choć od scalenia obie usługi
czytają tę samą bazę `produkcja/biezaca/instytucje.db` — API repozytorium warstwę
zastaną, wyszukiwarka warstwę scaloną (`karty`). Każde słowo zapytania jest
osobnym kluczem, więc „sądy” zwraca wykaz sądów, a „wrocław” wszystkie
instytucje z Wrocławia.

Trasy (GET z parametrami w adresie):
    /zdrowie                       kontrola procesu, bez dotykania bazy
    /stan                          liczby kart, rodzajów i wpisów indeksu
    /katalog                       drzewo katalogowe: grupa, podgrupa, rodzaj, liczba
    /szukaj    q, tree, grupa, miejscowosc, limit, offset
    /podpowiedz q, limit           podpowiedzi nazw do pola wyszukiwania
    /instytucja id                 karta wraz z komórkami i powiązaniami

Uwierzytelnienie: nagłówek X-Danaco-Szukaj-Token = DANACO_SZUKAJ_TOKEN.
Pusty token w środowisku oznacza tryb otwarty — dopuszczalny wyłącznie przy
nasłuchu na 127.0.0.1.

Zmienne środowiskowe:
    DANACO_SZUKAJ_DB     ścieżka bazy (domyślnie instytucje-szukaj.db obok programu)
    DANACO_SZUKAJ_ADRES  adres nasłuchu (domyślnie 127.0.0.1)
    DANACO_SZUKAJ_PORT   port (domyślnie 8773)
    DANACO_SZUKAJ_TOKEN  token dostępu
"""

import hmac
import json
import logging
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

KATALOG = os.path.dirname(os.path.abspath(__file__))
KOD_SZUKAJ = os.path.abspath(os.path.join(KATALOG, "..", "..", "kod", "szukaj"))
sys.path.insert(0, KOD_SZUKAJ)
import silnik  # noqa: E402

SCIEZKA_BAZY = os.environ.get("DANACO_SZUKAJ_DB", os.path.join(KATALOG, "instytucje.db"))
TOKEN = os.environ.get("DANACO_SZUKAJ_TOKEN", "")
START = time.time()
_dziennik = logging.getLogger("danaco-szukaj-api")
logging.basicConfig(level=logging.INFO, format="%(message)s")
_baza = None


def baza():
    global _baza
    if _baza is None:
        _baza = silnik.polacz(SCIEZKA_BAZY)
    return _baza


def pierwszy(parametry, nazwa, domyslna=None):
    wartosc = parametry.get(nazwa, [domyslna])[0]
    return wartosc if wartosc not in (None, "") else domyslna


class Obsluga(BaseHTTPRequestHandler):
    server_version = "danaco-szukaj/1.0"

    def log_message(self, wzor, *argumenty):
        _dziennik.info("%s %s", self.address_string(), wzor % argumenty)

    def odpowiedz(self, kod, tresc):
        dane = json.dumps(tresc, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dane)))
        self.end_headers()
        self.wfile.write(dane)

    def do_GET(self):
        adres = urlsplit(self.path)
        parametry = parse_qs(adres.query)
        sciezka = adres.path.rstrip("/") or "/"

        if sciezka == "/zdrowie":
            self.odpowiedz(200, {"stan": "sprawna", "czas_pracy_s": round(time.time() - START)})
            return
        if TOKEN and not hmac.compare_digest(self.headers.get("X-Danaco-Szukaj-Token", ""), TOKEN):
            self.odpowiedz(401, {"blad": "brak uprawnień"})
            return

        try:
            if sciezka == "/stan":
                self.odpowiedz(200, silnik.stan(baza()))
            elif sciezka == "/katalog":
                self.odpowiedz(200, {"katalog": silnik.katalog(baza())})
            elif sciezka == "/szukaj":
                ile, wiersze, fasety = silnik.szukaj(
                    baza(),
                    pierwszy(parametry, "q", "") or "",
                    tree=pierwszy(parametry, "tree"),
                    grupa=pierwszy(parametry, "grupa"),
                    miejscowosc=pierwszy(parametry, "miejscowosc"),
                    limit=pierwszy(parametry, "limit", "25"),
                    offset=pierwszy(parametry, "offset", "0"),
                )
                self.odpowiedz(200, {"liczba": ile, "wyniki": wiersze, "fasety": fasety})
            elif sciezka == "/podpowiedz":
                self.odpowiedz(
                    200,
                    {
                        "podpowiedzi": silnik.podpowiedzi(
                            baza(),
                            pierwszy(parametry, "q", "") or "",
                            pierwszy(parametry, "limit", "10"),
                        )
                    },
                )
            elif sciezka == "/instytucja":
                ident = pierwszy(parametry, "id")
                rekord = silnik.karta(baza(), ident) if ident else None
                if rekord is None:
                    self.odpowiedz(404, {"blad": "nie znaleziono"})
                else:
                    self.odpowiedz(200, rekord)
            else:
                self.odpowiedz(404, {"blad": "nieznana trasa"})
        except ValueError as blad:
            self.odpowiedz(400, {"blad": str(blad)})
        except Exception as blad:  # noqa: BLE001
            _dziennik.exception("awaria obsługi %s", sciezka)
            self.odpowiedz(500, {"blad": "awaria usługi", "szczegol": str(blad)})


def main():
    adres = os.environ.get("DANACO_SZUKAJ_ADRES", "127.0.0.1")
    port = int(os.environ.get("DANACO_SZUKAJ_PORT", "8773"))
    if not TOKEN and adres != "127.0.0.1":
        raise SystemExit("nasłuch poza 127.0.0.1 wymaga DANACO_SZUKAJ_TOKEN")
    if not os.path.exists(SCIEZKA_BAZY):
        raise SystemExit("brak bazy indeksu: %s" % SCIEZKA_BAZY)
    serwer = ThreadingHTTPServer((adres, port), Obsluga)
    _dziennik.info("wyszukiwarka instytucji: %s:%d, baza %s", adres, port, SCIEZKA_BAZY)
    serwer.serve_forever()


if __name__ == "__main__":
    main()
