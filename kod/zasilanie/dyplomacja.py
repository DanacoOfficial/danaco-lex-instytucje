"""Dopisuje do bazy placówki dyplomatyczne i konsularne — polskie za granicą oraz obce w Polsce.

Placówki RP leżą poza terytorium Polski, więc trafiają do osobnej gałęzi katalogu
„Służba zagraniczna i placówki dyplomatyczne”, a pola przywiązane do podziału
terytorialnego kraju (województwo, powiat, gmina, TERYT) zostają puste.
"""

import json
import os
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "szukaj"))

from normalizacja import bez_znakow as n  # noqa: E402

GRUPA = "Służba zagraniczna i placówki dyplomatyczne"

# Kolejność gałęzi w katalogu: najpierw placówki RP od najwyższej rangi, potem przedstawicielstwa obce.
GALEZIE = [
    ("dyp_amb_rp", "Placówki Rzeczypospolitej Polskiej za granicą", "Ambasady RP"),
    ("dyp_stale_rp", "Placówki Rzeczypospolitej Polskiej za granicą", "Stałe przedstawicielstwa RP"),
    ("dyp_kg_rp", "Placówki Rzeczypospolitej Polskiej za granicą", "Konsulaty generalne RP"),
    ("dyp_kons_rp", "Placówki Rzeczypospolitej Polskiej za granicą", "Konsulaty RP"),
    ("dyp_wk_rp", "Placówki Rzeczypospolitej Polskiej za granicą", "Wydziały konsularne placówek RP"),
    ("dyp_kh_rp", "Placówki Rzeczypospolitej Polskiej za granicą", "Konsulaty honorowe RP"),
    ("dyp_ip_rp", "Placówki Rzeczypospolitej Polskiej za granicą", "Instytuty Polskie"),
    ("dyp_inne_rp", "Placówki Rzeczypospolitej Polskiej za granicą", "Inne placówki RP za granicą"),
    ("dyp_amb_obce", "Przedstawicielstwa państw obcych w Polsce", "Ambasady państw obcych w Polsce"),
    ("dyp_kz_obce", "Przedstawicielstwa państw obcych w Polsce", "Konsulaty zawodowe państw obcych w Polsce"),
    ("dyp_kh_obce", "Przedstawicielstwa państw obcych w Polsce", "Konsulaty honorowe państw obcych w Polsce"),
]

WEDLE_RODZAJU = {rodzaj: (tree, podgrupa) for tree, podgrupa, rodzaj in GALEZIE}

KOLUMNY = [
    "id", "tree", "nazwa", "nazwa_glowna", "nazwa_norm", "grupa", "podgrupa", "rodzaj",
    "ulica", "kod_pocztowy", "miejscowosc", "miejscowosc_norm", "wojewodztwo", "powiat",
    "gmina", "teryt_siedziby", "telefon", "email", "www", "epuap", "edoreczenia",
    "nip", "regon", "jednostka_nadrzedna_id", "zrodla", "kind",
]


def _klucz(nazwa, miejscowosc):
    tekst = "%s|%s" % (n(nazwa or ""), n(miejscowosc or ""))
    return unicodedata.normalize("NFC", tekst)


def _wczytaj_wiersze(sciezka_jsonl):
    with open(sciezka_jsonl, encoding="utf-8") as plik:
        for wiersz in plik:
            wiersz = wiersz.strip()
            if wiersz:
                yield json.loads(wiersz)


def _zaloz_galezie(baza):
    """Gałęzie zakładamy raz; przy powtórnym uruchomieniu tylko odświeżamy liczniki."""
    znane = {w[0] for w in baza.execute("SELECT tree FROM katalog")}
    kolejnosc = baza.execute("SELECT COALESCE(MAX(kolejnosc), 0) FROM katalog").fetchone()[0]
    for tree, podgrupa, rodzaj in GALEZIE:
        if tree in znane:
            continue
        kolejnosc += 1
        baza.execute(
            "INSERT INTO katalog VALUES (?,?,?,?,?,0,?)",
            (tree, GRUPA, podgrupa, rodzaj, kolejnosc, "wykazy MSZ"),
        )


def _istniejace(baza):
    zapytanie = "SELECT nazwa, miejscowosc FROM karty WHERE tree IN (%s)" % ",".join(
        "?" * len(WEDLE_RODZAJU)
    )
    trees = [tree for tree, _, _ in GALEZIE]
    klucze = {_klucz(w[0], w[1]) for w in baza.execute(zapytanie, trees)}
    # karta o tej samej nazwie mogła powstać wcześniej poza naszą gałęzią - też jej nie dublujemy
    klucze |= {_klucz(w[0], w[1]) for w in baza.execute("SELECT nazwa, miejscowosc FROM karty")}
    return klucze


def wczytaj(baza, sciezka_jsonl):
    """Dopisuje karty placówek; ponowne uruchomienie na tym samym pliku niczego nie powiela."""
    _zaloz_galezie(baza)
    juz_sa = _istniejace(baza)
    nadrzedne = {}
    numer = baza.execute("SELECT COALESCE(MAX(id), 0) FROM karty").fetchone()[0]

    dopisane = 0
    pominiete = 0
    for rekord in _wczytaj_wiersze(sciezka_jsonl):
        rodzaj = rekord.get("rodzaj") or ""
        if rodzaj not in WEDLE_RODZAJU:
            pominiete += 1
            continue
        klucz = _klucz(rekord["nazwa"], rekord.get("miejscowosc"))
        if klucz in juz_sa:
            pominiete += 1
            continue
        tree, podgrupa = WEDLE_RODZAJU[rodzaj]
        numer += 1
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
            "kind": "placowka_dyplomatyczna",
        }
        for pole in ("ulica", "kod_pocztowy", "miejscowosc", "wojewodztwo", "powiat", "gmina",
                     "teryt_siedziby", "telefon", "email", "www", "epuap", "edoreczenia",
                     "nip", "regon"):
            wartosci[pole] = rekord.get(pole) or ""
        baza.execute(
            "INSERT INTO karty (%s) VALUES (%s)" % (",".join(KOLUMNY), ",".join("?" * len(KOLUMNY))),
            [wartosci[k] for k in KOLUMNY],
        )
        baza.execute(
            "INSERT INTO karty_szukaj(rowid, nazwa, miejscowosc, rodzaj, osoby, tresc) VALUES (?,?,?,?,?,?)",
            (numer, wartosci["nazwa"], wartosci["miejscowosc"], rodzaj, "",
             " ".join(filter(None, (wartosci["ulica"], wartosci["telefon"], wartosci["email"])))),
        )
        obszar = rekord.get("obszar") or ""
        if obszar:
            baza.execute(
                "INSERT INTO wlasciwosc VALUES (?,?,?,?,?)",
                (numer, obszar, "państwo urzędowania", "", rodzaj),
            )
        if rekord.get("jednostka_nadrzedna"):
            nadrzedne[numer] = rekord["jednostka_nadrzedna"]
        juz_sa.add(klucz)
        dopisane += 1

    _dowiaz_nadrzedne(baza, nadrzedne)
    _odswiez_liczniki(baza)
    return {"dopisane": dopisane, "pominiete": pominiete}


def _dowiaz_nadrzedne(baza, nadrzedne):
    """Zlecenie podaje jednostkę nadrzędną nazwą, więc numer odnajdujemy dopiero po dopisaniu kart."""
    wedle_nazwy = {}
    for karta_id, nazwa in baza.execute("SELECT id, nazwa FROM karty"):
        wedle_nazwy.setdefault(n(nazwa or ""), karta_id)
    for karta_id, nazwa in nadrzedne.items():
        cel = wedle_nazwy.get(n(nazwa))
        if cel and cel != karta_id:
            baza.execute("UPDATE karty SET jednostka_nadrzedna_id = ? WHERE id = ?", (cel, karta_id))


def _odswiez_liczniki(baza):
    for tree, _, _ in GALEZIE:
        baza.execute(
            "UPDATE katalog SET liczba = (SELECT count(*) FROM karty WHERE tree = ?) WHERE tree = ?",
            (tree, tree),
        )
