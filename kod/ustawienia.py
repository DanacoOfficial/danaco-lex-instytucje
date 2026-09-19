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


ZRODLO_PRAWDY = KATALOG_DANYCH / "zrodlo-prawdy"

# Podmiany odrzucone w ręcznej weryfikacji (pkt 97) — to są DANE, nie kod (K2 pkt 4),
# więc leżą w repozytorium danych, nie w katalogu roboczym orkiestracji. Część 3
# czyta ten plik, żeby automat nie proponował co kwartał wartości raz odrzuconych.
ODRZUCONE_PODMIANY = _z_otoczenia(
    "DANACO_INSTYTUCJE_ODRZUCONE", KATALOG_DANYCH / "odrzucone-podmiany.jsonl")

# Warstwa robocza — następca `wytwor/`. Tu składa się kandydata przed wydaniem.
ROBOCZE = _z_otoczenia("DANACO_INSTYTUCJE_ROBOCZE", KORZEN / "robocze")

# Pobrania surowe — wyłącznie materiał roboczy biegu (Operator 19.09.2026): po
# przerobieniu na zestaw zmian nie trafiają do repozytorium danych, bo źródłem
# bazy jest wyłącznie zrodlo-prawdy/*.jsonl; dowód (cytat, adres) zostaje w zestawie.
KATALOG_POBRAN = _z_otoczenia("DANACO_INSTYTUCJE_POBRANIA", ROBOCZE / "pobrania")

# Kod usług — źródło migawki wydania. NALEŻY DO REPOZYTORIUM KODU, poza wskaźnikiem
# ``produkcja`` (pkt 21, 104): gdy ``produkcja`` staje się dowiązaniem na wydanie,
# kod usług nie może leżeć pod nią, bo znika z drzewa repozytorium kodu. Docelowo
# ``kod/usluga``; w okresie przejściowym (przed przeniesieniem, część 7 i scalenie)
# stary ``kod/usluga``. Migracja przenosi go do ``kod/usluga`` bez usuwania
# plików śledzonych (git mv). Bez kodu usług wydanie się nie buduje — usługi trzeba
# dać z czego uruchomić.
_USLUGA_W_KOD = KORZEN / "kod" / "usluga"
KOD_USLUGA = _z_otoczenia(
    "DANACO_INSTYTUCJE_USLUGA",
    _USLUGA_W_KOD if _USLUGA_W_KOD.is_dir() else (KORZEN / "produkcja" / "usluga"))

WYDANIA = _z_otoczenia("DANACO_INSTYTUCJE_WYDANIA", KORZEN / "wydania")
PRZEDSIONEK = _z_otoczenia("DANACO_INSTYTUCJE_PRZEDSIONEK", KORZEN / "przedsionek")
PRODUKCJA = _z_otoczenia("DANACO_INSTYTUCJE_PRODUKCJA", KORZEN / "produkcja")

# Dzienniki biegów leżą POZA wskaźnikiem produkcji: ``produkcja`` jest dowiązaniem
# na nienaruszalne wydanie, więc nie wolno tam pisać. ``dzienniki/`` trzyma cross-biegowy
# ``biegi.jsonl`` oraz — TYLKO PRZEJŚCIOWO — log i list biegu, dopóki bieg nie zbuduje
# wydania. Gdy wydanie powstaje, jego log i list wędrują do ``wydania/<nr>/dziennik/``
# (pkt 104); w ``dzienniki/`` zostają wyłącznie biegi bez wydania (przerwane, „bez zmian”).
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
    """Czy wolno przestawiać produkcję wskaźnikiem (układ wydań), pkt 104.

    Stary układ trzyma bazę w ``produkcja/biezaca/instytucje.db``, a ``produkcja``
    jest zwykłym katalogiem — wtedy ``os.replace`` na nim rzuciłby ``IsADirectoryError``
    już po zatrzymaniu usług, więc podmiana ma odmówić **przed** ich zatrzymaniem.

    * ``produkcja`` jest dowiązaniem            → zmigrowany (przestawiamy dowiązanie);
    * ``produkcja`` nie istnieje jeszcze        → świeży układ wydań, wolno stawiać wskaźnik;
    * ``produkcja`` jest katalogiem wydania     → zmigrowany (ma podkatalog ``baza/``);
    * ``produkcja`` jest zwykłym katalogiem stanu → NIE zmigrowany (stary układ).
    """
    if PRODUKCJA.is_symlink():
        return True
    if not PRODUKCJA.exists():
        return True
    if PRODUKCJA.is_dir():
        return (PRODUKCJA / PODKAT_BAZY).is_dir()
    return False
