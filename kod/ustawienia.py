"""Położenia projektu w jednym miejscu — nikt nie wpisuje ścieżek na sztywno.

Wzorzec Vercela (plan pkt 104): kod i dane osobno, wydania nienaruszalne, a
`przedsionek` i `produkcja` to wskaźniki na katalog wydania. Każdy program bierze
ścieżkę stąd, więc przejście na nowy układ jest zmianą tego jednego pliku, nie
ośmiu skryptów.

Nazwy wywołane w kontrakcie K4:

* ``KORZEN``          — katalog projektu;
* ``KATALOG_DANYCH``  — repozytorium danych ``dane/`` (zmienna
  ``DANACO_INSTYTUCJE_DANE`` przestawia je na czas testu albo drugiego serwera);
* ``KATALOG_POBRAN``  — pobrania surowe ``dane/pobrania``; dopóki nie istnieją,
  stary ``robocza/zrodla`` (okres przejściowy przed podziałem kod/dane, pkt 75);
* ``ZRODLO_PRAWDY``   — ``dane/zrodlo-prawdy`` (część 4);
* ``ROBOCZE``         — warstwa robocza ``robocze/``; tu powstaje nowe wydanie,
  to pokazuje podgląd (pkt 49); zastępuje zniesiony ``wytwor/`` (pkt 104);
* ``WYDANIA``         — ``wydania/`` z katalogami ``<data>-<nr>``;
* ``PRZEDSIONEK``     — wskaźnik na wydanie z werdyktem pomarańczowym (pkt 83);
* ``PRODUKCJA``       — wskaźnik na wydanie bieżące; usługi czytają przez niego.

Wskaźnik wskazuje katalog wydania, w którym leżą ``kod/``, ``baza/instytucje.db``,
``podglad/``, ``MANIFEST.json`` i ``dziennik/``. Poniższe skróty prowadzą do bazy
i podglądu przez wskaźnik, żeby wołający nie musiał znać wnętrza wydania.
"""
from __future__ import annotations

import os
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]


def _z_otoczenia(nazwa: str, domyslna: Path) -> Path:
    """Ścieżka z otoczenia (bezwzględna albo względna wobec korzenia) lub domyślna."""
    wartosc = os.environ.get(nazwa)
    if not wartosc:
        return domyslna
    sciezka = Path(wartosc)
    return sciezka if sciezka.is_absolute() else (KORZEN / sciezka)


# Repozytorium danych — osobne od kodu (pkt 75). Do czasu podziału katalog może
# nie istnieć; wołający tworzy go, gdy zapisuje, a odczyt sprawdza istnienie.
KATALOG_DANYCH = _z_otoczenia("DANACO_INSTYTUCJE_DANE", KORZEN / "dane")

# Pobrania surowe. Docelowo w drzewie danych; w okresie przejściowym stary układ.
_POBRANIA_NOWE = KATALOG_DANYCH / "pobrania"
KATALOG_POBRAN = _POBRANIA_NOWE if _POBRANIA_NOWE.is_dir() else (KORZEN / "robocza" / "zrodla")

ZRODLO_PRAWDY = KATALOG_DANYCH / "zrodlo-prawdy"

# Warstwa robocza — następca `wytwor/`. Tu składa się kandydata przed wydaniem.
ROBOCZE = _z_otoczenia("DANACO_INSTYTUCJE_ROBOCZE", KORZEN / "robocze")

WYDANIA = _z_otoczenia("DANACO_INSTYTUCJE_WYDANIA", KORZEN / "wydania")
PRZEDSIONEK = _z_otoczenia("DANACO_INSTYTUCJE_PRZEDSIONEK", KORZEN / "przedsionek")
PRODUKCJA = _z_otoczenia("DANACO_INSTYTUCJE_PRODUKCJA", KORZEN / "produkcja")

# Dzienniki biegów i artefakty (wynik bramki, list, log biegu) leżą POZA wskaźnikiem
# produkcji: ``produkcja`` jest teraz dowiązaniem na nienaruszalne wydanie, więc nie
# wolno tam pisać. Cross-biegowy dziennik i pliki per-bieg trafiają do ``dzienniki/``.
DZIENNIKI = _z_otoczenia("DANACO_INSTYTUCJE_DZIENNIKI", KORZEN / "dzienniki")
DZIENNIK_BIEGOW = DZIENNIKI / "biegi.jsonl"

# Wnętrze katalogu wydania — jeden układ dla wszystkich narzędzi.
NAZWA_BAZY = "instytucje.db"
PODKAT_KOD = "kod"
PODKAT_BAZY = "baza"
PODKAT_PODGLAD = "podglad"
PODKAT_DZIENNIK = "dziennik"
NAZWA_MANIFESTU = "MANIFEST.json"


def baza_wydania(wydanie: Path) -> Path:
    """Plik bazy wewnątrz katalogu wydania."""
    return wydanie / PODKAT_BAZY / NAZWA_BAZY


def manifest_wydania(wydanie: Path) -> Path:
    return wydanie / NAZWA_MANIFESTU


def dziennik_wydania(wydanie: Path) -> Path:
    return wydanie / PODKAT_DZIENNIK


def baza_przez_wskaznik(wskaznik: Path = PRODUKCJA) -> Path:
    """Baza serwowana — przez wskaźnik, nie przez ścieżkę wydania wpisaną na stałe."""
    return baza_wydania(wskaznik)


def uklad_zmigrowany() -> bool:
    """Czy projekt jest już w układzie wydań (wskaźnik zamiast katalogu stanu).

    Stary układ trzyma bazę w ``produkcja/biezaca/instytucje.db`` i katalog
    ``produkcja`` jest zwykłym katalogiem. Nowy — ``produkcja`` jest dowiązaniem
    (albo katalogiem wydania) z podkatalogiem ``baza/``.
    """
    return WYDANIA.is_dir() and (PRODUKCJA.is_symlink() or (PRODUKCJA / PODKAT_BAZY).is_dir())
