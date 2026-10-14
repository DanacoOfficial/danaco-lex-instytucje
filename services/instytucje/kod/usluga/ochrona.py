# -*- coding: utf-8 -*-
"""Ochrona przed pobieraniem maszynowym bazy instytucji (pkt 58 planu).

Całkowite wycięcie pobierania jest niemożliwe — skrypt może udawać człowieka.
Cel Operatora (19.09.2026): pobranie całości ma trwać miesiące i być wykryte
w pierwszych dniach, a normalny użytkownik i własne usługi nie mogą tego odczuć.
Obrona jest warstwowa i liczona **na człowieka**, nie na połączenie:

  1. budżet różnych kart — na dobę i na 30 dni (główna obrona przed pobieraniem
     powolnym, rozłożonym na dni);
  2. limity zapytań — sekunda, godzina, doba; po przekroczeniu 429 z czasem
     ponowienia;
  3. wykrywanie wzorca — karty bez wcześniejszego wyszukiwania, równe odstępy
     między żądaniami, przechodzenie kolejnych kart bez przerw;
  4. powiadomienie Operatora przy zbliżeniu do budżetu i blokada po przekroczeniu.

Kontrakt (WYMAGANIA-STALE.md 7):
    sprawdz(zadanie) -> None | (kod, naglowki, tresc)   — na wejściu każdego żądania
    odnotuj_karte(uzytkownik, id_publiczny)             — po wydaniu karty

Platforma łączy się tokenem i przekazuje identyfikator zalogowanego człowieka
(nagłówek `X-Danaco-Uzytkownik`); limity liczone są wtedy per ten człowiek.
Wywołanie usługowe platformy bez identyfikatora człowieka (np. `/stan`,
`/zdrowie`) nie jest ograniczane. Ruch anonimowy jest kluczowany adresem sieci.

Stan (liczniki okien, budżet kart, powiadomienia) trzymany jest w osobnej,
zapisywalnej bazie SQLite — nigdy w bazie serwowanej, która jest tylko do
odczytu. Ścieżka: DANACO_INSTYTUCJE_OCHRONA_DB, a gdy jej nie ma — katalog
stanu usługi (STATE_DIRECTORY nadany przez systemd) albo katalog tymczasowy.
"""

from __future__ import annotations

import importlib.util
import logging
import os
import sqlite3
import tempfile
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

_dziennik = logging.getLogger("danaco-instytucje-ochrona")

# Kanał powiadomień Operatora — ten sam moduł poczty, co bieg aktualizacji
# (kod/aktualizacja/powiadom.py). Gdy poczta jest niedostępna, treść i tak
# powstaje i ląduje w pliku obok stanu ochrony — sygnał nie ginie przez awarię
# skrzynki. Adresat i ścieżka modułu nadpisywalne środowiskiem.
POCZTA_LEX = os.environ.get("DANACO_POCZTA_LEX",
                            "/danaco-server/danaco-projects/danaco-core/materials/lex-database-engine-legacy")
ADRESAT_OCHRONY = os.environ.get("DANACO_INSTYTUCJE_POCZTA", "support@danaco-core.pl")


def _lex_poczta():
    """Moduł poczty `lex_poczta` spoza projektu, wczytany z pliku bez wstawki do `sys.path`."""
    opis = importlib.util.spec_from_file_location(
        "lex_poczta", os.path.join(POCZTA_LEX, "lex_poczta.py"))
    if opis is None or opis.loader is None:
        raise ImportError(f"brak modułu poczty w {POCZTA_LEX}")
    modul = importlib.util.module_from_spec(opis)
    opis.loader.exec_module(modul)
    return modul


def _wyslij_poczta(tytul: str, tresc: str) -> bool:
    """Próba wysyłki listu do Operatora modułem lex_poczta. Zwraca, czy poszedł."""
    try:
        poczta = _lex_poczta()
    except Exception:  # noqa: BLE001
        return False
    try:
        wiadomosc = poczta.zbuduj(
            klasa=poczta.UWAGA, tytul=tytul, adres=ADRESAT_OCHRONY,
            sekcje=[{"naglowek": "Ochrona przed pobieraniem — baza instytucji",
                     "pozycje": tresc.splitlines()}],
            tekst_alternatywny=tresc,
            stopka="Powiadomienie warstwy ochrony Danaco LEX — instytucje.")
        return bool(poczta.wyslij(wiadomosc, ADRESAT_OCHRONY))
    except Exception:  # noqa: BLE001
        _dziennik.exception("wysyłka powiadomienia ochrony nie powiodła się")
        return False


def _zbuduj_powiadamiacz(sciezka_zapasu: str) -> Callable[[str, str], None]:
    """Domyślny kanał: dziennik + poczta do Operatora + zapas do pliku.

    `sciezka_zapasu` leży w katalogu stanu usługi (nigdy w produkcji) — plik
    dopisywany, żeby Operator znalazł sygnał także wtedy, gdy poczta milczy.
    """
    def powiadom(uzytkownik: str, powod: str) -> None:
        _dziennik.warning("OCHRONA %s: %s", powod, uzytkownik)
        tytul = "ochrona bazy instytucji — " + powod.split(":")[0].split("(")[0].strip()
        tresc = (f"Użytkownik/klucz: {uzytkownik}\n"
                 f"Powód: {powod}\n"
                 f"Czas: {time.strftime('%Y-%m-%d %H:%M:%S %z')}")
        poszlo = False
        try:
            poszlo = _wyslij_poczta(tytul, tresc)
        except Exception:  # noqa: BLE001
            _dziennik.exception("kanał poczty ochrony zawiódł")
        if not poszlo:
            try:
                katalog = os.path.dirname(sciezka_zapasu)
                if katalog:
                    os.makedirs(katalog, exist_ok=True)
                with open(sciezka_zapasu, "a", encoding="utf-8") as plik:
                    plik.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S %z')}] "
                               f"{tytul} — {uzytkownik} — {powod}\n")
            except OSError:
                _dziennik.exception("zapas powiadomienia ochrony do pliku zawiódł")
    return powiadom


def _sciezka_stanu_domyslna() -> str:
    jawna = os.environ.get("DANACO_INSTYTUCJE_OCHRONA_DB")
    if jawna:
        return jawna
    katalog_stanu = os.environ.get("STATE_DIRECTORY")
    if katalog_stanu:
        # systemd potrafi podać kilka katalogów rozdzielonych dwukropkiem.
        pierwszy = katalog_stanu.split(":")[0]
        return os.path.join(pierwszy, "ochrona.db")
    return os.path.join(tempfile.gettempdir(), "danaco-instytucje-ochrona.db")


def _liczba_ze_srodowiska(nazwa: str, domyslna: int) -> int:
    try:
        return max(0, int(os.environ.get(nazwa, str(domyslna))))
    except (TypeError, ValueError):
        return domyslna


@dataclass(frozen=True)
class Nastawy:
    """Sufity ochrony w jednym miejscu (pkt 51: ujednolicony sufit limitu).

    Wszystkie progi 429 i budżetu kart są tu, a nie rozsypane po usługach —
    manifest kodów i logika limitu czytają tę samą wartość.
    """

    budzet_doba: int = 300
    budzet_30dni: int = 2000
    limit_sekunda: int = 8
    limit_godzina: int = 600
    limit_doba: int = 5000
    # Wykrywanie wzorca: ile kart pod rząd bez żadnego wyszukiwania i jak równe
    # odstępy między żądaniami uznajemy za maszynę.
    wzorzec_karty_bez_szukania: int = 40
    wzorzec_prog_regularnosci_ms: int = 60
    wzorzec_okno: int = 20
    # Przechodzenie całych gałęzi (pkt 58): ile różnych kart jednej gałęzi
    # (grupa/rodzaj) obejrzanych przez jednego człowieka w dobie uznajemy za
    # systematyczne przeczesywanie gałęzi. Normalny użytkownik otwiera z gałęzi
    # kilka kart; skrypt bierze ją w całości.
    wzorzec_galaz_karty: int = 120
    # Powiadomienie Operatora przy zbliżeniu do budżetu — ułamek budżetu 30 dni.
    prog_powiadomienia: float = 0.8
    retry_po_sekundzie_s: int = 2
    retry_po_godzinie_s: int = 120
    retry_po_budzecie_s: int = 3600

    @classmethod
    def ze_srodowiska(cls) -> "Nastawy":
        return cls(
            budzet_doba=_liczba_ze_srodowiska("DANACO_OCHRONA_BUDZET_DOBA", 300),
            budzet_30dni=_liczba_ze_srodowiska("DANACO_OCHRONA_BUDZET_30DNI", 2000),
            limit_sekunda=_liczba_ze_srodowiska("DANACO_OCHRONA_LIMIT_SEK", 8),
            limit_godzina=_liczba_ze_srodowiska("DANACO_OCHRONA_LIMIT_GODZ", 600),
            limit_doba=_liczba_ze_srodowiska("DANACO_OCHRONA_LIMIT_DOBA", 5000),
            wzorzec_galaz_karty=_liczba_ze_srodowiska("DANACO_OCHRONA_GALAZ_KARTY", 120),
        )


SCHEMAT = """
CREATE TABLE IF NOT EXISTS okna (
    uzytkownik TEXT NOT NULL,
    rodzaj     TEXT NOT NULL,      -- 's' | 'h' | 'd'
    okno       INTEGER NOT NULL,   -- numer okna (floor czasu / szerokość)
    licznik    INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (uzytkownik, rodzaj, okno)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS karty_widziane (
    uzytkownik   TEXT NOT NULL,
    id_publiczny TEXT NOT NULL,
    ostatnio     REAL NOT NULL,
    galaz        TEXT,               -- gałąź karty (grupa/rodzaj) do wykrywania przeczesywania
    PRIMARY KEY (uzytkownik, id_publiczny)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS karty_widziane_czas ON karty_widziane (ostatnio);

CREATE TABLE IF NOT EXISTS slad (
    uzytkownik    TEXT PRIMARY KEY,
    ostatni_czas  REAL,
    karty_z_rzedu INTEGER NOT NULL DEFAULT 0,
    rytm_ms       REAL,             -- wygładzony odstęp między żądaniami
    rownomiernych INTEGER NOT NULL DEFAULT 0
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS powiadomienia (
    uzytkownik TEXT NOT NULL,
    powod      TEXT NOT NULL,
    dzien      INTEGER NOT NULL,
    czas       REAL NOT NULL,
    PRIMARY KEY (uzytkownik, powod, dzien)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS blokady (
    uzytkownik TEXT PRIMARY KEY,
    do_kiedy   REAL NOT NULL,
    powod      TEXT NOT NULL
) WITHOUT ROWID;
"""


@dataclass
class Zadanie:
    """Wejście do `sprawdz` — zbudowane z żądania HTTP przez `zadanie_z_naglowkow`."""

    uzytkownik: Optional[str]      # identyfikator człowieka; None = ruch usługowy platformy
    adres: str                     # adres sieciowy klienta (klucz zastępczy)
    sciezka: str                   # ścieżka żądania
    czy_karta: bool                # czy żądanie wyda pełną kartę
    czy_platforma: bool            # czy przyszło tokenem platformy
    czy_lista: bool = False        # czy żądanie wyda wykaz kart (liczony do budżetu)
    czas: Optional[float] = None   # dla prób; produkcyjnie time.time()

    @property
    def klucz(self) -> Optional[str]:
        """Klucz liczenia limitów: człowiek, jeśli znany; inaczej adres.

        Identyfikatorowi człowieka ufamy **wyłącznie w ruchu platformy** (token
        platformy). Bez tokenu nagłówek `X-Danaco-Uzytkownik` jest niepewny —
        skrypt podmieniałby go co żądanie i rozsypywał liczniki na nowe klucze,
        omijając limit. Dlatego ruch bez tokenu jest zawsze kluczowany adresem.
        Ruch usługowy platformy (token, brak identyfikatora człowieka) nie jest
        ograniczany — zwraca None.
        """
        if self.czy_platforma and self.uzytkownik:
            return "u:" + self.uzytkownik
        if self.czy_platforma:
            return None
        return "a:" + self.adres


def zadanie_z_naglowkow(sciezka: str, adres: str, naglowki, *, czy_karta: bool,
                        czy_platforma: bool, czy_lista: bool = False) -> Zadanie:
    """Buduje `Zadanie` z nagłówków — wspólne dla API repozytorium i wyszukiwarki.

    `naglowki` to obiekt z metodą `.get` (np. `http.client` / `email.message`).
    Identyfikator zalogowanego człowieka niesie nagłówek `X-Danaco-Uzytkownik`;
    platforma ustawia go po uwierzytelnieniu użytkownika po swojej stronie.
    Nagłówek honorujemy **tylko** w ruchu platformy (`czy_platforma=True`) —
    inaczej byłby furtką do omijania limitów przez podmianę tożsamości.
    """
    uzytkownik = None
    if czy_platforma:
        try:
            surowy = (naglowki.get("X-Danaco-Uzytkownik") or "").strip()
            # Ucinamy do rozsądnej długości — identyfikator, nie ładunek.
            uzytkownik = surowy[:120] or None
        except Exception:  # noqa: BLE001
            uzytkownik = None
    return Zadanie(uzytkownik=uzytkownik, adres=adres or "?", sciezka=sciezka,
                   czy_karta=czy_karta, czy_platforma=czy_platforma, czy_lista=czy_lista)


# Szerokość okien liczenia zapytań w sekundach.
_OKNA = {"s": 1, "h": 3600, "d": 86400}


class Ochrona:
    """Warstwowa ochrona z trwałym stanem w osobnej bazie SQLite."""

    def __init__(self, sciezka_stanu: Optional[str] = None,
                 nastawy: Optional[Nastawy] = None,
                 powiadamiacz: Optional[Callable[[str, str], None]] = None):
        self.nastawy = nastawy or Nastawy.ze_srodowiska()
        self.sciezka_stanu = sciezka_stanu or _sciezka_stanu_domyslna()
        katalog = os.path.dirname(self.sciezka_stanu)
        zapas = os.path.join(katalog or ".", "powiadomienia-ochrona.log")
        self._powiadamiacz = powiadamiacz or _zbuduj_powiadamiacz(zapas)
        self._zamek = threading.Lock()
        if katalog:
            os.makedirs(katalog, exist_ok=True)
        self._db = sqlite3.connect(self.sciezka_stanu, check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA busy_timeout=5000")
        self._db.executescript(SCHEMAT)
        # Migracja starej bazy stanu bez kolumny gałęzi (dodana dla pkt 58,
        # wykrywanie przechodzenia całych gałęzi).
        try:
            self._db.execute("ALTER TABLE karty_widziane ADD COLUMN galaz TEXT")
        except sqlite3.OperationalError:
            pass  # kolumna już jest
        self._db.commit()

    # ── narzędzia czasu ────────────────────────────────────────────────
    @staticmethod
    def _teraz(zadanie: Optional[Zadanie] = None) -> float:
        if zadanie is not None and zadanie.czas is not None:
            return zadanie.czas
        return time.time()

    # ── główne wejście ─────────────────────────────────────────────────
    def sprawdz(self, zadanie: Zadanie):
        """Na wejściu każdego żądania. Zwraca None (przepuść) albo (kod, nagłówki, treść)."""
        klucz = zadanie.klucz
        if klucz is None:
            return None  # ruch usługowy platformy — bez ograniczeń
        teraz = self._teraz(zadanie)
        with self._zamek:
            zablokowany = self._sprawdz_blokade(klucz, teraz)
            if zablokowany is not None:
                return zablokowany
            odmowa = self._limity_zapytan(klucz, teraz)
            if odmowa is not None:
                return odmowa
            # Budżet różnych kart obejmuje też wykazy: lista wydaje dane wielu
            # kart naraz, więc jej pominięcie otwierałoby drogę do pobrania
            # całości listami (pkt 58). Rekordy listy dolicza `odnotuj_karte`
            # po wydaniu; tu odmawiamy, gdy budżet jest już wyczerpany.
            if zadanie.czy_karta or zadanie.czy_lista:
                odmowa = self._budzet_kart(klucz, teraz)
                if odmowa is not None:
                    return odmowa
            self._slad_wzorca(klucz, zadanie, teraz)
            self._db.commit()
        return None

    # ── warstwa: blokada ───────────────────────────────────────────────
    def _sprawdz_blokade(self, klucz: str, teraz: float):
        r = self._db.execute("SELECT do_kiedy, powod FROM blokady WHERE uzytkownik=?",
                             (klucz,)).fetchone()
        if r is None:
            return None
        do_kiedy, powod = r
        if teraz >= do_kiedy:
            self._db.execute("DELETE FROM blokady WHERE uzytkownik=?", (klucz,))
            self._db.commit()
            return None
        pozostalo = int(do_kiedy - teraz) + 1
        return (429, {"Retry-After": pozostalo},
                {"przyczyna": "Nietypowo intensywne pobieranie — dostęp wstrzymany. "
                              "Normalne korzystanie wróci samo.",
                 "retry_after_s": pozostalo, "powod": powod})

    def _zablokuj(self, klucz: str, teraz: float, powod: str, na_ile_s: int) -> None:
        self._db.execute(
            "INSERT INTO blokady (uzytkownik, do_kiedy, powod) VALUES (?,?,?) "
            "ON CONFLICT(uzytkownik) DO UPDATE SET do_kiedy=excluded.do_kiedy, powod=excluded.powod",
            (klucz, teraz + na_ile_s, powod))
        self._powiadom(klucz, "blokada: " + powod, teraz)

    # ── warstwa: limity zapytań ────────────────────────────────────────
    def _limity_zapytan(self, klucz: str, teraz: float):
        progi = (("s", self.nastawy.limit_sekunda, self.nastawy.retry_po_sekundzie_s),
                 ("h", self.nastawy.limit_godzina, self.nastawy.retry_po_godzinie_s),
                 ("d", self.nastawy.limit_doba, self.nastawy.retry_po_budzecie_s))
        for rodzaj, limit, retry in progi:
            if limit <= 0:
                continue
            okno = int(teraz // _OKNA[rodzaj])
            r = self._db.execute(
                "SELECT licznik FROM okna WHERE uzytkownik=? AND rodzaj=? AND okno=?",
                (klucz, rodzaj, okno)).fetchone()
            biezacy = (r[0] if r else 0) + 1
            if biezacy > limit:
                # Doba przekroczona to już nie chwilowy tłok — blokujemy na dłużej.
                if rodzaj == "d":
                    self._zablokuj(klucz, teraz, "przekroczony limit dobowy zapytań",
                                   self.nastawy.retry_po_budzecie_s)
                return (429, {"Retry-After": retry},
                        {"przyczyna": "Za wiele zapytań w krótkim czasie — odczekaj i powtórz.",
                         "retry_after_s": retry, "okno": rodzaj})
        # Nie przekroczono — zapisujemy zliczenie każdego okna.
        for rodzaj in ("s", "h", "d"):
            okno = int(teraz // _OKNA[rodzaj])
            self._db.execute(
                "INSERT INTO okna (uzytkownik, rodzaj, okno, licznik) VALUES (?,?,?,1) "
                "ON CONFLICT(uzytkownik, rodzaj, okno) DO UPDATE SET licznik=licznik+1",
                (klucz, rodzaj, okno))
        self._sprzataj_okna(klucz, teraz)
        return None

    def _sprzataj_okna(self, klucz: str, teraz: float) -> None:
        # Trzymamy tylko bieżące okna; starsze nie są już do niczego potrzebne.
        for rodzaj in ("s", "h", "d"):
            okno = int(teraz // _OKNA[rodzaj])
            self._db.execute(
                "DELETE FROM okna WHERE uzytkownik=? AND rodzaj=? AND okno<>?",
                (klucz, rodzaj, okno))

    # ── warstwa: budżet różnych kart ───────────────────────────────────
    def _budzet_kart(self, klucz: str, teraz: float):
        doba = self._db.execute(
            "SELECT COUNT(*) FROM karty_widziane WHERE uzytkownik=? AND ostatnio>=?",
            (klucz, teraz - 86400)).fetchone()[0]
        miesiac = self._db.execute(
            "SELECT COUNT(*) FROM karty_widziane WHERE uzytkownik=? AND ostatnio>=?",
            (klucz, teraz - 30 * 86400)).fetchone()[0]
        if self.nastawy.budzet_30dni and miesiac >= self.nastawy.budzet_30dni:
            self._zablokuj(klucz, teraz, "wyczerpany budżet kart na 30 dni",
                           self.nastawy.retry_po_budzecie_s)
            return self._odmowa_budzetu("30 dni")
        if self.nastawy.budzet_doba and doba >= self.nastawy.budzet_doba:
            self._zablokuj(klucz, teraz, "wyczerpany budżet kart na dobę",
                           self.nastawy.retry_po_budzecie_s)
            return self._odmowa_budzetu("dobowy")
        # Zbliżenie do budżetu 30-dniowego — powiadomienie Operatora, bez blokady.
        if (self.nastawy.budzet_30dni
                and miesiac >= self.nastawy.prog_powiadomienia * self.nastawy.budzet_30dni):
            self._powiadom(klucz, f"zbliżenie do budżetu kart (30 dni): {miesiac}", teraz)
        return None

    def _odmowa_budzetu(self, ktory: str):
        retry = self.nastawy.retry_po_budzecie_s
        return (429, {"Retry-After": retry},
                {"przyczyna": f"Wyczerpany budżet kart ({ktory}). Dostęp wróci po odczekaniu.",
                 "retry_after_s": retry})

    # ── warstwa: wykrywanie wzorca ─────────────────────────────────────
    def _slad_wzorca(self, klucz: str, zadanie: Zadanie, teraz: float) -> None:
        r = self._db.execute(
            "SELECT ostatni_czas, karty_z_rzedu, rytm_ms, rownomiernych FROM slad WHERE uzytkownik=?",
            (klucz,)).fetchone()
        ostatni, kart_z_rzedu, rytm, rownomiernych = (r if r else (None, 0, None, 0))
        # Karty bez wcześniejszego wyszukiwania: rośnie na kartach, zeruje się
        # przy wyszukiwaniu. Człowiek zwykle najpierw szuka, potem otwiera kartę.
        if zadanie.czy_karta:
            kart_z_rzedu = (kart_z_rzedu or 0) + 1
        elif "szukaj" in zadanie.sciezka:
            kart_z_rzedu = 0
        # Równe odstępy: mały rozrzut kolejnych odstępów to znamię maszyny.
        if ostatni is not None:
            odstep_ms = (teraz - ostatni) * 1000.0
            if rytm is not None and abs(odstep_ms - rytm) <= self.nastawy.wzorzec_prog_regularnosci_ms:
                rownomiernych = (rownomiernych or 0) + 1
            else:
                rownomiernych = 0
            rytm = odstep_ms if rytm is None else (rytm * 0.5 + odstep_ms * 0.5)
        self._db.execute(
            "INSERT INTO slad (uzytkownik, ostatni_czas, karty_z_rzedu, rytm_ms, rownomiernych) "
            "VALUES (?,?,?,?,?) ON CONFLICT(uzytkownik) DO UPDATE SET "
            "ostatni_czas=excluded.ostatni_czas, karty_z_rzedu=excluded.karty_z_rzedu, "
            "rytm_ms=excluded.rytm_ms, rownomiernych=excluded.rownomiernych",
            (klucz, teraz, kart_z_rzedu, rytm, rownomiernych))
        podejrzany = (kart_z_rzedu >= self.nastawy.wzorzec_karty_bez_szukania
                      or (rownomiernych or 0) >= self.nastawy.wzorzec_okno)
        if podejrzany:
            self._powiadom(
                klucz,
                f"wzorzec maszynowy (kart bez szukania: {kart_z_rzedu}, "
                f"równych odstępów: {rownomiernych})", teraz)

    # ── powiadomienia ──────────────────────────────────────────────────
    def _powiadom(self, klucz: str, powod: str, teraz: float) -> None:
        dzien = int(teraz // 86400)
        # Jedno powiadomienie danego rodzaju na dobę na użytkownika — inaczej
        # zalałoby Operatora przy każdym żądaniu scrapera.
        etykieta = powod.split(":")[0].split("(")[0].strip()
        istnieje = self._db.execute(
            "SELECT 1 FROM powiadomienia WHERE uzytkownik=? AND powod=? AND dzien=?",
            (klucz, etykieta, dzien)).fetchone()
        if istnieje:
            return
        self._db.execute(
            "INSERT OR IGNORE INTO powiadomienia (uzytkownik, powod, dzien, czas) VALUES (?,?,?,?)",
            (klucz, etykieta, dzien, teraz))
        try:
            self._powiadamiacz(klucz, powod)
        except Exception:  # noqa: BLE001
            _dziennik.exception("powiadamiacz ochrony zawiódł")

    # ── warstwa: przechodzenie całych gałęzi ───────────────────────────
    def _sprawdz_galezie(self, klucz: str, galaz: Optional[str], teraz: float) -> None:
        """Sygnalizuje przeczesywanie jednej gałęzi (grupa/rodzaj) przez człowieka.

        Skrypt bierze gałąź w całości; człowiek otwiera z niej kilka kart.
        Liczymy różne karty tej gałęzi widziane w dobie; po przekroczeniu progu
        idzie powiadomienie (bez blokady — od blokowania jest budżet i limity).
        """
        if not galaz:
            return
        ile = self._db.execute(
            "SELECT COUNT(*) FROM karty_widziane WHERE uzytkownik=? AND galaz=? AND ostatnio>=?",
            (klucz, galaz, teraz - 86400)).fetchone()[0]
        if ile >= self.nastawy.wzorzec_galaz_karty:
            self._powiadom(klucz, f"przechodzenie całej gałęzi: {galaz} ({ile} kart w dobie)", teraz)

    # ── zapis wydanej karty ────────────────────────────────────────────
    def odnotuj_karte(self, uzytkownik: Optional[str], id_publiczny,
                      galaz: Optional[str] = None) -> None:
        """Po wydaniu karty (lub rekordu wykazu): zapamiętanie do budżetu.

        `uzytkownik` to ten sam klucz, co w `Zadanie.klucz`. Wywołujący podaje go
        wprost (zna go z żądania). Ruch usługowy platformy (klucz None) pomijamy.
        `galaz` (grupa/rodzaj karty) zasila wykrywanie przechodzenia gałęzi.
        """
        if not uzytkownik or id_publiczny is None:
            return
        teraz = time.time()
        with self._zamek:
            self._db.execute(
                "INSERT INTO karty_widziane (uzytkownik, id_publiczny, ostatnio, galaz) VALUES (?,?,?,?) "
                "ON CONFLICT(uzytkownik, id_publiczny) DO UPDATE SET ostatnio=excluded.ostatnio, "
                "galaz=COALESCE(excluded.galaz, karty_widziane.galaz)",
                (uzytkownik, str(id_publiczny), teraz, galaz))
            # Sprzątanie okresowe: karty starsze niż 30 dni nie liczą się już
            # do żadnego budżetu.
            self._db.execute("DELETE FROM karty_widziane WHERE ostatnio < ?",
                            (teraz - 30 * 86400,))
            self._sprawdz_galezie(uzytkownik, galaz, teraz)
            self._db.commit()

    def zamknij(self) -> None:
        with self._zamek:
            self._db.commit()
            self._db.close()


# ── domyślna instancja i funkcje modułu (dokładnie sygnatury z K4) ─────────
_domyslna: Optional[Ochrona] = None
_zamek_domyslnej = threading.Lock()


def domyslna() -> Ochrona:
    global _domyslna
    if _domyslna is None:
        with _zamek_domyslnej:
            if _domyslna is None:
                _domyslna = Ochrona()
    return _domyslna


def sprawdz(zadanie: Zadanie):
    return domyslna().sprawdz(zadanie)


def odnotuj_karte(uzytkownik: Optional[str], id_publiczny, galaz: Optional[str] = None) -> None:
    domyslna().odnotuj_karte(uzytkownik, id_publiczny, galaz)
