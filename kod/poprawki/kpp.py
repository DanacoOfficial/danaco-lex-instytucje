"""Odczyt Katalogu Podmiotów Publicznych (dane.gov.pl, zbiór 3520, CC0).

KPP niesie dla każdego podmiotu publicznego NIP, REGON, adres, TERYT (przez
nazwy województwa/powiatu/gminy/miasta), stronę www i adres do e-Doręczeń (ADE).
To źródło otwarte i urzędowe — zgodne z wymaganiem „źródła wyłącznie otwarte,
nigdy komercyjne" (WYMAGANIA-STALE 1.3) — więc nadaje się na dowód poprawki.

Plik: `robocza/zrodla/2026-09-17-kpp/export_gov.csv`, separator średnik, UTF-8.
Czytany tylko do odczytu, z głównego katalogu projektu (ścieżka bezwzględna).
"""

import csv
import unicodedata

SCIEZKA_DOMYSLNA = (
    "/danaco/projekty/danaco-lex-instytucje/robocza/zrodla/2026-09-17-kpp/"
    "export_gov.csv"
)
DOMENA = "dane.gov.pl"


def norm(s):
    """Normalizacja do porównań: bez ogonków, małe litery, bez podwójnych spacji."""
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.lower().split())


def _wiersze(sciezka):
    # Plik jest w większości UTF-8, ale niesie pojedyncze bajty spoza niego
    # (uszkodzenie po stronie wydawcy). Zastępujemy je, żeby wiersz się wczytał;
    # pola, na których zależy (NIP, REGON, TERYT, nazwy) są dalej porównywalne.
    with open(sciezka, encoding="utf-8", errors="replace", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            yield r


# Uporządkowane od najdłuższego: krótszy przedrostek nie może „zjeść" dłuższego
# (np. „urzad miasta i gminy" przed „urzad miasta i gminy w").
RDZEN = tuple(sorted((
    "urzad miasta i gminy", "urzad gminy i miasta", "urzad gminy w",
    "urzad gminy", "urzad miasta i gminy w", "urzad miejski w",
    "urzad miejski",
), key=len, reverse=True))


def _rdzen_nazwy(nazwa):
    """Nazwa gminy wydobyta z nazwy urzędu (bez członu 'urząd gminy')."""
    n = norm(nazwa)
    for przedrostek in RDZEN:
        if n.startswith(przedrostek + " "):
            return n[len(przedrostek) + 1:]
    return n


def wczytaj_urzedy_gmin(sciezka=SCIEZKA_DOMYSLNA):
    """Dwa indeksy urzędów gmin/miast: po (powiat, miejscowość) i po powiacie.

    Zwraca (idx, wg_powiatu). `idx` mapuje (powiat_norm, miasto_norm) na listę
    wierszy KPP; `wg_powiatu` mapuje powiat_norm na listę wierszy — do dopasowań
    zapasowych, gdy nazwa miejscowości siedziby różni się od miejscowości karty
    (np. „Wierzbica" a „Wierzbica-Osiedle").
    """
    idx: dict = {}
    wg_powiatu: dict = {}
    for r in _wiersze(sciezka):
        nazwa = r.get("Nazwa podmiotu", "") or ""
        n = norm(nazwa)
        if not n.startswith("urzad"):
            continue
        if not any(c in n for c in ("gmin", "miasta i gmin", "gminy i miasta",
                                    "miejsk")):
            continue
        if (r.get("Status") or "").upper() not in ("ACTIVE", ""):
            continue
        pow_norm = norm(r.get("Powiat siedziby"))
        idx.setdefault((pow_norm, norm(r.get("Miasto siedziby"))), []).append(r)
        wg_powiatu.setdefault(pow_norm, []).append(r)
    return idx, wg_powiatu


def dopasuj(idx, wg_powiatu, powiat, miejscowosc):
    """Zwraca pojedynczy wiersz KPP dla (powiat, miejscowość) albo None.

    Najpierw po (powiat, miejscowość). Gdy to zawiedzie — jeden urząd w tym
    powiecie, którego rdzeń nazwy zaczyna się jak nazwa miejscowości karty
    (rozstrzyga inną nazwę siedziby). Niejednoznaczność → None (nie zgadujemy).
    """
    kandydaci = idx.get((norm(powiat), norm(miejscowosc)), [])
    if len(kandydaci) == 1:
        return kandydaci[0]
    if kandydaci:
        return None
    rdzen_karty = norm(miejscowosc)[:4]
    zapas = [r for r in wg_powiatu.get(norm(powiat), [])
             if _rdzen_nazwy(r.get("Nazwa podmiotu", "")).startswith(rdzen_karty)]
    if len(zapas) == 1:
        return zapas[0]
    return None
