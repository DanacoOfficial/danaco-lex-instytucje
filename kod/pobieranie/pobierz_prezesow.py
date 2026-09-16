"""Odczyt kierownictwa sądów ze stron własnych i biuletynów informacji publicznej.

Dla każdego sądu program szuka strony z kierownictwem, a na niej funkcji prezesa,
wiceprezesa i dyrektora wraz z imieniem i nazwiskiem. Zapisuje wyłącznie odczyty
pewne — funkcja i nazwisko w jednym miejscu tekstu — wraz z adresem strony.
"""

import argparse
import html
import json
import os
import re
import sqlite3
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

NAGLOWKI = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) danaco-lex-instytucje/1.0",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "pl,en;q=0.7",
}
ETYKIETY = re.compile(
    r"(?i)(kierownictw|prezes|wiceprezes|struktur|o[\s\-]s[aą]dzie|informacje[\s\-]o[\s\-]s[aą]dzie"
    r"|w[lł]adze|dyrektor|kadra)"
)
SCIEZKI = (
    "/kierownictwo",
    "/informacje-o-sadzie/kierownictwo",
    "/o-sadzie/kierownictwo",
    "/sad/kierownictwo",
    "/informacje/kierownictwo",
    "/prezes",
    "/o-sadzie",
    "/informacje-o-sadzie",
)
OGON_NAZWY = r"(?:\s+(?:[a-ząćęłńóśźż]+|[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]*(?=\s+(?:w|we)\b)))*"
FUNKCJE = (
    ("prezes", r"(?i:(?<!wice)prezes\s+s[aą]du)" + OGON_NAZWY),
    ("wiceprezes", r"(?i:wiceprezes\s+s[aą]du)" + OGON_NAZWY),
    ("dyrektor", r"(?i:dyrektor\s+s[aą]du)" + OGON_NAZWY),
)
CZLON = r"[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]{2,}(?:-[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)?"
OSOBA = re.compile(r"\b(%s)\s+(%s)(?:\s+(%s))?\b" % (CZLON, CZLON, CZLON))
ZNACZNIK = re.compile(r"<[^>]+>")
KONTEKST = 140
NIE_NAZWISKO = {
    "dane", "sad", "sadu", "sady", "wydzial", "biuro", "kontakt", "kontaktowe", "informacje",
    "adres", "telefon", "sekretariat", "oddzial", "referat", "godziny", "strona", "portal",
    "ogloszenia", "konta", "rachunki", "skargi", "wnioski", "zespol", "obslugi", "interesantow",
    "okregowego", "rejonowego", "apelacyjnego", "sprawy", "pomoc", "prawna", "deklaracja",
    "dostepnosc", "dostepnosci", "menu", "serwisu", "mapa", "ochrona", "danych", "osobowych",
    "elektroniczna", "skrzynka", "podawcza", "zamowienia", "publiczne", "praca", "oferty",
}

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "imiona.json"), encoding="utf-8") as _plik:
    IMIONA = set(json.load(_plik))

_luzny = ssl.create_default_context()
_luzny.check_hostname = False
_luzny.verify_mode = ssl.CERT_NONE


def pobierz(adres, limit_b=900_000):
    zadanie = urllib.request.Request(adres, headers=NAGLOWKI)
    for kontekst in (None, _luzny):
        try:
            with urllib.request.urlopen(zadanie, timeout=25, context=kontekst) as odp:
                typ = odp.headers.get("Content-Type", "")
                if "html" not in typ and typ:
                    return ""
                dane = odp.read(limit_b)
            return dane.decode("utf-8", "replace")
        except (urllib.error.URLError, OSError, ValueError):
            continue
    return ""


def na_tekst(strona):
    tresc = re.sub(r"(?is)<(script|style|nav|footer).*?</\1>", " ", strona)
    tresc = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d|td|tr)>", "\n", tresc)
    tresc = ZNACZNIK.sub(" ", tresc)
    tresc = html.unescape(tresc)
    return re.sub(r"[ \t\u00a0]+", " ", tresc)


def odnosniki(strona, adres):
    wynik = []
    for dopasowanie in re.finditer(
        r"<a[^>]*href=[\"']([^\"'#]+)[\"'][^>]*>(.{0,400}?)</a>", strona, re.S | re.I
    ):
        etykieta = html.unescape(ZNACZNIK.sub(" ", dopasowanie.group(2))).strip()
        if not ETYKIETY.search(etykieta) and not ETYKIETY.search(dopasowanie.group(1)):
            continue
        cel = urllib.parse.urljoin(adres, dopasowanie.group(1))
        if urllib.parse.urlparse(cel).netloc != urllib.parse.urlparse(adres).netloc:
            continue
        if cel not in wynik:
            wynik.append(cel)
    return wynik


def poprawne_nazwisko(nazwisko):
    uproszczone = (
        nazwisko.lower()
        .translate(str.maketrans("ąćęłńóśźż", "acelnoszz"))
        .split("-")[0]
    )
    return uproszczone not in NIE_NAZWISKO


def osoba_w_oknie(okno):
    """Pierwsza para „imię nazwisko” w oknie tekstu, imię z wykazu imion."""
    for dopasowanie in OSOBA.finditer(okno):
        czlony = [c for c in dopasowanie.groups() if c]
        if czlony[0] not in IMIONA:
            continue
        nazwisko = czlony[2] if len(czlony) == 3 and czlony[1] in IMIONA else czlony[1]
        if not poprawne_nazwisko(nazwisko):
            continue
        return czlony[0], nazwisko
    return None


def wyczytaj_osoby(tekst, adres):
    """Wyszukuje funkcje kierownicze wraz z osobą, która je pełni."""
    znalezione = {}
    for rola, wzorzec in FUNKCJE:
        for dopasowanie in re.finditer(wzorzec, tekst):
            po = tekst[dopasowanie.end() : dopasowanie.end() + KONTEKST]
            po = re.split(r"(?i)\b(wiceprezes|prezes|dyrektor|kierownik|przewodnicz|rzecznik)", po)[0]
            osoba = osoba_w_oknie(po)
            if osoba is None:
                przed = tekst[max(0, dopasowanie.start() - KONTEKST) : dopasowanie.start()]
                przed = re.split(r"(?i)\b(wiceprezes|prezes|dyrektor|kierownik|przewodnicz|rzecznik)", przed)[-1]
                osoba = osoba_w_oknie(przed[::-1][:KONTEKST][::-1])
            if osoba is None or rola in znalezione:
                continue
            if any(
                (wpis["imie"], wpis["nazwisko"]) == osoba for wpis in znalezione.values()
            ):
                continue
            znalezione[rola] = {
                "funkcja": {
                    "prezes": "Prezes Sądu",
                    "wiceprezes": "Wiceprezes Sądu",
                    "dyrektor": "Dyrektor Sądu",
                }[rola],
                "imie": osoba[0],
                "nazwisko": osoba[1],
                "zrodlo_url": adres,
            }
    return list(znalezione.values())


def zbadaj_sad(nazwa, www, odstep):
    """Przechodzi stronę sądu i podstrony z kierownictwem, aż znajdzie prezesa."""
    if not www:
        return []
    adres = www if www.startswith("http") else "https://" + www
    strona = pobierz(adres)
    if not strona:
        return []
    odwiedzone = {adres}
    osoby = wyczytaj_osoby(na_tekst(strona), adres)
    if any(o["funkcja"] == "Prezes Sądu" for o in osoby):
        return osoby

    korzen = "%s://%s" % (urllib.parse.urlparse(adres).scheme, urllib.parse.urlparse(adres).netloc)
    kolejka = odnosniki(strona, adres)[:10] + [korzen + s for s in SCIEZKI]
    glebokosc = {cel: 1 for cel in kolejka}
    while kolejka and len(odwiedzone) <= 18:
        cel = kolejka.pop(0)
        if cel in odwiedzone:
            continue
        odwiedzone.add(cel)
        time.sleep(odstep)
        podstrona = pobierz(cel)
        if not podstrona:
            continue
        for znaleziona in wyczytaj_osoby(na_tekst(podstrona), cel):
            if not any(o["funkcja"] == znaleziona["funkcja"] for o in osoby):
                osoby.append(znaleziona)
        if any(o["funkcja"] == "Prezes Sądu" for o in osoby):
            break
        if glebokosc.get(cel, 1) < 2:
            for dalszy in odnosniki(podstrona, cel)[:6]:
                if dalszy not in odwiedzone and dalszy not in glebokosc:
                    glebokosc[dalszy] = glebokosc.get(cel, 1) + 1
                    kolejka.append(dalszy)
    return osoby


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baza", required=True)
    parser.add_argument("--wyjscie", required=True)
    parser.add_argument("--odstep", type=float, default=0.3)
    parser.add_argument("--udzial", default="")
    parser.add_argument("--limit", type=int, default=0)
    argumenty = parser.parse_args()

    baza = sqlite3.connect("file:%s?mode=ro" % argumenty.baza, uri=True)
    sady = baza.execute(
        """
        SELECT id, nazwa, www FROM karty
         WHERE rodzaj_zastany = 'sad' OR tree IN ('wsr_1','wso_2','wsa_3','sn_4','sadyadmin_5','nsa_6')
         ORDER BY id
        """
    ).fetchall()
    baza.close()

    if argumenty.udzial:
        numer, ile = (int(x) for x in argumenty.udzial.split("/"))
        sady = [s for i, s in enumerate(sady) if i % ile == numer]
    if argumenty.limit:
        sady = sady[: argumenty.limit]

    os.makedirs(os.path.dirname(os.path.abspath(argumenty.wyjscie)), exist_ok=True)
    with open(argumenty.wyjscie, "w", encoding="utf-8") as wyjscie:
        for ident, nazwa, www in sady:
            osoby = zbadaj_sad(nazwa, www, argumenty.odstep)
            wyjscie.write(
                json.dumps(
                    {"karta_id": ident, "nazwa": nazwa, "www": www, "osoby": osoby},
                    ensure_ascii=False,
                )
                + "\n"
            )
            wyjscie.flush()
            print(
                "%-60s %s"
                % (
                    nazwa[:60],
                    ", ".join("%s: %s %s" % (o["funkcja"], o["imie"], o["nazwisko"]) for o in osoby) or "—",
                ),
                flush=True,
            )


if __name__ == "__main__":
    main()
