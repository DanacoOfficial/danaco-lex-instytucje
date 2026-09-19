"""Odczyt rejestrów TERC i SIMC (GUS) — dowód dla poprawek TERYT (pkt 12, 100).

Pliki pobrane procedurą z pamięci projektu (`teryt-pobieranie.md`) i złożone w
katalogu danych roboczych części 5: `rejestry/TERC_Urzedowy_*.csv` oraz
`rejestry/SIMC_Urzedowy_*.csv` (separator średnik, UTF-8 z BOM, stan 2026-01-01).
Czytane tylko do odczytu — to dowód urzędowy, nie dane instytucji.

TERC: WOJ;POW;GMI;RODZ;NAZWA;NAZWA_DOD;STAN_NA
SIMC: WOJ;POW;GMI;RODZ_GMI;RM;MZ;NAZWA;SYM;SYMPOD;STAN_NA
"""

import csv
import glob
import os
import unicodedata

KATALOG = ("/danaco/projekty/danaco-lex-instytucje/.dane-robocze/czesc-5/rejestry")


def _plik(wzor):
    trafienia = sorted(glob.glob(os.path.join(KATALOG, wzor)))
    if not trafienia:
        raise FileNotFoundError(
            f"brak rejestru {wzor} w {KATALOG} — pobierz procedurą z "
            "teryt-pobieranie.md")
    return trafienia[-1]


def norm(s):
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.lower().split())


def wczytaj_terc(sciezka=None):
    """Zwraca (woj, powiat, gmina): woj[WW]=nazwa, powiat[WWPP]=nazwa,
    gmina[WWPPGGR]=nazwa (nazwy dokładnie jak w rejestrze)."""
    sciezka = sciezka or _plik("TERC_Urzedowy_*.csv")
    woj, powiat, gmina = {}, {}, {}
    with open(sciezka, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            w, p, g, rodz = r["WOJ"], r["POW"], r["GMI"], r["RODZ"]
            nazwa = r["NAZWA"]
            if p == "" and g == "":
                woj[w] = nazwa
            elif g == "":
                powiat[w + p] = nazwa
            else:
                gmina[w + p + g + rodz] = nazwa
    return woj, powiat, gmina


def indeks_powiatow(woj, powiat):
    """(woj_norm, powiat_norm) -> kod WWPP — do kierunku nazwa→kod."""
    idx: dict = {}
    for kod4, nazwa in powiat.items():
        wn = norm(woj.get(kod4[:2], ""))
        idx.setdefault((wn, norm(nazwa)), set()).add(kod4)
    return idx


def wczytaj_simc(sciezka=None):
    """nazwa_norm miejscowości -> lista kodów gminy (WWPPGGR) z rejestru SIMC."""
    sciezka = sciezka or _plik("SIMC_Urzedowy_*.csv")
    idx: dict = {}
    with open(sciezka, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            kod = r["WOJ"] + r["POW"] + r["GMI"] + r["RODZ_GMI"]
            idx.setdefault(norm(r["NAZWA"]), []).append({
                "gmina7": kod, "woj": r["WOJ"], "pow": r["POW"],
                "nazwa": r["NAZWA"], "sym": r["SYM"]})
    return idx
