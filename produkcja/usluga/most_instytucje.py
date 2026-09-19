#!/usr/bin/env python3
"""Most repozytorium instytucji e-kancelaria.app: Next.js (SSR) -> API instytucji na danaco-data.

Wzorzec: most_przepisy.py (strefa przepisow). Nasluch wylacznie 127.0.0.1:3400 —
wola go tylko serwer aplikacji. Biala lista czynnosci (wylacznie odczyt), semafor
ograniczajacy rownoleglosc, limity czasu, token w naglowku X-Danaco-Instytucje-Token.
Odpowiedz zawsze w kopercie {"ok": bool, "dane": ..., "kod": ...}.

Instalacja (danaco-web): /srv/danaco/e-kancelaria/serwis/most-instytucje/most_instytucje.py,
konfiguracja.env (MOST_TOKEN), jednostka ekancelaria-most-instytucje.service.
"""

import json
import os
import socket
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ADRES = os.environ.get("MOST_ADRES", "127.0.0.1")
PORT = int(os.environ.get("MOST_PORT", "3400"))
API = os.environ.get("MOST_API", "http://10.66.0.2:8772")
TOKEN = os.environ.get("MOST_TOKEN", "")
LIMIT_ROWNOLEGLE = int(os.environ.get("MOST_ROWNOLEGLE", "6"))
LIMIT_S = float(os.environ.get("MOST_LIMIT_S", "8"))
MAKS_CIALO = 8_000

# Biala lista: czynnosc -> sciezka API. Wszystko jest odczytem po kluczu / indeksie.
CZYNNOSCI = {
    "zdrowie": "/zdrowie",
    "stan": "/stan",
    "szukaj": "/szukaj",
    "jednostka": "/jednostka",
    "wydzialy": "/wydzialy",
    "wlasciwosc": "/wlasciwosc",
    "komornicy": "/komornicy",
    "przegladaj": "/przegladaj",
    "slowniki": "/slowniki",
}

_bramka = threading.BoundedSemaphore(LIMIT_ROWNOLEGLE)


class Obsluga(BaseHTTPRequestHandler):
    server_version = "DanacoMostInstytucje/1.0"

    def log_message(self, format, *args):
        print("most-instytucje %s - %s" % (self.address_string(), format % args), flush=True)

    def _odp(self, kod, ladunek):
        tresc = json.dumps(ladunek, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(tresc)))
        self.end_headers()
        self.wfile.write(tresc)

    def _czynnosc(self):
        czesci = urllib.parse.urlsplit(self.path)
        return czesci.path.strip("/").split("/")[-1], czesci.query

    def do_GET(self):
        czynnosc, zapytanie = self._czynnosc()
        if czynnosc not in CZYNNOSCI:
            self._odp(404, {"ok": False, "kod": "nieznana_sciezka"})
            return
        dane = {k: v[0] for k, v in urllib.parse.parse_qs(zapytanie).items()}
        self._przekaz(czynnosc, dane)

    def do_POST(self):
        czynnosc, _ = self._czynnosc()
        if czynnosc not in CZYNNOSCI:
            self._odp(404, {"ok": False, "kod": "poza_biala_lista"})
            return
        dlugosc = int(self.headers.get("Content-Length") or 0)
        if dlugosc > MAKS_CIALO:
            self._odp(413, {"ok": False, "kod": "zly_rozmiar"})
            return
        try:
            dane = json.loads(self.rfile.read(dlugosc) or b"{}")
            if not isinstance(dane, dict):
                raise ValueError
        except ValueError:
            self._odp(400, {"ok": False, "kod": "zly_json"})
            return
        self._przekaz(czynnosc, dane)

    def _przekaz(self, czynnosc, dane):
        sciezka = CZYNNOSCI[czynnosc]
        if not _bramka.acquire(blocking=True, timeout=5):
            self._odp(503, {"ok": False, "kod": "api_obciazone"})
            return
        try:
            naglowki = {"X-Danaco-Instytucje-Token": TOKEN, "User-Agent": "danaco-most-instytucje"}
            if czynnosc in ("zdrowie", "stan"):
                zad = urllib.request.Request(f"{API}{sciezka}", headers=naglowki)
            else:
                naglowki["Content-Type"] = "application/json"
                zad = urllib.request.Request(f"{API}{sciezka}", data=json.dumps(dane).encode("utf-8"),
                                             headers=naglowki, method="POST")
            with urllib.request.urlopen(zad, timeout=LIMIT_S) as o:
                surowe = o.read()
            try:
                ladunek = json.loads(surowe)
            except ValueError:
                # API odpowiedziało, ale treść nie jest poprawnym JSON-em —
                # to nie jest przekroczony czas ani odmowa, to zła odpowiedź.
                self._odp(502, {"ok": False, "kod": "zla_odpowiedz_api"})
                return
            self._odp(200, {"ok": True, "dane": ladunek})
        except urllib.error.HTTPError as blad:
            # API odpowiedziało kodem błędu — przenosimy jego znaczenie.
            przyczyna = None
            try:
                przyczyna = json.loads(blad.read().decode("utf-8")).get("przyczyna")
            except Exception:
                pass
            kod = {400: "zle_zapytanie", 401: "brak_uprawnienia", 404: "nie_znaleziono",
                   413: "zly_rozmiar", 429: "limit_przekroczony",
                   503: "api_obciazone"}.get(blad.code, "api_odrzucilo")
            self._odp(blad.code, {"ok": False, "kod": kod, "przyczyna": przyczyna})
        except socket.timeout:
            # Gniazdo milczało dłużej niż LIMIT_S — API żyje, ale nie zdążyło.
            self._odp(504, {"ok": False, "kod": "przekroczony_czas"})
        except urllib.error.URLError as blad:
            powod = getattr(blad, "reason", None)
            if isinstance(powod, (socket.timeout, TimeoutError)):
                self._odp(504, {"ok": False, "kod": "przekroczony_czas"})
            elif isinstance(powod, ConnectionRefusedError):
                # Nic nie nasłuchuje pod adresem API — usługa nie działa.
                self._odp(502, {"ok": False, "kod": "api_niedostepne"})
            else:
                # Inny błąd sieci albo nazwy — rozróżnialny od przekroczenia czasu.
                self._odp(502, {"ok": False, "kod": "blad_sieci",
                                "przyczyna": str(powod) if powod else None})
        except (BrokenPipeError, ConnectionResetError):
            # Klient (serwer aplikacji) zerwał połączenie — nie ma do kogo pisać.
            pass
        except Exception:
            self._odp(500, {"ok": False, "kod": "blad_mostu"})
        finally:
            _bramka.release()


def main():
    if not TOKEN:
        raise SystemExit("Brak MOST_TOKEN — usluga nie startuje.")
    serwer = ThreadingHTTPServer((ADRES, PORT), Obsluga)
    print(f"most instytucji: {ADRES}:{PORT} -> {API}, rownolegle {LIMIT_ROWNOLEGLE}, limit {LIMIT_S:.0f} s", flush=True)
    serwer.serve_forever()


if __name__ == "__main__":
    main()
