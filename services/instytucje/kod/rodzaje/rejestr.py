"""Rejestr rodzajów: atrybuty każdego rodzaju instytucji w jednym miejscu.

Trzy odwzorowania po rodzaju:

* `GRUPA` — rodzaj → grupa katalogowa, dla rodzajów spoza pierwotnego drzewa,
  które inaczej zostają w gałęzi zbiorczej (dawne `korekty/taksonomia.py`);
* `TYP_KPP` — rodzaj → typ podmiotu w Katalogu Podmiotów Publicznych, klucz
  dopasowania kart do wykazu przy uzupełnianiu NIP i REGON (dawne
  `korekty/identyfikatory.py`);
* mapa rodzajów zastanych → kod gałęzi drzewa i nazwa, wczytywana z pliku
  konfiguracyjnego `scalanie/mapa_rodzajow.json` (plik zostaje przy kodzie —
  to konfiguracja, nie dane instytucji).

Kod czytający rodzaje bierze je stąd, nie z własnej kopii. Nowy rodzaj albo
zmianę grupy wpisuje się raz, tutaj.
"""

import json
import os

# Gałąź zbiorcza drzewa katalogowego — rodzaje bez przypisanej grupy tu trafiają.
WOREK = "Instytucje spoza drzewa katalogowego"

# rodzaj karty → grupa katalogowa. Przypisanie jawne, po rodzaju, nie ze słów
# w nazwie: „Inspektorat Weterynarii" i „Inspektorat Transportu Drogowego"
# dzielą słowo, a należą do dwóch dziedzin.
GRUPA = {
    # Wymiar sprawiedliwości i zawody prawnicze
    "Kancelarie notarialne": "Sądy i komornicy",
    "Zespoły kuratorskiej służby sądowej": "Sądy i komornicy",
    "Opiniodawcze zespoły sądowych specjalistów": "Sądy i komornicy",
    "Zakłady poprawcze i schroniska dla nieletnich": "Sądy i komornicy",
    "Prokuratury — jednostki pozostałe": "Prokuratury",

    # Samorząd i administracja terenowa
    "Urzędy stanu cywilnego": "Administracja",
    "Straże gminne i miejskie": "Administracja",
    "Kuratoria oświaty": "Administracja",
    "Archiwa państwowe": "Administracja",
    "Wojewódzkie urzędy ochrony zabytków": "Administracja",
    "Inspekcja geodezyjna i kartograficzna": "Administracja",
    "Urzędy miar": "Administracja",

    # Pomoc społeczna
    "Ośrodki pomocy społecznej": "Pomoc społeczna",
    "Centra usług społecznych": "Pomoc społeczna",
    "Domy pomocy społecznej": "Pomoc społeczna",
    "Placówki opiekuńczo-wychowawcze": "Pomoc społeczna",
    "Środowiskowe domy samopomocy": "Pomoc społeczna",
    "Ośrodki interwencji kryzysowej": "Pomoc społeczna",
    "Ośrodki adopcyjne": "Pomoc społeczna",

    # Służby, inspekcje i straże
    "Jednostki Policji — komendy powiatowe i komisariaty": "Służby mundurowe",
    "Komendy Państwowej Straży Pożarnej": "Służby mundurowe",
    "Jednostki Straży Granicznej": "Służby mundurowe",
    "Jednostki ABW": "Służby mundurowe",

    # Nadzór budowlany, sanitarny, weterynaryjny, środowiskowy
    "Powiatowe inspektoraty nadzoru budowlanego": "Inspekcje i nadzór",
    "Powiatowe stacje sanitarno-epidemiologiczne": "Inspekcje i nadzór",
    "Inspektoraty weterynarii": "Inspekcje i nadzór",
    "Inspektoraty ochrony roślin i nasiennictwa": "Inspekcje i nadzór",
    "Inspektoraty ochrony środowiska": "Inspekcje i nadzór",
    "Inspekcja Handlowa": "Inspekcje i nadzór",
    "Inspektoraty jakości handlowej artykułów rolno-spożywczych": "Inspekcje i nadzór",
    "Inspektoraty transportu drogowego": "Inspekcje i nadzór",
    "Urzędy górnicze": "Inspekcje i nadzór",

    # Środowisko, lasy i gospodarka wodna
    "Jednostki Wód Polskich": "Środowisko i gospodarka przestrzenna",
    "Regionalne dyrekcje ochrony środowiska": "Środowisko i gospodarka przestrzenna",
    "Nadleśnictwa": "Środowisko i gospodarka przestrzenna",
    "Parki narodowe": "Środowisko i gospodarka przestrzenna",
    "Parki krajobrazowe": "Środowisko i gospodarka przestrzenna",
    "Państwowa Straż Rybacka": "Środowisko i gospodarka przestrzenna",

    # Rolnictwo i rynki rolne
    "Placówki ARiMR": "Rolnictwo i rynki rolne",
    "Oddziały KOWR": "Rolnictwo i rynki rolne",

    # Transport i drogi
    "Zarządy dróg powiatowych": "Transport i drogi",
    "Zarządy dróg wojewódzkich": "Transport i drogi",
    "Oddziały GDDKiA": "Transport i drogi",
    "Wojewódzkie ośrodki ruchu drogowego": "Transport i drogi",

    # Kultura
    "Muzea wpisane do Państwowego Rejestru Muzeów": "Kultura",
    "Państwowe instytucje kultury": "Kultura",

    # Administracja skarbowa
    "Oddziały celne": "Krajowa administracja skarbowa",
    "Krajowa Informacja Skarbowa": "Krajowa administracja skarbowa",
    "Krajowa administracja skarbowa — jednostki pozostałe": "Krajowa administracja skarbowa",

    # Nauka i szkolnictwo wyższe
    "Uczelnie publiczne": "Nauka i szkolnictwo wyższe",
    "Instytuty Polskiej Akademii Nauk": "Nauka i szkolnictwo wyższe",
    "Instytuty badawcze": "Nauka i szkolnictwo wyższe",
    "Okręgowe komisje egzaminacyjne": "Nauka i szkolnictwo wyższe",

    # Samorządy zawodowe spoza zawodów prawniczych
    "Okręgowe izby lekarskie": "Samorządy zawodowe",
    "Okręgowe izby pielęgniarek i położnych": "Samorządy zawodowe",
    "Okręgowe izby aptekarskie": "Samorządy zawodowe",
    "Okręgowe izby lekarsko-weterynaryjne": "Samorządy zawodowe",
    "Okręgowe izby architektów": "Samorządy zawodowe",
    "Okręgowe izby inżynierów budownictwa": "Samorządy zawodowe",
}

# rodzaj karty → typ podmiotu w Katalogu Podmiotów Publicznych. Tylko rodzaje,
# dla których wykaz niesie NIP i REGON pod jednoznacznym typem.
TYP_KPP = {
    "Urzędy gmin": "urzędy miast i gmin",
    "Urzędy miast na prawach powiatu": "urzędy miast i gmin",
    "Urzędy miast": "urzędy miast i gmin",
    "Ośrodki pomocy społecznej": "ośrodki pomocy społecznej",
    "Domy pomocy społecznej": "domy pomocy społecznej",
    "Placówki opiekuńczo-wychowawcze": "placówki opiekuńczo-wychowawcze",
    "Środowiskowe domy samopomocy": "ośrodki wsparcia",
    "Straże gminne i miejskie": "straże gminne i miejskie",
}

_KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_PLIK_MAPY = os.path.join(_KORZEN, "kod", "scalanie", "mapa_rodzajow.json")

_mapa_zastanych = None


def mapa_zastanych():
    """Mapa rodzajów zastanych → {tree, nazwa} z pliku konfiguracyjnego.

    Wczytywana raz i pamiętana. Zwraca sam podsłownik `rodzaje`; kod gałęzi
    i nazwę zastanego rodzaju czyta się przez `tree()` i `nazwa_zastanego()`.
    """
    global _mapa_zastanych
    if _mapa_zastanych is None:
        with open(_PLIK_MAPY, encoding="utf-8") as plik:
            _mapa_zastanych = json.load(plik).get("rodzaje", {})
    return _mapa_zastanych


def grupa(rodzaj, domyslna=WOREK):
    """Grupa katalogowa rodzaju; dla rodzaju bez przypisania — gałąź zbiorcza."""
    return GRUPA.get(rodzaj, domyslna)


def typ_kpp(rodzaj):
    """Typ rodzaju w Katalogu Podmiotów Publicznych albo None."""
    return TYP_KPP.get(rodzaj)


def tree(rodzaj_zastany):
    """Kod gałęzi drzewa dla rodzaju zastanego; pusty, gdy spoza drzewa."""
    return mapa_zastanych().get(rodzaj_zastany, {}).get("tree", "")


def nazwa_zastanego(rodzaj_zastany):
    """Nazwa wyświetlana rodzaju zastanego albo None."""
    wpis = mapa_zastanych().get(rodzaj_zastany)
    return wpis.get("nazwa") if wpis else None
