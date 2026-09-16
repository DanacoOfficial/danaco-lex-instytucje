"""Normalizacja i skracanie słów polskich na potrzeby indeksu wyszukiwarki.

Każde słowo zapytania jest osobnym kluczem. Słowo sprowadzamy do rdzenia bez
znaków diakrytycznych, żeby „sądy”, „sąd” i „sądowi” trafiały w ten sam wpis.

Klucz indeksu jest tępym narzędziem: skraca rdzeń do stałej długości, więc
„marszałkowska” i „marszałkowski” dają ten sam wpis. Odróżnia je dopiero
dopasowanie dokładne po pełnym słowie, które silnik ocenia osobno i wyżej.
"""

import re
import unicodedata

# Wersja reguł rdzeniowania. Podbij ją przy każdej zmianie `KONCOWKI`,
# `NIETYKALNE` albo `DLUGOSC_KLUCZA` — indeks zbudowany starymi regułami
# przestaje wtedy pasować do silnika. Bez tego znamienia usługa wstawała
# na niedopasowanym indeksie, odpowiadała kodem 200 i po cichu wyszukiwała
# gorzej: najgorszy rodzaj awarii, bo niewidoczny.
WERSJA_REGUL = "1"

DIAKRYTYKI = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
PODZIAL = re.compile(r"[^0-9a-z]+")

KONCOWKI = (
    "ami",
    "ach",
    "iem",
    "om",
    "owi",
    "ow",
    "ie",
    "iu",
    "ia",
    "ich",
    "ym",
    "im",
    "ego",
    "emu",
    "ej",
    "ych",
    "imi",
    "em",
    "u",
    "y",
    "i",
    "a",
    "e",
    "o",
)

NIETYKALNE = {
    "sad",
    "sn",
    "nsa",
    "us",
    "zus",
    "nfz",
    "krus",
    "ue",
    "ipn",
    "nik",
    "gus",
    "nbp",
    "kas",
    "pip",
    "gis",
    "abw",
}


def bez_znakow(tekst):
    tekst = unicodedata.normalize("NFC", tekst or "")
    return tekst.translate(DIAKRYTYKI).lower()


def slowa(tekst):
    return [s for s in PODZIAL.split(bez_znakow(tekst)) if s]


def rdzen(slowo):
    """Obcina jedną polską końcówkę fleksyjną, zostawiając co najmniej trzy znaki."""
    if slowo in NIETYKALNE or len(slowo) <= 3:
        return slowo
    for koncowka in sorted(KONCOWKI, key=len, reverse=True):
        if slowo.endswith(koncowka) and len(slowo) - len(koncowka) >= 3:
            return slowo[: -len(koncowka)]
    return slowo


def rdzenie(tekst):
    return [rdzen(s) for s in slowa(tekst)]


DLUGOSC_KLUCZA = 8
NAJKROTSZY_PRZEDROSTEK = 4


def klucz(slowo, dlugosc=None):
    """Klucz indeksu: rdzeń obcięty do stałej długości, żeby zniósł oboczności."""
    return rdzen(slowo)[: dlugosc or DLUGOSC_KLUCZA]


def klucze(tekst, dlugosc=None):
    return [klucz(s, dlugosc) for s in slowa(tekst)]


def przedrostki(klucz_slowa, najkrotszy=NAJKROTSZY_PRZEDROSTEK):
    """Przedrostki klucza od najdłuższego — wyłącznie dla członów dość długich.

    Poniżej czterech znaków przedrostek przestaje odróżniać słowa: „sr” wchodzi
    w „src” z atrybutów HTML, a „sad” zgarnia wszystkie sądy przy zapytaniu
    „sadek”. Dlatego zakres zaczyna się dopiero od czterech znaków.
    """
    if len(klucz_slowa) <= najkrotszy:
        return []
    return [klucz_slowa[:n] for n in range(len(klucz_slowa) - 1, najkrotszy - 1, -1)]


def zakres(przedrostek):
    """Granice zakresu przedrostkowego dla `klucz >= ? AND klucz < ?`.

    Zwraca `None`, gdy przedrostek jest pusty albo jego ostatni znak nie ma
    następnika — wtedy zakres nie istnieje i trzeba porównać dokładnie.
    """
    if not przedrostek:
        return None
    ostatni = ord(przedrostek[-1])
    if ostatni >= 0x10FFFF:
        return None
    return przedrostek, przedrostek[:-1] + chr(ostatni + 1)
