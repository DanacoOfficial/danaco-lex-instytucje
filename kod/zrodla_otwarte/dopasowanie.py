"""Dopasowanie kart do Katalogu Podmiotów Publicznych (pkt 103, wchłania 28).

Kolejność dopasowania Operatora: **po NIP, po REGON, a w braku — po nazwie
i obszarze** (TERYT/gmina). Obejmuje wszystkie karty, także te bez `zrodlo_id`,
dziś poza zasięgiem biegu (18 008 kart, pkt 28). Karta bez dopasowania idzie do
źródła „strona instytucji" (pkt 103) — tu ją tylko odnotowujemy jako niedopasowaną.
"""

import os
import sys

_TU = os.path.dirname(os.path.abspath(__file__))
_KOD = os.path.dirname(_TU)
for _p in (os.path.join(_KOD, "szukaj"),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from normalizacja import bez_znakow  # noqa: E402


def _norm(tekst):
    return bez_znakow((tekst or "").strip().lower())


def indeks_po_nazwie(rekordy_kpp):
    """nazwa_norm → lista rekordów KPP (rozstrzyganie po gminie w dopasowaniu)."""
    indeks = {}
    for rekord in rekordy_kpp:
        indeks.setdefault(_norm(rekord["nazwa"]), []).append(rekord)
    return indeks


def dopasuj_karte(karta, indeks, indeks_nazw=None):
    """Zwraca (rekord_kpp, metoda) albo (None, "brak").

    `karta` — słownik z nip, regon, nazwa, nazwa_norm, gmina, powiat,
    wojewodztwo, miejscowosc. `indeks` — z `kpp.indeksuj`.
    """
    nip = "".join(ch for ch in (karta.get("nip") or "") if ch.isdigit())
    if nip and nip in indeks["nip"]:
        return indeks["nip"][nip], "nip"
    regon = "".join(ch for ch in (karta.get("regon") or "") if ch.isdigit())
    if regon and regon in indeks["regon"]:
        return indeks["regon"][regon], "regon"
    if indeks_nazw is not None:
        nazwa = karta.get("nazwa_norm") or _norm(karta.get("nazwa"))
        kandydaci = indeks_nazw.get(nazwa, [])
        if len(kandydaci) == 1:
            return kandydaci[0], "nazwa"
        gmina = _norm(karta.get("gmina"))
        miejscowosc = _norm(karta.get("miejscowosc"))
        for obszar, metoda in ((gmina, "nazwa+gmina"), (miejscowosc, "nazwa+miejscowosc")):
            if not obszar:
                continue
            zgodni = [k for k in kandydaci if _norm(k["gmina"]) == obszar
                      or _norm(k["miejscowosc"]) == obszar]
            if len(zgodni) == 1:
                return zgodni[0], metoda
    return None, "brak"


def dopasuj(karty, indeks, indeks_nazw=None):
    """Dopasowuje wiele kart. Zwraca (dopasowania, niedopasowane, licznik_metod)."""
    dopasowania = {}
    niedopasowane = []
    licznik = {}
    for karta in karty:
        rekord, metoda = dopasuj_karte(karta, indeks, indeks_nazw)
        licznik[metoda] = licznik.get(metoda, 0) + 1
        if rekord is None:
            niedopasowane.append(karta.get("id"))
        else:
            dopasowania[karta.get("id")] = {"kpp": rekord, "metoda": metoda}
    return dopasowania, niedopasowane, licznik
