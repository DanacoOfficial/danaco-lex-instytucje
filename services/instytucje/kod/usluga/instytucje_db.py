"""
Repozytorium Instytucji — warstwa bazy danych.

Danaco Core CRS / projekt "repozytorium instytucji" (2026-09-05).
Baza: /srv/danaco/danaco-instytucje/instytucje.db (SQLite, WAL).

Zasady:
  * zapis IDEMPOTENTNY — upsert po kluczu naturalnym, ponowny bieg nie duplikuje;
  * rekordow NIE kasujemy — nieobecne w zrodle dostaja aktywna=0;
  * kazdy rekord merytoryczny ma zrodlo_url i pobrano (ISO 8601 UTC);
  * braki zapisujemy jako NULL, nigdy nie zgadujemy.

Uzycie (watki zasilajace):

    from instytucje_db import BazaInstytucji, teraz

    with BazaInstytucji() as db:
        bieg = db.zacznij_bieg("sady")
        jid = db.zapisz_jednostke({
            "rodzaj": "sad", "szczebel": "rejonowy",
            "nazwa": "Sąd Rejonowy dla Warszawy-Śródmieścia w Warszawie",
            "ulica": "Marszałkowska", "nr_domu": "82", "kod_pocztowy": "00-517",
            "miejscowosc": "Warszawa", "wojewodztwo": "mazowieckie",
            "telefon": "+48 22 553 90 00", "email": "boi@srodmiescie.waw.sr.gov.pl",
            "zrodlo_url": "https://...", "pobrano": teraz(),
        }, bieg_id=bieg)
        db.zapisz_wydzial(jid, {...}, bieg_id=bieg)
        db.zakoncz_bieg(bieg)
"""

from __future__ import annotations

import os
import sqlite3
from typing import Any, Iterable, Mapping, Optional, Sequence

# norm() i teraz() mieszkają teraz w module wspólnym; tutaj je przywozimy i
# ponownie udostępniamy, żeby dawni odbiorcy `from instytucje_db import norm`
# działali bez zmiany (pkt 73 planu).
from .normy import norm, teraz

KATALOG = os.path.dirname(os.path.abspath(__file__))
SCIEZKA_BAZY = os.path.join(KATALOG, "instytucje.db")
SCIEZKA_SCHEMATU = os.path.join(KATALOG, "schemat.sql")

RODZAJE = ("sad", "prokuratura", "kancelaria_komornicza")
SZCZEBLE = ("rejonowy", "okregowy", "apelacyjny", "regionalny",
            "krajowy", "wojewodzki", "najwyzszy", "inny")

# Slownik wlasciwosci RZECZOWEJ — ladowany przy inicjalizacji bazy.
WLASCIWOSC_RZECZOWA: tuple[tuple[str, str, str], ...] = (
    ("cywilny", "Cywilny", "Sprawy cywilne procesowe i nieprocesowe"),
    ("karny", "Karny", "Sprawy karne w pierwszej i drugiej instancji"),
    ("rodzinny", "Rodzinny i nieletnich", "Sprawy rodzinne, opiekuncze i nieletnich"),
    ("pracy", "Pracy", "Sprawy z zakresu prawa pracy"),
    ("ubezpieczen", "Ubezpieczen spolecznych", "Sprawy z zakresu ubezpieczen spolecznych"),
    ("pracy_ubezpieczen", "Pracy i ubezpieczen spolecznych", "Wydzial laczony: praca oraz ubezpieczenia spoleczne"),
    ("gospodarczy", "Gospodarczy", "Sprawy gospodarcze miedzy przedsiebiorcami"),
    ("ksiag_wieczystych", "Ksiag wieczystych", "Prowadzenie ksiag wieczystych"),
    ("wykonawczy", "Wykonawczy", "Wykonywanie orzeczen"),
    ("penitencjarny", "Penitencjarny", "Nadzor penitencjarny i sprawy wykonania kary"),
    ("upadlosciowy", "Upadlosciowy i restrukturyzacyjny", "Sprawy upadlosciowe i restrukturyzacyjne"),
    ("krs", "Gospodarczy — Krajowy Rejestr Sadowy", "Rejestrowy: KRS i rejestr zastawow"),
    ("rejestr_zastawow", "Rejestr zastawow", "Rejestr zastawow"),
    ("odwolawczy_cywilny", "Cywilny odwolawczy", "Rozpoznawanie srodkow odwolawczych w sprawach cywilnych"),
    ("odwolawczy_karny", "Karny odwolawczy", "Rozpoznawanie srodkow odwolawczych w sprawach karnych"),
    ("wizytacyjny", "Wizytacyjny", "Nadzor i wizytacje"),
    ("wlasnosci_intelektualnej", "Wlasnosci intelektualnej", "Sprawy wlasnosci intelektualnej"),
    ("sluzba_pracownicza", "Administracyjny/oddzial", "Komorki administracyjne jednostki"),
    ("inny", "Inny", "Rodzaj spraw nierozpoznany lub nietypowy — wymaga uzupelnienia"),
)


# ----------------------------------------------------------------------
# Narzedzia
# ----------------------------------------------------------------------
ROMAN = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100, "d": 500, "m": 1000}


def numer_na_arabski(numer: Optional[str]) -> Optional[int]:
    """'VII' -> 7, '7' -> 7, None/nierozpoznane -> None."""
    if numer is None:
        return None
    s = str(numer).strip().rstrip(".").strip()
    if not s:
        return None
    if s.isdigit():
        return int(s)
    s2 = s.lower()
    if not s2 or any(c not in ROMAN for c in s2):
        return None
    wynik, poprz = 0, 0
    for c in reversed(s2):
        w = ROMAN[c]
        wynik = wynik - w if w < poprz else wynik + w
        poprz = max(poprz, w)
    return wynik or None


def klucz_jednostki(rodzaj: str, szczebel: Optional[str], nazwa: str,
                    miejscowosc: Optional[str] = None,
                    rozroznik: Optional[str] = None) -> str:
    """
    Klucz naturalny jednostki. Stabilny miedzy biegami, wiec aktualizacja
    miesieczna jest idempotentna. Rozroznik sluzy kancelariom komorniczym
    (nazwa kancelarii bywa powtarzalna — rozroznia ja komornik lub numer rewiru).
    """
    czesci = [norm(rodzaj), norm(szczebel or ""), norm(nazwa)]
    if miejscowosc:
        czesci.append(norm(miejscowosc))
    if rozroznik:
        czesci.append(norm(rozroznik))
    return "|".join(c for c in czesci if c)


def klucz_wydzialu(numer: Optional[str], nazwa: str,
                   rodzaj_spraw: Optional[str] = None) -> str:
    n = numer_na_arabski(numer)
    return "|".join(x for x in (str(n) if n else norm(numer or ""),
                                norm(nazwa), norm(rodzaj_spraw or "")) if x)


def klucz_osoby(funkcja: str, imie: Optional[str], nazwisko: Optional[str]) -> str:
    return "|".join(x for x in (norm(funkcja), norm(imie or ""), norm(nazwisko or "")) if x)


# ----------------------------------------------------------------------
# Baza
# ----------------------------------------------------------------------
KOLUMNY_JEDNOSTKI = (
    "rodzaj", "szczebel", "nazwa", "nazwa_skrocona", "ulica", "nr_domu",
    "kod_pocztowy", "miejscowosc", "wojewodztwo", "telefon", "faks", "email",
    "www", "nip", "regon", "epuap", "jednostka_nadrzedna_id", "zrodlo_url",
    "pobrano",
)
KOLUMNY_WYDZIALU = (
    "numer", "numer_arabski", "nazwa", "rodzaj_spraw", "ulica", "nr_domu",
    "kod_pocztowy", "miejscowosc", "telefon", "faks", "email",
    "przewodniczacy", "zrodlo_url", "pobrano",
)
KOLUMNY_OSOBY = (
    "funkcja", "imie", "nazwisko", "tytul", "od_kiedy", "telefon", "email",
    "zrodlo_url", "pobrano",
)
KOLUMNY_WLASCIWOSCI = (
    "rodzaj_obszaru", "nazwa_obszaru", "nazwa_norm", "teryt", "zrodlo_url", "pobrano",
)
# Pola techniczne pomijane przy porownaniu "czy sie zmienilo".
POMIJANE_W_POROWNANIU = frozenset({"pobrano", "zrodlo_url"})


class BazaSerwowanaError(RuntimeError):
    """Próba założenia schematu na bazie, którą serwuje usługa (pkt 73)."""


class BazaInstytucji:
    """Polaczenie z baza + zapisy idempotentne."""

    def __init__(self, sciezka: str = SCIEZKA_BAZY, inicjuj: bool = True):
        self.sciezka = sciezka
        self.polaczenie = sqlite3.connect(sciezka, timeout=30.0)
        self.polaczenie.row_factory = sqlite3.Row
        self.polaczenie.execute("PRAGMA journal_mode=WAL")
        self.polaczenie.execute("PRAGMA foreign_keys=ON")
        self.polaczenie.execute("PRAGMA busy_timeout=30000")
        self.polaczenie.execute("PRAGMA synchronous=NORMAL")
        if inicjuj:
            self.utworz_schemat()

    def _baza_juz_zasilona(self) -> bool:
        """Czy baza ma już warstwę zastaną — wtedy schematu się nie dokłada.

        Wykonanie schematu (CREATE IF NOT EXISTS + upsert słownika) na bazie,
        którą właśnie serwuje usługa, otwiera transakcję zapisu na żywym pliku
        i potrafi go zablokować dla czytelników. Bazę uznajemy za zasiloną, gdy
        istnieje tabela `jednostki` i ma choć jeden wiersz — czyli powstała
        wcześniej i jest w użyciu, a nie jest świeżo zakładana.
        """
        try:
            czy_tabela = self.polaczenie.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='jednostki'"
            ).fetchone()
            if not czy_tabela:
                return False
            return self.polaczenie.execute(
                "SELECT 1 FROM jednostki LIMIT 1").fetchone() is not None
        except sqlite3.DatabaseError:
            return False

    def _tabele(self) -> set[str]:
        return {w[0] for w in self.polaczenie.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}

    def _nadaj_id(self, tabela: str, rowid: int) -> int:
        """Id nowego wiersza równe rowid.

        W schemacie wiernym produkcji (`schemat.sql`) `id` to zwykła kolumna, nie
        alias rowid, więc bez tego nowy wiersz miałby `id` puste i żaden późniejszy
        `UPDATE … WHERE id=?` by go nie znalazł.
        """
        self.polaczenie.execute(
            f"UPDATE {tabela} SET id = rowid WHERE rowid = ? AND id IS NULL", (rowid,))
        return rowid

    # --- cykl zycia -------------------------------------------------
    def __enter__(self) -> "BazaInstytucji":
        return self

    def __exit__(self, *_):
        self.zamknij()

    def zamknij(self) -> None:
        try:
            self.polaczenie.commit()
        finally:
            self.polaczenie.close()

    def utworz_schemat(self, wymus: bool = False) -> None:
        # Zabezpieczenie przed wykonaniem schematu na bazie serwowanej (pkt 73):
        # jeżeli baza jest już zasilona, dokładanie schematu tylko zaszkodzi
        # (transakcja zapisu na żywym pliku), więc odmawiamy. `wymus=True` daje
        # furtkę dla świadomej migracji poza godzinami serwowania.
        if not wymus and self._baza_juz_zasilona():
            raise BazaSerwowanaError(
                f"baza {self.sciezka} jest już zasilona (tabela jednostki niepusta) — "
                "odmowa wykonania schematu; użyj wymus=True dla świadomej migracji")
        # Jedyny DDL (`schemat.sql`, pkt 36) jest wiernym zapisem produkcji, bez
        # `IF NOT EXISTS` — wykonujemy go wyłącznie na bazie bez tabel. Upsert słownika
        # potrzebuje unikatu na `kod`, którego produkcja nie ma; zakładamy go tu.
        if not self._tabele():
            with open(SCIEZKA_SCHEMATU, "r", encoding="utf-8") as f:
                self.polaczenie.executescript(f.read())
        self.polaczenie.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS ux_slownik_rzeczowej_kod "
            "ON slownik_wlasciwosci_rzeczowej(kod)")
        self.polaczenie.executemany(
            "INSERT INTO slownik_wlasciwosci_rzeczowej (kod, nazwa, opis) VALUES (?,?,?) "
            "ON CONFLICT(kod) DO UPDATE SET nazwa=excluded.nazwa, opis=excluded.opis",
            WLASCIWOSC_RZECZOWA,
        )
        self.polaczenie.commit()

    # --- rejestr biegow ---------------------------------------------
    def zacznij_bieg(self, rodzaj: str, uwagi: Optional[str] = None) -> int:
        cur = self.polaczenie.execute(
            "INSERT INTO biegi_aktualizacji (rodzaj, start, uwagi) VALUES (?,?,?)",
            (rodzaj, teraz(), uwagi),
        )
        bieg_id = self._nadaj_id("biegi_aktualizacji", int(cur.lastrowid or 0))
        self.polaczenie.commit()
        self._licznik = getattr(self, "_licznik", {})
        self._licznik[bieg_id] = {"nowe": 0, "zmienione": 0, "usuniete": 0}
        return bieg_id

    def zakoncz_bieg(self, bieg_id: int, blad: Optional[str] = None,
                     uwagi: Optional[str] = None) -> None:
        lic = getattr(self, "_licznik", {}).get(bieg_id, {"nowe": 0, "zmienione": 0, "usuniete": 0})
        self.polaczenie.execute(
            "UPDATE biegi_aktualizacji SET koniec=?, nowe=?, zmienione=?, usuniete=?, "
            "blad=COALESCE(?,blad), uwagi=COALESCE(?,uwagi) WHERE id=?",
            (teraz(), lic["nowe"], lic["zmienione"], lic["usuniete"], blad, uwagi, bieg_id),
        )
        self.polaczenie.commit()

    def _licz(self, bieg_id: Optional[int], co: str) -> None:
        if bieg_id is None:
            return
        lic = getattr(self, "_licznik", None)
        if lic is None:
            self._licznik = lic = {}
        lic.setdefault(bieg_id, {"nowe": 0, "zmienione": 0, "usuniete": 0})[co] += 1

    # --- upsert generyczny ------------------------------------------
    def _upsert(self, tabela: str, warunek_sql: str, warunek_arg: Sequence[Any],
                kolumny: Sequence[str], dane: Mapping[str, Any],
                dodatkowe: Mapping[str, Any], bieg_id: Optional[int]) -> int:
        wiersz = self.polaczenie.execute(
            f"SELECT * FROM {tabela} WHERE {warunek_sql}", tuple(warunek_arg)
        ).fetchone()
        wartosci = {k: dane.get(k) for k in kolumny}
        wartosci.update(dodatkowe)
        if wiersz is None:
            pola = list(dict.fromkeys(wartosci))
            sql = (f"INSERT INTO {tabela} ({', '.join(pola)}) "
                   f"VALUES ({', '.join('?' for _ in pola)})")
            cur = self.polaczenie.execute(sql, [wartosci[p] for p in pola])
            self._licz(bieg_id, "nowe")
            return self._nadaj_id(tabela, int(cur.lastrowid or 0))

        zmiany = {k: v for k, v in wartosci.items()
                  if k not in POMIJANE_W_POROWNANIU and wiersz[k] != v}
        # zrodlo/pobrano odswiezamy zawsze, aktywna przywracamy
        zawsze: dict[str, Any] = {k: wartosci[k] for k in ("zrodlo_url", "pobrano") if k in wartosci}
        zawsze["aktywna"] = 1
        do_zapisu = {**zmiany, **zawsze}
        if zmiany or wiersz["aktywna"] != 1:
            do_zapisu["zmieniono"] = teraz()
            self._licz(bieg_id, "zmienione")
        sql = (f"UPDATE {tabela} SET " + ", ".join(f"{k}=?" for k in do_zapisu) +
               " WHERE id=?")
        self.polaczenie.execute(sql, [*do_zapisu.values(), wiersz["id"]])
        return int(wiersz["id"])

    # --- zapisy -----------------------------------------------------
    def zapisz_jednostke(self, dane: Mapping[str, Any],
                         bieg_id: Optional[int] = None) -> int:
        if dane.get("rodzaj") not in RODZAJE:
            raise ValueError(f"nieznany rodzaj jednostki: {dane.get('rodzaj')!r}")
        if not dane.get("nazwa"):
            raise ValueError("jednostka bez nazwy")
        klucz = dane.get("klucz") or klucz_jednostki(
            dane["rodzaj"], dane.get("szczebel"), dane["nazwa"],
            dane.get("miejscowosc"), dane.get("rozroznik"))
        return self._upsert("jednostki", "klucz=?", (klucz,), KOLUMNY_JEDNOSTKI,
                            dane, {"klucz": klucz, "aktywna": 1}, bieg_id)

    def zapisz_wydzial(self, jednostka_id: int, dane: Mapping[str, Any],
                       bieg_id: Optional[int] = None) -> int:
        if not dane.get("nazwa"):
            raise ValueError("wydzial bez nazwy")
        d = dict(dane)
        d.setdefault("numer_arabski", numer_na_arabski(d.get("numer")))
        klucz = d.get("klucz") or klucz_wydzialu(d.get("numer"), d["nazwa"],
                                                 d.get("rodzaj_spraw"))
        return self._upsert("wydzialy", "jednostka_id=? AND klucz=?",
                            (jednostka_id, klucz), KOLUMNY_WYDZIALU, d,
                            {"jednostka_id": jednostka_id, "klucz": klucz, "aktywna": 1},
                            bieg_id)

    def zapisz_osobe(self, jednostka_id: int, dane: Mapping[str, Any],
                     bieg_id: Optional[int] = None) -> int:
        if not dane.get("funkcja"):
            raise ValueError("osoba bez funkcji")
        klucz = dane.get("klucz") or klucz_osoby(
            dane["funkcja"], dane.get("imie"), dane.get("nazwisko"))
        return self._upsert("osoby_funkcyjne", "jednostka_id=? AND klucz=?",
                            (jednostka_id, klucz), KOLUMNY_OSOBY, dane,
                            {"jednostka_id": jednostka_id, "klucz": klucz, "aktywna": 1},
                            bieg_id)

    def zapisz_wlasciwosc(self, jednostka_id: int, rodzaj_obszaru: str,
                          nazwa_obszaru: str, wydzial_id: Optional[int] = None,
                          teryt: Optional[str] = None,
                          zrodlo_url: Optional[str] = None,
                          pobrano: Optional[str] = None,
                          bieg_id: Optional[int] = None) -> int:
        nn = norm(nazwa_obszaru)
        if not nn:
            raise ValueError("pusta nazwa obszaru")
        dane = {"rodzaj_obszaru": rodzaj_obszaru, "nazwa_obszaru": nazwa_obszaru,
                "nazwa_norm": nn, "teryt": teryt, "zrodlo_url": zrodlo_url,
                "pobrano": pobrano}
        return self._upsert(
            "wlasciwosc_miejscowa",
            "jednostka_id=? AND IFNULL(wydzial_id,0)=? AND rodzaj_obszaru=? AND nazwa_norm=?",
            (jednostka_id, wydzial_id or 0, rodzaj_obszaru, nn),
            KOLUMNY_WLASCIWOSCI, dane,
            {"jednostka_id": jednostka_id, "wydzial_id": wydzial_id, "aktywna": 1},
            bieg_id)

    # --- wygaszanie zamiast kasowania -------------------------------
    def wygas_nieobecne(self, tabela: str, klucze_obecne: Iterable[str],
                        warunek: str = "1=1", arg: Sequence[Any] = (),
                        bieg_id: Optional[int] = None) -> int:
        """
        Oznacza aktywna=0 rekordy, ktorych kluczy nie bylo w biezacym biegu.
        Nic nie kasuje. Zwraca liczbe wygaszonych.
        """
        obecne = set(klucze_obecne)
        wiersze = self.polaczenie.execute(
            f"SELECT id, klucz FROM {tabela} WHERE aktywna=1 AND ({warunek})", tuple(arg)
        ).fetchall()
        do_wygaszenia = [w["id"] for w in wiersze if w["klucz"] not in obecne]
        for wid in do_wygaszenia:
            self.polaczenie.execute(
                f"UPDATE {tabela} SET aktywna=0, zmieniono=? WHERE id=?", (teraz(), wid))
            self._licz(bieg_id, "usuniete")
        self.polaczenie.commit()
        return len(do_wygaszenia)

    # --- odczyt -----------------------------------------------------
    def jednostka_po_kluczu(self, klucz: str) -> Optional[sqlite3.Row]:
        return self.polaczenie.execute(
            "SELECT * FROM jednostki WHERE klucz=?", (klucz,)).fetchone()

    def statystyki(self) -> dict[str, int]:
        w = {}
        for t in ("jednostki", "wydzialy", "osoby_funkcyjne",
                  "wlasciwosc_miejscowa", "biegi_aktualizacji"):
            w[t] = self.polaczenie.execute(
                f"SELECT COUNT(*) c FROM {t}").fetchone()["c"]
        for r in RODZAJE:
            w[f"jednostki_{r}"] = self.polaczenie.execute(
                "SELECT COUNT(*) c FROM jednostki WHERE rodzaj=? AND aktywna=1",
                (r,)).fetchone()["c"]
        return w

    def zatwierdz(self) -> None:
        self.polaczenie.commit()


if __name__ == "__main__":
    import json
    with BazaInstytucji() as _db:
        print(json.dumps(_db.statystyki(), indent=2, ensure_ascii=False))
