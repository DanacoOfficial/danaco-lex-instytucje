"""Dopisuje do bazy nadleśnictwa, parki narodowe i krajobrazowe oraz Państwową Straż Rybacką.

Baza miała siedemnaście regionalnych dyrekcji Lasów Państwowych i ani jednego
nadleśnictwa, a to nadleśniczy jest organem w sprawie wyłączenia gruntu
z produkcji leśnej, w sprawie szkody łowieckiej i przy służebności przesyłu na
gruncie Skarbu Państwa — hierarchia urywała się nad jednostką, z którą strona
ma do czynienia. Nadleśnictwa wiążemy z dyrekcją regionalną po nazwie, bo
zlecenie podaje nazwę, nie numer; parki narodowe z ministrem właściwym do
spraw środowiska, komendy rybackie z wojewodą.

Zasięg terytorialny nadleśnictwa nie pokrywa się z podziałem gminnym, więc
trafia do tablicy `wlasciwosc` jako opis słowny, bez kodu TERYT.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "szukaj"))

from normalizacja import bez_znakow as n  # noqa: E402

from . import wspolne  # noqa: E402

GRUPA = "Administracja"

# Gałęzie idą za układem, który baza już ma: nadleśnictwo pod Lasami
# Państwowymi, obok dyrekcji regionalnych, reszta pod ochroną przyrody.
GALEZIE = [
    ("lasy_nadlesnictwa", "Lasy Państwowe", "Nadleśnictwa"),
    ("lasy_parki_narodowe", "Ochrona przyrody", "Parki narodowe"),
    ("lasy_parki_krajobrazowe", "Ochrona przyrody", "Parki krajobrazowe"),
    ("lasy_straz_rybacka", "Ochrona przyrody", "Państwowa Straż Rybacka"),
]

WEDLE_RODZAJU = {rodzaj: (tree, podgrupa) for tree, podgrupa, rodzaj in GALEZIE}

ZRODLO_GALEZI = "Katalog Podmiotów Publicznych, strony jednostek Lasów Państwowych"

KOLUMNY = [
    "id", "tree", "nazwa", "nazwa_glowna", "nazwa_norm", "grupa", "podgrupa", "rodzaj",
    "ulica", "kod_pocztowy", "miejscowosc", "miejscowosc_norm", "wojewodztwo", "powiat",
    "gmina", "teryt_siedziby", "telefon", "email", "www", "epuap", "edoreczenia",
    "nip", "regon", "jednostka_nadrzedna_id", "zrodla", "kind",
]

POLA_PROSTE = (
    "ulica", "kod_pocztowy", "miejscowosc", "wojewodztwo", "powiat", "gmina",
    "teryt_siedziby", "telefon", "email", "www", "epuap", "edoreczenia", "nip", "regon",
)


def _zaloz_galezie(baza):
    """Gałęzie zakładamy raz; powtórne uruchomienie zostawia je nietknięte."""
    znane = {wiersz[0] for wiersz in baza.execute("SELECT tree FROM katalog")}
    kolejnosc = baza.execute("SELECT COALESCE(MAX(kolejnosc), 0) FROM katalog").fetchone()[0]
    for tree, podgrupa, rodzaj in GALEZIE:
        if tree in znane:
            continue
        kolejnosc += 1
        baza.execute(
            "INSERT INTO katalog VALUES (?,?,?,?,?,0,?)",
            (tree, GRUPA, podgrupa, rodzaj, kolejnosc, ZRODLO_GALEZI),
        )


def _dopisz_karte(baza, numer, rekord, tree, podgrupa, rodzaj):
    wartosci = {
        "id": numer,
        "tree": tree,
        "nazwa": rekord["nazwa"],
        "nazwa_glowna": rekord["nazwa"],
        "nazwa_norm": n(rekord["nazwa"]),
        "grupa": GRUPA,
        "podgrupa": podgrupa,
        "rodzaj": rodzaj,
        "miejscowosc_norm": n(rekord.get("miejscowosc") or ""),
        "jednostka_nadrzedna_id": None,
        "zrodla": rekord.get("zrodlo") or "",
        "kind": "lasy_przyroda",
    }
    for pole in POLA_PROSTE:
        wartosci[pole] = rekord.get(pole) or ""
    baza.execute(
        "INSERT INTO karty (%s) VALUES (%s)" % (",".join(KOLUMNY), ",".join("?" * len(KOLUMNY))),
        [wartosci[kolumna] for kolumna in KOLUMNY],
    )
    baza.execute(
        "INSERT INTO karty_katalog (karta_id, tree, glowna) VALUES (?,?,1)", (numer, tree)
    )
    baza.execute(
        "INSERT INTO karty_szukaj(rowid, nazwa, miejscowosc, rodzaj, osoby, tresc)"
        " VALUES (?,?,?,?,?,?)",
        (numer, wartosci["nazwa"], wartosci["miejscowosc"], rodzaj, "",
         " ".join(filter(None, (wartosci["ulica"], wartosci["telefon"], wartosci["email"])))),
    )
    obszar = rekord.get("obszar") or ""
    if obszar:
        # Zasięg nadleśnictwa opisuje gminy i powiaty, ale nie pokrywa się
        # z żadną z tych jednostek, więc zostaje bez kodu terytorialnego.
        baza.execute(
            "INSERT INTO wlasciwosc VALUES (?,?,?,?,?)",
            (numer, obszar, "zasięg terytorialny jednostki", "", rodzaj),
        )
    return wartosci


def wczytaj(baza, sciezka_jsonl):
    """Dopisuje karty leśne i przyrodnicze; powtórne uruchomienie nic nie powiela."""
    _zaloz_galezie(baza)
    nadrzedne = {}
    numer = baza.execute("SELECT COALESCE(MAX(id), 0) FROM karty").fetchone()[0]

    dopisane = 0
    pominiete = 0
    for rekord in wspolne.wczytaj_jsonl(sciezka_jsonl):
        rodzaj = rekord.get("rodzaj") or ""
        if rodzaj not in WEDLE_RODZAJU or wspolne.juz_jest(baza, rekord, n):
            pominiete += 1
            continue
        tree, podgrupa = WEDLE_RODZAJU[rodzaj]
        numer += 1
        _dopisz_karte(baza, numer, rekord, tree, podgrupa, rodzaj)
        if rekord.get("jednostka_nadrzedna"):
            nadrzedne[numer] = rekord["jednostka_nadrzedna"]
        dopisane += 1

    _dowiaz_nadrzedne(baza, nadrzedne)
    wspolne.przelicz_liczniki(baza)
    return {"dopisane": dopisane, "pominiete": pominiete}


def _dowiaz_nadrzedne(baza, nadrzedne):
    """Zlecenie podaje jednostkę nadrzędną nazwą, więc numer szukamy po dopisaniu kart."""
    wedle_nazwy = {}
    for karta_id, nazwa in baza.execute("SELECT id, nazwa FROM karty"):
        wedle_nazwy.setdefault(n(nazwa or ""), karta_id)
    for karta_id, nazwa in nadrzedne.items():
        cel = wedle_nazwy.get(n(nazwa))
        if cel and cel != karta_id:
            baza.execute("UPDATE karty SET jednostka_nadrzedna_id = ? WHERE id = ?", (cel, karta_id))
