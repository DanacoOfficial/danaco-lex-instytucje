"""Przybory testów układu wydań części 2 — piaskownica w katalogu tymczasowym.

Nie dotykamy produkcji ani usług: całość biegnie na małej bazie i katalogach
w ``tmp_path``, a położenia przestawiamy zmiennymi środowiskowymi, które czyta
``kod/ustawienia.py``. Fikstury przeładowują ``ustawienia`` w miejscu, więc
moduły trzymające ``import ustawienia as ust`` widzą nowe ścieżki.
"""
from __future__ import annotations

import importlib
import os
import sqlite3
from pathlib import Path

import pytest
from kod import ustawienia


# Tabele, których liczebność wchodzi do manifestu — takie same jak w wydania.MIARY.
TABELE = ("karty", "osoby", "komorki", "wlasciwosc", "katalog", "jednostki",
          "urzedy", "osoby_funkcyjne", "wydzialy", "wlasciwosc_miejscowa",
          "komornicy_dodatkowe")


def mala_baza(sciezka: Path, *, user_version: int = 20260918, kart: int = 5,
              schemat: str = "e37d24d133b4") -> Path:
    """Mała baza o kształcie potrzebnym modelowi wydań: metryka, biegi, tabele miar."""
    pol = sqlite3.connect(sciezka)
    pol.execute("CREATE TABLE metryka (klucz TEXT PRIMARY KEY, wartosc TEXT)")
    pol.execute("INSERT INTO metryka VALUES ('indeks_wersja', ?)", (schemat,))
    pol.execute("CREATE TABLE biegi_aktualizacji (id, rodzaj, start, koniec, nowe,"
                " zmienione, usuniete, blad, uwagi)")
    for t in TABELE:
        pol.execute(f"CREATE TABLE {t} (id INTEGER)")
    for i in range(kart):
        pol.execute("INSERT INTO karty VALUES (?)", (i + 1,))
    pol.execute(f"pragma user_version = {user_version}")
    pol.commit()
    pol.close()
    return Path(sciezka)


def przeladuj_srodowisko(tmp_path: Path):
    """Ustawia położenia na piaskownicę i przeładowuje moduły części 2."""
    os.environ["DANACO_INSTYTUCJE_WYDANIA"] = str(tmp_path / "wydania")
    os.environ["DANACO_INSTYTUCJE_PRZEDSIONEK"] = str(tmp_path / "przedsionek")
    os.environ["DANACO_INSTYTUCJE_PRODUKCJA"] = str(tmp_path / "produkcja")
    os.environ["DANACO_INSTYTUCJE_KANDYDAT"] = str(tmp_path / "kandydat")
    os.environ["DANACO_INSTYTUCJE_DANE"] = str(tmp_path / "dane")
    os.environ["DANACO_INSTYTUCJE_DZIENNIKI"] = str(tmp_path / "dzienniki")
    importlib.reload(ustawienia)
    return ustawienia


@pytest.fixture
def srodowisko(tmp_path, monkeypatch):
    """Piaskownica z przeładowanym ``ustawienia``; sprząta zmienne po teście."""
    for zmienna in ("WYDANIA", "PRZEDSIONEK", "PRODUKCJA", "KATALOG_KANDYDATA", "DANE", "DZIENNIKI"):
        monkeypatch.delenv(f"DANACO_INSTYTUCJE_{zmienna}", raising=False)
    ust = przeladuj_srodowisko(tmp_path)
    yield ust
    # Przywrócenie domyślnych ścieżek dla kolejnych testów spoza tej piaskownicy.
    for zmienna in ("WYDANIA", "PRZEDSIONEK", "PRODUKCJA", "KATALOG_KANDYDATA", "DANE", "DZIENNIKI"):
        os.environ.pop(f"DANACO_INSTYTUCJE_{zmienna}", None)
    importlib.reload(ust)


def mala_baza_w(tmp_path: Path, nazwa: str = "kandydat.db", **kw) -> Path:
    return mala_baza(tmp_path / nazwa, **kw)


def na_produkcje(wydanie: Path) -> Path:
    """Wprowadza wydanie na produkcję w piaskownicy — tak jak robi to podmiana.

    Testy nie przestawiają już dowiązania: wydanie fizycznie przeprowadza się
    z przedsionka pod nazwę ``produkcja``, a dotychczasowa produkcja idzie do
    ``wydania/``. Zwraca katalog produkcji.
    """
    from kod.aktualizacja import wydania  # noqa: PLC0415

    return wydania.ustaw_produkcje(wydanie)["produkcja"]
