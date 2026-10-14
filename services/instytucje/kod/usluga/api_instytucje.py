# -*- coding: utf-8 -*-
"""API Repozytorium Instytucji — sądy, prokuratury, komornicy w sieci prywatnej.

Nasłuch na pętli zwrotnej (127.0.0.1:8772); ruch z platformy wchodzi przez most
na tym samym serwerze. Warstwa cienka nad bazą produkcja/biezaca/instytucje.db (SQLite, tryb WAL,
połączenie tylko do odczytu per wątek). Wzorzec: /srv/danaco/baza-lex/api/api_lex.py —
ten sam styl odpowiedzi JSON, token w nagłówku, rozdzielone kody 400/401/404/413/503,
trasa GET /zdrowie bez dotykania bazy.

Klienci: lex-web (sekcja „Repozytorium instytucji" na danaco-lex.pl) i most
most_instytucje.py serwisu e-kancelaria.app (danaco-web, przez WireGuard).

Trasy (GET z parametrami w adresie albo POST z ciałem JSON — te same pola):
    /zdrowie                         kontrola procesu (bez bazy)
    /stan                            liczby, pokrycie pól, ostatnie biegi aktualizacji
    /szukaj    q, rodzaj, szczebel, miejscowosc, kod, limit
    /jednostka id                    karta jednostki: wydziały, osoby, obszar, zakres spraw, podległe
    /wydzialy  jednostka_id          wydziały jednostki (z nazwą rodzaju spraw)
    /wlasciwosc miejsce, rodzaj_obszaru
               → który sąd (rejonowy → okręgowy → apelacyjny) i która prokuratura
                 (rejonowa → okręgowa → regionalna) są właściwe dla miejsca,
                 z podziałem na właściwość rzeczową (zakres spraw + wydziały) i komornikami rewiru
    /komornicy sad_id | rewir | miejscowosc | izba, limit
    /urzedy    q, rodzaj, kategoria, szczebel, miejscowosc, wojewodztwo, powiat, gmina, kod, teryt,
               limit, offset → urzędy (78 rodzajów) ze stronicowaniem i licznikiem całości
    /urzad     id                    karta urzędu: nadrzędne, podległe, obszar, rachunki, osoby
    /wlasciwosc_urzedow miejsce | teryt, rodzaj, limit
               → urzędy właściwe dla miejsca (urząd skarbowy, USC, starostwo…) z obszarem właściwości

Uwierzytelnienie: nagłówek X-Danaco-Instytucje-Token = DANACO_INSTYTUCJE_TOKEN
(porównanie stałoczasowe; brak tokenu w środowisku = odmowa startu).

Zmienne środowiskowe:
    DANACO_INSTYTUCJE_DB      ścieżka bazy (domyślnie instytucje.db obok programu)
    DANACO_INSTYTUCJE_ADRES   adres nasłuchu (domyślnie 127.0.0.1; ruch z platformy
                              prowadzi most na tym serwerze)
    DANACO_INSTYTUCJE_PORT    port (domyślnie 8772)
    DANACO_INSTYTUCJE_TOKEN   token (wymagany)
    DANACO_INSTYTUCJE_MAKS_WATKOW  sufit równoczesnych żądań (domyślnie 32 → 503)
    DANACO_INSTYTUCJE_GNIAZDO_S    limit czasu gniazda (domyślnie 30)
"""
from __future__ import annotations

import hmac
import json
import logging
import os
import sqlite3
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from types import ModuleType
from typing import overload
from zoneinfo import ZoneInfo

from kod.aktualizacja import zgodnosc

# Wyłącznie normalizator, z modułu wspólnego — usługa serwująca nie ładuje już
# `instytucje_db` (kod zdolny do zapisu schematu) tylko po to, żeby mieć norm().
from .normy import norm

# Ochrona przed pobieraniem maszynowym (pkt 58). Import warunkowy: brak modułu
# nie może wyłączyć prywatnego API — usługa działa dalej bez warstwy ochrony,
# a fakt jej braku odnotowuje w dzienniku przy starcie.
_ochrona: ModuleType | None
try:
    from . import ochrona as _ochrona
except Exception:  # noqa: BLE001
    _ochrona = None

KATALOG = os.path.dirname(os.path.abspath(__file__))

# Trasy wydające pełną kartę pojedynczej instytucji — liczone do budżetu kart.
TRASY_KARTY = frozenset({"/jednostka", "/urzad"})

# Trasy wydające wykaz kart. Rekordy wykazu też liczą się do budżetu różnych
# kart (pkt 58) — inaczej listami dałoby się obejść budżet. Wykaz nie niesie
# kontaktów, ale każdy widziany identyfikator wchodzi do budżetu.
TRASY_LISTY = frozenset({"/szukaj", "/przegladaj", "/urzedy", "/komornicy",
                         "/wlasciwosc", "/wlasciwosc_urzedow"})

# Płytkie stronicowanie (pkt 58): głębiej niż tyle nie da się przejść wykazem —
# dalej tylko przez zawężenie filtrem. Zamyka pobieranie przez rosnący offset.
MAKS_OFFSET_LISTY = 200

NAGLOWKI_OCHRONNE = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}

SCIEZKA_BAZY = os.environ.get("DANACO_INSTYTUCJE_DB", os.path.join(KATALOG, "instytucje.db"))
STREFA_PL = ZoneInfo("Europe/Warsaw")
MAKS_CIALO_B = 16 * 1024
_MAKS_WATKOW = max(1, int(os.environ.get("DANACO_INSTYTUCJE_MAKS_WATKOW", "32")))
_GNIAZDO_S = float(os.environ.get("DANACO_INSTYTUCJE_GNIAZDO_S", "30"))
_START_PROCESU = time.time()
_dziennik = logging.getLogger("danaco-instytucje-api")
logging.basicConfig(level=logging.INFO, format="%(message)s")

SZCZEBLE_SADU = ("rejonowy", "okregowy", "apelacyjny")
SZCZEBLE_PROK = ("rejonowy", "okregowy", "regionalny", "krajowy")
NAZWY_SZCZEBLI = {
    ("sad", "rejonowy"): "sąd rejonowy", ("sad", "okregowy"): "sąd okręgowy",
    ("sad", "apelacyjny"): "sąd apelacyjny", ("sad", "wojewodzki"): "wojewódzki sąd administracyjny",
    ("sad", "najwyzszy"): "sąd najwyższy",
    ("prokuratura", "rejonowy"): "prokuratura rejonowa", ("prokuratura", "okregowy"): "prokuratura okręgowa",
    ("prokuratura", "regionalny"): "prokuratura regionalna", ("prokuratura", "krajowy"): "Prokuratura Krajowa",
    ("kancelaria_komornicza", None): "kancelaria komornicza",
}
# Kolumny wykazu (skrótu) — bez danych kontaktowych. Telefon, e-mail, www i
# adres wydaje wyłącznie karta pojedynczej instytucji (/jednostka, /urzad),
# liczona do budżetu kart (pkt 58); wykaz i odsyłacze w karcie służą nawigacji,
# nie zbieraniu kontaktów listami. Wcześniej wykaz niósł komplet kontaktów, więc
# kilkaset żądań list oddawało całą bazę poza budżetem.
KOLUMNY_SKROTU = ("id", "rodzaj", "szczebel", "nazwa", "miejscowosc", "wojewodztwo",
                  "jednostka_nadrzedna_id")


# ── wyjątki sterujące kodem HTTP (jak w api_lex.py) ───────────────────────
class BladWejscia(ValueError):
    """Kontrolowany błąd danych wejściowych (400)."""


class NieznanaSciezka(Exception):
    """Ścieżka bez obsługi (404)."""


class NieZnaleziono(Exception):
    """Rekord o podanym identyfikatorze nie istnieje (404)."""


class ZaDuzeCialo(Exception):
    def __init__(self, dlugosc: int):
        super().__init__(dlugosc)
        self.dlugosc = dlugosc


# ── liczniki i sufit wątków ───────────────────────────────────────────────
_watki_rygiel = threading.Lock()
_watki_aktywne = 0
_liczniki_rygiel = threading.Lock()
_liczniki = {"200": 0, "400": 0, "401": 0, "404": 0, "413": 0, "429": 0, "500": 0, "503": 0,
             "zerwane": 0}


def _zlicz(kod: str) -> None:
    with _liczniki_rygiel:
        _liczniki[kod] = _liczniki.get(kod, 0) + 1


def _zajmij_watek() -> bool:
    global _watki_aktywne
    with _watki_rygiel:
        if _watki_aktywne >= _MAKS_WATKOW:
            return False
        _watki_aktywne += 1
        return True


def _zwolnij_watek() -> None:
    global _watki_aktywne
    with _watki_rygiel:
        _watki_aktywne -= 1


def zamaskuj_blad(kontekst: str) -> dict:
    _dziennik.exception("Niepowodzenie: %s", kontekst)
    return {"przyczyna": f"Niepowodzenie wykonania zapytania ({kontekst}) — "
                         "szczegóły odnotowano w dzienniku serwera."}


# ── baza: połączenie tylko do odczytu per wątek ───────────────────────────
_lokalne = threading.local()


def db() -> sqlite3.Connection:
    c = getattr(_lokalne, "db", None)
    if c is None:
        c = sqlite3.connect(f"file:{SCIEZKA_BAZY}?mode=ro", uri=True, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA busy_timeout=15000")
        c.execute("PRAGMA query_only=1")
        c.create_function("norm", 1, norm)
        _lokalne.db = c
    return c


def zamknij_db() -> None:
    c = getattr(_lokalne, "db", None)
    if c is not None:
        try:
            c.close()
        finally:
            _lokalne.db = None


# Pola, których usługa NIE wydaje nigdy (pkt 54): pochodzenie danych (`zrodl*`,
# `pobrano`) i pola wewnętrzne warstwy wyszukiwania (`*_norm`). Warstwa zastana
# niesie je w prawie każdej tabeli, a odpowiedzi budujemy z `SELECT *`, więc
# odsiew musi stać w jednym miejscu — tutaj, przez które idzie każdy wiersz.
# Jedyny dozwolony wyjątek to `zrodlo_domena` — domena do stopki karty (pkt 102).
DOZWOLONE_MIMO_PRZEDROSTKA = frozenset({"zrodlo_domena"})


def _wydawane(nazwa: str) -> bool:
    if nazwa in DOZWOLONE_MIMO_PRZEDROSTKA:
        return True
    return not (nazwa.startswith("zrodl") or nazwa == "pobrano" or nazwa.endswith("_norm"))


@overload
def wiersz(r: sqlite3.Row, kolumny: tuple[str, ...] | None = None) -> dict: ...
@overload
def wiersz(r: None, kolumny: tuple[str, ...] | None = None) -> None: ...
def wiersz(r: sqlite3.Row | None, kolumny: tuple[str, ...] | None = None) -> dict | None:
    if r is None:
        return None
    nazwy = [k for k in (kolumny or r.keys()) if _wydawane(k)]
    return {k: r[k] for k in nazwy if k in r.keys()}


def _etykieta(rodzaj: str, szczebel: str | None, nazwa: str | None = None) -> str:
    # Sąd Najwyższy i Naczelny Sąd Administracyjny dzielą szczebel, ale są odrębnymi sądami.
    if rodzaj == "sad" and szczebel == "najwyzszy" and nazwa:
        if nazwa.startswith("Naczelny"):
            return "naczelny sąd administracyjny"
        return "sąd najwyższy"
    return NAZWY_SZCZEBLI.get((rodzaj, szczebel if rodzaj != "kancelaria_komornicza" else None), rodzaj)


def skrot(r: sqlite3.Row) -> dict:
    # Wykaz bez kontaktów i bez adresu ulicznego — sama nawigacja (pkt 54, 58).
    d = wiersz(r, KOLUMNY_SKROTU) or {}
    d["etykieta"] = _etykieta(r["rodzaj"], r["szczebel"], r["nazwa"])
    return d


def adres_jednej_linii(r: sqlite3.Row | dict) -> str | None:
    ul = r["ulica"]
    nr = r["nr_domu"]
    kod = r["kod_pocztowy"]
    m = r["miejscowosc"]
    czesci = []
    if ul:
        czesci.append(f"{ul} {nr}".strip() if nr else ul)
    if kod or m:
        czesci.append(" ".join(x for x in (kod, m) if x))
    return ", ".join(czesci) or None


# ── walidacja wejścia ─────────────────────────────────────────────────────
def _tekst(dane: dict, pole: str, wymagane: bool = False, maks: int = 200) -> str | None:
    w = dane.get(pole)
    if w is None or (isinstance(w, str) and not w.strip()):
        if wymagane:
            raise BladWejscia(f"brak wymaganego pola: {pole}")
        return None
    if not isinstance(w, str):
        w = str(w)
    w = w.strip()
    if len(w) > maks:
        raise BladWejscia(f"pole {pole} dłuższe niż {maks} znaków")
    return w


def _liczba(dane: dict, pole: str, domyslna: int, minimum: int, maksimum: int) -> int:
    w = dane.get(pole)
    if w is None or w == "":
        return domyslna
    try:
        n = int(w)
    except (TypeError, ValueError):
        raise BladWejscia(f"pole {pole} musi być liczbą całkowitą") from None
    return max(minimum, min(maksimum, n))


def _identyfikator(dane: dict, pole: str) -> int:
    w = dane.get(pole)
    if w is None or w == "":
        raise BladWejscia(f"brak wymaganego pola: {pole}")
    try:
        n = int(w)
    except (TypeError, ValueError):
        raise BladWejscia(f"pole {pole} musi być liczbą całkowitą") from None
    if n <= 0:
        raise BladWejscia(f"pole {pole} musi być dodatnie")
    return n


# ── czynności ─────────────────────────────────────────────────────────────
def zdrowie() -> dict:
    with _liczniki_rygiel:
        liczniki = dict(_liczniki)
    try:
        fd = len(os.listdir("/proc/self/fd"))
    except OSError:
        fd = None
    return {
        "ok": True, "wersja": Obsluga.server_version, "pid": os.getpid(),
        "czas_pracy_s": round(time.time() - _START_PROCESU, 1),
        "baza": SCIEZKA_BAZY, "baza_istnieje": os.path.exists(SCIEZKA_BAZY),
        "fd": fd, "watki": threading.active_count(), "watki_aktywne": _watki_aktywne,
        "watki_maks": _MAKS_WATKOW, "liczniki": liczniki,
        "czas": datetime.now(STREFA_PL).isoformat(timespec="seconds"),
    }


def stan() -> dict:
    c = db()
    liczby = [wiersz(r) for r in c.execute(
        "SELECT rodzaj, szczebel, COUNT(*) AS liczba FROM jednostki WHERE aktywna=1 "
        "GROUP BY rodzaj, szczebel ORDER BY rodzaj, szczebel")]
    # Sądy powszechne i sądy administracyjne mierzone osobno: mają inne źródła i inne pokrycie,
    # a łączna średnia zaciera fakt, że wszystkie 377 sądów powszechnych ma komplet danych.
    GRUPY = (
        ("sad", "AND j.szczebel IN ('rejonowy','okregowy','apelacyjny')", "sady_powszechne"),
        ("sad", "AND j.szczebel IN ('wojewodzki','najwyzszy')", "sady_administracyjne_i_najwyzsze"),
        ("prokuratura", "", "prokuratury"),
        ("kancelaria_komornicza", "", "kancelarie_komornicze"),
    )
    pokrycie = {}
    for rodzaj, dodatek, nazwa_grupy in GRUPY:
        r = c.execute(
            "SELECT COUNT(*) n, SUM(j.telefon IS NOT NULL) tel, SUM(j.email IS NOT NULL) email, "
            "SUM(j.www IS NOT NULL) www, "
            "SUM(j.ulica IS NOT NULL AND j.kod_pocztowy IS NOT NULL AND j.miejscowosc IS NOT NULL) adres, "
            "SUM(j.id IN (SELECT jednostka_id FROM wlasciwosc_miejscowa WHERE aktywna=1)) obszar "
            f"FROM jednostki j WHERE j.aktywna=1 AND j.rodzaj=? {dodatek}", (rodzaj,)).fetchone()
        n = r["n"] or 0
        pokrycie[nazwa_grupy] = {"jednostki": n, **{k: (round(100.0 * (r[k] or 0) / n, 1) if n else None)
                                                    for k in ("tel", "email", "www", "adres", "obszar")}}
    # Zgodność wstecz: klucz "sad" pozostaje i oznacza sądy powszechne (377), tak jak przed
    # dołączeniem sądów administracyjnych — dokładnie tę liczbę deklarują obie witryny.
    pokrycie["sad"] = pokrycie["sady_powszechne"]
    pokrycie["prokuratura"] = pokrycie["prokuratury"]
    pokrycie["kancelaria_komornicza"] = pokrycie["kancelarie_komornicze"]
    inne = {
        "wydzialy": c.execute("SELECT COUNT(*) FROM wydzialy WHERE aktywna=1").fetchone()[0],
        "osoby_funkcyjne": c.execute("SELECT COUNT(*) FROM osoby_funkcyjne WHERE aktywna=1").fetchone()[0],
        "obszary_wlasciwosci": c.execute("SELECT COUNT(*) FROM wlasciwosc_miejscowa WHERE aktywna=1").fetchone()[0],
        "urzedy": c.execute("SELECT COUNT(*) FROM urzedy WHERE aktywna=1").fetchone()[0],
        "rodzaje_urzedow": c.execute("SELECT COUNT(DISTINCT rodzaj) FROM urzedy WHERE aktywna=1").fetchone()[0],
        "kierownicy_prokuratur": c.execute(
            "SELECT COUNT(DISTINCT jednostka_id) FROM osoby_funkcyjne WHERE aktywna=1 "
            "AND funkcja LIKE 'prokurator%'").fetchone()[0],
    }
    biegi = [wiersz(r) for r in c.execute(
        "SELECT id, rodzaj, start, koniec, nowe, zmienione, usuniete, blad FROM biegi_aktualizacji "
        "ORDER BY id DESC LIMIT 8")]
    ostatnie = c.execute(
        "SELECT MAX(koniec) FROM biegi_aktualizacji WHERE blad IS NULL").fetchone()[0]
    return {"liczby": liczby, "pokrycie_procent": pokrycie, **inne,
            "ostatnia_udana_aktualizacja": ostatnie, "biegi": biegi,
            "czas": datetime.now(STREFA_PL).isoformat(timespec="seconds")}


def szukaj(dane: dict) -> dict:
    q = _tekst(dane, "q", maks=200)
    rodzaj = _tekst(dane, "rodzaj", maks=30)
    szczebel = _tekst(dane, "szczebel", maks=30)
    miejscowosc = _tekst(dane, "miejscowosc", maks=100)
    kod = _tekst(dane, "kod", maks=10)
    limit = _liczba(dane, "limit", 30, 1, 100)
    if not any((q, miejscowosc, kod)):
        raise BladWejscia("podaj co najmniej jedno z pól: q, miejscowosc, kod")
    if q is not None and len(q) < 2:
        raise BladWejscia("pole q musi mieć co najmniej 2 znaki")
    if rodzaj and rodzaj not in ("sad", "prokuratura", "kancelaria_komornicza"):
        raise BladWejscia("nieznany rodzaj (sad | prokuratura | kancelaria_komornicza)")
    warunki, arg = ["j.aktywna=1"], []
    if q:
        warunki.append("norm(j.nazwa) LIKE ?")
        arg.append(f"%{norm(q)}%")
    if rodzaj:
        warunki.append("j.rodzaj=?")
        arg.append(rodzaj)
    if szczebel:
        warunki.append("j.szczebel=?")
        arg.append(szczebel)
    if miejscowosc:
        warunki.append("norm(j.miejscowosc)=?")
        arg.append(norm(miejscowosc))
    if kod:
        warunki.append("REPLACE(j.kod_pocztowy,'-','') LIKE ?")
        arg.append(kod.replace("-", "") + "%")
    sql = ("SELECT j.* FROM jednostki j WHERE " + " AND ".join(warunki) +
           " ORDER BY CASE j.rodzaj WHEN 'sad' THEN 0 WHEN 'prokuratura' THEN 1 ELSE 2 END, "
           "CASE j.szczebel WHEN 'krajowy' THEN 0 WHEN 'najwyzszy' THEN 0 WHEN 'apelacyjny' THEN 1 "
           "WHEN 'regionalny' THEN 1 WHEN 'okregowy' THEN 2 WHEN 'wojewodzki' THEN 2 ELSE 3 END, j.nazwa "
           "LIMIT ?")
    wyniki = [skrot(r) for r in db().execute(sql, [*arg, limit + 1])]
    return {"q": q, "liczba": min(len(wyniki), limit), "wiecej": len(wyniki) > limit,
            "wyniki": wyniki[:limit]}


def _wydzialy(jid: int) -> list[dict]:
    return [wiersz(r) for r in db().execute(
        "SELECT w.id, w.numer, w.numer_arabski, w.nazwa, w.rodzaj_spraw, s.nazwa AS rodzaj_spraw_nazwa, "
        "w.ulica, w.nr_domu, w.kod_pocztowy, w.miejscowosc, w.telefon, w.faks, w.email, "
        "w.przewodniczacy, w.zrodlo_url, w.pobrano FROM wydzialy w "
        "LEFT JOIN slownik_wlasciwosci_rzeczowej s ON s.kod=w.rodzaj_spraw "
        "WHERE w.jednostka_id=? AND w.aktywna=1 ORDER BY w.numer_arabski IS NULL, w.numer_arabski, w.nazwa",
        (jid,))]


def _osoby(jid: int) -> list[dict]:
    return [wiersz(r) for r in db().execute(
        "SELECT id, funkcja, imie, nazwisko, tytul, od_kiedy, telefon, email, zrodlo_url, pobrano "
        "FROM osoby_funkcyjne WHERE jednostka_id=? AND aktywna=1 ORDER BY funkcja, nazwisko", (jid,))]


def _zakres(jid: int) -> dict | None:
    r = db().execute("SELECT zakres_spraw, rodzaje_spraw, zrodlo_url, pobrano FROM zakres_spraw_jednostki "
                     "WHERE jednostka_id=?", (jid,)).fetchone()
    if r is None:
        return None
    d = wiersz(r)
    try:
        d["rodzaje_spraw"] = json.loads(d["rodzaje_spraw"]) if d.get("rodzaje_spraw") else None
    except ValueError:
        pass
    return d


def _obszary(jid: int, limit: int = 600) -> dict:
    c = db()
    n = c.execute("SELECT COUNT(*) FROM wlasciwosc_miejscowa WHERE jednostka_id=? AND aktywna=1",
                  (jid,)).fetchone()[0]
    lista = [wiersz(r) for r in c.execute(
        "SELECT rodzaj_obszaru, nazwa_obszaru, teryt, zrodlo_url, pobrano FROM wlasciwosc_miejscowa "
        "WHERE jednostka_id=? AND aktywna=1 ORDER BY CASE rodzaj_obszaru WHEN 'wojewodztwo' THEN 0 "
        "WHEN 'powiat' THEN 1 WHEN 'miejscowosc' THEN 2 WHEN 'gmina' THEN 3 ELSE 4 END, nazwa_obszaru LIMIT ?",
        (jid, limit))]
    return {"liczba": n, "obszary": lista, "ucieto": n > limit}


def _komornicy_sadu(sad_id: int, limit: int = 200) -> dict:
    c = db()
    n = c.execute("SELECT COUNT(*) FROM komornicy_dodatkowe d JOIN jednostki j ON j.id=d.jednostka_id "
                  "WHERE d.sad_rejonowy_id=? AND j.aktywna=1", (sad_id,)).fetchone()[0]
    lista = [wiersz(r) for r in c.execute(
        "SELECT v.*, d.sad_rejonowy_id FROM v_komornicy v JOIN komornicy_dodatkowe d ON d.jednostka_id=v.jednostka_id "
        "WHERE d.sad_rejonowy_id=? ORDER BY v.status_kancelarii IS NOT NULL, v.imie_nazwisko LIMIT ?",
        (sad_id, limit))]
    return {"liczba": n, "kancelarie": lista, "ucieto": n > limit}


def jednostka(dane: dict) -> dict:
    jid = _identyfikator(dane, "id")
    c = db()
    r = c.execute("SELECT * FROM jednostki WHERE id=?", (jid,)).fetchone()
    if r is None:
        raise NieZnaleziono()
    d = wiersz(r)
    d.pop("klucz", None)
    d["etykieta"] = _etykieta(r["rodzaj"], r["szczebel"], r["nazwa"])
    d["adres"] = adres_jednej_linii(r)
    nad = None
    lancuch: list = []
    biezaca = r
    while biezaca is not None and biezaca["jednostka_nadrzedna_id"] and len(lancuch) < 6:
        biezaca = c.execute("SELECT * FROM jednostki WHERE id=?", (biezaca["jednostka_nadrzedna_id"],)).fetchone()
        if biezaca is None:
            break
        lancuch.append(skrot(biezaca))
    if lancuch:
        nad = lancuch[0]
    d["jednostka_nadrzedna"] = nad
    d["lancuch_nadrzednych"] = lancuch
    d["podlegle"] = [skrot(x) for x in c.execute(
        "SELECT * FROM jednostki WHERE jednostka_nadrzedna_id=? AND aktywna=1 ORDER BY szczebel, nazwa", (jid,))]
    d["wydzialy"] = _wydzialy(jid)
    d["osoby_funkcyjne"] = _osoby(jid)
    d["zakres_spraw"] = _zakres(jid)
    d["wlasciwosc_miejscowa"] = _obszary(jid)
    if r["rodzaj"] == "kancelaria_komornicza":
        k = c.execute("SELECT * FROM komornicy_dodatkowe WHERE jednostka_id=?", (jid,)).fetchone()
        d["komornik"] = wiersz(k)
        if k is not None and k["sad_rejonowy_id"]:
            sr = c.execute("SELECT * FROM jednostki WHERE id=?", (k["sad_rejonowy_id"],)).fetchone()
            d["sad_rejonowy"] = skrot(sr) if sr is not None else None
            d["rewir"] = _obszary(k["sad_rejonowy_id"])
    elif r["rodzaj"] == "sad" and r["szczebel"] == "rejonowy":
        d["komornicy"] = _komornicy_sadu(jid)
    d["podlegle_urzedy"] = _podlegle_urzedy(jid)
    return d


def wydzialy(dane: dict) -> dict:
    jid = _identyfikator(dane, "jednostka_id")
    r = db().execute("SELECT id, nazwa, rodzaj, szczebel FROM jednostki WHERE id=?", (jid,)).fetchone()
    if r is None:
        raise NieZnaleziono()
    lista = _wydzialy(jid)
    return {"jednostka": wiersz(r), "liczba": len(lista), "wydzialy": lista}


def _grupuj_wydzialy(lista: list[dict]) -> dict[str, list[dict]]:
    grupy: dict[str, list[dict]] = {}
    for w in lista:
        klucz = w.get("rodzaj_spraw_nazwa") or "inne / nierozpoznane"
        grupy.setdefault(klucz, []).append({k: w[k] for k in ("id", "numer", "nazwa", "telefon", "email", "ulica", "nr_domu", "kod_pocztowy", "miejscowosc")})
    return grupy


def _karta_wlasciwosci(r: sqlite3.Row, trafienia: list[dict], z_komornikami: bool) -> dict:
    d = skrot(r)
    # /wlasciwosc to trasa karty (sąd właściwy dla miejsca), liczona do budżetu
    # kart — niesie komplet teleadresu, nie sam skrót nawigacyjny (pkt 58).
    d["adres"] = adres_jednej_linii(r)
    d["telefon"] = r["telefon"]
    d["email"] = r["email"]
    d["faks"] = r["faks"]
    d["epuap"] = r["epuap"]
    # Bez `zrodlo_url` i `pobrano`: pochodzenie danych nie wychodzi do użytkownika
    # (pkt 54). Odsiew w `wiersz()` ich tu nie łapie, bo szły wprost z wiersza bazy.
    d["dopasowane_obszary"] = trafienia
    d["zakres_spraw"] = _zakres(r["id"])
    wyd = _wydzialy(r["id"])
    d["wydzialy_wg_rodzaju_spraw"] = _grupuj_wydzialy(wyd)
    d["liczba_wydzialow"] = len(wyd)
    d["osoby_funkcyjne"] = _osoby(r["id"])
    if r["rodzaj"] == "sad" and r["szczebel"] == "rejonowy":
        dz = [wiersz(x) for x in db().execute(
            "SELECT rodzaj_obszaru, nazwa_obszaru FROM wlasciwosc_miejscowa WHERE jednostka_id=? "
            "AND aktywna=1 AND rodzaj_obszaru='dzielnica' ORDER BY nazwa_obszaru", (r["id"],))]
        if dz:
            d["dzielnice"] = [x["nazwa_obszaru"] for x in dz]
        if z_komornikami:
            d["komornicy"] = _komornicy_sadu(r["id"], limit=100)
    if r["rodzaj"] == "prokuratura" and r["szczebel"] == "rejonowy":
        dz = [x["nazwa_obszaru"] for x in db().execute(
            "SELECT nazwa_obszaru FROM wlasciwosc_miejscowa WHERE jednostka_id=? AND aktywna=1 "
            "AND rodzaj_obszaru='dzielnica' ORDER BY nazwa_obszaru", (r["id"],))]
        if dz:
            d["dzielnice"] = dz
    return d


def _nadrzedna(r: sqlite3.Row) -> sqlite3.Row | None:
    if not r["jednostka_nadrzedna_id"]:
        return None
    return db().execute("SELECT * FROM jednostki WHERE id=? AND aktywna=1", (r["jednostka_nadrzedna_id"],)).fetchone()


def wlasciwosc(dane: dict) -> dict:
    miejsce = _tekst(dane, "miejsce", wymagane=True, maks=200)
    rodzaj_obszaru = _tekst(dane, "rodzaj_obszaru", maks=20)
    if rodzaj_obszaru and rodzaj_obszaru not in ("gmina", "powiat", "miejscowosc", "dzielnica", "wojewodztwo"):
        raise BladWejscia("nieznany rodzaj_obszaru")
    z_komornikami = str(dane.get("komornicy", "1")).lower() not in ("0", "false", "nie")
    n = norm(miejsce)
    if len(n) < 2:
        raise BladWejscia("pole miejsce musi mieć co najmniej 2 znaki")
    c = db()
    # kandydat: „Gmina X" / „miasto X" → X
    for przedrostek in ("gmina ", "miasto ", "m ", "gm "):
        if n.startswith(przedrostek):
            n = n[len(przedrostek):]
    warunek = "w.aktywna=1 AND j.aktywna=1 AND w.nazwa_norm=? AND j.szczebel='rejonowy'"
    arg: list = [n]
    if rodzaj_obszaru:
        warunek += " AND w.rodzaj_obszaru=?"
        arg.append(rodzaj_obszaru)
    trafienia = c.execute(
        "SELECT w.jednostka_id, w.rodzaj_obszaru, w.nazwa_obszaru, w.zrodlo_url, w.pobrano, j.rodzaj "
        "FROM wlasciwosc_miejscowa w JOIN jednostki j ON j.id=w.jednostka_id WHERE " + warunek +
        " ORDER BY j.rodzaj, w.rodzaj_obszaru", arg).fetchall()
    odpowiedz: dict = {"miejsce": miejsce, "znaleziono": bool(trafienia)}
    if not trafienia:
        propozycje = [wiersz(r) for r in c.execute(
            "SELECT DISTINCT nazwa_obszaru, rodzaj_obszaru FROM wlasciwosc_miejscowa WHERE aktywna=1 "
            "AND nazwa_norm LIKE ? ORDER BY nazwa_obszaru LIMIT 20", (n + "%",))]
        if not propozycje and len(n) >= 4:
            propozycje = [wiersz(r) for r in c.execute(
                "SELECT DISTINCT nazwa_obszaru, rodzaj_obszaru FROM wlasciwosc_miejscowa WHERE aktywna=1 "
                "AND nazwa_norm LIKE ? ORDER BY nazwa_obszaru LIMIT 20", ("%" + n + "%",))]
        odpowiedz["propozycje"] = propozycje
        odpowiedz["uwaga"] = ("Nie znaleziono obszaru o tej nazwie w rozporządzeniach o siedzibach "
                              "i obszarach właściwości sądów i prokuratur.")
        return odpowiedz

    def _lancuch(rodzaj: str, szczeble: tuple[str, ...]) -> dict:
        wg_id: dict[int, list[dict]] = {}
        for t in trafienia:
            if t["rodzaj"] == rodzaj:
                wg_id.setdefault(t["jednostka_id"], []).append(
                    {"rodzaj_obszaru": t["rodzaj_obszaru"],
                     "nazwa_obszaru": t["nazwa_obszaru"]})   # bez pochodzenia (pkt 54)
        poziomy: dict[str, list[dict]] = {s: [] for s in szczeble}
        widziane: set[int] = set()
        for jid, traf in wg_id.items():
            r = c.execute("SELECT * FROM jednostki WHERE id=? AND aktywna=1", (jid,)).fetchone()
            if r is None:
                continue
            poziomy[szczeble[0]].append(_karta_wlasciwosci(r, traf, z_komornikami))
            widziane.add(jid)
            wyzsza = _nadrzedna(r)
            glebokosc = 1
            while wyzsza is not None and glebokosc < len(szczeble):
                if wyzsza["id"] not in widziane:
                    poziomy.setdefault(wyzsza["szczebel"], []).append(
                        _karta_wlasciwosci(wyzsza, [], False))
                    widziane.add(wyzsza["id"])
                wyzsza = _nadrzedna(wyzsza)
                glebokosc += 1
        return poziomy

    sady = _lancuch("sad", SZCZEBLE_SADU)
    prokuratury = _lancuch("prokuratura", SZCZEBLE_PROK)
    odpowiedz["sady"] = sady
    odpowiedz["prokuratury"] = prokuratury
    uwagi = []
    if len(sady.get("rejonowy", [])) > 1:
        uwagi.append("Miejsce leży w obszarze kilku sądów rejonowych (miasto dzielone między sądy albo "
                     "kilka miejscowości o tej nazwie) — właściwość zależy od dzielnicy, ulicy lub gminy; "
                     "porównaj pola dopasowane_obszary i dzielnice.")
    if len(prokuratury.get("rejonowy", [])) > 1:
        uwagi.append("Miejsce leży w obszarze kilku prokuratur rejonowych — patrz dopasowane_obszary i dzielnice.")
    if not prokuratury.get("rejonowy"):
        uwagi.append("Brak prokuratury rejonowej dopasowanej do tej nazwy obszaru (67 prokuratur wielkomiejskich "
                     "ma właściwość opisaną granicami ulic — zapisana jest tylko miejscowość).")
    odpowiedz["uwagi"] = uwagi
    # Wykaz adresów źródłowych zdjęty: opis pochodzenia danych nie wychodzi do
    # użytkownika (pkt 54). Dowód wartości niesie zestaw zmian wydania, nie API.
    return odpowiedz


def komornicy(dane: dict) -> dict:
    limit = _liczba(dane, "limit", 50, 1, 300)
    warunki: list[str] = ["j.aktywna=1"]
    arg: list = []
    sad_id = dane.get("sad_id")
    rewir = _tekst(dane, "rewir", maks=200)
    miejscowosc = _tekst(dane, "miejscowosc", maks=100)
    izba = _tekst(dane, "izba", maks=100)
    nazwisko = _tekst(dane, "nazwisko", maks=100)
    if sad_id not in (None, ""):
        warunki.append("d.sad_rejonowy_id=?")
        arg.append(_identyfikator(dane, "sad_id"))
    if rewir:
        warunki.append("(norm(d.sad_rejonowy) LIKE ? OR d.sad_rejonowy_id IN "
                       "(SELECT id FROM jednostki WHERE rodzaj='sad' AND norm(nazwa) LIKE ?))")
        arg += [f"%{norm(rewir)}%", f"%{norm(rewir)}%"]
    if miejscowosc:
        warunki.append("norm(j.miejscowosc)=?")
        arg.append(norm(miejscowosc))
    if izba:
        warunki.append("norm(d.izba_komornicza) LIKE ?")
        arg.append(f"%{norm(izba)}%")
    if nazwisko:
        warunki.append("norm(d.imie_nazwisko) LIKE ?")
        arg.append(f"%{norm(nazwisko)}%")
    if len(warunki) == 1:
        raise BladWejscia("podaj co najmniej jedno z pól: sad_id, rewir, miejscowosc, izba, nazwisko")
    # Wykaz bez danych kontaktowych, adresu ulicznego i rachunków — te wydaje
    # karta komornika (/jednostka?id=jednostka_id), liczona do budżetu (pkt 58).
    # Wcześniej wykaz oddawał telefon, e-mail, www i rachunek wszystkich kancelarii
    # w kilkunastu żądaniach, poza budżetem.
    sql = ("SELECT j.id AS jednostka_id, j.nazwa AS nazwa_kancelarii, d.imie_nazwisko, d.numer_kancelarii, "
           "d.czy_zastepca, d.zastepowany_komornik, d.sad_rejonowy, d.sad_rejonowy_id, d.sad_okregowy, "
           "d.izba_komornicza, j.miejscowosc, j.wojewodztwo, d.status_kancelarii, d.wybor_wierzyciela, "
           "d.wybor_wierzyciela_zrodlo FROM jednostki j "
           "JOIN komornicy_dodatkowe d ON d.jednostka_id=j.id WHERE " + " AND ".join(warunki) +
           " ORDER BY d.status_kancelarii IS NOT NULL, d.sad_rejonowy, d.imie_nazwisko LIMIT ?")
    lista = [wiersz(r) for r in db().execute(sql, [*arg, limit + 1])]
    return {"liczba": min(len(lista), limit), "wiecej": len(lista) > limit, "kancelarie": lista[:limit],
            "podstawa_rewiru": "art. 8 ust. 2 ustawy o komornikach sądowych — rewirem jest obszar "
                               "właściwości sądu rejonowego, przy którym działa komornik"}


def przegladaj(dane: dict) -> dict:
    """Repozytorium do przeglądania ręcznego: stronicowanie, licznik całości, filtry.

    W odróżnieniu od /szukaj nie wymaga frazy — pusty formularz zwraca pierwszą stronę
    całego zbioru, a klient wyświetla „pokazano X z Y”.
    """
    q = _tekst(dane, "q", maks=200)
    rodzaj = _tekst(dane, "rodzaj", maks=30)
    szczebel = _tekst(dane, "szczebel", maks=30)
    miejscowosc = _tekst(dane, "miejscowosc", maks=100)
    wojewodztwo = _tekst(dane, "wojewodztwo", maks=60)
    wydzial = _tekst(dane, "wydzial", maks=120)
    limit = _liczba(dane, "limit", 25, 1, 100)
    offset = _liczba(dane, "offset", 0, 0, MAKS_OFFSET_LISTY)
    if rodzaj and rodzaj not in ("sad", "prokuratura", "kancelaria_komornicza"):
        raise BladWejscia("nieznany rodzaj (sad | prokuratura | kancelaria_komornicza)")
    warunki, arg = ["j.aktywna=1"], []
    if q:
        warunki.append("(norm(j.nazwa) LIKE ? OR norm(COALESCE(j.miejscowosc,'')) LIKE ?)")
        arg += [f"%{norm(q)}%", f"%{norm(q)}%"]
    if rodzaj:
        warunki.append("j.rodzaj=?")
        arg.append(rodzaj)
    if szczebel:
        warunki.append("j.szczebel=?")
        arg.append(szczebel)
    if miejscowosc:
        warunki.append("norm(j.miejscowosc)=?")
        arg.append(norm(miejscowosc))
    if wojewodztwo:
        warunki.append("norm(COALESCE(j.wojewodztwo,''))=?")
        arg.append(norm(wojewodztwo))
    if wydzial:
        warunki.append("EXISTS (SELECT 1 FROM wydzialy w WHERE w.jednostka_id=j.id "
                       "AND w.aktywna=1 AND norm(w.nazwa) LIKE ?)")
        arg.append(f"%{norm(wydzial)}%")
    gdzie = " AND ".join(warunki)
    c = db()
    razem = c.execute("SELECT COUNT(*) FROM jednostki j WHERE " + gdzie, arg).fetchone()[0]
    sql = ("SELECT j.* FROM jednostki j WHERE " + gdzie +
           " ORDER BY CASE j.rodzaj WHEN 'sad' THEN 0 WHEN 'prokuratura' THEN 1 ELSE 2 END, "
           "CASE j.szczebel WHEN 'krajowy' THEN 0 WHEN 'najwyzszy' THEN 0 WHEN 'apelacyjny' THEN 1 "
           "WHEN 'regionalny' THEN 1 WHEN 'okregowy' THEN 2 WHEN 'wojewodzki' THEN 2 ELSE 3 END, "
           "j.nazwa LIMIT ? OFFSET ?")
    wyniki = [skrot(r) for r in c.execute(sql, [*arg, limit, offset])]
    return {"razem": razem, "offset": offset, "limit": limit,
            "pokazano": len(wyniki), "wyniki": wyniki}


def slowniki(dane: dict) -> dict:
    """Wartości do rozwijanych filtrów — liczone z bazy, nie wpisane na sztywno."""
    c = db()
    return {
        "rodzaje": [wiersz(r) for r in c.execute(
            "SELECT rodzaj, COUNT(*) AS liczba FROM jednostki WHERE aktywna=1 "
            "GROUP BY rodzaj ORDER BY rodzaj")],
        "szczeble": [wiersz(r) for r in c.execute(
            "SELECT rodzaj, szczebel, COUNT(*) AS liczba FROM jednostki WHERE aktywna=1 "
            "AND szczebel IS NOT NULL GROUP BY rodzaj, szczebel ORDER BY rodzaj, szczebel")],
        "wojewodztwa": [wiersz(r) for r in c.execute(
            "SELECT wojewodztwo, COUNT(*) AS liczba FROM jednostki WHERE aktywna=1 "
            "AND wojewodztwo IS NOT NULL AND wojewodztwo<>'' "
            "GROUP BY wojewodztwo ORDER BY wojewodztwo")],
        "wydzialy": [wiersz(r) for r in c.execute(
            "SELECT nazwa, COUNT(*) AS liczba FROM wydzialy WHERE aktywna=1 "
            "GROUP BY nazwa HAVING liczba>=3 ORDER BY liczba DESC, nazwa LIMIT 60")],
        "rodzaje_urzedow": [wiersz(r) for r in c.execute(
            "SELECT rodzaj, kategoria, COUNT(*) AS liczba FROM urzedy WHERE aktywna=1 "
            "GROUP BY rodzaj ORDER BY rodzaj")],
        "szczeble_urzedow": [wiersz(r) for r in c.execute(
            "SELECT szczebel, COUNT(*) AS liczba FROM urzedy WHERE aktywna=1 AND szczebel<>'' "
            "GROUP BY szczebel ORDER BY szczebel")],
    }


# ── urzędy: druga tabela bazy, 78 rodzajów poza sądami, prokuraturami i komornikami ──
# Identyfikatory urzędów zaczynają się od 100001, jednostek kończą poniżej tysiąca, więc
# sam numer rozstrzyga, w której tabeli leży rekord nadrzędny.
PROG_ID_URZEDU = 100000
KOLEJNOSC_URZEDOW = ("CASE u.szczebel WHEN 'centralny' THEN 0 WHEN 'regionalny' THEN 1 "
                     "WHEN 'wojewodzki' THEN 2 WHEN 'podregionalny' THEN 3 WHEN 'powiatowy' THEN 4 "
                     "WHEN 'gminny' THEN 5 ELSE 6 END, u.nazwa")


def _bez_pustych(r: sqlite3.Row, kolumny) -> dict:
    # Tabela urzędów zapisuje brak wartości pustym napisem; klient dostaje null jak przy jednostkach.
    return {k: (r[k] if r[k] != "" else None) for k in kolumny}


def skrot_urzedu(r: sqlite3.Row) -> dict:
    # Wykaz urzędów bez kontaktów i adresu ulicznego — karta pod /urzad (pkt 58).
    d = _bez_pustych(r, (*KOLUMNY_SKROTU, "kategoria", "powiat", "gmina", "teryt_siedziby"))
    d["tabela"] = "urzedy"
    d["etykieta"] = (r["rodzaj"] or "").replace("_", " ")
    return d


def _skrot_dowolny(c: sqlite3.Connection, identyfikator) -> dict | None:
    try:
        n = int(identyfikator)
    except (TypeError, ValueError):
        return None
    if n >= PROG_ID_URZEDU:
        r = c.execute("SELECT * FROM urzedy WHERE id=?", (str(n),)).fetchone()
        return {**skrot_urzedu(r), "_nadrzedny": r["jednostka_nadrzedna_id"]} if r is not None else None
    r = c.execute("SELECT * FROM jednostki WHERE id=?", (str(n),)).fetchone()
    return {**skrot(r), "tabela": "jednostki", "_nadrzedny": r["jednostka_nadrzedna_id"]} if r is not None else None


def _podlegle_urzedy(pid: int, limit: int = 300) -> dict:
    c = db()
    n = c.execute("SELECT COUNT(*) FROM urzedy WHERE jednostka_nadrzedna_id=? AND aktywna=1",
                  (str(pid),)).fetchone()[0]
    lista = [skrot_urzedu(r) for r in c.execute(
        f"SELECT u.* FROM urzedy u WHERE u.jednostka_nadrzedna_id=? AND u.aktywna=1 "
        f"ORDER BY {KOLEJNOSC_URZEDOW} LIMIT ?", (str(pid), limit))]
    return {"liczba": n, "urzedy": lista, "ucieto": n > limit}


def _obszary_urzedu(uid: int, limit: int = 600) -> dict:
    c = db()
    n = c.execute("SELECT COUNT(*) FROM urzedy_wlasciwosc_miejscowa WHERE urzad_id=? AND aktywna=1",
                  (str(uid),)).fetchone()[0]
    lista = [_bez_pustych(r, r.keys()) for r in c.execute(
        "SELECT rodzaj_obszaru, nazwa_obszaru, teryt, uwagi, zrodlo_url, pobrano "
        "FROM urzedy_wlasciwosc_miejscowa WHERE urzad_id=? AND aktywna=1 "
        "ORDER BY CASE rodzaj_obszaru WHEN 'kraj' THEN 0 WHEN 'wojewodztwo' THEN 1 WHEN 'powiat' THEN 2 "
        "WHEN 'gmina' THEN 3 WHEN 'miejscowosc' THEN 4 ELSE 5 END, nazwa_obszaru LIMIT ?", (str(uid), limit))]
    return {"liczba": n, "obszary": lista, "ucieto": n > limit}


def _fraza_pelnotekstowa(q: str) -> str:
    # Indeks jest bez znaków diakrytycznych; każde słowo jako przedrostek w cudzysłowie,
    # więc słowa kluczowe FTS5 (AND, OR, NOT) i znaki specjalne nie zmieniają zapytania.
    slowa = norm(q).split()
    if not slowa:
        raise BladWejscia("pole q musi zawierać litery albo cyfry")
    return " ".join(f'"{s}"*' for s in slowa[:8])


def _teryt(dane: dict) -> str | None:
    t = _tekst(dane, "teryt", maks=7)
    if t is not None and not t.isdigit():
        raise BladWejscia("pole teryt musi składać się z cyfr")
    return t


def urzedy(dane: dict) -> dict:
    """Wyszukiwanie i przeglądanie urzędów: fraza, filtry, stronicowanie, licznik całości."""
    q = _tekst(dane, "q", maks=200)
    kod = _tekst(dane, "kod", maks=10)
    teryt = _teryt(dane)
    limit = _liczba(dane, "limit", 25, 1, 100)
    offset = _liczba(dane, "offset", 0, 0, MAKS_OFFSET_LISTY)
    if q is not None and len(q) < 2:
        raise BladWejscia("pole q musi mieć co najmniej 2 znaki")
    warunki, arg = ["u.aktywna=1"], []
    if q:
        warunki.append("u.id IN (SELECT id FROM szukaj WHERE szukaj MATCH ? AND tabela='urzedy')")
        arg.append(_fraza_pelnotekstowa(q))
    for pole in ("rodzaj", "kategoria", "szczebel"):
        wartosc = _tekst(dane, pole, maks=60)
        if wartosc:
            warunki.append(f"u.{pole}=?")
            arg.append(wartosc)
    for pole in ("miejscowosc", "wojewodztwo", "powiat", "gmina"):
        wartosc = _tekst(dane, pole, maks=100)
        if wartosc:
            warunki.append(f"norm(u.{pole})=?")
            arg.append(norm(wartosc))
    if kod:
        warunki.append("REPLACE(u.kod_pocztowy,'-','') LIKE ?")
        arg.append(kod.replace("-", "") + "%")
    if teryt:
        warunki.append("u.teryt_siedziby LIKE ?")
        arg.append(teryt + "%")
    gdzie = " AND ".join(warunki)
    c = db()
    razem = c.execute("SELECT COUNT(*) FROM urzedy u WHERE " + gdzie, arg).fetchone()[0]
    wyniki = [skrot_urzedu(r) for r in c.execute(
        f"SELECT u.* FROM urzedy u WHERE {gdzie} ORDER BY {KOLEJNOSC_URZEDOW} LIMIT ? OFFSET ?",
        [*arg, limit, offset])]
    return {"q": q, "razem": razem, "offset": offset, "limit": limit,
            "pokazano": len(wyniki), "wyniki": wyniki}


def urzad(dane: dict) -> dict:
    uid = _identyfikator(dane, "id")
    if uid < PROG_ID_URZEDU:
        raise BladWejscia(f"identyfikator {uid} należy do jednostki — karta pod /jednostka")
    c = db()
    r = c.execute("SELECT * FROM urzedy WHERE id=?", (str(uid),)).fetchone()
    if r is None:
        raise NieZnaleziono()
    d = _bez_pustych(r, r.keys())
    d.pop("klucz", None)
    d["tabela"] = "urzedy"
    d["etykieta"] = (r["rodzaj"] or "").replace("_", " ")
    d["adres"] = adres_jednej_linii(r)
    lancuch: list = []
    nastepny = r["jednostka_nadrzedna_id"]
    while nastepny and len(lancuch) < 6:
        nad = _skrot_dowolny(c, nastepny)
        if nad is None:
            break
        nastepny = nad.pop("_nadrzedny")
        lancuch.append(nad)
    d["jednostka_nadrzedna"] = lancuch[0] if lancuch else None
    d["lancuch_nadrzednych"] = lancuch
    d["podlegle"] = _podlegle_urzedy(uid)
    d["wlasciwosc_miejscowa"] = _obszary_urzedu(uid)
    d["rachunki"] = [wiersz(x) for x in c.execute(
        "SELECT rodzaj_rachunku, numer_rachunku, kod_urzedu, zrodlo_url, stan_danych, pobrano "
        "FROM urzedy_rachunki WHERE urzad_id=? ORDER BY rodzaj_rachunku", (str(uid),))]
    d["osoby_funkcyjne"] = [wiersz(x) for x in c.execute(
        "SELECT id, funkcja, imie, nazwisko, tytul, od_kiedy, telefon, email, zrodlo_url, pobrano "
        "FROM osoby_funkcyjne WHERE tabela='urzedy' AND jednostka_id=? AND aktywna=1 "
        "ORDER BY funkcja, nazwisko", (str(uid),))]
    return d


def wlasciwosc_urzedow(dane: dict) -> dict:
    """Urzędy właściwe dla miejsca — po nazwie obszaru albo po kodzie TERYT.

    Kod TERYT gminy trafia także w obszary wyższego rzędu: urząd właściwy dla powiatu 0201
    jest właściwy dla gminy 0201011, dlatego porównanie idzie od strony zapytania.
    """
    miejsce = _tekst(dane, "miejsce", maks=100)
    teryt = _teryt(dane)
    rodzaj = _tekst(dane, "rodzaj", maks=60)
    limit = _liczba(dane, "limit", 100, 1, 300)
    if not (miejsce or teryt):
        raise BladWejscia("podaj co najmniej jedno z pól: miejsce, teryt")
    warunki, arg = ["w.aktywna=1", "u.aktywna=1"], []
    if miejsce:
        warunki.append("w.nazwa_norm=?")
        arg.append(norm(miejsce))
    if teryt:
        warunki.append("w.teryt<>'' AND ? LIKE w.teryt || '%'")
        arg.append(teryt)
    if rodzaj:
        warunki.append("u.rodzaj=?")
        arg.append(rodzaj)
    wyniki: dict[str, dict] = {}
    for r in db().execute(
            "SELECT u.*, w.rodzaj_obszaru, w.nazwa_obszaru, w.teryt AS teryt_obszaru, w.uwagi AS uwagi_obszaru "
            "FROM urzedy_wlasciwosc_miejscowa w JOIN urzedy u ON u.id=w.urzad_id "
            f"WHERE {' AND '.join(warunki)} ORDER BY {KOLEJNOSC_URZEDOW}", arg):
        if r["id"] not in wyniki:
            if len(wyniki) >= limit:
                break
            wyniki[r["id"]] = {**skrot_urzedu(r), "obszary": []}
        wyniki[r["id"]]["obszary"].append(
            _bez_pustych(r, ("rodzaj_obszaru", "nazwa_obszaru", "teryt_obszaru", "uwagi_obszaru")))
    return {"miejsce": miejsce, "teryt": teryt, "liczba": len(wyniki), "urzedy": list(wyniki.values())}


TRASY = {"/stan": lambda d: stan(), "/szukaj": szukaj, "/jednostka": jednostka,
         "/wydzialy": wydzialy, "/wlasciwosc": wlasciwosc, "/komornicy": komornicy,
         "/przegladaj": przegladaj, "/slowniki": lambda d: slowniki(d),
         "/urzedy": urzedy, "/urzad": urzad, "/wlasciwosc_urzedow": wlasciwosc_urzedow}


def obsluz(sciezka: str, dane: dict) -> dict:
    czynnosc = TRASY.get(sciezka)
    if czynnosc is None:
        raise NieznanaSciezka(sciezka)
    return czynnosc(dane)


def _galaz_rekordu(rekord: dict) -> str | None:
    """Gałąź karty (grupa/rodzaj) do wykrywania przechodzenia całych gałęzi."""
    rodzaj = rekord.get("rodzaj") or rekord.get("tabela")
    if not rodzaj:
        return None
    szczebel = rekord.get("szczebel")
    return f"{rodzaj}/{szczebel}" if szczebel else str(rodzaj)


def _rekordy_listy(sciezka: str, tresc: dict):
    """(identyfikator, rekord) dla każdej pozycji wykazu — do budżetu kart."""
    if sciezka == "/komornicy":
        return [(r.get("jednostka_id"), r) for r in tresc.get("kancelarie", [])]
    if sciezka == "/wlasciwosc":
        # Odpowiedź niesie karty teleadresowe sądów i prokuratur pogrupowane
        # po szczeblu; każda karta liczy się do budżetu, inaczej iterując nazwy
        # miejscowości dałoby się zebrać kontakty poza budżetem (pkt 58).
        return [(r.get("id"), r)
                for grupa in ("sady", "prokuratury")
                for karty in tresc.get(grupa, {}).values()
                for r in karty]
    for klucz in ("wyniki", "urzedy"):
        if klucz in tresc:
            return [(r.get("id"), r) for r in tresc.get(klucz, [])]
    return []


# ── serwer HTTP ───────────────────────────────────────────────────────────
class Obsluga(BaseHTTPRequestHandler):
    server_version = "DanacoInstytucjeAPI/1.0"
    timeout = _GNIAZDO_S

    def finish(self):
        try:
            super().finish()
        finally:
            zamknij_db()

    def _odpowiedz(self, kod: int, tresc: dict, naglowki: dict | None = None) -> None:
        dane = json.dumps(tresc, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dane)))
        # Nagłówki ochronne — takie same jak w usłudze wyszukiwania. Odpowiedź
        # jest JSON-em, więc zgadywanie typu przez przeglądarkę i osadzanie
        # w ramce nie mają tu żadnego zastosowania poza nadużyciem.
        for nazwa, wartosc in NAGLOWKI_OCHRONNE.items():
            self.send_header(nazwa, wartosc)
        for nazwa, wartosc in (naglowki or {}).items():
            self.send_header(nazwa, str(wartosc))
        self.end_headers()
        self.wfile.write(dane)
        _zlicz(str(kod) if str(kod) in _liczniki else "200")

    def _uwierzytelniony(self) -> bool:
        token = os.environ.get("DANACO_INSTYTUCJE_TOKEN", "")
        if not token:
            return False
        podany = self.headers.get("X-Danaco-Instytucje-Token", "")
        return hmac.compare_digest(podany, token)

    def _z_licznikiem(self, praca) -> None:
        liczone = urlsplit(self.path).path != "/zdrowie"
        try:
            if liczone and not _zajmij_watek():
                self._odpowiedz(503, {"przyczyna": "Usługa przeciążona (sufit równoczesnych żądań) — "
                                                  "ponów za chwilę.", "retry_after_s": 3},
                                {"Retry-After": 3})
                return
            try:
                praca()
            finally:
                if liczone:
                    _zwolnij_watek()
        except (BrokenPipeError, ConnectionResetError):
            _zlicz("zerwane")

    def _zadanie_ochrony(self, sciezka: str):
        """Buduje opis żądania dla warstwy ochrony albo None, gdy ochrony nie ma.

        Prywatne API 8772 przyjmuje wyłącznie ruch tokenem (platforma, most),
        więc `czy_platforma=True`; limity liczą się dopiero, gdy platforma poda
        identyfikator zalogowanego człowieka nagłówkiem `X-Danaco-Uzytkownik`.
        """
        if _ochrona is None:
            return None
        return _ochrona.zadanie_z_naglowkow(
            sciezka, self.address_string(), self.headers,
            czy_karta=sciezka in TRASY_KARTY, czy_platforma=True,
            czy_lista=sciezka in TRASY_LISTY)

    def _ochrona_przepuszcza(self, sciezka: str) -> bool:
        """Sprawdza limity; przy odmowie sama wysyła odpowiedź i zwraca False."""
        zadanie = self._zadanie_ochrony(sciezka)
        if zadanie is None or _ochrona is None:
            self._zadanie_biezace = None
            return True
        self._zadanie_biezace = zadanie
        try:
            wynik = _ochrona.sprawdz(zadanie)
        except Exception:  # noqa: BLE001
            _dziennik.exception("warstwa ochrony zawiodła — przepuszczam żądanie")
            return True
        if wynik is None:
            return True
        kod, naglowki, tresc = wynik
        self._odpowiedz(kod, tresc, {k: str(v) for k, v in naglowki.items()})
        return False

    def _odnotuj_ochrone(self, sciezka: str, tresc: dict) -> None:
        """Po wydaniu karty/wykazu: dopisanie widzianych kart do budżetu (pkt 58).

        Karta wlicza jeden identyfikator; wykaz — każdy zwrócony rekord, więc
        pobieranie listami też zużywa budżet. Gałąź (rodzaj/szczebel) zasila
        wykrywanie przechodzenia całych gałęzi.
        """
        zadanie = getattr(self, "_zadanie_biezace", None)
        if _ochrona is None or zadanie is None:
            return
        klucz = zadanie.klucz
        if klucz is None:
            return
        try:
            if sciezka in TRASY_KARTY:
                ident = tresc.get("id")
                if ident not in (None, ""):
                    _ochrona.odnotuj_karte(klucz, ident, _galaz_rekordu(tresc))
            elif sciezka in TRASY_LISTY:
                for ident, rekord in _rekordy_listy(sciezka, tresc):
                    if ident not in (None, ""):
                        _ochrona.odnotuj_karte(klucz, ident, _galaz_rekordu(rekord))
        except Exception:  # noqa: BLE001
            _dziennik.exception("odnotowanie w ochronie zawiodło")

    def _wykonaj(self, sciezka: str, dane: dict) -> None:
        if not self._uwierzytelniony():
            self._odpowiedz(401, {"przyczyna": "Brak uprawnienia."})
            return
        if sciezka == "/zdrowie":
            self._odpowiedz(200, zdrowie())
            return
        if not self._ochrona_przepuszcza(sciezka):
            return
        try:
            odpowiedz_tresc = obsluz(sciezka, dane)
            # Dopisanie do budżetu przed odesłaniem — inaczej kolejne żądanie
            # klienta zdążyłoby wejść, zanim policzymy wydane karty (wyścig).
            self._odnotuj_ochrone(sciezka, odpowiedz_tresc)
            self._odpowiedz(200, odpowiedz_tresc)
        except NieznanaSciezka:
            self._odpowiedz(404, {"przyczyna": "nieznana ścieżka"})
        except NieZnaleziono:
            self._odpowiedz(404, {"przyczyna": "nie znaleziono rekordu o podanym identyfikatorze"})
        except BladWejscia as blad:
            self._odpowiedz(400, {"przyczyna": str(blad)[:200]})
        except sqlite3.OperationalError as blad:
            if "locked" in str(blad).lower() or "busy" in str(blad).lower():
                self._odpowiedz(503, {"przyczyna": "Baza chwilowo zajęta (aktualizacja) — ponów za chwilę.",
                                      "retry_after_s": 5}, {"Retry-After": 5})
            else:
                self._odpowiedz(500, zamaskuj_blad(sciezka))
        except (BrokenPipeError, ConnectionResetError):
            raise
        except Exception:  # noqa: BLE001
            self._odpowiedz(500, zamaskuj_blad(sciezka))

    def do_GET(self):
        self._z_licznikiem(self._do_get)

    def _do_get(self) -> None:
        czesci = urlsplit(self.path)
        dane = {k: v[0] for k, v in parse_qs(czesci.query, keep_blank_values=False).items()}
        self._wykonaj(czesci.path.rstrip("/") or "/", dane)

    def do_POST(self):
        self._z_licznikiem(self._do_post)

    def _do_post(self) -> None:
        sciezka = urlsplit(self.path).path.rstrip("/") or "/"
        try:
            dane = self._wczytaj_cialo()
        except ZaDuzeCialo as blad:
            self._odpowiedz(413, {"przyczyna": "ciało żądania za duże", "dlugosc": blad.dlugosc,
                                  "maks": MAKS_CIALO_B})
            return
        except BladWejscia as blad:
            self._odpowiedz(400, {"przyczyna": str(blad)[:200]})
            return
        self._wykonaj(sciezka, dane)

    def _wczytaj_cialo(self) -> dict:
        naglowek = self.headers.get("Content-Length", "0").strip()
        try:
            dlugosc = int(naglowek)
        except ValueError:
            raise BladWejscia("nagłówek Content-Length nie jest liczbą") from None
        if dlugosc < 0:
            raise BladWejscia("nagłówek Content-Length nie może być ujemny")
        if dlugosc > MAKS_CIALO_B:
            raise ZaDuzeCialo(dlugosc)
        surowe = self.rfile.read(dlugosc) if dlugosc else b""
        if not surowe.strip():
            return {}
        try:
            dane = json.loads(surowe.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise BladWejscia("ciało żądania nie jest poprawnym JSON") from None
        if not isinstance(dane, dict):
            raise BladWejscia("ciało żądania musi być obiektem JSON")
        return dane

    def log_message(self, wzor, *argumenty):  # dziennik do stdout (journal)
        print(f"{self.address_string()} {wzor % argumenty}", flush=True)


def main() -> None:
    if not os.environ.get("DANACO_INSTYTUCJE_TOKEN", ""):
        sys.exit("BŁĄD KONFIGURACJI: zmienna DANACO_INSTYTUCJE_TOKEN nie jest ustawiona. "
                 "Usługa odmawia startu (fail-closed). Ustaw ją w /etc/danaco/instytucje-api.env.")
    if not os.path.exists(SCIEZKA_BAZY):
        sys.exit(f"BŁĄD KONFIGURACJI: brak bazy {SCIEZKA_BAZY}")
    # Kod wydania nie serwuje bazy spoza swojego wydania (pkt 98) — przy rozjeździe
    # wersji schematu usługa kończy się kodem 1, zamiast podawać błędne wyniki.
    zgodnosc.wymus_zgodnosc_albo_wyjdz(Path(SCIEZKA_BAZY))
    # Domyślnie pętla zwrotna — usługa nasłuchuje na 127.0.0.1 (adres 10.66.0.2
    # nie istnieje na tym serwerze i próba nasłuchu na nim kończyła się błędem).
    # Ruch z platformy wchodzi przez most na 127.0.0.1.
    adres = os.environ.get("DANACO_INSTYTUCJE_ADRES", "127.0.0.1")
    port = int(os.environ.get("DANACO_INSTYTUCJE_PORT", "8772"))
    if _ochrona is None:
        print("UWAGA: moduł ochrony niedostępny — API działa bez warstwy ochrony przed pobieraniem.",
              flush=True)
    else:
        try:
            _ochrona.domyslna()
            print(f"Ochrona: stan w {_ochrona.domyslna().sciezka_stanu}", flush=True)
        except Exception as blad:  # noqa: BLE001
            print(f"UWAGA: ochrona nie wystartowała ({blad}) — API bez warstwy ochrony.", flush=True)
    print(f"API Instytucje: nasłuch {adres}:{port} (pętla zwrotna, ruch przez most); baza: {SCIEZKA_BAZY}; "
          f"sufit wątków {_MAKS_WATKOW}, gniazdo {_GNIAZDO_S:.0f} s", flush=True)
    ThreadingHTTPServer((adres, port), Obsluga).serve_forever()


if __name__ == "__main__":
    main()
