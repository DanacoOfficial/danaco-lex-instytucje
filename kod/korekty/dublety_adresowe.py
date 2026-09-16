"""Scalenie kart tej samej jednostki rozdzielonych zapisem adresu.

Scalanie po ścisłym porównaniu adresu przepuszcza pary, w których ten sam adres
zapisano inaczej: „Al. Piłsudskiego 52/54" i „Aleja Józefa Piłsudskiego 52/54".

Sam adres nie wystarczy do rozstrzygnięcia: pod jednym adresem stoją różne
jednostki — zespół orzekający o niepełnosprawności mieści się zwykle w centrum
pomocy rodzinie, a to dwie odrębne instytucje. Dlatego scalamy wyłącznie karty,
których **nazwy opisują tę samą jednostkę**: po sprowadzeniu do rdzenia jedna
zawiera się w drugiej albo są równe. Zapis ulicy potwierdza, nie rozstrzyga.
"""

import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from teryt_i_dublety import _kolumny, _scal_karty  # noqa: E402

SKROTY_ULIC = (
    (r"\bal\.?\b", "aleja"),
    (r"\bpl\.?\b", "plac"),
    (r"\bos\.?\b", "osiedle"),
    (r"\bśw\.?\b", "swietego"),
    (r"\bgen\.?\b", "generala"),
    (r"\bks\.?\b", "ksiedza"),
    (r"\bul\.?\b", ""),
)


def _numer(ulica):
    """Sam numer domu — jedyna część adresu, której zapis nie bywa dowolny."""
    dopasowanie = re.findall(r"\d+[a-zA-Z]?(?:[/\\]\d+[a-zA-Z]?)*", ulica or "")
    return re.sub(r"\\", "/", dopasowanie[-1]).lower() if dopasowanie else ""


def _ulica_uproszczona(ulica):
    tekst = (ulica or "").lower()
    tekst = tekst.translate(str.maketrans("ąćęłńóśźż", "acelnoszz"))
    for wzorzec, zamiast in SKROTY_ULIC:
        tekst = re.sub(wzorzec, zamiast, tekst)
    return re.sub(r"[^a-z0-9]+", " ", tekst).strip()


def _ten_sam_adres(pierwsza, druga):
    """Adresy uznajemy za jeden, gdy zgadza się numer domu, a człony nazwy ulicy
    jednego zapisu mieszczą się w drugim.

    Porównanie po członach, nie po ciągu znaków: „Al. Piłsudskiego 52/54" i
    „Aleja Józefa Piłsudskiego 52/54" różnią się wstawionym imieniem, a „Rynek 1A"
    i „Rynek Ratusz 1A" dopowiedzeniem — w obu razach to ten sam adres.
    """
    if _numer(pierwsza) != _numer(druga) or not _numer(pierwsza):
        return False
    a = {c for c in _ulica_uproszczona(pierwsza).split() if not c.isdigit()}
    b = {c for c in _ulica_uproszczona(druga).split() if not c.isdigit()}
    if not a or not b:
        return False
    return a <= b or b <= a


DOPOWIEDZENIA = re.compile(
    r"\b(w|we|z|ze|dla|przy|siedziba|siedziba|miasta|miasto|powiatu|gminy|gmina|"
    r"trybunalskim|trybunalskiego)\b"
)


def _nazwa_rdzenna(nazwa):
    """Nazwa sprowadzona do członów znaczących — bez dopowiedzeń o siedzibie."""
    tekst = (nazwa or "").lower().translate(str.maketrans("ąćęłńóśźż", "acelnoszz"))
    tekst = re.sub(r"[^a-z0-9 ]+", " ", tekst)
    tekst = DOPOWIEDZENIA.sub(" ", tekst)
    czlony = [c for c in tekst.split() if len(c) > 2]
    return " ".join(czlony)


def _ta_sama_jednostka(pierwsza, druga):
    """Czy obie nazwy opisują tę samą jednostkę.

    Dopuszczamy różnicę w dopowiedzeniu („w Toruniu", „z siedzibą w…") i drobną
    odmianę, ale nie różnicę w rdzeniu nazwy — „centrum pomocy rodzinie" i
    „zespół do spraw orzekania" to dwie instytucje, choćby stały pod jednym
    adresem.
    """
    a, b = _nazwa_rdzenna(pierwsza), _nazwa_rdzenna(druga)
    if not a or not b:
        return False
    if a == b or a.startswith(b) or b.startswith(a):
        return True
    slowa_a, slowa_b = set(a.split()), set(b.split())
    wspolne = slowa_a & slowa_b
    # Każdy człon rzadszej nazwy musi się znaleźć w drugiej — inaczej to nie ta
    # sama jednostka, tylko sąsiad pod tym samym adresem.
    return bool(wspolne) and wspolne in (slowa_a, slowa_b)


def _pary(baza):
    zapytanie = """
        SELECT id, nazwa, rodzaj, ulica, kod_pocztowy, miejscowosc_norm, zrodlo_id, id_zastany
          FROM karty
         WHERE kod_pocztowy <> '' AND miejscowosc_norm <> ''
         ORDER BY id
    """
    wedle_gniazda = {}
    for wiersz in baza.execute(zapytanie):
        wedle_gniazda.setdefault((wiersz[2], wiersz[4], wiersz[5]), []).append(wiersz)

    pary = []
    for karty in wedle_gniazda.values():
        if len(karty) < 2:
            continue
        for numer, pierwsza in enumerate(karty):
            for druga in karty[numer + 1 :]:
                z_katalogu = pierwsza[6] is not None and not druga[6]
                z_zastanej = druga[7] not in (None, "") and not pierwsza[7]
                if not (z_katalogu and z_zastanej):
                    continue
                if not _ta_sama_jednostka(pierwsza[1], druga[1]):
                    continue
                if _ten_sam_adres(pierwsza[3], druga[3]):
                    pary.append((druga[0], pierwsza[0]))
    return pary


def _karta(baza, identyfikator):
    """Karta jako wiersz z dostępem po nazwie kolumny — takiego oczekuje scalanie."""
    poprzednia = baza.row_factory
    baza.row_factory = sqlite3.Row
    try:
        return baza.execute("SELECT * FROM karty WHERE id = ?", (identyfikator,)).fetchone()
    finally:
        baza.row_factory = poprzednia


def zastosuj(baza):
    kolumny = _kolumny(baza)
    scalone = 0
    for zostaje, znika in _pary(baza):
        karta_zostaje = _karta(baza, zostaje)
        karta_znika = _karta(baza, znika)
        if karta_zostaje is None or karta_znika is None:
            continue
        _scal_karty(baza, karta_zostaje, karta_znika, kolumny)
        scalone += 1
    return {"scalone karty": scalone}


def sprawdz(baza):
    zastrzezenia = []
    pozostale = _pary(baza)
    if pozostale:
        zastrzezenia.append("kart do scalenia po zapisie adresu: %d" % len(pozostale))
    sieroty = baza.execute(
        """
        SELECT COUNT(*) FROM osoby WHERE instytucja_id NOT IN (SELECT id FROM karty)
        """
    ).fetchone()[0]
    if sieroty:
        zastrzezenia.append("osób bez karty: %d" % sieroty)
    return zastrzezenia
