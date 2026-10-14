"""Położenia projektu w jednym miejscu — nikt nie wpisuje ścieżek na sztywno.

Wzorzec Vercela (plan pkt 104): kod i dane osobno, wydania nienaruszalne. Każdy
program bierze ścieżkę stąd, więc przejście na nowy układ jest zmianą tego jednego
pliku, nie ośmiu skryptów.

Baza wędruje przez trzy katalogi i tylko w jedną stronę (układ zadany przez
Operatora 21.09.2026):

    przedsionek/<data>-<nr>/   →   produkcja/   →   wydania/<data>-<nr>/

* **przedsionek** — bazy poddawane weryfikacji, zanim wejdą na produkcję. **Tu
  i tylko tu składa swoją bazę bieg aktualizacji.** Bieg nie zagląda do
  ``wydania/`` w ogóle;
* **produkcja** — zawsze najnowsza baza, ta serwowana. To sam katalog wydania,
  nie dowiązanie: ``produkcja/baza/instytucje.db``, ``produkcja/kod/``,
  ``produkcja/podglad/``, ``produkcja/MANIFEST.json``, ``produkcja/dziennik/``;
* **wydania** — bazy, które **były na produkcji i zostały zastąpione**. W chwili
  podmiany dotychczasowa produkcja wypychana jest tutaj, żeby dało się na nią
  cofnąć. Trzymamy trzy ostatnie zastąpione bazy; ze starszych zostaje sam
  manifest i dziennik (pkt 33).

Przejście między katalogami jest przeniesieniem katalogu (``os.rename`` w obrębie
jednego systemu plików), nie kopiowaniem — baza nigdy nie istnieje w dwóch
miejscach naraz i nie ma wątpliwości, gdzie jest.

Nazwy wywołane w kontrakcie K4:

* ``KORZEN``          — katalog projektu;
* ``KATALOG_DANYCH``  — repozytorium danych ``dane/`` (zmienna
  ``DANACO_INSTYTUCJE_DANE`` przestawia je na czas testu albo drugiego serwera);
* ``KATALOG_POBRAN``  — pobrania surowe ``dane/pobrania``; dopóki nie istnieją,
  materiał roboczy biegu, nietrzymany na stałe (decyzja Operatora 19.09.2026);
* ``ZRODLO_PRAWDY``   — ``dane/zrodlo-prawdy`` (część 4);
* ``KATALOG_KANDYDATA`` — warstwa robocza, wyłącznie materiał przejściowy biegu
  i złożenia: pobrania surowe, wyliczone podmiany, złożona baza przed wydaniem,
  piaskownica bramki, raporty wydajności. Nic stąd nie jest wytworem — gotowe
  wydanie idzie do ``przedsionek/``. Zastępuje zniesiony ``wytwor/`` (pkt 104);
* ``PRZEDSIONEK``     — ``przedsionek/`` z katalogami ``<data>-<nr>``: kandydaci
  w weryfikacji; jedyne miejsce, do którego pisze bieg aktualizacji (pkt 83);
* ``PRODUKCJA``       — ``produkcja/``: katalog wydania bieżącego, to z niego
  czytają usługi;
* ``WYDANIA``         — ``wydania/`` z katalogami ``<data>-<nr>``: wydania
  zastąpione na produkcji, droga cofnięcia (pkt 30, 104).

Katalog wydania ma zawsze to samo wnętrze — ``kod/``, ``baza/instytucje.db``,
``podglad/``, ``MANIFEST.json`` i ``dziennik/`` — niezależnie od tego, w którym
z trzech katalogów akurat leży.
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

# Warstwa robocza biegu i złożenia — następca `wytwor/`. Leży tu wyłącznie materiał
# przejściowy: `pobrania/` (surowe pliki źródeł), `podmiany-<bieg>/` (wyliczone
# zmiany i zestaw), `kandydat-<bieg>/` (baza biegu), `baza/` (pełne złożenie przed
# wdrożeniem), `raporty/`, `szukaj/`, piaskownice bramki. Każda z tych rzeczy ginie
# po zbudowaniu wydania; sprzątanie trzyma trzy ostatnie do wglądu. Nic stąd nie
# jest serwowane ani nie jest wytworem — wytworem jest wydanie w `przedsionek/`.
KATALOG_KANDYDATA = _z_otoczenia("DANACO_INSTYTUCJE_KANDYDAT", KORZEN / "kandydat")

# Pobrania surowe — wyłącznie materiał roboczy biegu (Operator 19.09.2026): po
# przerobieniu na zestaw zmian nie trafiają do repozytorium danych, bo źródłem
# bazy jest wyłącznie zrodlo-prawdy/*.jsonl; dowód (cytat, adres) zostaje w zestawie.
KATALOG_POBRAN = _z_otoczenia("DANACO_INSTYTUCJE_POBRANIA", KATALOG_KANDYDATA / "pobrania")

# Kod usług — źródło migawki wydania. NALEŻY DO REPOZYTORIUM KODU, poza katalogiem
# ``produkcja`` (pkt 21, 104): gdy ``produkcja`` staje się katalogiem wydania,
# kod usług nie może leżeć pod nią, bo znika z drzewa repozytorium kodu. Docelowo
# ``kod/usluga``; w okresie przejściowym (przed przeniesieniem, część 7 i scalenie)
# stary ``kod/usluga``. Migracja przenosi go do ``kod/usluga`` bez usuwania
# plików śledzonych (git mv). Bez kodu usług wydanie się nie buduje — usługi trzeba
# dać z czego uruchomić.
_USLUGA_W_KOD = KORZEN / "kod" / "usluga"
KOD_USLUGA = _z_otoczenia(
    "DANACO_INSTYTUCJE_USLUGA",
    _USLUGA_W_KOD if _USLUGA_W_KOD.is_dir() else (KORZEN / "produkcja" / "usluga"))

# Trzy przystanki bazy. PRZEDSIONEK i WYDANIA to katalogi zbierające katalogi
# wydań `<data>-<nr>`; PRODUKCJA to POJEDYNCZY katalog wydania — nie zbiornik
# i nie dowiązanie. Bieg aktualizacji pisze wyłącznie do PRZEDSIONEK.
PRZEDSIONEK = _z_otoczenia("DANACO_INSTYTUCJE_PRZEDSIONEK", KORZEN / "przedsionek")
PRODUKCJA = _z_otoczenia("DANACO_INSTYTUCJE_PRODUKCJA", KORZEN / "produkcja")
WYDANIA = _z_otoczenia("DANACO_INSTYTUCJE_WYDANIA", KORZEN / "wydania")

# Ile zastąpionych wydań trzyma w `wydania/` swoją ciężką bazę gotową do cofnięcia.
# Ze starszych zostaje manifest i dziennik — na zawsze (pkt 33, 99).
ZACHOWANYCH_ZASTAPIONYCH = 3

# Dzienniki biegów leżą POZA katalogiem produkcji: ``produkcja`` jest katalogiem
# nienaruszalnego wydania, więc nie wolno tam pisać. ``dzienniki/`` trzyma cross-biegowy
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


def baza_produkcji() -> Path:
    """Baza serwowana: ``produkcja/baza/instytucje.db``. Stała ścieżka, bez wyjątków.

    Przy podmianie katalog wydania wjeżdża pod nazwę ``produkcja`` przeniesieniem,
    więc ścieżka bazy nigdy się nie zmienia i żadna usługa nie potrzebuje wiedzieć,
    które wydanie akurat serwuje.
    """
    return baza_wydania(PRODUKCJA)


# Nazwa dawna, zanim `produkcja` przestała być dowiązaniem — trzymana, żeby nie
# przepisywać wołających jednym ruchem; znaczy dokładnie to samo co `baza_produkcji`.
def baza_przez_wskaznik(wskaznik: Path = PRODUKCJA) -> Path:
    return baza_wydania(wskaznik)


def uklad_zmigrowany() -> bool:
    """Czy ``produkcja/`` jest już katalogiem wydania (pkt 104).

    Podmiana wjeżdża na ``produkcja`` przeniesieniem katalogu, więc to, co tam
    zastanie, musi dać się wypchnąć do ``wydania/`` w całości. Stary układ trzyma
    pod ``produkcja/`` stan maszyny (``biezaca/``, ``usluga/``, ``aktualizacje/``) —
    nie wydanie; podmiana ma wtedy odmówić **przed** zatrzymaniem usług.

    * ``produkcja`` nie istnieje                  → świeży układ, wolno wstawiać;
    * ``produkcja`` jest katalogiem wydania       → zmigrowany (ma ``MANIFEST.json``);
    * ``produkcja`` jest dowiązaniem              → układ poprzedni (wskaźnikowy);
    * ``produkcja`` jest zwykłym katalogiem stanu → NIE zmigrowany (układ najstarszy).
    """
    if PRODUKCJA.is_symlink():
        return False
    if not PRODUKCJA.exists():
        return True
    if PRODUKCJA.is_dir():
        return manifest_wydania(PRODUKCJA).exists()
    return False
