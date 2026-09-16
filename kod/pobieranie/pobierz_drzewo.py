"""Pobranie katalogu instytucji i kart jednostek z drzewa katalogowego.

Wyjście: katalog.json (grupa, podgrupa, liść) oraz karty.jsonl na liść.
Bieg jest wznawialny: liść z gotowym plikiem i znacznikiem końca jest pomijany.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from karta_drzewa import rozbierz  # noqa: E402

# Adres wykazu, z którego pobieramy drzewo, nie jest wpisany w kod: podaje go
# Operator przy uruchomieniu (`--zrodlo`) albo zmienna środowiskowa. Repozytorium
# nie niesie odnośników do cudzych serwisów, także w warstwie kodowej.
BAZA = os.environ.get("DANACO_ZRODLO_DRZEWA", "")
NAGLOWKI = {"User-Agent": "danaco-lex-instytucje/1.0 (+kontakt: support@danaco-group.pl)"}


def pobierz(adres, prob=4, odstep=0.6):
    ostatni = None
    for numer in range(prob):
        try:
            zadanie = urllib.request.Request(adres, headers=NAGLOWKI)
            with urllib.request.urlopen(zadanie, timeout=45) as odp:
                tresc = odp.read().decode("utf-8", "replace")
            time.sleep(odstep)
            return tresc
        except (urllib.error.URLError, OSError) as blad:
            ostatni = blad
            time.sleep(2 + 3 * numer)
    raise RuntimeError("nie pobrano %s: %s" % (adres, ostatni))


class DrzewoKatalogu(HTMLParser):
    """Składa zagnieżdżoną listę katalogu z kolumny lewej."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stos = [[]]
        self.biezacy = None

    def handle_starttag(self, znacznik, atrybuty):
        atr = dict(atrybuty)
        if znacznik == "ul":
            self.stos.append([])
        elif znacznik == "a" and atr.get("name") == "treeTabLink":
            self.biezacy = {"nazwa": "", "tree": "", "dzieci": []}
            href = atr.get("href", "")
            m = re.search(r"treeName=([A-Za-z0-9_]+)", href)
            if m:
                self.biezacy["tree"] = m.group(1)
            self.stos[-1].append(self.biezacy)

    def handle_data(self, dane):
        if self.biezacy is not None and dane.strip():
            self.biezacy["nazwa"] += dane.strip()

    def handle_endtag(self, znacznik):
        if znacznik == "a":
            self.biezacy = None
        elif znacznik == "ul":
            dzieci = self.stos.pop()
            if not self.stos:
                self.stos = [dzieci]
            elif self.stos[-1]:
                self.stos[-1][-1]["dzieci"] = dzieci
            else:
                self.stos[-1].extend(dzieci)


def katalog(html_drzewa):
    lewa = html_drzewa[html_drzewa.find("<body") : html_drzewa.find("right-column")]
    lewa = lewa[lewa.find("<ul") :]
    parser = DrzewoKatalogu()
    parser.feed(lewa)
    return parser.stos[0]


def liscie(galezie, grupa=None, podgrupa=None):
    wynik = []
    for galaz in galezie:
        if galaz["tree"]:
            wynik.append(
                {
                    "tree": galaz["tree"],
                    "nazwa": galaz["nazwa"],
                    "grupa": grupa or galaz["nazwa"],
                    "podgrupa": podgrupa or "",
                }
            )
        else:
            wynik += liscie(
                galaz["dzieci"],
                grupa or galaz["nazwa"],
                galaz["nazwa"] if grupa else "",
            )
    return wynik


def pozycje_strony(html_listy):
    prawa = html_listy[html_listy.find("right-column") :]
    pozycje = []
    for blok in re.findall(r'<div class="item">(.*?)</div>', prawa, re.S):
        m = re.search(
            r"institutionsStructureTreeResultSite\?id=(\d+)&(?:amp;)?kind=([A-Za-z0-9_]+)", blok
        )
        if not m:
            continue
        nazwa = re.search(r"<a[^>]*>(.*?)</a>", blok, re.S)
        pozycje.append(
            {
                "id": int(m.group(1)),
                "kind": m.group(2),
                "nazwa": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", nazwa.group(1))).strip()
                if nazwa
                else "",
            }
        )
    ostatnia = [int(x) for x in re.findall(r"pageNumber=(\d+)", prawa)]
    return pozycje, max(ostatnia) if ostatnia else 0


def bloki_komorek(html_karty):
    """Wycina ukryte karty komórek, licząc zagnieżdżenie znaczników span."""
    otwarcie = '<span name="data" style="display:none">'
    bloki = []
    poczatek = html_karty.find(otwarcie)
    while poczatek >= 0:
        kursor = poczatek + len(otwarcie)
        glebokosc = 1
        while glebokosc:
            nastepny = re.compile(r"<span\b|</span>").search(html_karty, kursor)
            if not nastepny:
                return bloki
            glebokosc += 1 if nastepny.group(0) == "<span" else -1
            kursor = nastepny.end()
        bloki.append(html_karty[poczatek + len(otwarcie) : kursor - len("</span>")])
        poczatek = html_karty.find(otwarcie, kursor)
    return bloki


def karta_jednostki(html_karty, lisc, pozycja):
    prawa = html_karty[html_karty.find("powrót do listy instytucji") :]
    poczatek = prawa.find("<h4>")
    if poczatek < 0:
        return None
    poczatek = prawa.rfind("<div>", 0, poczatek)
    granica = prawa.find('<div class="item">', poczatek)
    glowna = prawa[poczatek : granica if granica > 0 else len(prawa)]
    rekord = rozbierz(glowna)
    rekord["zrodlo_id"] = pozycja["id"]
    rekord["kind"] = pozycja["kind"]
    rekord["tree"] = lisc["tree"]
    rekord["grupa"] = lisc["grupa"]
    rekord["podgrupa"] = lisc["podgrupa"]
    rekord["rodzaj_katalogu"] = lisc["nazwa"]
    rekord["zrodlo_url"] = "%s/institutionsStructureTreeResultSite?id=%d&kind=%s" % (
        BAZA,
        pozycja["id"],
        pozycja["kind"],
    )
    if not rekord["nazwa"]:
        rekord["nazwa"] = pozycja["nazwa"]

    komorki = [rozbierz(blok) for blok in bloki_komorek(html_karty) if "<h4>" in blok]
    rekord["komorki"] = komorki

    powiazania = []
    ogon = prawa[granica:] if granica > 0 else ""
    for m in re.finditer(
        r'href="[^"]*institutionsStructureTreeResultSite\?id=(\d+)&(?:amp;)?kind=([A-Za-z0-9_]+)[^"]*"[^>]*>(.*?)</a>',
        ogon,
        re.S,
    ):
        powiazania.append(
            {
                "id": int(m.group(1)),
                "kind": m.group(2),
                "nazwa": re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(3))).strip(),
            }
        )
    rekord["powiazania"] = powiazania
    return rekord


def wykaz_liscia(lisc, katalog_wyjscia, odstep):
    """Wykaz pozycji liścia, zapamiętany na dysku — strony wykazu bywają kosztowne."""
    zapas = os.path.join(katalog_wyjscia, "%s.wykaz.json" % lisc["tree"])
    if os.path.exists(zapas):
        with open(zapas, encoding="utf-8") as plik:
            return json.load(plik)
    pozycje = []
    strona = 0
    while True:
        html_listy = pobierz(
            "%s/institutionsStructureTree?treeName=%s&pageNumber=%d" % (BAZA, lisc["tree"], strona),
            odstep=odstep,
        )
        czesc, ostatnia = pozycje_strony(html_listy)
        pozycje += czesc
        if strona >= ostatnia:
            break
        strona += 1
    with open(zapas, "w", encoding="utf-8") as plik:
        json.dump(pozycje, plik, ensure_ascii=False)
    return pozycje


def pobierz_lisc(lisc, katalog_wyjscia, odstep, udzial=None):
    """Pobiera liść w całości albo jego część — udział (numer, ile) dzieli wykaz."""
    if udzial:
        plik = os.path.join(katalog_wyjscia, "%s.czesc%d-%d.jsonl" % (lisc["tree"], udzial[0], udzial[1]))
    else:
        plik = os.path.join(katalog_wyjscia, "%s.jsonl" % lisc["tree"])
    znacznik = plik + ".gotowe"
    if os.path.exists(znacznik):
        return 0
    pozycje = wykaz_liscia(lisc, katalog_wyjscia, odstep)
    widziane = set()
    with open(plik, "w", encoding="utf-8") as wyjscie:
        for numer, pozycja in enumerate(pozycje):
            klucz = (pozycja["id"], pozycja["kind"])
            if klucz in widziane:
                continue
            widziane.add(klucz)
            if udzial and numer % udzial[1] != udzial[0]:
                continue
            html_karty = pobierz(
                "%s/institutionsStructureTreeResultSite?id=%d&kind=%s&pageNumber=0&treeNameToSelect=%s"
                % (BAZA, pozycja["id"], pozycja["kind"], lisc["tree"]),
                odstep=odstep,
            )
            rekord = karta_jednostki(html_karty, lisc, pozycja)
            if rekord is None:
                continue
            wyjscie.write(json.dumps(rekord, ensure_ascii=False) + "\n")
    with open(znacznik, "w"):
        pass
    return len(widziane)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wyjscie", required=True)
    parser.add_argument(
        "--zrodlo",
        default="",
        help="adres wykazu instytucji; bez niego bieg nie ruszy "
        "(można podać zmienną DANACO_ZRODLO_DRZEWA)",
    )
    parser.add_argument("--odstep", type=float, default=0.5)
    parser.add_argument("--tylko", default="")
    parser.add_argument("--udzial", default="", help="numer/ile — pobranie części wykazu liścia")
    argumenty = parser.parse_args()

    global BAZA
    BAZA = (argumenty.zrodlo or BAZA).rstrip("/")
    if not BAZA:
        raise SystemExit(
            "nie wskazano źródła wykazu — podaj --zrodlo albo DANACO_ZRODLO_DRZEWA"
        )
    os.makedirs(argumenty.wyjscie, exist_ok=True)
    drzewo = katalog(pobierz("%s/institutionsStructureTree" % BAZA, odstep=argumenty.odstep))
    wykaz = liscie(drzewo)
    with open(os.path.join(argumenty.wyjscie, "katalog.json"), "w", encoding="utf-8") as plik:
        json.dump({"drzewo": drzewo, "liscie": wykaz}, plik, ensure_ascii=False, indent=1)
    wybrane = {x for x in argumenty.tylko.split(",") if x}
    for numer, lisc in enumerate(wykaz, 1):
        if wybrane and lisc["tree"] not in wybrane:
            continue
        udzial = None
        if argumenty.udzial:
            numer, ile_czesci = argumenty.udzial.split("/")
            udzial = (int(numer), int(ile_czesci))
        ile = pobierz_lisc(lisc, argumenty.wyjscie, argumenty.odstep, udzial)
        print("%3d/%d %-12s %-55s %5d" % (numer, len(wykaz), lisc["tree"], lisc["nazwa"][:55], ile), flush=True)


if __name__ == "__main__":
    main()
