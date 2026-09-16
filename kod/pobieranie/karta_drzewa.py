"""Rozbiór karty instytucji z drzewa katalogowego na pola i tekst."""

import html
import re

ZNACZNIK = re.compile(r"<[^>]+>")
ODSTEP = re.compile(r"[ \t ]+")


def _tekst(fragment):
    t = fragment.replace("&nbsp;", " ")
    t = re.sub(r"<br\s*/?>", "\n", t, flags=re.I)
    t = re.sub(r"</(p|div|h4|li)>", "\n", t, flags=re.I)
    t = ZNACZNIK.sub("", t)
    t = html.unescape(t)
    t = ODSTEP.sub(" ", t)
    t = "\n".join(w.strip() for w in t.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def _akapity(fragment):
    return re.findall(r"<p\b[^>]*>(.*?)</p>", fragment, re.S | re.I)


def _po_etykiecie(akapit, etykieta):
    m = re.search(
        r"<strong>\s*%s\s*</strong>(.*?)(?=<strong>|$)" % re.escape(etykieta),
        akapit,
        re.S | re.I,
    )
    return _tekst(m.group(1)).strip(" ,;") if m else ""


def rozbierz(fragment):
    """Zwraca pola jednej karty: nazwa, adres, łączność, rachunki, uwagi, tekst."""
    karta = {}
    m = re.search(r"<h4>(.*?)</h4>", fragment, re.S | re.I)
    karta["nazwa"] = _tekst(m.group(1)) if m else ""

    karta["uwagi"] = [
        _tekst(u) for u in re.findall(r'class="qtip-sel"[^>]*data="(.*?)"', fragment, re.S)
    ]

    ulica = kod = miejscowosc = ""
    for akapit in _akapity(fragment):
        if "<strong>" in akapit or "mailto:" in akapit or "href=" in akapit:
            continue
        wiersze = [w for w in _tekst(akapit).split("\n") if w]
        if not wiersze:
            continue
        if len(wiersze) >= 2:
            ulica = wiersze[0]
            ogon = wiersze[1]
        else:
            ogon = wiersze[0]
        m = re.match(r"^(\d{2}-\d{3})\s+(.+)$", ogon)
        if m:
            kod, miejscowosc = m.group(1), m.group(2)
        elif not ulica:
            ulica = ogon
        break
    karta["ulica"] = ulica
    karta["kod_pocztowy"] = kod
    karta["miejscowosc"] = miejscowosc

    telefon = faks = rachunki = ""
    for akapit in _akapity(fragment):
        if not telefon:
            telefon = _po_etykiecie(akapit, "tel:")
        if not faks:
            faks = _po_etykiecie(akapit, "fax:")
        if not rachunki and re.search(r"<strong>\s*rachunek", akapit, re.I):
            rachunki = _tekst(akapit)
    karta["telefon"] = telefon
    karta["faks"] = faks
    karta["rachunki"] = rachunki

    karta["email"] = sorted(
        {html.unescape(a) for a in re.findall(r'href="mailto:([^"]+)"', fragment)}
    )
    karta["www"] = []
    for adres in re.findall(r'href="(https?://[^"]+)"', fragment):
        adres = html.unescape(adres)
        if adres not in karta["www"]:
            karta["www"].append(adres)

    karta["tekst"] = _tekst(fragment)
    return karta
