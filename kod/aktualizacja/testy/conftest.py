"""Przybory wspólne testów potoku aktualizacji.

Baza próbna powstaje ze **schematu bazy produkcyjnej**, nie z osobnego opisu
przepisanego ręcznie. Gdyby schemat kiedyś się rozjechał, testy zaczną się mijać
z rzeczywistością w tej samej chwili, w której rozjedzie się produkcja — a nie
pół roku później, gdy ktoś zajrzy do zapomnianej stałej.
"""

import json
import sqlite3
import sys
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _poczta_na_sucho(monkeypatch):
    """Żadnego sudo, msmtp ani systemctl przy wysyłce poczty w testach (K2 pkt 3).

    ``powiadom.wyslij`` przy tej zmiennej nie sięga po ``lex_poczta`` (który wysyła
    listy przez ``sudo -n msmtp``). Autouse — obejmuje każdy test części 2, także te,
    które wołają cofnięcie albo zatwierdzenie bez ``--bez-powiadomienia``. Treść listu
    i tak powstaje i ląduje obok dziennika; pomijamy wyłącznie samą wysyłkę.
    """
    monkeypatch.setenv("DANACO_INSTYTUCJE_POCZTA_NA_SUCHO", "1")


KORZEN = Path(__file__).resolve().parents[3]
PRODUKCYJNA = KORZEN / "produkcja" / "biezaca" / "instytucje.db"
sys.path.insert(0, str(KORZEN / "kod" / "aktualizacja"))

# Tabele warstwy scalonej, których dotykają `odswiez_pola.py` i `raport_zmian.py`.
TABELE = ("karty", "osoby", "komorki", "wlasciwosc", "katalog",
          "slowa", "slowa_pelne", "karty_szukaj")


def schemat_produkcyjny() -> list[str]:
    if not PRODUKCYJNA.exists():
        pytest.skip(f"nie ma bazy produkcyjnej {PRODUKCYJNA} — nie ma z czego wziąć schematu")
    polaczenie = sqlite3.connect(f"file:{PRODUKCYJNA}?mode=ro", uri=True)
    nazwy = ",".join("?" * len(TABELE))
    wiersze = polaczenie.execute(
        "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL"
        f" AND (name IN ({nazwy}) OR tbl_name IN ({nazwy}))"
        " AND name NOT LIKE 'karty_szukaj_%'",
        TABELE + TABELE).fetchall()
    polaczenie.close()
    return [w[0] for w in wiersze]


def kolumny(polaczenie: sqlite3.Connection, tabela: str) -> list[str]:
    return [w[1] for w in polaczenie.execute(f"pragma table_info({tabela})")]


def wstaw(polaczenie: sqlite3.Connection, tabela: str, **wartosci) -> None:
    """Wstawia wiersz, dopełniając pustym łańcuchem kolumny niepodane."""
    nazwy = kolumny(polaczenie, tabela)
    dane = [wartosci.get(n, "") for n in nazwy]
    polaczenie.execute(
        f"INSERT INTO {tabela} ({','.join(nazwy)}) VALUES ({','.join('?' * len(nazwy))})", dane)


@pytest.fixture
def baza(tmp_path) -> Path:
    """Mała baza o schemacie produkcyjnym: dwie karty i jedna osoba funkcyjna."""
    sciezka = tmp_path / "instytucje.db"
    polaczenie = sqlite3.connect(sciezka)
    for polecenie in schemat_produkcyjny():
        polaczenie.execute(polecenie)
    wstaw(polaczenie, "karty", id=1, kind="sady", zrodlo_id=101, tree="wsr_1",
          rodzaj_zastany="sad", nazwa="Sąd Rejonowy w Białogardzie",
          nazwa_norm="sad rejonowy w bialogardzie", ulica="Lipowa 1",
          kod_pocztowy="78-200", miejscowosc="Białogard", miejscowosc_norm="bialogard",
          telefon="94 111 11 11", email="stary@sr.gov.pl", www="https://stary.example",
          epuap="/sr-bialogard/SkrytkaESP", rachunki="")
    wstaw(polaczenie, "karty", id=2, kind="urzedy", zrodlo_id=202, tree="urzedy_9",
          nazwa="Urząd Gminy Biała", nazwa_norm="urzad gminy biala",
          miejscowosc="Biała", miejscowosc_norm="biala", telefon="43 222 22 22")
    wstaw(polaczenie, "osoby", id=1, instytucja_id=1, funkcja="Prezes Sądu",
          funkcja_norm="prezes sadu", kieruje=1, imie="Anna", nazwisko="Kowalska")
    wstaw(polaczenie, "katalog", tree="wsr_1", rodzaj="Sądy rejonowe")
    wstaw(polaczenie, "katalog", tree="urzedy_9", rodzaj="Urzędy gmin")
    polaczenie.commit()
    polaczenie.close()
    return sciezka


def zapisz_zrodla(katalog: Path, rekordy: list[dict], nazwa: str = "drzewo.jsonl") -> Path:
    katalog.mkdir(parents=True, exist_ok=True)
    plik = katalog / nazwa
    plik.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rekordy), encoding="utf-8")
    return katalog


@pytest.fixture
def zrodla(tmp_path) -> Path:
    """Pobranie wydawcy: karta 101 ze zmienionym telefonem i nowym adresem poczty."""
    return zapisz_zrodla(tmp_path / "zrodla", [
        {"kind": "sady", "zrodlo_id": 101, "tree": "wsr_1",
         "nazwa": "Sąd Rejonowy w Białogardzie", "ulica": "Lipowa 1",
         "kod_pocztowy": "78-200", "miejscowosc": "Białogard",
         "telefon": "94 999 99 99", "faks": "94 999 99 98",
         "email": ["nowy@sr.gov.pl"], "www": ["https://nowy.example"],
         "epuap": "/sr-bialogard/skrytka", "uwagi": []},
    ])
