# -*- coding: utf-8 -*-
"""Podgląd Operatora na żywo (pkt 49) — test.danaco-lex.pl.

Zastępuje statyczny zrzut 93 MB (pkt 58, 62): czyta bezpośrednio przy każdym
żądaniu bazę stojącą w przedsionku — tę poddaną weryfikacji przed wejściem na
produkcję — więc każda praca nad bazą jest widoczna od razu, bez udziału agenta
i bez kroku budowania. Wydaje kartę po karcie — nigdy
kompletu jednym plikiem — więc na wypadek wycieku hasła nie oddaje całej bazy.

Wyłącznie dla Operatora. Hasło bez loginu pilnuje brama (decyzja 18.09.2026);
tutaj, jako druga zapora, opcjonalny żeton sesji (nagłówek `X-Podglad-Zeton`)
z chronionego pliku poświadczeń (pkt 62) — bez niego usługa odmawia, gdy żeton
jest ustawiony. Nasłuch domyślnie na 127.0.0.1; ruch prowadzi brama.

Silnik wyszukiwania to ten sam, co w usłudze (`kod/szukaj/silnik.py`) — podgląd
i produkcja odpowiadają tak samo.

Zmienne środowiskowe:
    DANACO_PODGLAD_DB            baza w weryfikacji (domyślnie kandydat z przedsionka)
    DANACO_PODGLAD_PRODUKCJA_DB  baza produkcji do widoku różnic (opcjonalna)
    DANACO_PODGLAD_KATALOG       katalog plików statycznych (domyślnie kod/podglad/statyczne)
    DANACO_PREVIEW_URL         adres nasłuchu (domyślnie 127.0.0.1)
    DANACO_PREVIEW_PORT          port (domyślnie 8774)
    DANACO_PREVIEW_TOKEN         żeton sesji wymagany w nagłówku (pusty = bez żetonu)
"""

from __future__ import annotations

import hmac
import json
import logging
import os
from pathlib import Path
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from kod.szukaj import mapa, silnik, slownik_filtrow, wydawane, wzory
from kod.podglad import roznice

KATALOG = os.path.dirname(os.path.abspath(__file__))
KORZEN = os.path.abspath(os.path.join(KATALOG, ".."))          # katalog kod/
KORZEN_PROJEKTU = os.path.dirname(KORZEN)


def _domyslne_sciezki() -> tuple[str, str]:
    """Domyślna baza w weryfikacji i baza produkcyjna (część 2, K4).

    Podgląd Operatora pokazuje **to, co stoi w przedsionku** — czyli dokładnie
    bazę poddaną weryfikacji przed wejściem na produkcję. Gdy w przedsionku nie
    ma jeszcze kandydata, pokazujemy bazę z warstwy roboczej biegu (praca w toku).
    Produkcja służy wyłącznie widokowi różnic — nigdy nie jest tu warstwą roboczą.

    Import warunkowy z zapasem: do czasu scalenia części 2 bierzemy układ bieżący.
    """
    try:
        from kod import ustawienia  # noqa: PLC0415
        korzen_przedsionka = ustawienia.PRZEDSIONEK
        robocza = str(ustawienia.KATALOG_KANDYDATA / "baza" / "instytucje.db")
        produkcja = str(ustawienia.PRODUKCJA / "baza" / "instytucje.db")
    except Exception:  # noqa: BLE001
        korzen_przedsionka = Path(KORZEN_PROJEKTU) / "przedsionek"
        robocza = os.path.join(KORZEN_PROJEKTU, "kandydat", "baza", "instytucje.db")
        produkcja = os.path.join(KORZEN_PROJEKTU, "produkcja", "baza", "instytucje.db")
    if not os.path.exists(produkcja):  # dawny układ sprzed przełączenia
        produkcja = os.path.join(KORZEN_PROJEKTU, "produkcja", "biezaca", "instytucje.db")
    kandydat = _kandydat_w_przedsionku(korzen_przedsionka)
    return (kandydat or robocza), produkcja


# Werdykty kandydatów, które naprawdę czekają na weryfikację. Odrzucony (czerwony),
# zastąpiony i zatwierdzony zostają w przedsionku jako ślad — podglądu nie zajmują.
W_WERYFIKACJI = ("pomaranczowy", "zatwierdzany")


def _kandydat_w_przedsionku(przedsionek) -> str:
    """Baza najnowszego kandydata poddanego weryfikacji albo pusty napis.

    Czytamy sam katalog, bez importu modułu wydań: podgląd ma wstawać także wtedy,
    gdy reszta potoku jest w trakcie przebudowy. Kandydat w weryfikacji ma
    pierwszeństwo; gdy takiego nie ma, bierzemy najnowszego kandydata z bazą,
    żeby podgląd pokazywał choćby ostatni stan przedsionka.
    """
    przedsionek = Path(przedsionek)
    if not przedsionek.is_dir():
        return ""
    zapasowa = ""
    for katalog in sorted((k for k in przedsionek.iterdir() if k.is_dir()),
                          key=lambda k: k.name, reverse=True):
        baza = katalog / "baza" / "instytucje.db"
        manifest = katalog / "MANIFEST.json"
        if not (baza.exists() and manifest.exists()):
            continue
        try:
            werdykt = json.loads(manifest.read_text(encoding="utf-8")).get("werdykt")
        except (OSError, ValueError):
            werdykt = None
        if werdykt in W_WERYFIKACJI:
            return str(baza)
        zapasowa = zapasowa or str(baza)
    return zapasowa


# Ścieżki jawne z otoczenia mają pierwszeństwo i nigdy nie są przeliczane —
# podaje je jednostka systemd albo test i to one rozstrzygają.
_JAWNA_BAZA = os.environ.get("DANACO_PODGLAD_DB", "")
_JAWNA_PRODUKCJA = os.environ.get("DANACO_PODGLAD_PRODUKCJA_DB", "")

# Bez jawnej ścieżki podgląd sam odnajduje kandydata w przedsionku — i robi to
# NA BIEŻĄCO, nie raz przy starcie. Gdy bieg postawi w przedsionku nowe wydanie,
# podgląd ma je pokazać bez restartu usługi („stan na żywo”, pkt 49). Przeliczamy
# najwyżej co ``_ODSWIEZANIE_S``, żeby nie listować katalogu przy każdym żądaniu.
_ODSWIEZANIE_S = 5.0
_przeliczone_o: float = 0.0
_przeliczona_baza = ""
_przeliczona_produkcja = ""


def _odswiez_sciezki() -> None:
    global _przeliczone_o, _przeliczona_baza, _przeliczona_produkcja
    teraz = time.monotonic()
    if _przeliczona_baza and teraz - _przeliczone_o < _ODSWIEZANIE_S:
        return
    baza, produkcja = _domyslne_sciezki()
    _przeliczone_o = teraz
    _przeliczona_baza = baza
    _przeliczona_produkcja = produkcja if os.path.exists(produkcja) else ""


def sciezka_bazy() -> str:
    """Baza pokazywana przez podgląd: jawna z otoczenia albo kandydat z przedsionka."""
    if _JAWNA_BAZA:
        return _JAWNA_BAZA
    _odswiez_sciezki()
    return _przeliczona_baza


def sciezka_produkcji() -> str:
    """Baza produkcyjna do widoku różnic; pusty napis znaczy „bez produkcji”."""
    if _JAWNA_PRODUKCJA:
        return _JAWNA_PRODUKCJA
    _odswiez_sciezki()
    return _przeliczona_produkcja


KATALOG_STATYCZNY = os.environ.get(
    "DANACO_PODGLAD_KATALOG",
    os.path.join(KORZEN_PROJEKTU, "kod", "podglad", "statyczne"))
ZETON = os.environ.get("DANACO_PREVIEW_TOKEN", "")

# Płytkie stronicowanie w podglądzie (pkt 58): głębiej nie da się przejść listą —
# element ochrony na wypadek wycieku hasła Operatora.
MAKS_OFFSET_PODGLAD = 200

NAGLOWKI_OCHRONNE = (
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "no-referrer"),
    ("Cache-Control", "no-store"),
)
PLIKI_STATYCZNE = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/podglad.js": ("podglad.js", "application/javascript; charset=utf-8"),
    "/styl.css": ("styl.css", "text/css; charset=utf-8"),
}
OKRES_ROZNIC_S = 15  # różnice liczone najwyżej co tyle — obie bazy czytane w całości
_dziennik = logging.getLogger("danaco-instytucje-podglad")
logging.basicConfig(level=logging.INFO, format="%(message)s")

_roznice_pamiec: dict = {}


def _katalog_wydania() -> Path | None:
    """Katalog wydania, z którego pochodzi pokazywana baza — albo ``None``.

    Baza wydania leży w ``<wydanie>/baza/instytucje.db``, więc katalog wydania to
    dziadek pliku; rozpoznajemy go po ``MANIFEST.json``.
    """
    katalog = Path(sciezka_bazy()).resolve().parent.parent
    return katalog if (katalog / "MANIFEST.json").exists() else None


def _numer_wydania() -> str | None:
    """Numer wydania z manifestu — Operator ma wiedzieć, co ogląda."""
    katalog = _katalog_wydania()
    if katalog is None:
        return None
    try:
        return json.loads((katalog / "MANIFEST.json").read_text(encoding="utf-8")).get("numer")
    except (OSError, ValueError):
        return None


def _opis_warstwy() -> str:
    """Skąd pochodzi pokazywana baza — przedsionek albo warstwa robocza biegu."""
    katalog = _katalog_wydania()
    if katalog is None:
        return "warstwa robocza biegu — podgląd Operatora na żywo"
    gdzie = katalog.parent.name
    if gdzie == "przedsionek":
        return "przedsionek — baza w weryfikacji, na żywo"
    return f"{gdzie} — podgląd Operatora na żywo"


def stan_bazy() -> dict:
    """Czas zbudowania i rewizja — na górze podglądu (pkt 49)."""
    try:
        mtime = os.path.getmtime(sciezka_bazy())
        zbudowano = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mtime))
    except OSError:
        zbudowano = None
    baza = silnik.polacz(sciezka_bazy())
    try:
        rewizja = baza.execute("PRAGMA user_version").fetchone()[0]
        metryka = dict(baza.execute("SELECT klucz, wartosc FROM metryka").fetchall())
        podstawowy = silnik.stan(baza)
    finally:
        baza.close()
    return {
        "warstwa": _opis_warstwy(),
        "wydanie": _numer_wydania(),
        "zbudowano": zbudowano,
        "rewizja": rewizja,
        "stan_na": metryka.get("stan_na"),
        "wydawca": metryka.get("wydawca"),
        "baza": os.path.basename(sciezka_bazy()),
        "liczby": podstawowy,
        "roznice": _roznice_liczby(),
    }


def _roznice_liczby() -> dict:
    """Same liczby różnic wobec produkcji (z pamięcią na OKRES_ROZNIC_S)."""
    wpis = _roznice_pamiec.get("liczby")
    teraz = time.time()
    if wpis and teraz - wpis[0] < OKRES_ROZNIC_S:
        return wpis[1]
    # limit_wykazu=0 ucina wykaz, ale liczby są pełne (roznice.liczby) — pasek
    # stanu pokazuje te same liczby, co /api/zmiany (zarzut 8).
    r = roznice.policz(sciezka_bazy(), sciezka_produkcji() or None, limit_wykazu=0)
    liczby = r.liczby()
    _roznice_pamiec["liczby"] = (teraz, liczby)
    return liczby


def zmiany() -> dict:
    wpis = _roznice_pamiec.get("pelne")
    teraz = time.time()
    if wpis and teraz - wpis[0] < OKRES_ROZNIC_S:
        return wpis[1]
    r = roznice.policz(sciezka_bazy(), sciezka_produkcji() or None)
    tresc = _publiczne_karty(roznice.na_slownik(r))
    _roznice_pamiec["pelne"] = (teraz, tresc)
    return tresc


def _publiczny(ident):
    """Identyfikator publiczny karty (pkt 58); wpis nie będący numerem — bez zmian."""
    try:
        return wydawane.publiczny_id(int(ident))
    except (TypeError, ValueError):
        return str(ident)


def _publiczne_karty(tresc: dict) -> dict:
    """Karty w wykazie zmian pod identyfikatorem publicznym — jak w karcie i w wyszukiwaniu."""
    wynik = dict(tresc)
    for klucz in ("dodane", "zniknione", "zmienione"):
        wynik[klucz] = [{**w, "id": _publiczny(w.get("id"))} for w in tresc.get(klucz) or []]
    return wynik


class Obsluga(BaseHTTPRequestHandler):
    server_version = "DanacoInstytucjePodglad/1.0"

    def log_message(self, wzor, *argumenty):
        _dziennik.info("%s %s", self.address_string(), (wzor % argumenty) if argumenty else wzor)

    def _naglowki(self, kod, typ, dlugosc):
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(dlugosc))
        for nazwa, wartosc in NAGLOWKI_OCHRONNE:
            self.send_header(nazwa, wartosc)
        self.end_headers()

    def _json(self, kod, tresc):
        dane = json.dumps(tresc, ensure_ascii=False, default=str).encode("utf-8")
        self._naglowki(kod, "application/json; charset=utf-8", len(dane))
        self.wfile.write(dane)

    def _plik(self, nazwa, typ):
        sciezka = os.path.join(KATALOG_STATYCZNY, nazwa)
        try:
            with open(sciezka, "rb") as f:
                dane = f.read()
        except OSError:
            self._json(404, {"blad": "brak pliku podglądu — złóż warstwę kliencką"})
            return
        self._naglowki(200, typ, len(dane))
        self.wfile.write(dane)

    def _zeton_ok(self) -> bool:
        if not ZETON:
            return True
        podany = self.headers.get("X-Podglad-Zeton", "")
        try:
            return hmac.compare_digest(podany, ZETON)
        except (TypeError, ValueError):
            return False

    def do_GET(self):
        adres = urlsplit(self.path)
        sciezka = adres.path.rstrip("/") or "/"
        if sciezka == "/api/zdrowie":
            self._json(200, {"stan": "sprawna", "baza": os.path.basename(sciezka_bazy())})
            return
        if not self._zeton_ok():
            self._json(401, {"blad": "brak żetonu podglądu"})
            return
        try:
            if sciezka in PLIKI_STATYCZNE:
                nazwa, typ = PLIKI_STATYCZNE[sciezka]
                self._plik(nazwa, typ)
            elif sciezka == "/api/stan":
                self._json(200, stan_bazy())
            elif sciezka == "/api/zmiany":
                self._json(200, zmiany())
            elif sciezka == "/api/katalog":
                self._json(200, self._katalog())
            elif sciezka == "/api/szukaj":
                self._json(200, self._szukaj(parse_qs(adres.query)))
            elif sciezka == "/api/instytucja":
                self._instytucja(parse_qs(adres.query))
            elif sciezka == "/api/mapa":
                self._mapa(parse_qs(adres.query))
            else:
                self._json(404, {"blad": "nieznana ścieżka podglądu"})
        except ValueError as blad:
            self._json(400, {"blad": str(blad)})
        except Exception:  # noqa: BLE001
            _dziennik.exception("awaria podglądu %s", sciezka)
            self._json(500, {"blad": "awaria podglądu"})

    def _katalog(self):
        baza = silnik.polacz(sciezka_bazy())
        try:
            return {"katalog": silnik.katalog(baza)}
        finally:
            baza.close()

    def _szukaj(self, parametry):
        fraza = (parametry.get("q", [""])[0] or "")[: silnik.MAKS_DLUGOSC_ZAPYTANIA]
        # Filtry zaawansowane (pkt 39): jawny wybór pola, wpis wymuszony wzorem zapisu
        # w bazie — ten sam silnik i te same komunikaty o wzorze, co w usłudze 8773.
        pole = (parametry.get("pole", ["nazwa"])[0] or "nazwa").strip().lower()
        if pole not in wzory.POLA:
            raise ValueError("nieznane pole: %s (dozwolone: %s)" % (pole, ", ".join(wzory.POLA)))
        if pole != "nazwa" and not fraza.strip():
            raise ValueError("filtr %s wymaga wartości" % pole)
        filtry = {n: parametry.get(n, [None])[0] for n in
                  ("tree", "grupa", "podgrupa", "rodzaj", "wojewodztwo", "powiat", "miejscowosc")}
        filtry = {n: w for n, w in filtry.items() if w}
        if not fraza.strip() and not filtry:
            raise ValueError("podaj q albo co najmniej jeden filtr")
        limit = min(int(parametry.get("limit", ["25"])[0] or 25), silnik.MAKS_LIMIT)
        # Płytkie stronicowanie — dalej tylko przez zawężenie filtrem (pkt 58).
        offset = min(int(parametry.get("offset", ["0"])[0] or 0), MAKS_OFFSET_PODGLAD)
        baza = silnik.polacz(sciezka_bazy())
        try:
            ile, wiersze, fasety = silnik.szukaj(baza, fraza, pole=pole, limit=limit,
                                                 offset=offset, **filtry)
            nieznane = slownik_filtrow.nieznane_wartosci(baza, filtry) if not ile else []
        finally:
            baza.close()
        # Wykaz bez kontaktów — klient podglądu używa z listy tylko id, nazwy
        # i miejscowości; karta z kompletem idzie osobnym żądaniem /api/instytucja.
        # Bez tego przejście gałęzi oddawało telefon, e-mail, www i adres całej bazy.
        skrocone = [{"id": _publiczny(w.get("id")), "nazwa": w.get("nazwa"),
                     "miejscowosc": w.get("miejscowosc")} for w in wiersze]
        wynik = {"liczba": ile, "limit": limit, "offset": offset, "pole": pole,
                 "wyniki": skrocone, "fasety": fasety}
        if nieznane:
            wynik["komunikat"] = slownik_filtrow.komunikat(nieznane)
        return wynik

    def _instytucja(self, parametry):
        ident = parametry.get("id", [None])[0]
        if ident is None:
            raise ValueError("brak parametru id")
        # Karta jak zobaczy ją użytkownik: identyfikator publiczny i biała lista pól
        # usługi (pkt 54, 58) — bez pól pochodzenia, wewnętrznych i liczbowych id.
        wewnetrzny = wydawane.wewnetrzny_id(ident)
        baza = silnik.polacz(sciezka_bazy())
        try:
            rekord = silnik.karta(baza, wewnetrzny)
        finally:
            baza.close()
        if rekord is None:
            self._json(404, {"blad": "nie znaleziono karty"})
        else:
            karta = wydawane.karta(rekord)
            # Sam znak dostępności osadzenia — klucz wychodzi dopiero z /api/mapa.
            karta["mapa_osadzenie"] = bool(karta.get("mapa") and mapa.klucz_osadzenia())
            self._json(200, karta)

    def _mapa(self, parametry):
        """Adresy Map Google dla karty — wołane dopiero po kliknięciu (pkt 110).

        Bez klucza `osadzenie` jest puste: przycisk mapy się nie pokazuje,
        a „Wyznacz trasę” działa, bo nie wymaga klucza.
        """
        ident = parametry.get("id", [None])[0]
        if ident is None:
            raise ValueError("brak parametru id")
        wewnetrzny = wydawane.wewnetrzny_id(ident)
        baza = silnik.polacz(sciezka_bazy())
        try:
            rekord = silnik.karta(baza, wewnetrzny)
        finally:
            baza.close()
        if rekord is None:
            self._json(404, {"blad": "nie znaleziono karty"})
            return
        pole = mapa.pole_mapy(rekord)
        self._json(200, {"osadzenie": mapa.adres_osadzenia(pole, mapa.klucz_osadzenia()),
                         "trasa": mapa.adres_trasy(pole)})


def main():
    adres = os.environ.get("DANACO_PREVIEW_URL", "127.0.0.1")
    port = int(os.environ.get("DANACO_PREVIEW_PORT", "8774"))
    if not os.path.exists(sciezka_bazy()):
        raise SystemExit(f"brak bazy roboczej podglądu: {sciezka_bazy()}")
    if not ZETON and adres != "127.0.0.1":
        raise SystemExit("nasłuch poza 127.0.0.1 wymaga DANACO_PREVIEW_TOKEN")
    _dziennik.info("podgląd instytucji na żywo: %s:%d, baza %s, produkcja do różnic: %s",
                   adres, port, sciezka_bazy(), sciezka_produkcji() or "—")
    ThreadingHTTPServer((adres, port), Obsluga).serve_forever()


if __name__ == "__main__":
    main()
