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
    "wojewodztwo",
    "powiat",
    "telefon",
    "email",
    "www",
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
             WHERE id IN (SELECT id FROM karty WHERE nazwa_norm LIKE ? || '%')
            """,
            (czlony[0],),
        )
        zrodlo = "karty JOIN trafienia ON trafienia.id = karty.id"
        porzadek = "trafienia.ocena DESC, LENGTH(karty.nazwa), karty.nazwa"
        del identyfikatory
    else:
        zrodlo = "karty"
        porzadek = "karty.rodzaj, karty.nazwa"

    gdzie = (" WHERE " + " AND ".join(warunki)) if warunki else ""
    ile = baza.execute("SELECT COUNT(*) FROM %s%s" % (zrodlo, gdzie), parametry).fetchone()[0]
    wiersze = baza.execute(
        "SELECT %s FROM %s%s ORDER BY %s LIMIT ? OFFSET ?"
        % (", ".join("karty." + k for k in KOLUMNY_SKROTU), zrodlo, gdzie, porzadek),
        parametry + [limit, offset],
    ).fetchall()

    fasety = {}
    for pole, nazwa in (("grupa", "grupy"), ("rodzaj", "rodzaje"), ("miejscowosc", "miejscowosci")):
        fasety[nazwa] = [
            {"wartosc": w[0], "liczba": w[1]}
            for w in baza.execute(
                "SELECT karty.%s, COUNT(*) FROM %s%s GROUP BY 1 ORDER BY 2 DESC LIMIT 20"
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
        SELECT karty.nazwa, karty.miejscowosc, karty.rodzaj, karty.id
        FROM slowa_pelne JOIN karty ON karty.id = slowa_pelne.instytucja_id
        WHERE slowa_pelne.slowo >= ? AND slowa_pelne.slowo < ?
        GROUP BY karty.id ORDER BY LENGTH(karty.nazwa) LIMIT ?
        """,
        (ostatnie, ostatnie[:-1] + chr(ord(ostatnie[-1]) + 1), int(limit)),
    )
    return [dict(w) for w in wiersze]


def karta(baza, ident):
    """Pełna karta: dane jednostki, komórki, osoby, właściwość, rachunki, powiązania."""
    wiersz = baza.execute("SELECT * FROM karty WHERE id = ?", (int(ident),)).fetchone()
    if wiersz is None:
        return None
    rekord = dict(wiersz)

    rekord["komorki"] = [
        dict(k)
        for k in baza.execute(
            """
            SELECT k.*, jo.nazwa AS jednostka_odwolawcza, ko.nazwa AS komorka_odwolawcza
              FROM komorki AS k
              LEFT JOIN karty AS jo ON jo.id = k.jednostka_odwolawcza_id
              LEFT JOIN komorki AS ko ON ko.id = k.komorka_odwolawcza_id
             WHERE k.instytucja_id = ? ORDER BY k.id
            """,
            (ident,),
        )
    ]
    rekord["osoby"] = [
        dict(o)
        for o in baza.execute(
            """
            SELECT funkcja, kieruje, tytul, imie, nazwisko, od_kiedy, telefon, email
              FROM osoby WHERE instytucja_id = ? ORDER BY kieruje DESC, nazwisko
            """,
            (ident,),
        )
    ]
    rekord["kierownictwo"] = [o for o in rekord["osoby"] if o["kieruje"]]

    nadrzedna = None
    if rekord.get("jednostka_nadrzedna_id"):
        nadrzedna = baza.execute(
            "SELECT id, nazwa, rodzaj, miejscowosc FROM karty WHERE id = ?",
            (rekord["jednostka_nadrzedna_id"],),
        ).fetchone()
    rekord["jednostka_nadrzedna"] = dict(nadrzedna) if nadrzedna else None

    rekord["jednostki_podlegle"] = [
        dict(p)
        for p in baza.execute(
            "SELECT id, nazwa, rodzaj, miejscowosc FROM karty WHERE jednostka_nadrzedna_id = ? ORDER BY nazwa LIMIT 200",
            (ident,),
        )
    ]
    rekord["powiazania"] = [
        dict(p)
        for p in baza.execute(
            "SELECT cel_id, rola, cel_nazwa FROM powiazania WHERE instytucja_id = ? AND rola <> 'jednostka podległa'",
            (ident,),
        )
    ]
    rekord["wlasciwosc"] = [
        dict(w)
        for w in baza.execute(
            "SELECT obszar, rodzaj_obszaru, teryt, zakres FROM wlasciwosc WHERE instytucja_id = ? ORDER BY rodzaj_obszaru, obszar",
            (ident,),
        )
    ]
    rekord["rachunki_wykaz"] = [
        dict(r)
        for r in baza.execute(
            "SELECT rodzaj_rachunku, numer, opis FROM rachunki WHERE instytucja_id = ? ORDER BY rodzaj_rachunku",
            (ident,),
        )
    ]
    return rekord


def katalog(baza):
    return [dict(w) for w in baza.execute("SELECT * FROM katalog ORDER BY kolejnosc")]


def stan(baza):
    liczby = {
        "karty": baza.execute("SELECT COUNT(*) FROM karty").fetchone()[0],
        "komorki": baza.execute("SELECT COUNT(*) FROM komorki").fetchone()[0],
        "powiazania": baza.execute("SELECT COUNT(*) FROM powiazania").fetchone()[0],
        "rodzaje": baza.execute("SELECT COUNT(*) FROM katalog").fetchone()[0],
        "wpisy_indeksu": baza.execute("SELECT COUNT(*) FROM slowa").fetchone()[0],
        "miejscowosci": baza.execute("SELECT COUNT(DISTINCT miejscowosc_norm) FROM karty").fetchone()[0],
        "osoby": baza.execute("SELECT COUNT(*) FROM osoby").fetchone()[0],
        "kierownictwo": baza.execute("SELECT COUNT(*) FROM osoby WHERE kieruje = 1").fetchone()[0],
        "obszary_wlasciwosci": baza.execute("SELECT COUNT(*) FROM wlasciwosc").fetchone()[0],
    }
    liczby["grupy"] = [
        {"grupa": w[0], "liczba": w[1]}
        for w in baza.execute("SELECT grupa, COUNT(*) FROM karty GROUP BY 1 ORDER BY 2 DESC")
    ]
    return liczby
