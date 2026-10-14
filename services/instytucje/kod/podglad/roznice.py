# -*- coding: utf-8 -*-
"""Różnice między bazą sprzed produkcji a produkcją — dla podglądu Operatora (pkt 49).

„Robocza” w nazwach parametrów znaczy tu: ta, która jeszcze nie jest na produkcji —
dziś baza z przedsionka, a gdy przedsionek pusty, baza z warstwy roboczej biegu.

Podgląd pokazuje pracę w toku i „co zmieniło się względem produkcji". Ta warstwa
liczy różnicę po polach użytkowych: instytucje (karty) dodane, zniknięte i zmienione,
a także zmiany w komórkach (wydziałach) i osobach funkcyjnych — bo to one zmieniają
się w biegu kwartalnym (WYMAGANIA-STALE 3.3, pkt 93–94), a sam widok kart by ich
nie pokazał. Obie bazy czytane wyłącznie do odczytu.

Liczby są zawsze pełne (nie zależą od `limit_wykazu`); wykaz kart jest przycinany,
żeby odpowiedź podglądu nie rosła do rozmiaru całego zasobu — to też element
ochrony: podgląd nie wydaje kompletu jednym strzałem.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Optional

# Pola karty porównywane jako „treść widoczna dla użytkownika".
POLA = ("nazwa", "rodzaj", "ulica", "kod_pocztowy", "miejscowosc", "wojewodztwo",
        "powiat", "gmina", "telefon", "faks", "email", "www", "epuap",
        "edoreczenia", "nip", "regon", "teryt_siedziby")

# Pola komórek (wydziałów) i osób z zakresu biegu (WYMAGANIA-STALE 3.3).
POLA_KOMORKI = ("numer", "nazwa", "rodzaj_spraw", "rodzaj_spraw_nazwa", "ulica",
                "kod_pocztowy", "miejscowosc", "telefon", "faks", "email", "www",
                "przewodniczacy", "uwagi")
POLA_OSOBY = ("funkcja", "kieruje", "tytul", "imie", "nazwisko", "od_kiedy",
              "telefon", "email")


@dataclass
class Zmiana:
    id: int
    nazwa: str
    pola: dict = field(default_factory=dict)   # pole -> {"przed":..., "po":...}


@dataclass
class RoznicaTabeli:
    """Różnica jednej tabeli: pełne liczby + przycięty wykaz zmienionych."""

    dodane_razem: int = 0
    zniknione_razem: int = 0
    zmienione_razem: int = 0
    dodane: list = field(default_factory=list)     # [{"id","nazwa"}] (przycięte)
    zniknione: list = field(default_factory=list)  # [{"id","nazwa"}] (przycięte)
    zmienione: list = field(default_factory=list)  # [Zmiana] (przycięte)

    def liczby(self) -> dict:
        return {"dodane": self.dodane_razem, "zniknione": self.zniknione_razem,
                "zmienione": self.zmienione_razem}


@dataclass
class Roznice:
    karty: RoznicaTabeli = field(default_factory=RoznicaTabeli)
    komorki: RoznicaTabeli = field(default_factory=RoznicaTabeli)
    osoby: RoznicaTabeli = field(default_factory=RoznicaTabeli)
    bez_produkcji: bool = False    # nie podano/nieczytelna baza produkcji

    def liczby(self) -> dict:
        """Pełne liczby różnic — te same, których używa pasek stanu i widok zmian.

        Zgodność `_/api/stan_` z `/api/zmiany` (zarzut 8): oba biorą liczby stąd.
        """
        return {
            "dodane": self.karty.dodane_razem,
            "zniknione": self.karty.zniknione_razem,
            "zmienione": self.karty.zmienione_razem,
            "komorki_zmienione": (self.komorki.dodane_razem + self.komorki.zniknione_razem
                                  + self.komorki.zmienione_razem),
            "osoby_zmienione": (self.osoby.dodane_razem + self.osoby.zniknione_razem
                                + self.osoby.zmienione_razem),
            "bez_produkcji": self.bez_produkcji,
        }


def _otworz_ro(sciezka: str) -> sqlite3.Connection:
    """Otwarcie tylko do odczytu, odporne na tryb WAL.

    `mode=ro` na bazie w trybie WAL wymaga dostępnego pliku `-shm`; gdy go nie ma
    (albo jest niespójny), otwarcie kończy się „unable to open database file", co
    dawniej dawało wynik „bez produkcji" i różnice 0/0/0. Wtedy sięgamy po odczyt
    `immutable=1` — migawkowy, bez dotykania `-wal`/`-shm`; dla porównania stanów
    to wystarcza.
    """
    try:
        c = sqlite3.connect(f"file:{sciezka}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        c = sqlite3.connect(f"file:{sciezka}?immutable=1", uri=True)
    c.row_factory = sqlite3.Row
    return c


def _ma_tabele(baza: sqlite3.Connection, nazwa: str) -> bool:
    return baza.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nazwa,)).fetchone() is not None


def _wczytaj(baza: sqlite3.Connection, tabela: str, pola: tuple[str, ...],
             klucz: str = "id") -> dict:
    if not _ma_tabele(baza, tabela):
        return {}
    kolumny = ", ".join(dict.fromkeys((klucz, "nazwa" if "nazwa" in pola else klucz, *pola)))
    wynik = {}
    for w in baza.execute(f"SELECT {kolumny} FROM {tabela}"):
        wynik[w[klucz]] = w
    return wynik


def _roznica_tabeli(r: dict, p: dict, pola: tuple[str, ...], limit_wykazu: int,
                    etykieta_pole: Optional[str]) -> RoznicaTabeli:
    wynik = RoznicaTabeli()
    id_r, id_p = set(r), set(p)
    dodane_ids = sorted(id_r - id_p)
    zniknione_ids = sorted(id_p - id_r)
    wynik.dodane_razem = len(dodane_ids)
    wynik.zniknione_razem = len(zniknione_ids)

    def _nazwa(w) -> str:
        if etykieta_pole and etykieta_pole in w.keys():
            return w[etykieta_pole]
        return str(w["id"])

    wynik.dodane = [{"id": i, "nazwa": _nazwa(r[i])} for i in dodane_ids[:limit_wykazu]]
    wynik.zniknione = [{"id": i, "nazwa": _nazwa(p[i])} for i in zniknione_ids[:limit_wykazu]]
    for ident in sorted(id_r & id_p):
        wr, wp = r[ident], p[ident]
        zmiany = {}
        for pole in pola:
            if pole not in wr.keys() or pole not in wp.keys():
                continue
            if (wr[pole] or None) != (wp[pole] or None):
                zmiany[pole] = {"przed": wp[pole], "po": wr[pole]}
        if zmiany:
            wynik.zmienione_razem += 1
            if len(wynik.zmienione) < limit_wykazu:
                wynik.zmienione.append(Zmiana(id=ident, nazwa=_nazwa(wr), pola=zmiany))
    return wynik


def policz(sciezka_robocza: str, sciezka_produkcja: Optional[str],
           limit_wykazu: int = 500) -> Roznice:
    """Różnice roboczej wobec produkcji. Bez bazy produkcji — sam znacznik."""
    if not sciezka_produkcja:
        return Roznice(bez_produkcji=True)
    robocza = _otworz_ro(sciezka_robocza)
    try:
        try:
            produkcja = _otworz_ro(sciezka_produkcja)
        except sqlite3.Error:
            return Roznice(bez_produkcji=True)
        try:
            wynik = Roznice()
            wynik.karty = _roznica_tabeli(
                _wczytaj(robocza, "karty", POLA), _wczytaj(produkcja, "karty", POLA),
                POLA, limit_wykazu, "nazwa")
            wynik.komorki = _roznica_tabeli(
                _wczytaj(robocza, "komorki", POLA_KOMORKI),
                _wczytaj(produkcja, "komorki", POLA_KOMORKI),
                POLA_KOMORKI, limit_wykazu, "nazwa")
            wynik.osoby = _roznica_tabeli(
                _wczytaj(robocza, "osoby", POLA_OSOBY),
                _wczytaj(produkcja, "osoby", POLA_OSOBY),
                POLA_OSOBY, limit_wykazu, "nazwisko")
            return wynik
        finally:
            produkcja.close()
    finally:
        robocza.close()


def _tabela_na_slownik(t: RoznicaTabeli) -> dict:
    return {
        "liczby": t.liczby(),
        "dodane": t.dodane,
        "zniknione": t.zniknione,
        "zmienione": [{"id": z.id, "nazwa": z.nazwa, "pola": z.pola} for z in t.zmienione],
    }


def na_slownik(r: Roznice) -> dict:
    """Postać JSON dla klienta podglądu."""
    return {
        "bez_produkcji": r.bez_produkcji,
        "liczby": r.liczby(),
        # Zgodność wstecz: klucze dodane/zniknione/zmienione = karty (jak dotąd).
        "dodane": r.karty.dodane,
        "zniknione": r.karty.zniknione,
        "zmienione": [{"id": z.id, "nazwa": z.nazwa, "pola": z.pola} for z in r.karty.zmienione],
        "komorki": _tabela_na_slownik(r.komorki),
        "osoby": _tabela_na_slownik(r.osoby),
    }
