"""Budowa repozytorium katalogowego i indeksu wyszukiwarki instytucji.

Wejście: katalog.json i pliki <tree>.jsonl z pobrania drzewa katalogowego.
Wyjście: baza SQLite z kartami, komórkami, powiązaniami, katalogiem, indeksem
słownym (każde słowo osobnym kluczem) oraz indeksem pełnotekstowym.
"""

import argparse
import glob
import json
import os
import re
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalizacja import bez_znakow, klucz, slowa  # noqa: E402

SCHEMAT = """
PRAGMA journal_mode=WAL;
CREATE TABLE katalog (
    tree TEXT PRIMARY KEY, grupa TEXT, podgrupa TEXT, rodzaj TEXT,
    kolejnosc INTEGER, liczba INTEGER
);
CREATE TABLE instytucje (
    id INTEGER PRIMARY KEY, tree TEXT, kind TEXT, zrodlo_id INTEGER,
    nazwa TEXT, nazwa_glowna TEXT, nazwa_norm TEXT, wojewodztwo TEXT, powiat TEXT,
    grupa TEXT, podgrupa TEXT, rodzaj TEXT,
    ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT, miejscowosc_norm TEXT,
    telefon TEXT, faks TEXT, email TEXT, www TEXT, epuap TEXT,
    rachunki TEXT, uwagi TEXT, zrodlo_url TEXT, pobrano TEXT,
    liczba_komorek INTEGER, tekst TEXT
);
CREATE TABLE komorki (
    id INTEGER PRIMARY KEY, instytucja_id INTEGER, nazwa TEXT,
    ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT, telefon TEXT, faks TEXT,
    email TEXT, www TEXT, uwagi TEXT, tekst TEXT
);
CREATE TABLE powiazania (
    instytucja_id INTEGER, cel_zrodlo_id INTEGER, cel_kind TEXT, cel_nazwa TEXT
);
CREATE TABLE slowa (
    klucz TEXT, instytucja_id INTEGER, waga INTEGER,
    PRIMARY KEY (klucz, instytucja_id)
) WITHOUT ROWID;
CREATE TABLE slowa_pelne (
    slowo TEXT, instytucja_id INTEGER, PRIMARY KEY (slowo, instytucja_id)
) WITHOUT ROWID;
CREATE INDEX i_inst_tree ON instytucje(tree);
CREATE INDEX i_inst_miejsce ON instytucje(miejscowosc_norm);
CREATE INDEX i_kom_inst ON komorki(instytucja_id);
CREATE INDEX i_pow_inst ON powiazania(instytucja_id);
CREATE VIRTUAL TABLE szukaj USING fts5(
    nazwa, miejscowosc, rodzaj, tresc,
    content='', tokenize='unicode61 remove_diacritics 2'
);
"""

WOJEWODZTWA = (
    "dolnośląskie", "kujawsko-pomorskie", "lubelskie", "lubuskie", "łódzkie", "małopolskie",
    "mazowieckie", "opolskie", "podkarpackie", "podlaskie", "pomorskie", "śląskie",
    "świętokrzyskie", "warmińsko-mazurskie", "wielkopolskie", "zachodniopomorskie",
)


def rozbierz_nazwe(nazwa):
    """Oddziela dopisek „(województwo, powiat)” od właściwej nazwy jednostki."""
    dopasowanie = re.match(r"^(.*?)\s*\(([^()]*)\)\s*$", nazwa or "")
    if not dopasowanie:
        return nazwa or "", "", ""
    czlony = [c.strip() for c in dopasowanie.group(2).split(",")]
    if czlony and czlony[0].lower() in WOJEWODZTWA:
        return dopasowanie.group(1), czlony[0], czlony[1] if len(czlony) > 1 else ""
    return nazwa, "", ""


WAGI = {"nazwa": 8, "rodzaj": 5, "grupa": 3, "miejscowosc": 6, "adres": 2, "tekst": 1}


def zbierz(rekord, pole):
    wartosc = rekord.get(pole) or ""
    if isinstance(wartosc, list):
        return "; ".join(str(x) for x in wartosc)
    return str(wartosc)


def epuap_z_uwag(uwagi):
    for uwaga in uwagi or []:
        if "ePUAP" in uwaga or "SkrytkaESP" in uwaga:
            return uwaga
    return ""


def zasil(baza, katalog_zrodel):
    with open(os.path.join(katalog_zrodel, "katalog.json"), encoding="utf-8") as plik:
        katalog = json.load(plik)
    liscie = {l["tree"]: l for l in katalog["liscie"]}
    for kolejnosc, lisc in enumerate(katalog["liscie"], 1):
        baza.execute(
            "INSERT INTO katalog VALUES (?,?,?,?,?,0)",
            (lisc["tree"], lisc["grupa"], lisc["podgrupa"], lisc["nazwa"], kolejnosc),
        )

    instytucja_id = 0
    komorka_id = 0
    for plik in sorted(glob.glob(os.path.join(katalog_zrodel, "*.jsonl"))):
        tree = os.path.basename(plik)[: -len(".jsonl")]
        if tree not in liscie:
            continue
        with open(plik, encoding="utf-8") as strumien:
            wiersze = strumien.readlines()
        for wiersz in wiersze:
            rekord = json.loads(wiersz)
            instytucja_id += 1
            uwagi = rekord.get("uwagi") or []
            nazwa_glowna, wojewodztwo, powiat = rozbierz_nazwe(rekord.get("nazwa", ""))
            baza.execute(
                "INSERT INTO instytucje VALUES (%s)" % ",".join("?" * 27),
                (
                    instytucja_id,
                    rekord["tree"],
                    rekord.get("kind", ""),
                    rekord.get("zrodlo_id"),
                    rekord.get("nazwa", ""),
                    nazwa_glowna,
                    bez_znakow(rekord.get("nazwa", "")),
                    wojewodztwo,
                    powiat,
                    rekord.get("grupa", ""),
                    rekord.get("podgrupa", ""),
                    rekord.get("rodzaj_katalogu", ""),
                    rekord.get("ulica", ""),
                    rekord.get("kod_pocztowy", ""),
                    rekord.get("miejscowosc", ""),
                    bez_znakow(rekord.get("miejscowosc", "")),
                    rekord.get("telefon", ""),
                    rekord.get("faks", ""),
                    zbierz(rekord, "email"),
                    zbierz(rekord, "www"),
                    epuap_z_uwag(uwagi),
                    rekord.get("rachunki", ""),
                    " | ".join(u for u in uwagi if u != epuap_z_uwag(uwagi)),
                    rekord.get("zrodlo_url", ""),
                    rekord.get("pobrano", ""),
                    len(rekord.get("komorki") or []),
                    rekord.get("tekst", ""),
                ),
            )
            for komorka in rekord.get("komorki") or []:
                komorka_id += 1
                baza.execute(
                    "INSERT INTO komorki VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        komorka_id,
                        instytucja_id,
                        komorka.get("nazwa", ""),
                        komorka.get("ulica", ""),
                        komorka.get("kod_pocztowy", ""),
                        komorka.get("miejscowosc", ""),
                        komorka.get("telefon", ""),
                        komorka.get("faks", ""),
                        zbierz(komorka, "email"),
                        zbierz(komorka, "www"),
                        " | ".join(komorka.get("uwagi") or []),
                        komorka.get("tekst", ""),
                    ),
                )
            for powiazanie in rekord.get("powiazania") or []:
                baza.execute(
                    "INSERT INTO powiazania VALUES (?,?,?,?)",
                    (
                        instytucja_id,
                        powiazanie.get("id"),
                        powiazanie.get("kind", ""),
                        powiazanie.get("nazwa", ""),
                    ),
                )
    baza.execute(
        "UPDATE katalog SET liczba = (SELECT COUNT(*) FROM instytucje WHERE instytucje.tree = katalog.tree)"
    )
    return instytucja_id, komorka_id


def zindeksuj(baza):
    wagi_slow = {}
    pelne = set()
    zapytanie = """
        SELECT id, nazwa, rodzaj, grupa, podgrupa, miejscowosc, ulica, kod_pocztowy,
               telefon, email, www, tekst, wojewodztwo, powiat
        FROM instytucje
    """
    for wiersz in baza.execute(zapytanie).fetchall():
        (
            ident,
            nazwa,
            rodzaj,
            grupa,
            podgrupa,
            miejscowosc,
            ulica,
            kod,
            telefon,
            email,
            www,
            tekst,
            wojewodztwo,
            powiat,
        ) = wiersz
        komorki = " ".join(
            x[0] for x in baza.execute("SELECT nazwa FROM komorki WHERE instytucja_id=?", (ident,))
        )
        zrodla = (
            (nazwa, "nazwa"),
            (rodzaj, "rodzaj"),
            ("%s %s" % (grupa, podgrupa), "grupa"),
            ("%s %s %s" % (miejscowosc, wojewodztwo, powiat), "miejscowosc"),
            ("%s %s" % (ulica, kod), "adres"),
            ("%s %s %s %s" % (komorki, telefon, email, www), "tekst"),
            (tekst, "tekst"),
        )
        for tresc, pole in zrodla:
            waga = WAGI[pole]
            for slowo in set(slowa(tresc)):
                if len(slowo) < 2:
                    continue
                para = (klucz(slowo), ident)
                wagi_slow[para] = max(wagi_slow.get(para, 0), waga)
                if pole in ("nazwa", "miejscowosc", "rodzaj"):
                    pelne.add((slowo, ident))
        baza.execute(
            "INSERT INTO szukaj(rowid, nazwa, miejscowosc, rodzaj, tresc) VALUES (?,?,?,?,?)",
            (ident, nazwa, miejscowosc, "%s %s %s" % (rodzaj, grupa, podgrupa), tekst),
        )
    baza.executemany(
        "INSERT INTO slowa VALUES (?,?,?)",
        [(k, i, w) for (k, i), w in wagi_slow.items()],
    )
    baza.executemany("INSERT INTO slowa_pelne VALUES (?,?)", sorted(pelne))
    return len(wagi_slow)


def wyeksportuj_tsv(baza, katalog_wyjscia):
    """Zapisuje repozytorium w postaci rozdzielanej znakiem tabulacji."""
    os.makedirs(katalog_wyjscia, exist_ok=True)
    for tabela in ("katalog", "instytucje", "komorki", "powiazania"):
        wiersze = baza.execute("SELECT * FROM %s" % tabela)
        naglowki = [opis[0] for opis in wiersze.description]
        with open(os.path.join(katalog_wyjscia, tabela + ".tsv"), "w", encoding="utf-8") as plik:
            plik.write("\t".join(naglowki) + "\n")
            for wiersz in wiersze:
                plik.write(
                    "\t".join(
                        str(pole if pole is not None else "").replace("\t", " ").replace("\n", "\\n")
                        for pole in wiersz
                    )
                    + "\n"
                )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zrodla", required=True)
    parser.add_argument("--baza", required=True)
    parser.add_argument("--tsv", default="")
    argumenty = parser.parse_args()

    if os.path.exists(argumenty.baza):
        os.remove(argumenty.baza)
    for ogon in ("-wal", "-shm"):
        if os.path.exists(argumenty.baza + ogon):
            os.remove(argumenty.baza + ogon)
    baza = sqlite3.connect(argumenty.baza)
    baza.executescript(SCHEMAT)
    instytucje, komorki = zasil(baza, argumenty.zrodla)
    wpisy = zindeksuj(baza)
    baza.commit()
    if argumenty.tsv:
        wyeksportuj_tsv(baza, argumenty.tsv)
    baza.execute("PRAGMA optimize")
    baza.execute("VACUUM")
    baza.close()
    print("instytucje %d, komórki %d, wpisy indeksu %d" % (instytucje, komorki, wpisy))


if __name__ == "__main__":
    main()
