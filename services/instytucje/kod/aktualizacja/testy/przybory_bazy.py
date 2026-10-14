"""Budowniczy bazy syntetycznej do testów bramki (runda 2).

`porownanie()` uznaje bieg za „bez zmian" tylko wtedy, gdy każda tabela z
`WYMAGANE` ma w bazie bieżącej choć jeden wiersz — inaczej rozstrzyga zmianę już
na samym braku danych. Żeby test warty `bez zmian` mierzył to, co ma mierzyć
(odcisk treści, nie brak tabeli), baza musi nieść komplet tabel z zawartością.
Tabele „bogate" dostają kolumny, których dotyka bieg; reszta — sam klucz.
"""
import shutil
import sqlite3
from pathlib import Path

# Tabele bogate: (definicja kolumn, wiersz startowy jako słownik).
_BOGATE = {
    "karty": (
        "id INTEGER PRIMARY KEY, tree TEXT, rodzaj TEXT, nazwa TEXT, nazwa_norm TEXT,"
        " ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT, wojewodztwo TEXT, powiat TEXT,"
        " gmina TEXT, teryt_siedziby TEXT, teryt_jednostki TEXT, teryt_miejscowosci TEXT,"
        " telefon TEXT, faks TEXT, email TEXT, nip TEXT, regon TEXT",
        {"id": 1, "tree": "wsr_1", "rodzaj": "sad", "nazwa": "Sąd Rejonowy w Białogardzie",
         "nazwa_norm": "sad rejonowy w bialogardzie", "ulica": "Lipowa 1",
         "kod_pocztowy": "78-200", "miejscowosc": "Białogard", "wojewodztwo": "zachodniopomorskie",
         "powiat": "białogardzki", "gmina": "Białogard", "teryt_siedziby": "3201011",
         "teryt_miejscowosci": "0949690", "telefon": "+48 94 311 45 00", "faks": "",
         "email": "sr@bialogard.gov.pl", "nip": "6721234567", "regon": "000321456"}),
    "komorki": (
        "id INTEGER PRIMARY KEY, instytucja_id INTEGER, numer TEXT, nazwa TEXT,"
        " telefon TEXT, faks TEXT, email TEXT",
        {"id": 1, "instytucja_id": 1, "numer": "I", "nazwa": "I Wydział Cywilny",
         "telefon": "+48 94 311 45 10", "faks": "", "email": "cywilny@bialogard.gov.pl"}),
    "wydzialy": (
        "id INTEGER PRIMARY KEY, jednostka_id INTEGER, numer TEXT, nazwa TEXT,"
        " telefon TEXT, faks TEXT, email TEXT",
        {"id": 1, "jednostka_id": 1, "numer": "I", "nazwa": "I Wydział Cywilny",
         "telefon": "+48 94 311 45 11", "faks": "", "email": ""}),
    "osoby": (
        "id INTEGER PRIMARY KEY, instytucja_id INTEGER, nazwisko TEXT, telefon TEXT, email TEXT",
        {"id": 1, "instytucja_id": 1, "nazwisko": "Kowalska", "telefon": "", "email": ""}),
    "osoby_funkcyjne": (
        "id INTEGER PRIMARY KEY, jednostka_id INTEGER, nazwisko TEXT, telefon TEXT, email TEXT",
        {"id": 1, "jednostka_id": 1, "nazwisko": "Nowak", "telefon": "", "email": ""}),
    "jednostki": (
        "id INTEGER PRIMARY KEY, nazwa TEXT, telefon TEXT, nip TEXT, regon TEXT",
        {"id": 1, "nazwa": "Sąd Rejonowy w Białogardzie", "telefon": "+48 94 311 45 00",
         "nip": "6721234567", "regon": "000321456"}),
    "urzedy": (
        "id INTEGER PRIMARY KEY, nazwa TEXT, telefon TEXT, nip TEXT, regon TEXT",
        {"id": 1, "nazwa": "Urząd Skarbowy w Białogardzie", "telefon": "+48 94 311 50 00",
         "nip": "6720000000", "regon": "000111222"}),
    "katalog": ("tree TEXT, rodzaj TEXT, liczba INTEGER",
                {"tree": "wsr_1", "rodzaj": "Sądy rejonowe", "liczba": 1}),
    "karty_katalog": ("karta_id INTEGER, tree TEXT", {"karta_id": 1, "tree": "wsr_1"}),
}

# Tabele „ubogie" — sam klucz `id` i jeden wiersz. Dość, by porownanie() nie
# rozstrzygało zmiany na pustce.
_UBOGIE = (
    "wlasciwosc_miejscowa", "komornicy_dodatkowe", "izby_komornicze",
    "zakres_spraw_jednostki", "slownik_wlasciwosci_rzeczowej", "biegi_aktualizacji",
    "urzedy_wlasciwosc_miejscowa", "urzedy_rachunki", "szukaj", "karty_szukaj",
    "wlasciwosc", "rachunki", "powiazania", "slowa", "slowa_pelne", "skroty",
    "metryka", "sciezki_odwolawcze", "przedrostki_nazw", "podstawy_prawne",
    "terminy_zaskarzenia", "opisy_rodzajow", "jednostki_identyfikatory",
)


def zbuduj_pelna(sciezka: Path) -> Path:
    """Baza z kompletem tabel z `WYMAGANE`, warstwy prawnej i odcisku — po jednym wierszu."""
    pol = sqlite3.connect(sciezka)
    for tabela, (kolumny, wiersz) in _BOGATE.items():
        pol.execute('CREATE TABLE "%s" (%s)' % (tabela, kolumny))
        nazwy = list(wiersz)
        pol.execute('INSERT INTO "%s" (%s) VALUES (%s)'
                    % (tabela, ",".join(nazwy), ",".join("?" * len(nazwy))),
                    [wiersz[n] for n in nazwy])
    for tabela in _UBOGIE:
        pol.execute('CREATE TABLE "%s" (id INTEGER PRIMARY KEY, wartosc TEXT)' % tabela)
        pol.execute('INSERT INTO "%s" (id, wartosc) VALUES (1, ?)' % tabela, (tabela,))
    pol.commit()
    pol.close()
    return sciezka


def kopiuj(zrodlo: Path, cel: Path) -> Path:
    """Wierna kopia bazy (kandydat startuje jako bliźniak bieżącej)."""
    shutil.copy(zrodlo, cel)
    return cel


def wykonaj(sciezka: Path, *polecenia: str) -> None:
    pol = sqlite3.connect(sciezka)
    for p in polecenia:
        pol.execute(p)
    pol.commit()
    pol.close()
