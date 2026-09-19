# -*- coding: utf-8 -*-
"""Różnice między roboczą wersją bazy a produkcją — dla podglądu Operatora (pkt 49).

Podgląd pokazuje pracę w toku i „co zmieniło się względem produkcji". Ta warstwa
liczy różnicę po polach użytkowych karty: instytucje dodane, zniknięte i zmienione,
z wykazem pól przed/po. Obie bazy czytane wyłącznie do odczytu.

Porównanie jest po polach widocznych dla użytkownika (nazwa, adres, kontakt,
identyfikatory), nie po polach technicznych — Operator ma widzieć zmianę treści,
nie przetasowania indeksu.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Optional

# Pola karty porównywane jako „treść widoczna dla użytkownika".
POLA = ("nazwa", "rodzaj", "ulica", "kod_pocztowy", "miejscowosc", "wojewodztwo",
        "powiat", "gmina", "telefon", "faks", "email", "www", "epuap",
        "edoreczenia", "nip", "regon", "teryt_siedziby")


@dataclass
class Zmiana:
    id: int
    nazwa: str
    pola: dict = field(default_factory=dict)   # pole -> {"przed":..., "po":...}


@dataclass
class Roznice:
    dodane: list = field(default_factory=list)     # [{"id","nazwa"}]
    zniknione: list = field(default_factory=list)  # [{"id","nazwa"}]
    zmienione: list = field(default_factory=list)  # [Zmiana]
    bez_produkcji: bool = False                     # nie podano/nieczytelna baza produkcji

    def liczby(self) -> dict:
        return {"dodane": len(self.dodane), "zniknione": len(self.zniknione),
                "zmienione": len(self.zmienione), "bez_produkcji": self.bez_produkcji}


def _otworz_ro(sciezka: str) -> sqlite3.Connection:
    c = sqlite3.connect(f"file:{sciezka}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


def _wczytaj(baza: sqlite3.Connection) -> dict:
    kolumny = ", ".join(("id", *POLA))
    wynik = {}
    for w in baza.execute(f"SELECT {kolumny} FROM karty"):
        wynik[w["id"]] = w
    return wynik


def policz(sciezka_robocza: str, sciezka_produkcja: Optional[str],
           limit_wykazu: int = 500) -> Roznice:
    """Różnice roboczej wobec produkcji. Bez bazy produkcji — sam znacznik.

    `limit_wykazu` ogranicza wykaz kart zmienionych/dodanych/zniekniętych (liczby
    zawsze pełne), żeby odpowiedź podglądu nie rosła do rozmiaru całego zasobu —
    to też element ochrony: podgląd nie wydaje kompletu jednym strzałem.
    """
    if not sciezka_produkcja:
        return Roznice(bez_produkcji=True)
    robocza = _otworz_ro(sciezka_robocza)
    try:
        try:
            produkcja = _otworz_ro(sciezka_produkcja)
        except sqlite3.Error:
            return Roznice(bez_produkcji=True)
        try:
            r = _wczytaj(robocza)
            p = _wczytaj(produkcja)
        finally:
            produkcja.close()
    finally:
        robocza.close()

    wynik = Roznice()
    id_robocza, id_produkcja = set(r), set(p)
    # Liczby zawsze pełne; wykaz przycinany do limit_wykazu — podgląd nie wydaje
    # kompletu jednym strzałem (element ochrony), a Operator widzi „X (pokazano N)".
    dodane_ids = sorted(id_robocza - id_produkcja)
    zniknione_ids = sorted(id_produkcja - id_robocza)
    wynik.dodane = [{"id": i, "nazwa": r[i]["nazwa"]} for i in dodane_ids[:limit_wykazu]]
    wynik.zniknione = [{"id": i, "nazwa": p[i]["nazwa"]} for i in zniknione_ids[:limit_wykazu]]
    wynik._dodane_razem = len(dodane_ids)          # type: ignore[attr-defined]
    wynik._zniknione_razem = len(zniknione_ids)    # type: ignore[attr-defined]

    zmienione_razem = 0
    for ident in sorted(id_robocza & id_produkcja):
        wr, wp = r[ident], p[ident]
        pola = {}
        for pole in POLA:
            if (wr[pole] or None) != (wp[pole] or None):
                pola[pole] = {"przed": wp[pole], "po": wr[pole]}
        if pola:
            zmienione_razem += 1
            if len(wynik.zmienione) < limit_wykazu:
                wynik.zmienione.append(Zmiana(id=ident, nazwa=wr["nazwa"], pola=pola))
    wynik._zmienione_razem = zmienione_razem       # type: ignore[attr-defined]
    return wynik


def na_slownik(r: Roznice) -> dict:
    """Postać JSON dla klienta podglądu."""
    return {
        "bez_produkcji": r.bez_produkcji,
        "liczby": {
            "dodane": getattr(r, "_dodane_razem", len(r.dodane)),
            "zniknione": getattr(r, "_zniknione_razem", len(r.zniknione)),
            "zmienione": getattr(r, "_zmienione_razem", len(r.zmienione)),
        },
        "dodane": r.dodane,
        "zniknione": r.zniknione,
        "zmienione": [{"id": z.id, "nazwa": z.nazwa, "pola": z.pola} for z in r.zmienione],
    }
