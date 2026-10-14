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
# Fold oboczności nosowej ą/ę: w odmianie polskiej „urząd" przechodzi w
# „urzędu", a po zdjęciu znaków diakrytycznych zostaje z tego para „urzad"/
# „urzedu" — inny rdzeń, więc okno gubiło dopełniacz (pkt 40, 43). Tu obie
# nosówki sprowadzamy do jednej litery, żeby rdzeń był wspólny. Fold działa
# wyłącznie w warstwie dopasowania nazwy (indeks nazwy i klucz zapytania);
# `bez_znakow` zostaje bez zmian, bo po nim równamy się do kolumn `*_norm`
# w bazie (ą→a, ę→e) i do filtrów obszaru.
OBOCZNA = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acalnoszzACALNOSZZ")
PODZIAL = re.compile(r"[^0-9a-z]+")
PODZIAL_SUROWY = re.compile(r"[^0-9a-ząćęłńóśźż]+")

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


def bez_znakow_oboczny(tekst):
    """Jak `bez_znakow`, lecz ę i ą sprowadzone do jednej litery (fold nosówek).

    Używane wyłącznie w dopasowaniu nazwy: „urzędu" i „urząd" dają wspólny
    rdzeń „urzad", więc okno trafia w odmianę z obocznością ą/ę.
    """
    tekst = unicodedata.normalize("NFC", tekst or "")
    return tekst.translate(OBOCZNA).lower()


def slowa(tekst):
    return [s for s in PODZIAL.split(bez_znakow(tekst)) if s]


def slowa_oboczne(tekst):
    """Słowa z foldem nosówek — w tej samej kolejności co `slowa`."""
    return [s for s in PODZIAL.split(bez_znakow_oboczny(tekst)) if s]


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


def klucz_oboczny(slowo_ob, dlugosc=None):
    """Klucz indeksu z rdzenia słowa już sprowadzonego foldem nosówek.

    `slowo_ob` jest wynikiem `bez_znakow_oboczny` (albo elementem
    `slowa_oboczne`). Poza foldem nosówek zdejmujemy jeszcze resztkę „i"/„y"
    po spółgłosce, którą zostawia przymiotnik miękkotematowy: „miejskiej"
    daje rdzeń „miejski", a „miejska" — „miejsk"; bez tego okno gubiło
    „Komendę Miejską". Ta warstwa jest niezależna od `klucz`/`KONCOWKI`
    i `wersja_regul`, więc nie wymaga przebudowy indeksu bazy — indeks nazwy
    jest liczony w usłudze i po obu stronach używa tej samej reguły.
    """
    r = rdzen(slowo_ob)
    if len(r) >= 5 and r[-1] in "iy" and r[-2] not in "aeiouy":
        r = r[:-1]
    return r[: dlugosc or DLUGOSC_KLUCZA]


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
