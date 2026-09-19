"""Układ źródła prawdy: podział tabel i odwzorowanie drzewa katalogowego.

Źródło prawdy trzyma dane merytoryczne raz, w postaci wierszowej ułożonej
wedle drzewa katalogowego (jedna instytucja jeden wiersz z wydziałami, osobami,
właściwością, drogą odwoławczą, rachunkami i podstawami prawnymi). Warstwa
zastana tej samej instytucji (wiersz `urzedy`/`jednostki`/`izby_komornicze`
z jej wydziałami, osobami funkcyjnymi i właściwością) leży w tym samym wierszu
źródła — 8772 i 8773 czytają dane z jednego wiersza (WYMAGANIA-STALE.md 2.2,
pkt 90). Tabele indeksu i wyszukiwarki nie są przechowywane — potok odtwarza je
regułami przy budowie bazy (pkt 89). Dzięki temu przebudowa ze źródła daje
dzisiejszy stan danych, a nie cofnięcie zasobu w czasie (WYMAGANIA-STALE.md 2.1).
"""

import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "szukaj"))
from normalizacja import bez_znakow  # noqa: E402

# Tabele odtwarzane regułami — nie trafiają do źródła prawdy jako dane (pkt 89).
# Indeks słowny, oba indeksy pełnotekstowe (nad kartami `karty_szukaj` i nad
# warstwą zastaną `szukaj`), przedrostki podpowiedzi i statystyki planisty
# powstają jednym przebiegiem potoku przy budowie bazy.
ODTWARZANE = frozenset({
    "slowa", "slowa_pelne", "przedrostki_nazw",
    "karty_szukaj", "karty_szukaj_config", "karty_szukaj_data",
    "karty_szukaj_docsize", "karty_szukaj_idx",
    "szukaj", "szukaj_config", "szukaj_content",
    "szukaj_data", "szukaj_docsize", "szukaj_idx",
    "sqlite_stat1",
})

# Tabela kart i jej dzieci — zapisywane w wierszu instytucji, kluczem jest karta.
# Droga odwoławcza (`sciezki_odwolawcze`) jest dzieckiem karty jak każda inna —
# leży w wierszu instytucji, nie w osobnej tabeli (pkt 89).
KARTA = "karty"
DZIECI_KARTY = (
    ("komorki", "instytucja_id"),
    ("osoby", "instytucja_id"),
    ("wlasciwosc", "instytucja_id"),
    ("rachunki", "instytucja_id"),
    ("powiazania", "instytucja_id"),
    ("podstawy_prawne", "instytucja_id"),
    ("sciezki_odwolawcze", "instytucja_id"),
)
# Przynależność katalogowa — trzymana przy karcie, odbudowuje odesłania gałęzi.
KATALOG_KARTY = ("karty_katalog", "karta_id")

# Tabela katalogu (drzewo grup i gałęzi) — zapisywana osobno w katalog.json.
KATALOG = "katalog"

# Warstwa zastana (czytana przez 8772). Korzeń wiąże się z kartą 1:1 przez
# `karty.tabela_zastana`/`karty.id_zastany`; jego dzieci wiszą na kluczu obcym.
# Wiersz zastany leży w wierszu instytucji, a budowa odtwarza z niego płaskie
# tabele 8772 — z polami kontaktowymi wziętymi z karty (POLA_UJEDNOLICONE),
# żeby dane tej samej instytucji były w obu warstwach identyczne (2.2).
ZASTANA_KORZENIE = ("urzedy", "jednostki", "izby_komornicze")
ZASTANA_KLUCZ = "id"
ZASTANA_DZIECI = {
    "urzedy": (
        ("urzedy_rachunki", "urzad_id"),
        ("urzedy_wlasciwosc_miejscowa", "urzad_id"),
    ),
    "jednostki": (
        ("wydzialy", "jednostka_id"),
        ("jednostki_identyfikatory", "jednostka_id"),
        ("zakres_spraw_jednostki", "jednostka_id"),
        ("komornicy_dodatkowe", "jednostka_id"),
        ("wlasciwosc_miejscowa", "jednostka_id"),
    ),
    "izby_komornicze": (),
}
# Osoby funkcyjne należą do wszystkich trzech korzeni — rozstrzyga je kolumna
# `tabela` obok klucza `jednostka_id`.
ZASTANA_OSOBY = "osoby_funkcyjne"
ZASTANA_OSOBY_TABELA = "tabela"
ZASTANA_OSOBY_KLUCZ = "jednostka_id"

# Płaskie tabele warstwy zastanej — nie przechowywane osobno w `_tabele/`,
# odtwarzane z wierszy instytucji i z wierszy bez karty (`zastana_bez_karty`).
ZASTANA_TABELE = frozenset(
    set(ZASTANA_KORZENIE)
    | {t for dzieci in ZASTANA_DZIECI.values() for t, _ in dzieci}
    | {ZASTANA_OSOBY}
)

# Pola kontaktowe ujednolicane z kartą przy budowie płaskiej tabeli zastanej.
# Adresu (ulica/nr_domu — inny podział) i `www` (inny zapis) nie ujednolicamy,
# żeby nie zgadywać treści; te pola zostają takie, jak zapisano w wierszu.
POLA_UJEDNOLICONE = ("telefon", "faks", "email", "epuap", "nip", "regon")

# Plik z wierszami warstwy zastanej bez karty (np. 19 urzędów bez odpowiednika
# w katalogu i sieroty kluczy obcych) — przechowywane, nie kasowane (1.1).
ZASTANA_BEZ_KARTY = "zastana_bez_karty"

# Właściwość rozdzielona na miejscową (`wlasciwosc`) i rzeczową
# (`wlasciwosc_rzeczowa`) — rodzaj obszaru „zakres spraw" znaczy rzeczową (pkt 14).
RODZAJ_RZECZOWA = "zakres spraw"
WLASCIWOSC_RZECZOWA = "wlasciwosc_rzeczowa"

_MAPA_L = str.maketrans("łŁ", "lL")
_TABLICA_JSON = re.compile(r"\s*(\[.*\])\s*$", re.S)


def rozdziel_zakres(zakres):
    """Rozdziela doklejoną tablicę JSON od treści opisowej pola `zakres` (pkt 13).

    Zwraca `(opis, dane)`, gdzie `dane` to lista rodzajów spraw wydobyta z
    tablicy JSON na końcu treści, a `opis` — treść bez tej tablicy. Bez utraty
    treści: gdy tablicy nie ma, `dane` jest puste, a `opis` równy wejściu.
    """
    tekst = zakres or ""
    dopasowanie = _TABLICA_JSON.search(tekst)
    if not dopasowanie:
        return tekst, None
    surowe = dopasowanie.group(1)
    try:
        dane = json.loads(surowe)
    except (ValueError, TypeError):
        return tekst, None
    if not isinstance(dane, list):
        return tekst, None
    # Zapamiętujemy surową tablicę JSON (a nie ponowną serializację), żeby złożenie
    # `opis + " " + dane` odtwarzało pierwotną treść co do znaku (bez utraty treści).
    opis = tekst[: dopasowanie.start(1)].rstrip()
    return opis, surowe


def postac_indeksu(wartosc):
    """Postać pola dla indeksu `szukaj`: bez znaków diakrytycznych, małą literą.

    Odpowiada tokenizatorowi FTS `remove_diacritics 2` (pełny Unicode) uzupełnionemu
    o polskie „ł", które nie ma rozkładu łączącego. Tą samą regułą warstwa zastana
    była zindeksowana w produkcji — odtworzenie daje ten sam wpis co do bajtu.
    """
    tekst = (wartosc or "").translate(_MAPA_L)
    tekst = unicodedata.normalize("NFKD", tekst)
    tekst = "".join(znak for znak in tekst if not unicodedata.combining(znak))
    return tekst.lower()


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
