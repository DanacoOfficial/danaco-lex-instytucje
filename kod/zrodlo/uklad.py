"""Układ źródła prawdy: podział tabel i odwzorowanie drzewa katalogowego.

Źródło prawdy trzyma dane merytoryczne raz, w postaci wierszowej ułożonej
wedle drzewa katalogowego (jedna instytucja jeden wiersz z wydziałami, osobami,
właściwością, drogą odwoławczą, rachunkami i podstawami prawnymi). Tabele
indeksu i wyszukiwarki nie są przechowywane — potok odtwarza je regułami przy
budowie bazy. Dzięki temu przebudowa ze źródła daje dzisiejszy stan danych,
a nie cofnięcie zasobu w czasie (WYMAGANIA-STALE.md 2.1).
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "szukaj"))
from normalizacja import bez_znakow  # noqa: E402

# Tabele odtwarzane regułami z tabeli `karty` — nie trafiają do źródła prawdy.
# Indeks słowny, indeks pełnotekstowy nad kartami, przedrostki podpowiedzi
# i statystyki planisty powstają jednym przebiegiem potoku (scal_bazy.zindeksuj,
# zbuduj_przedrostki, ANALYZE).
ODTWARZANE = frozenset({
    "slowa", "slowa_pelne", "przedrostki_nazw",
    "karty_szukaj", "karty_szukaj_config", "karty_szukaj_data",
    "karty_szukaj_docsize", "karty_szukaj_idx",
    "sqlite_stat1",
})

# Tabela kart i jej dzieci — zapisywane w wierszu instytucji, kluczem jest karta.
KARTA = "karty"
DZIECI_KARTY = (
    ("komorki", "instytucja_id"),
    ("osoby", "instytucja_id"),
    ("wlasciwosc", "instytucja_id"),
    ("rachunki", "instytucja_id"),
    ("powiazania", "instytucja_id"),
    ("podstawy_prawne", "instytucja_id"),
)
# Przynależność katalogowa — trzymana przy karcie, odbudowuje odesłania gałęzi.
KATALOG_KARTY = ("karty_katalog", "karta_id")

# Tabela katalogu (drzewo grup i gałęzi) — zapisywana osobno w katalog.json.
KATALOG = "katalog"


def czy_odtwarzana(nazwa):
    return nazwa in ODTWARZANE


def _slug(wartosc):
    """Nazwa katalogu bez polskich znaków i spacji, jednoznaczna dla ścieżki."""
    tekst = bez_znakow(wartosc or "").lower()
    tekst = re.sub(r"[^a-z0-9]+", "-", tekst).strip("-")
    return tekst or "bez-nazwy"


def sciezka_galezi(tree, grupa, podgrupa, rodzaj, zajete=None):
    """Ścieżka katalogu gałęzi: grupa/[podgrupa/]rodzaj, bez kolizji.

    Nazwy biorą się z grupy, podgrupy i rodzaju sprowadzonych do postaci bez
    polskich znaków i spacji. Gdy dwie gałęzie dają tę samą ścieżkę, do liścia
    dokładany jest kod gałęzi (`tree`), żeby wypis pozostał odwracalny.
    """
    czlony = [_slug(grupa)]
    if podgrupa:
        czlony.append(_slug(podgrupa))
    czlony.append(_slug(rodzaj))
    sciezka = "/".join(czlony)
    if zajete is not None and sciezka in zajete and zajete[sciezka] != tree:
        sciezka = sciezka + "__" + _slug(tree)
    if zajete is not None:
        zajete[sciezka] = tree
    return sciezka
