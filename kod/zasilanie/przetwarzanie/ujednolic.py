"""Sprowadza pobrane rejestry do wspólnej postaci: lista wierszy, wiersz to lista komórek.

Arkusze i dokumenty biurowe idą przez LibreOffice, PDF przez pdftotext z zachowaniem
układu, HTML przez parser ze standardowej biblioteki. Wynik ląduje w katalogu `tabele`
jako JSON — dopiero na nim pisze się odwzorowanie kolumn, osobne dla każdego źródła.
"""

import html
import html.parser
import json
import re
import os
import subprocess
import sys

KATALOG = os.path.dirname(os.path.abspath(__file__))
SUROWE = os.path.join(KATALOG, "surowe")
TABELE = os.path.join(KATALOG, "tabele")
ROBOCZY = os.path.join(KATALOG, "konwersja")
SOFFICE = "/danaco/programy/bin/soffice"


class CzytnikTabel(html.parser.HTMLParser):
    """Wyjmuje zawartość znaczników table z dokumentu HTML."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tabele = []
        self.stos = []
        self.wiersz = None
        self.komorka = None

    def handle_starttag(self, znacznik, atrybuty):
        if znacznik == "table":
            self.stos.append([])
        elif znacznik == "tr" and self.stos:
            self.wiersz = []
        elif znacznik in ("td", "th") and self.wiersz is not None:
            self.komorka = []

    def handle_endtag(self, znacznik):
        if znacznik == "table" and self.stos:
            self.tabele.append(self.stos.pop())
        elif znacznik == "tr" and self.wiersz is not None and self.stos:
            self.stos[-1].append(self.wiersz)
            self.wiersz = None
        elif znacznik in ("td", "th") and self.komorka is not None:
            self.wiersz.append(" ".join("".join(self.komorka).split()))
            self.komorka = None
        elif znacznik == "br" and self.komorka is not None:
            self.komorka.append("\n")

    def handle_data(self, tekst):
        if self.komorka is not None:
            self.komorka.append(tekst)


def przez_libreoffice(sciezka, docelowy):
    """Konwersja dokumentu biurowego. Zwraca ścieżkę pliku wynikowego albo None."""
    os.makedirs(ROBOCZY, exist_ok=True)
    wynik = subprocess.run(
        [SOFFICE, "--headless", "--convert-to", docelowy, "--outdir", ROBOCZY, sciezka],
        capture_output=True, text=True, timeout=300,
    )
    trzon = os.path.splitext(os.path.basename(sciezka))[0]
    kandydat = os.path.join(ROBOCZY, "%s.%s" % (trzon, docelowy.split(":")[0]))
    if os.path.exists(kandydat):
        return kandydat
    sys.stderr.write("konwersja %s nie dała wyniku: %s\n" % (sciezka, wynik.stderr[:200]))
    return None


def z_arkusza(sciezka):
    import openpyxl

    if not sciezka.endswith(".xlsx"):
        sciezka = przez_libreoffice(sciezka, "xlsx")
        if not sciezka:
            return []
    skoroszyt = openpyxl.load_workbook(sciezka, data_only=True)
    wiersze = []
    for arkusz in skoroszyt.worksheets:
        for wiersz in arkusz.iter_rows(values_only=True):
            wiersze.append([("" if k is None else str(k)).strip() for k in wiersz])
    return wiersze


def z_dokumentu(sciezka):
    """Dokument tekstowy: bierzemy z niego tabele, bo rejestry są zawsze tabelą."""
    przetworzony = przez_libreoffice(sciezka, "html")
    if not przetworzony:
        return []
    return z_html(przetworzony)


def z_html(sciezka):
    with open(sciezka, encoding="utf-8", errors="replace") as plik:
        tresc = plik.read()
    czytnik = CzytnikTabel()
    czytnik.feed(tresc)
    wiersze = []
    for tabela in czytnik.tabele:
        if len(tabela) < 3:
            continue
        # Stopka metrykalna BIP też jest tabelą; z wykazem nie ma wspólnego nic
        # poza znacznikiem.
        tresc_tabeli = " ".join(k for w in tabela for k in w)
        if "Podmiot udostępniający informację" in tresc_tabeli:
            continue
        wiersze.extend(tabela)
        wiersze.append(["---"])
    if wiersze:
        return wiersze
    # Część BIP-ów podaje wykaz akapitami, nie tabelą. Zdejmujemy znaczniki
    # i zostawiamy same linie — pozycje rozpoznaje dopiero odwzorowanie.
    tresc = re.sub(r"(?is)<(script|style).*?</\1>", " ", tresc)
    tekst = html.unescape(re.sub(r"(?s)<[^>]+>", "\n", tresc))
    return [[linia.strip()] for linia in tekst.splitlines() if linia.strip()]


def rynny(linie, najmniejsza=2):
    """Zwraca zakresy kolumn rozdzielone pionowymi pasmami spacji.

    Rejestr w PDF nie niesie struktury tabeli, ale `pdftotext -layout` zachowuje
    położenie znaków. Kolumna to pasmo, w którym choć jeden wiersz ma treść;
    pasmo puste we wszystkich wierszach strony jest rynną między kolumnami.
    """
    szerokosc = max((len(w) for w in linie), default=0)
    zajete = [False] * szerokosc
    for linia in linie:
        for numer, znak in enumerate(linia):
            if znak != " ":
                zajete[numer] = True
    zakresy = []
    poczatek = None
    pusto = 0
    for numer in range(szerokosc):
        if zajete[numer]:
            if poczatek is None:
                poczatek = numer
            pusto = 0
        else:
            pusto += 1
            if poczatek is not None and pusto >= najmniejsza:
                zakresy.append((poczatek, numer - pusto + 1))
                poczatek = None
    if poczatek is not None:
        zakresy.append((poczatek, szerokosc))
    return zakresy


def z_pdf(sciezka):
    """PDF rozbijamy na kolumny wedle rynien, osobno dla każdej strony."""
    wynik = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", sciezka, "-"],
        capture_output=True, text=True, timeout=300,
    )
    wiersze = []
    for strona in wynik.stdout.split("\f"):
        linie = strona.splitlines()
        if not any(linia.strip() for linia in linie):
            continue
        zakresy = rynny(linie)
        for linia in linie:
            komorki = [linia[a:b].rstrip() for a, b in zakresy]
            if any(k.strip() for k in komorki):
                wiersze.append(komorki)
            elif len(linia) <= 2:
                # Wiersz pusty bez żadnego znaku rozdziela pozycje rejestru;
                # wiersz wypełniony samymi spacjami biegnie wewnątrz pozycji.
                wiersze.append(["---pusty---"])
        wiersze.append(["---strona---"])
    return wiersze


CZYTNIKI = {
    ".xlsx": z_arkusza, ".xls": z_arkusza, ".xlsm": z_arkusza, ".ods": z_arkusza,
    ".doc": z_dokumentu, ".docx": z_dokumentu, ".rtf": z_dokumentu,
    ".html": z_html, ".htm": z_html, ".pdf": z_pdf,
}


def main():
    os.makedirs(TABELE, exist_ok=True)
    pliki = sys.argv[1:] or sorted(os.listdir(SUROWE))
    for nazwa in pliki:
        sciezka = os.path.join(SUROWE, nazwa)
        rozszerzenie = os.path.splitext(nazwa)[1].lower()
        czytnik = CZYTNIKI.get(rozszerzenie)
        if not czytnik or not os.path.getsize(sciezka):
            print("pomijam", nazwa)
            continue
        try:
            wiersze = czytnik(sciezka)
        except Exception as blad:
            print("blad", nazwa, blad)
            continue
        cel = os.path.join(TABELE, os.path.splitext(nazwa)[0] + ".json")
        with open(cel, "w", encoding="utf-8") as plik:
            json.dump(wiersze, plik, ensure_ascii=False)
        print("%-45s %5d wierszy" % (nazwa, len(wiersze)))


if __name__ == "__main__":
    main()
