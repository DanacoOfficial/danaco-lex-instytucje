"""Przybory wspólne modułów zasilających.

Każdy zbiór dokładany do bazy przechodzi tę samą drogę: sprawdzenie, czy karty
już nie ma, dopisanie jej wraz z przynależnością katalogową, związanie
z jednostką nadrzędną po nazwie. Gdyby każdy moduł robił to po swojemu,
rozjechałyby się reguły tożsamości — a to właśnie na nich stoi brak dubletów.
"""

import json


def wczytaj_jsonl(sciezka):
    """Czyta zbiór wiersz po wierszu, pomijając wiersze puste."""
    with open(sciezka, encoding="utf-8") as plik:
        for wiersz in plik:
            wiersz = wiersz.strip()
            if wiersz:
                yield json.loads(wiersz)


def identyfikator(nip, regon):
    """Para identyfikatorów w postaci porównywalnej.

    REGON jednostki lokalnej ma czternaście cyfr i zaczyna się od
    dziewięciocyfrowego REGON-u podmiotu macierzystego, więc porównujemy
    pierwsze dziewięć.
    """
    nip = "".join(c for c in (nip or "") if c.isdigit())
    regon = "".join(c for c in (regon or "") if c.isdigit())[:9]
    return nip, regon


def juz_jest(baza, rekord, bez_znakow):
    """Czy karta o tej tożsamości jest już w bazie — zwraca jej numer albo None.

    Najpierw identyfikatory, bo są rozstrzygające. Dopiero potem nazwa wraz
    z miejscowością: w tej bazie dwie różne jednostki potrafią mieć zbliżoną
    nazwę pod jednym adresem, więc sama nazwa nie wystarcza do orzeczenia
    tożsamości — ale wystarcza do orzeczenia, że czegoś już nie dokładamy.
    """
    nip, regon = identyfikator(rekord.get("nip"), rekord.get("regon"))
    if nip:
        wiersz = baza.execute(
            "SELECT id FROM karty WHERE REPLACE(REPLACE(nip,'-',''),' ','') = ?", (nip,)
        ).fetchone()
        if wiersz:
            return wiersz[0]
    if regon:
        wiersz = baza.execute(
            "SELECT id FROM karty WHERE substr(REPLACE(regon,' ',''), 1, 9) = ?", (regon,)
        ).fetchone()
        if wiersz:
            return wiersz[0]
    nazwa_norm = bez_znakow(rekord.get("nazwa") or "")
    miejscowosc_norm = bez_znakow(rekord.get("miejscowosc") or "")
    wiersz = baza.execute(
        "SELECT id FROM karty WHERE nazwa_norm = ? AND IFNULL(miejscowosc_norm,'') = ?",
        (nazwa_norm, miejscowosc_norm),
    ).fetchone()
    return wiersz[0] if wiersz else None


def zapewnij_galaz(baza, tree, grupa, podgrupa, rodzaj):
    """Dokłada gałąź katalogu, jeżeli jeszcze jej nie ma."""
    baza.execute(
        "INSERT OR IGNORE INTO katalog(tree, grupa, podgrupa, rodzaj, liczba)"
        " VALUES (?,?,?,?,0)", (tree, grupa, podgrupa or "", rodzaj),
    )


def przelicz_liczniki(baza):
    baza.execute(
        "UPDATE katalog SET liczba ="
        " (SELECT COUNT(*) FROM karty_katalog WHERE karty_katalog.tree = katalog.tree)"
    )
