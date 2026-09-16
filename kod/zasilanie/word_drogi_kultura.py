"""Wczytanie zbioru: ośrodki ruchu drogowego, zarządy dróg, muzea, instytucje kultury.

Rekord bez pola `komorka_w` zakłada kartę w tabeli `karty` i wpis w `karty_katalog`,
a brakujący rodzaj dopisuje do tabeli `katalog` w grupie instytucji spoza drzewa.
Rekord z polem `komorka_w` opisuje komórkę organizacyjną, nie jednostkę — trafia
do tabeli `komorki` przy karcie jednostki, w której ta komórka działa, i nie zakłada
karty. Tak jest z wydziałami dróg starostw i z oddziałami terenowymi ośrodków ruchu
drogowego: bez własnego REGON-u i bez własnego kierownika nie są jednostkami.

Powtórne uruchomienie nie mnoży wpisów: karta rozpoznaje się po REGON-ie, a gdy go
brak — po znormalizowanej nazwie w obrębie rodzaju; komórka po nazwie w obrębie
jednostki. Wpis już obecny zostaje nietknięty.
"""

import json
import os
import re
import sqlite3
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "szukaj"))
from normalizacja import bez_znakow  # noqa: E402

GRUPA_SPOZA = "Instytucje spoza drzewa katalogowego"
ZRODLA_KARTY = "zbiór word_drogi_kultura"


def tree_rodzaju(rodzaj):
    """Rodzaje spoza drzewa katalogowego mają klucz `poza_` i nazwę bez diakrytyków."""
    trzon = re.sub(r"[^a-z0-9]+", "_", bez_znakow(rodzaj)).strip("_")
    return "poza_" + trzon


def wczytaj_rekordy(sciezka_jsonl):
    rekordy = []
    with open(sciezka_jsonl, encoding="utf-8") as plik:
        for wiersz in plik:
            wiersz = wiersz.strip()
            if wiersz:
                rekordy.append(json.loads(wiersz))
    return rekordy


def dopisz_katalog(baza, rodzaje):
    """Dokłada brakujące rodzaje do katalogu, zachowując dotychczasową kolejność."""
    znane = {w[0] for w in baza.execute("SELECT tree FROM katalog")}
    kolejnosc = baza.execute("SELECT COALESCE(MAX(kolejnosc),0) FROM katalog").fetchone()[0]
    for rodzaj in rodzaje:
        tree = tree_rodzaju(rodzaj)
        if tree in znane:
            continue
        kolejnosc += 1
        baza.execute(
            "INSERT INTO katalog(tree, grupa, podgrupa, rodzaj, kolejnosc, liczba, zrodlo)"
            " VALUES (?,?,'',?,?,0,?)",
            (tree, GRUPA_SPOZA, rodzaj, kolejnosc, ZRODLA_KARTY),
        )
        znane.add(tree)


def klucze_kart(baza):
    """Dwa klucze rozpoznawcze karty: REGON oraz nazwa znormalizowana w rodzaju."""
    po_regonie = {}
    po_nazwie = {}
    for identyfikator, tree, nazwa_norm, regon in baza.execute(
        "SELECT id, COALESCE(tree,''), COALESCE(nazwa_norm,''), COALESCE(regon,'') FROM karty"
    ):
        if regon:
            po_regonie[regon] = identyfikator
        po_nazwie[(tree, nazwa_norm)] = identyfikator
    return po_regonie, po_nazwie


def nazwy_kart(baza):
    mapa = {}
    for identyfikator, nazwa_norm in baza.execute(
        "SELECT id, COALESCE(nazwa_norm,'') FROM karty"
    ):
        mapa.setdefault(nazwa_norm, identyfikator)
    return mapa


def wskaz_karte(nazwa, mapa):
    """Nazwa z wykazu bywa krótsza albo dłuższa od tej, którą nosi karta w bazie.

    Po dokładnym dopasowaniu próbujemy zawierania, ale wynik przyjmujemy tylko wtedy,
    gdy jest jeden — dwa równie dobre dopasowania znaczą, że nie wiadomo, o którą
    jednostkę chodzi, i wtedy nie wiążemy nic.
    """
    norma = bez_znakow(nazwa)
    if norma in mapa:
        return mapa[norma]
    trafienia = [
        identyfikator
        for zapisana, identyfikator in mapa.items()
        if zapisana and (zapisana.startswith(norma) or norma.startswith(zapisana))
    ]
    return trafienia[0] if len(trafienia) == 1 else None


def uwagi_rekordu(rekord):
    """Właściwość opisowa i organizator nie mają własnych kolumn — idą do uwag."""
    czesci = []
    if rekord.get("obszar"):
        czesci.append("Właściwość: " + rekord["obszar"])
    if rekord.get("organizator"):
        czesci.append("Organizator: " + rekord["organizator"])
    return ". ".join(czesci)


def zapisz_karte(baza, identyfikator, rekord):
    baza.execute(
        """
        INSERT INTO karty(
            id, tree, nazwa, nazwa_glowna, nazwa_norm, grupa, podgrupa, rodzaj,
            ulica, kod_pocztowy, miejscowosc, miejscowosc_norm, wojewodztwo, powiat,
            gmina, teryt_siedziby, telefon, email, www, epuap, edoreczenia, nip, regon,
            uwagi, kind, zrodla)
        VALUES (?,?,?,?,?,?,'',?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            identyfikator,
            tree_rodzaju(rekord["rodzaj"]),
            rekord["nazwa"],
            rekord["nazwa"],
            bez_znakow(rekord["nazwa"]),
            rekord.get("grupa") or GRUPA_SPOZA,
            rekord["rodzaj"],
            rekord.get("ulica", ""),
            rekord.get("kod_pocztowy", ""),
            rekord.get("miejscowosc", ""),
            bez_znakow(rekord.get("miejscowosc", "")),
            rekord.get("wojewodztwo", ""),
            rekord.get("powiat", ""),
            rekord.get("gmina", ""),
            rekord.get("teryt_siedziby", ""),
            rekord.get("telefon", ""),
            rekord.get("email", ""),
            rekord.get("www", ""),
            rekord.get("epuap", ""),
            rekord.get("edoreczenia", ""),
            rekord.get("nip", ""),
            rekord.get("regon", ""),
            uwagi_rekordu(rekord),
            "word_drogi_kultura",
            ZRODLA_KARTY + ": " + rekord.get("zrodlo", ""),
        ),
    )
    baza.execute(
        "INSERT OR IGNORE INTO karty_katalog(karta_id, tree, glowna) VALUES (?,?,1)",
        (identyfikator, tree_rodzaju(rekord["rodzaj"])),
    )


def zapisz_komorke(baza, rekord, po_nazwie_kart, istniejace):
    """Komórkę dopinamy do karty jednostki wskazanej w `komorka_w`."""
    gospodarz = wskaz_karte(rekord["komorka_w"], po_nazwie_kart)
    if gospodarz is None:
        return "bez jednostki"
    nazwa_norm = bez_znakow(rekord["nazwa"])
    if (gospodarz, nazwa_norm) in istniejace:
        return "pominięta"
    numer = baza.execute("SELECT COALESCE(MAX(id),0)+1 FROM komorki").fetchone()[0]
    baza.execute(
        """
        INSERT INTO komorki(
            id, instytucja_id, numer, nazwa, nazwa_norm, rodzaj_spraw, rodzaj_spraw_nazwa,
            ulica, kod_pocztowy, miejscowosc, telefon, faks, email, www, przewodniczacy,
            uwagi, zrodla)
        VALUES (?,?,'',?,?,'','',?,?,?,?,'',?,?,'',?,?)
        """,
        (
            numer,
            gospodarz,
            rekord["nazwa"],
            nazwa_norm,
            rekord.get("ulica", ""),
            rekord.get("kod_pocztowy", ""),
            rekord.get("miejscowosc", ""),
            rekord.get("telefon", ""),
            rekord.get("email", ""),
            rekord.get("www", ""),
            uwagi_rekordu(rekord),
            ZRODLA_KARTY + ": " + rekord.get("zrodlo", ""),
        ),
    )
    istniejace.add((gospodarz, nazwa_norm))
    return "dopisana"


def zwiaz_nadrzedne(baza, powiazania):
    """Jednostkę nadrzędną wiążemy po nazwie; brak dopasowania zostawia puste pole."""
    mapa = nazwy_kart(baza)
    zwiazane = 0
    for identyfikator, nazwa_nadrzednej in powiazania:
        nadrzedna = wskaz_karte(nazwa_nadrzednej, mapa)
        if nadrzedna and nadrzedna != identyfikator:
            baza.execute(
                "UPDATE karty SET jednostka_nadrzedna_id = ? WHERE id = ?",
                (nadrzedna, identyfikator),
            )
            zwiazane += 1
    return zwiazane


def odswiez_liczby(baza, rodzaje):
    for rodzaj in rodzaje:
        tree = tree_rodzaju(rodzaj)
        baza.execute(
            "UPDATE katalog SET liczba = (SELECT COUNT(*) FROM karty_katalog WHERE tree = ?)"
            " WHERE tree = ?",
            (tree, tree),
        )


def wczytaj(baza, sciezka_jsonl):
    """Dopisuje karty i komórki ze zbioru; powtórne uruchomienie niczego nie dubluje."""
    rekordy = wczytaj_rekordy(sciezka_jsonl)
    rodzaje = sorted({r["rodzaj"] for r in rekordy})
    dopisz_katalog(baza, rodzaje)

    po_regonie, po_nazwie = klucze_kart(baza)
    istniejace_komorki = {
        (w[0], w[1])
        for w in baza.execute("SELECT instytucja_id, COALESCE(nazwa_norm,'') FROM komorki")
    }
    kolejny = baza.execute("SELECT COALESCE(MAX(id),0)+1 FROM karty").fetchone()[0]

    wynik = {"karty": 0, "karty_pominiete": 0, "komorki": 0, "komorki_pominiete": 0,
             "komorki_bez_jednostki": 0}
    powiazania = []
    komorki = []
    for rekord in rekordy:
        if rekord.get("komorka_w"):
            komorki.append(rekord)
            continue
        tree = tree_rodzaju(rekord["rodzaj"])
        regon = rekord.get("regon") or ""
        nazwa_norm = bez_znakow(rekord["nazwa"])
        if (regon and regon in po_regonie) or (tree, nazwa_norm) in po_nazwie:
            wynik["karty_pominiete"] += 1
            continue
        zapisz_karte(baza, kolejny, rekord)
        if regon:
            po_regonie[regon] = kolejny
        po_nazwie[(tree, nazwa_norm)] = kolejny
        if rekord.get("jednostka_nadrzedna"):
            powiazania.append((kolejny, rekord["jednostka_nadrzedna"]))
        wynik["karty"] += 1
        kolejny += 1

    # Komórki dopisujemy po kartach: gospodarzem bywa karta z tego samego zbioru.
    po_nazwie_kart = nazwy_kart(baza)
    for rekord in komorki:
        stan = zapisz_komorke(baza, rekord, po_nazwie_kart, istniejace_komorki)
        if stan == "dopisana":
            wynik["komorki"] += 1
        elif stan == "pominięta":
            wynik["komorki_pominiete"] += 1
        else:
            wynik["komorki_bez_jednostki"] += 1

    wynik["powiazane"] = zwiaz_nadrzedne(baza, powiazania)
    odswiez_liczby(baza, rodzaje)
    baza.commit()
    return wynik


def main():
    if len(sys.argv) != 3:
        print("użycie: word_drogi_kultura.py <baza.db> <zbior.jsonl>", file=sys.stderr)
        return 2
    baza = sqlite3.connect(sys.argv[1])
    wynik = wczytaj(baza, sys.argv[2])
    baza.close()
    print(json.dumps(wynik, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
