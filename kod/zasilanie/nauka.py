"""Dopisuje do bazy uczelnie publiczne, instytuty PAN, instytuty badawcze i komisje egzaminacyjne.

Uczelnia publiczna jest organem administracji w sprawach studenckich, a instytut
badawczy podmiotem nadzorowanym przez ministra — obie grupy bywają stroną
postępowania, więc dostają własną gałąź katalogu zamiast trafiać do „urzędów
centralnych”. Instytuty PAN wiążemy z kartą Polskiej Akademii Nauk, która jest
już w bazie; wiązanie idzie po nazwie, bo zlecenie podaje nazwę, nie numer.
"""

import json
import os
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "szukaj"))

from normalizacja import bez_znakow as n  # noqa: E402

GRUPA = "Nauka i szkolnictwo wyższe"

# Kolejność gałęzi: uczelnie, potem zaplecze naukowe, na końcu komisje egzaminacyjne.
GALEZIE = [
    ("nauka_uczelnie_akademickie", "Uczelnie publiczne", "Uczelnie akademickie"),
    ("nauka_uczelnie_zawodowe", "Uczelnie publiczne", "Publiczne uczelnie zawodowe"),
    ("nauka_instytuty_pan", "Polska Akademia Nauk", "Instytuty Polskiej Akademii Nauk"),
    ("nauka_instytuty_badawcze", "", "Instytuty badawcze"),
    ("nauka_komisje_egzaminacyjne", "", "Okręgowe komisje egzaminacyjne"),
]

WEDLE_RODZAJU = {rodzaj: (tree, podgrupa) for tree, podgrupa, rodzaj in GALEZIE}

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


def _cyfry(tekst):
    return "".join(znak for znak in (tekst or "") if znak.isdigit())


def _klucz(nazwa, miejscowosc):
    return unicodedata.normalize("NFC", "%s|%s" % (n(nazwa or ""), n(miejscowosc or "")))


def _wczytaj_wiersze(sciezka_jsonl):
    with open(sciezka_jsonl, encoding="utf-8") as plik:
        for wiersz in plik:
            wiersz = wiersz.strip()
            if wiersz:
                yield json.loads(wiersz)


def _zaloz_galezie(baza):
    """Gałęzie zakładamy raz; przy powtórnym uruchomieniu zostają nietknięte."""
    znane = {w[0] for w in baza.execute("SELECT tree FROM katalog")}
    kolejnosc = baza.execute("SELECT COALESCE(MAX(kolejnosc), 0) FROM katalog").fetchone()[0]
    for tree, podgrupa, rodzaj in GALEZIE:
        if tree in znane:
            continue
        kolejnosc += 1
        baza.execute(
            "INSERT INTO katalog VALUES (?,?,?,?,?,0,?)",
            (tree, GRUPA, podgrupa, rodzaj, kolejnosc, "POL-on, KPP, rejestr instytutów badawczych"),
        )


def _znane_tozsamosci(baza):
    """Zbiera identyfikatory i nazwy kart już w bazie — na nich stoi brak dubletów."""
    nipy, regony, nazwy = set(), set(), set()
    for nip, regon, nazwa, miejscowosc in baza.execute(
        "SELECT IFNULL(nip,''), IFNULL(regon,''), nazwa, IFNULL(miejscowosc,'') FROM karty"
    ):
        if len(_cyfry(nip)) == 10:
            nipy.add(_cyfry(nip))
        if len(_cyfry(regon)) >= 9:
            regony.add(_cyfry(regon)[:9])
        nazwy.add(_klucz(nazwa, miejscowosc))
    return nipy, regony, nazwy


def _czy_znana(rekord, nipy, regony, nazwy):
    nip = _cyfry(rekord.get("nip"))
    regon = _cyfry(rekord.get("regon"))[:9]
    if len(nip) == 10 and nip in nipy:
        return True
    if len(regon) == 9 and regon in regony:
        return True
    return _klucz(rekord.get("nazwa"), rekord.get("miejscowosc")) in nazwy


def wczytaj(baza, sciezka_jsonl):
    """Dopisuje karty nauki i szkolnictwa wyższego; powtórne uruchomienie nic nie powiela."""
    _zaloz_galezie(baza)
    nipy, regony, nazwy = _znane_tozsamosci(baza)
    nadrzedne = {}
    numer = baza.execute("SELECT COALESCE(MAX(id), 0) FROM karty").fetchone()[0]

    dopisane = 0
    pominiete = 0
    for rekord in _wczytaj_wiersze(sciezka_jsonl):
        rodzaj = rekord.get("rodzaj") or ""
        if rodzaj not in WEDLE_RODZAJU or _czy_znana(rekord, nipy, regony, nazwy):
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
            "kind": "nauka",
        }
        for pole in POLA_PROSTE:
            wartosci[pole] = rekord.get(pole) or ""
        baza.execute(
            "INSERT INTO karty (%s) VALUES (%s)" % (",".join(KOLUMNY), ",".join("?" * len(KOLUMNY))),
            [wartosci[k] for k in KOLUMNY],
        )
        baza.execute(
            "INSERT INTO karty_katalog (karta_id, tree, glowna) VALUES (?,?,1)", (numer, tree)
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
                (numer, obszar, "właściwość ustawowa", "", rodzaj),
            )
        if rekord.get("jednostka_nadrzedna"):
            nadrzedne[numer] = rekord["jednostka_nadrzedna"]
        nazwy.add(_klucz(wartosci["nazwa"], wartosci["miejscowosc"]))
        if len(_cyfry(wartosci["nip"])) == 10:
            nipy.add(_cyfry(wartosci["nip"]))
        if len(_cyfry(wartosci["regon"])) >= 9:
            regony.add(_cyfry(wartosci["regon"])[:9])
        dopisane += 1

    _dowiaz_nadrzedne(baza, nadrzedne)
    _odswiez_liczniki(baza)
    return {"dopisane": dopisane, "pominiete": pominiete}


def _dowiaz_nadrzedne(baza, nadrzedne):
    """Zlecenie podaje jednostkę nadrzędną nazwą, więc numer odnajdujemy po dopisaniu kart."""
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
            "UPDATE katalog SET liczba = (SELECT count(*) FROM karty_katalog WHERE tree = ?)"
            " WHERE tree = ?",
            (tree, tree),
        )
