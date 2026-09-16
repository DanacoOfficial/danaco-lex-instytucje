"""Normalizacja i skracanie słów polskich na potrzeby indeksu wyszukiwarki.

Każde słowo zapytania jest osobnym kluczem. Słowo sprowadzamy do rdzenia bez
znaków diakrytycznych, żeby „sądy”, „sąd” i „sądowi” trafiały w ten sam wpis.
"""

import re
import unicodedata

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
    "ami",
    "em",
    "u",
    "y",
    "i",
    "a",
    "e",
    "o",
    "ę",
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


DLUGOSC_KLUCZA = 6


def klucz(slowo):
    """Klucz indeksu: rdzeń obcięty do stałej długości, żeby zniosł oboczności."""
    return rdzen(slowo)[:DLUGOSC_KLUCZA]


def klucze(tekst):
    return [klucz(s) for s in slowa(tekst)]


def przedrostki(klucz_slowa, najkrotszy=3):
    """Przedrostki klucza — indeks dopuszcza dopasowanie krótszego rdzenia."""
    return [klucz_slowa[:n] for n in range(najkrotszy, len(klucz_slowa))]
