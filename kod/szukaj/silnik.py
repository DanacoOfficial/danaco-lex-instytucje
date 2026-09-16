"""Silnik wyszukiwarki instytucji — dobór, ocena trafności i stronicowanie.

Każde słowo zapytania jest osobnym kluczem i musi trafić w kartę. Klucze łączy
się przedrostkowo, więc „sądy” trafia w „Sąd Rejonowy”, a „wrocław” w każdą
instytucję z Wrocławia — niezależnie od przypadka i znaków diakrytycznych.
"""

import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalizacja import bez_znakow, klucz, przedrostki, slowa  # noqa: E402

KOLUMNY_SKROTU = (
    "id",
    "nazwa",
    "grupa",
    "podgrupa",
    "rodzaj",
    "ulica",
    "kod_pocztowy",
    "miejscowosc",
    "telefon",
    "email",
    "www",
    "liczba_komorek",
)
MAKS_LIMIT = 200


def polacz(sciezka):
    baza = sqlite3.connect("file:%s?mode=ro" % sciezka, uri=True, check_same_thread=False)
    baza.row_factory = sqlite3.Row
    return baza


def _trafienia_slowa(baza, slowo):
    kl = klucz(slowo)
    wynik = {}
    zakres = baza.execute(
        "SELECT instytucja_id, MAX(waga) FROM slowa WHERE klucz >= ? AND klucz < ? GROUP BY instytucja_id",
        (kl, kl[:-1] + chr(ord(kl[-1]) + 1) if kl else "￿"),
    )
    for ident, waga in zakres:
        wynik[ident] = max(wynik.get(ident, 0), waga)
    krotsze = przedrostki(kl)
    if krotsze:
        znaki = ",".join("?" * len(krotsze))
        for ident, waga in baza.execute(
            "SELECT instytucja_id, MAX(waga) FROM slowa WHERE klucz IN (%s) GROUP BY instytucja_id" % znaki,
            krotsze,
        ):
            wynik[ident] = max(wynik.get(ident, 0), waga)
    return wynik


def szukaj(baza, zapytanie, tree=None, grupa=None, miejscowosc=None, limit=25, offset=0):
    """Zwraca (liczba_wszystkich, wiersze, fasety) dla zapytania słownego."""
    limit = max(1, min(int(limit or 25), MAKS_LIMIT))
    offset = max(0, int(offset or 0))
    czlony = [s for s in slowa(zapytanie) if len(s) >= 2]

    if czlony:
        oceny = None
        for slowo in czlony:
            trafienia = _trafienia_slowa(baza, slowo)
            if oceny is None:
                oceny = trafienia
            else:
                oceny = {
                    ident: oceny[ident] + waga
                    for ident, waga in trafienia.items()
                    if ident in oceny
                }
            if not oceny:
                break
        oceny = oceny or {}
    else:
        oceny = None

    warunki = []
    parametry = []
    if tree:
        warunki.append("tree = ?")
        parametry.append(tree)
    if grupa:
        warunki.append("grupa = ?")
        parametry.append(grupa)
    if miejscowosc:
        warunki.append("miejscowosc_norm = ?")
        parametry.append(bez_znakow(miejscowosc))

    if oceny is not None:
        if not oceny:
            return 0, [], {"grupy": [], "rodzaje": [], "miejscowosci": []}
        identyfikatory = list(oceny)
        baza.execute("CREATE TEMP TABLE IF NOT EXISTS trafienia (id INTEGER PRIMARY KEY, ocena INTEGER)")
        baza.execute("DELETE FROM trafienia")
        baza.executemany("INSERT INTO trafienia VALUES (?,?)", oceny.items())
        baza.execute(
            """
            UPDATE trafienia SET ocena = ocena + 5
             WHERE id IN (SELECT id FROM instytucje WHERE nazwa_norm LIKE ? || '%')
            """,
            (czlony[0],),
        )
        zrodlo = "instytucje JOIN trafienia ON trafienia.id = instytucje.id"
        porzadek = "trafienia.ocena DESC, LENGTH(instytucje.nazwa), instytucje.nazwa"
        del identyfikatory
    else:
        zrodlo = "instytucje"
        porzadek = "instytucje.rodzaj, instytucje.nazwa"

    gdzie = (" WHERE " + " AND ".join(warunki)) if warunki else ""
    ile = baza.execute("SELECT COUNT(*) FROM %s%s" % (zrodlo, gdzie), parametry).fetchone()[0]
    wiersze = baza.execute(
        "SELECT %s FROM %s%s ORDER BY %s LIMIT ? OFFSET ?"
        % (", ".join("instytucje." + k for k in KOLUMNY_SKROTU), zrodlo, gdzie, porzadek),
        parametry + [limit, offset],
    ).fetchall()

    fasety = {}
    for pole, nazwa in (("grupa", "grupy"), ("rodzaj", "rodzaje"), ("miejscowosc", "miejscowosci")):
        fasety[nazwa] = [
            {"wartosc": w[0], "liczba": w[1]}
            for w in baza.execute(
                "SELECT instytucje.%s, COUNT(*) FROM %s%s GROUP BY 1 ORDER BY 2 DESC LIMIT 20"
                % (pole, zrodlo, gdzie),
                parametry,
            )
            if w[0]
        ]
    return ile, [dict(w) for w in wiersze], fasety


def podpowiedzi(baza, zapytanie, limit=10):
    czlony = slowa(zapytanie)
    if not czlony:
        return []
    ostatnie = czlony[-1]
    wiersze = baza.execute(
        """
        SELECT instytucje.nazwa, instytucje.miejscowosc, instytucje.rodzaj, instytucje.id
        FROM slowa_pelne JOIN instytucje ON instytucje.id = slowa_pelne.instytucja_id
        WHERE slowa_pelne.slowo >= ? AND slowa_pelne.slowo < ?
        GROUP BY instytucje.id ORDER BY LENGTH(instytucje.nazwa) LIMIT ?
        """,
        (ostatnie, ostatnie[:-1] + chr(ord(ostatnie[-1]) + 1), int(limit)),
    )
    return [dict(w) for w in wiersze]


def karta(baza, ident):
    wiersz = baza.execute("SELECT * FROM instytucje WHERE id = ?", (int(ident),)).fetchone()
    if wiersz is None:
        return None
    rekord = dict(wiersz)
    rekord["komorki"] = [
        dict(k) for k in baza.execute("SELECT * FROM komorki WHERE instytucja_id = ? ORDER BY id", (ident,))
    ]
    rekord["powiazania"] = [
        dict(p)
        for p in baza.execute(
            """
            SELECT powiazania.cel_nazwa AS nazwa, powiazania.cel_kind AS kind,
                   (SELECT id FROM instytucje AS cel
                     WHERE cel.zrodlo_id = powiazania.cel_zrodlo_id
                       AND cel.kind = powiazania.cel_kind LIMIT 1) AS instytucja_id
            FROM powiazania WHERE instytucja_id = ?
            """,
            (ident,),
        )
    ]
    return rekord


def katalog(baza):
    return [dict(w) for w in baza.execute("SELECT * FROM katalog ORDER BY kolejnosc")]


def stan(baza):
    liczby = {
        "instytucje": baza.execute("SELECT COUNT(*) FROM instytucje").fetchone()[0],
        "komorki": baza.execute("SELECT COUNT(*) FROM komorki").fetchone()[0],
        "powiazania": baza.execute("SELECT COUNT(*) FROM powiazania").fetchone()[0],
        "rodzaje": baza.execute("SELECT COUNT(*) FROM katalog").fetchone()[0],
        "wpisy_indeksu": baza.execute("SELECT COUNT(*) FROM slowa").fetchone()[0],
        "miejscowosci": baza.execute("SELECT COUNT(DISTINCT miejscowosc_norm) FROM instytucje").fetchone()[0],
    }
    liczby["grupy"] = [
        {"grupa": w[0], "liczba": w[1]}
        for w in baza.execute("SELECT grupa, COUNT(*) FROM instytucje GROUP BY 1 ORDER BY 2 DESC")
    ]
    return liczby
