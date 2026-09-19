"""Formaty kanoniczne pól źródła prawdy i warta pilnująca ich (pkt 101).

Jeden format zapisu dla każdego pola — warunek wymuszonego wzoru wpisu w
wyszukiwarce (pkt 39). Wzory kanoniczne (K4):

* telefon — `+48 22 270 70 69` (stacjonarny) albo `+48 660 558 097` (komórkowy),
  numer wewnętrzny jako ` wew. <n>`, kilka wartości rozdzielonych `; `;
* NIP — 10 cyfr; REGON — 9 albo 14 cyfr; TERYT — 7 cyfr (z zerem na początku).

Warta w bramce (część 1) woła `warta_formatow(baza)` i zgłasza pola niezgodne
z wzorem — bez ich kasowania (naprawia część 5 ze źródeł, pkt 101).
"""

import os
import re
import sys

ROZDZIELNIK = "; "

_STACJONARNY = r"\+48 \d{2} \d{3} \d{2} \d{2}"
_KOMORKOWY = r"\+48 \d{3} \d{3} \d{3}"
_WEWNETRZNY = r"(?: wew\. \d+)?"
RE_TELEFON = re.compile(r"^(?:%s|%s)%s$" % (_STACJONARNY, _KOMORKOWY, _WEWNETRZNY))
RE_NIP = re.compile(r"^\d{10}$")
RE_REGON = re.compile(r"^\d{9}$|^\d{14}$")
RE_TERYT = re.compile(r"^\d{7}$")


def _wartosci(pole):
    """Rozbija pole wielowartościowe po kanonicznym rozdzielniku."""
    tekst = (pole or "").strip()
    if not tekst:
        return []
    return [w.strip() for w in tekst.split(";") if w.strip()]


def czy_kanoniczny_telefon(pole):
    """Czy pole telefonu (jedna lub kilka wartości) jest w postaci kanonicznej."""
    wartosci = _wartosci(pole)
    return bool(wartosci) and all(RE_TELEFON.match(w) for w in wartosci)


def czy_kanoniczny_nip(pole):
    return bool(pole) and bool(RE_NIP.match(pole.strip()))


def czy_kanoniczny_regon(pole):
    return bool(pole) and bool(RE_REGON.match(pole.strip()))


def czy_kanoniczny_teryt(pole):
    return bool(pole) and bool(RE_TERYT.match(pole.strip()))


def kanoniczny_telefon(wartosc):
    """Sprowadza telefon do postaci kanonicznej z rozdzielnikiem `; ` (pkt 101).

    Rozbiór numerów bierzemy z modułu korekt (jedno miejsce prawdy o kształcie
    numeru), a rozdzielnik ujednolicamy do średnika — wzór wyszukiwarki i zapis
    w bazie muszą mówić tym samym.
    """
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "korekty"))
    from pola_tekstowe import kanoniczny_telefon as _kanoniczny  # noqa: PLC0415
    wynik = _kanoniczny(wartosc)
    if not wynik:
        return ""
    return ROZDZIELNIK.join(czlon.strip() for czlon in wynik.split(",") if czlon.strip())


# Pola kart objęte wartą i sprawdzian każdego z nich.
POLA_KART = (
    ("telefon", czy_kanoniczny_telefon),
    ("faks", czy_kanoniczny_telefon),
    ("nip", czy_kanoniczny_nip),
    ("regon", czy_kanoniczny_regon),
    ("teryt_siedziby", czy_kanoniczny_teryt),
    ("teryt_jednostki", czy_kanoniczny_teryt),
)


def warta_formatow(baza, sufit_przykladow=20):
    """Zgłasza pola kart niezgodne z formatem kanonicznym. Pola puste pomija.

    Zwraca słownik: liczba niezgodnych na pole i przykłady (do `sufit_przykladow`
    łącznie). Warta zgłasza zarzut, nie kasuje wartości (WYMAGANIA-STALE.md 1.1).
    """
    kolumny = {w[1] for w in baza.execute("PRAGMA table_info('karty')")}
    liczby = {}
    przyklady = []
    for pole, sprawdzian in POLA_KART:
        if pole not in kolumny:
            continue
        for ident, wartosc in baza.execute(
            "SELECT id, %s FROM karty WHERE IFNULL(%s,'') <> ''" % (pole, pole)
        ):
            if sprawdzian(wartosc):
                continue
            liczby[pole] = liczby.get(pole, 0) + 1
            if len(przyklady) < sufit_przykladow:
                przyklady.append({"id": ident, "pole": pole, "wartosc": wartosc})
    return {"niezgodne": liczby, "razem": sum(liczby.values()), "przyklady": przyklady}
