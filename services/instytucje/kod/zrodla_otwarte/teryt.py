"""Rejestr TERYT z GUS — TERC (jednostki) i SIMC (miejscowości), pkt 29.

Plik źródłowy z datą, w repozytorium danych, w postaci CSV (XML wyklucza
`.gitignore`). Służy kontroli w bramce (warta części 1): kod siedziby istnieje,
nazwa gminy się zgadza, województwo i powiat zgodne z kartą — dziś 22 446 kodów
siedzib nigdy nie porównanych.

Tu mieszka wczytanie rejestru, pobranie i sama kontrola karty; wpięcie kontroli
w bramkę należy do części 1 (funkcje `zapewnij_rejestr`, `sprawdz_baze` gotowe do
wywołania z datą wersji bieżącej). Pobranie pełnego pliku z eteryt.stat.gov.pl nie
wymaga wskazania adresu — `pobierz` używa domyślnie publicznej strony eTeryt;
zmienna `DANACO_TERYT_ETERYT_URL` nadpisuje adres.

Bieg podmian (`kod/aktualizacja/przygotuj_podmiany.py`) tego rejestru NIE woła:
TERYT jest źródłem kontroli w bramce, nie źródłem podmian (zarzut R10). Rejestr
zapewnia bieg kwartalny przed bramką (`python3 -m kod.zrodla_otwarte.teryt
--zapewnij`) — pobiera wersję bieżącą, gdy jej brak (pkt 29, automatyka zależna);
sama bramka do sieci nie sięga.
"""

import argparse
import csv
import hashlib
import http.cookiejar
import io
import os
import re
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from kod.szukaj.normalizacja import bez_znakow
from kod.zrodla_otwarte import polozenia


# Pełne pliki TERYT wydaje formularz ASP.NET eTeryt (bez logowania). Pobranie to
# odtworzenie postbacku: GET po pola ukryte, POST z przyciskiem pobrania → zip
# z plikami XML i CSV (sprawdzona droga, pamięć projektu „teryt-pobieranie").
ETERYT_URL = ("https://eteryt.stat.gov.pl/eTeryt/rejestr_teryt/udostepnianie_danych/"
              "baza_teryt/uzytkownicy_indywidualni/pobieranie/pliki_pelne.aspx")
PRZYCISKI = {"TERC": "ctl00$body$BTERCUrzedowyPobierz",
             "SIMC": "ctl00$body$BSIMCUrzedowyPobierz"}
NAGLOWKI = {"User-Agent": "danaco-lex-instytucje/1.0 (+kontakt przez Operatora)"}


def _norm(tekst):
    return bez_znakow((tekst or "").strip().lower())


def _kod(*czesci):
    return "".join((c or "").strip() for c in czesci)


def wczytaj_terc(sciezka):
    """Buduje z TERC_Urzędowy słowniki nazw na trzech poziomach.

    Zwraca {"wojewodztwa": {WOJ: nazwa}, "powiaty": {WOJWOJPOW: nazwa},
    "gminy": {WOJPOWGMIRODZ: nazwa}, "stan_na": data}. Kolumny GUS:
    WOJ;POW;GMI;RODZ;NAZWA;NAZWA_DOD;STAN_NA.
    """
    wojewodztwa, powiaty, gminy = {}, {}, {}
    stan_na = ""
    with open(sciezka, encoding="utf-8-sig", newline="") as strumien:
        for wiersz in csv.DictReader(strumien, delimiter=";"):
            woj = (wiersz.get("WOJ") or "").strip()
            pow_ = (wiersz.get("POW") or "").strip()
            gmi = (wiersz.get("GMI") or "").strip()
            rodz = (wiersz.get("RODZ") or "").strip()
            nazwa = (wiersz.get("NAZWA") or "").strip()
            stan_na = (wiersz.get("STAN_NA") or stan_na).strip()
            if woj and not pow_ and not gmi:
                wojewodztwa[woj] = nazwa
            elif woj and pow_ and not gmi:
                powiaty[_kod(woj, pow_)] = nazwa
            elif woj and pow_ and gmi:
                gminy[_kod(woj, pow_, gmi, rodz)] = nazwa
    return {"wojewodztwa": wojewodztwa, "powiaty": powiaty, "gminy": gminy, "stan_na": stan_na}


def wczytaj_simc(sciezka):
    """Miejscowości z SIMC_Urzędowy: SYM (7 cyfr) → {nazwa, gmina}. Kolumny:
    WOJ;POW;GMI;RODZ_GMI;RM;MZ;NAZWA;SYM;SYMPOD;STAN_NA.
    """
    miejscowosci = {}
    with open(sciezka, encoding="utf-8-sig", newline="") as strumien:
        for wiersz in csv.DictReader(strumien, delimiter=";"):
            sym = (wiersz.get("SYM") or "").strip()
            if not sym:
                continue
            miejscowosci[sym] = {
                "nazwa": (wiersz.get("NAZWA") or "").strip(),
                "gmina": _kod(wiersz.get("WOJ"), wiersz.get("POW"),
                              wiersz.get("GMI"), wiersz.get("RODZ_GMI")),
            }
    return miejscowosci


def sprawdz_karte(karta, terc):
    """Zarzuty do jednej karty wobec TERC (pkt 29). Pusta lista = zgodne.

    Sprawdza kod siedziby (7 cyfr WOJ+POW+GMI+RODZ): istnienie w rejestrze,
    zgodność nazwy gminy, województwa i powiatu z kartą. Karta bez kodu siedziby
    nie daje zarzutu tutaj — jego uzupełnienie to osobne zadanie (pkt 100).
    """
    kod = (karta.get("teryt_siedziby") or "").strip()
    if not kod:
        return []
    if len(kod) != 7 or not kod.isdigit():
        return ["teryt_siedziby '%s' nie jest 7-cyfrowym kodem" % kod]
    if kod not in terc["gminy"]:
        return ["kod siedziby '%s' nie istnieje w rejestrze TERYT (TERC %s)"
                % (kod, terc.get("stan_na", ""))]
    zarzuty = []
    woj, pow_ = kod[:2], kod[:4]
    if karta.get("gmina") and _norm(karta["gmina"]) != _norm(terc["gminy"][kod]):
        zarzuty.append("gmina karty '%s' ≠ TERYT '%s' dla kodu %s"
                       % (karta["gmina"], terc["gminy"][kod], kod))
    if karta.get("wojewodztwo") and woj in terc["wojewodztwa"] \
            and _norm(karta["wojewodztwo"]) != _norm(terc["wojewodztwa"][woj]):
        zarzuty.append("województwo karty '%s' ≠ TERYT '%s'"
                       % (karta["wojewodztwo"], terc["wojewodztwa"][woj]))
    if karta.get("powiat") and pow_ in terc["powiaty"]:
        nazwa_pow = terc["powiaty"][pow_]
        # Powiat grodzki bywa zapisany „m. Nazwa" w rejestrze, w karcie samą nazwą.
        if _norm(karta["powiat"]) not in (_norm(nazwa_pow), _norm(nazwa_pow.replace("m. ", ""))):
            zarzuty.append("powiat karty '%s' ≠ TERYT '%s' dla kodu %s"
                           % (karta["powiat"], nazwa_pow, pow_))
    return zarzuty


def sprawdz_baze(karty, terc):
    """Kontrola wielu kart; zwraca (liczba_kart, zarzuty[]) — materiał dla bramki."""
    zarzuty = []
    zbadanych = 0
    for karta in karty:
        zbadanych += 1
        for zarzut in sprawdz_karte(karta, terc):
            zarzuty.append({"karta_id": karta.get("id"), "zarzut": zarzut})
    return zbadanych, zarzuty


# Kolumna, bez której plik nie jest rejestrem danego rodzaju (kontrola nagłówka).
NAGLOWKI_CSV = {"TERC.csv": "GMI", "SIMC.csv": "SYM"}


def _pola_ukryte(tekst):
    """Wyłuskuje pola ukryte formularza ASP.NET (__VIEWSTATE itp.) z treści strony."""
    pola = {}
    for nazwa in ("__VIEWSTATE", "__VIEWSTATEGENERATOR", "__EVENTVALIDATION",
                  "ctl00$body$TBData"):
        dop = re.search(
            r'(?is)<input[^>]*name="%s"[^>]*value="([^"]*)"' % re.escape(nazwa), tekst)
        if dop is None:
            dop = re.search(
                r'(?is)<input[^>]*value="([^"]*)"[^>]*name="%s"' % re.escape(nazwa), tekst)
        if dop is not None:
            pola[nazwa] = dop.group(1)
    return pola


def _csv_z_zip(bajty):
    """Zwraca zawartość pierwszego pliku .csv z archiwum zip (bajty)."""
    with zipfile.ZipFile(io.BytesIO(bajty)) as archiwum:
        nazwy = [n for n in archiwum.namelist() if n.lower().endswith(".csv")]
        if not nazwy:
            raise RuntimeError("archiwum eTeryt nie zawiera pliku CSV")
        return nazwy[0], archiwum.read(nazwy[0])


def _domyslny_otwieracz():
    ciasteczka = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(ciasteczka))


def pobierz(katalog_calosc, data, url_aspx=None, otwieracz=None):
    """Pobiera pełne pliki TERC/SIMC z formularza eTeryt do `katalog_calosc/teryt/<data>/`.

    Odtwarza postback ASP.NET: GET po pola ukryte, POST z `__EVENTTARGET` przycisku
    pobrania (`ctl00$body$BTERCUrzedowyPobierz`, `BSIMCUrzedowyPobierz`) → archiwum
    zip z plikiem CSV. CSV zapisujemy z sumą kontrolną (pkt 89). Bez wskazanego
    adresu używamy publicznej strony eTeryt (zmienna DANACO_TERYT_ETERYT_URL nadpisuje).
    Zwraca (ścieżka_terc, ścieżka_simc).
    """
    url_aspx = url_aspx or os.environ.get("DANACO_TERYT_ETERYT_URL") or ETERYT_URL
    otwieracz = otwieracz or _domyslny_otwieracz()
    cel = Path(katalog_calosc) / "teryt" / data
    cel.mkdir(parents=True, exist_ok=True)
    wyniki = []
    for nazwa, przycisk in (("TERC.csv", PRZYCISKI["TERC"]),
                            ("SIMC.csv", PRZYCISKI["SIMC"])):
        with otwieracz.open(urllib.request.Request(url_aspx, headers=NAGLOWKI),
                            timeout=300) as odp:  # adres publiczny GUS, https
            strona = odp.read().decode("utf-8", "replace")
        pola = _pola_ukryte(strona)
        if "__VIEWSTATE" not in pola:
            raise RuntimeError("strona eTeryt bez pól formularza (__VIEWSTATE) — zmiana formularza GUS")
        pola["__EVENTTARGET"] = przycisk
        pola["__EVENTARGUMENT"] = ""
        dane = urllib.parse.urlencode(pola).encode("ascii")
        zadanie = urllib.request.Request(url_aspx, data=dane, headers=NAGLOWKI)
        with otwieracz.open(zadanie, timeout=300) as odp:
            archiwum = odp.read()
        if not zipfile.is_zipfile(io.BytesIO(archiwum)):
            raise RuntimeError("eTeryt zwrócił stronę zamiast archiwum zip (%s)" % nazwa)
        _, csv_bajty = _csv_z_zip(archiwum)
        naglowek = csv_bajty[:300].decode("utf-8-sig", "replace").splitlines()[:1]
        if not naglowek or NAGLOWKI_CSV[nazwa] not in naglowek[0].split(";"):
            raise RuntimeError("plik %s z eTeryt bez kolumny %s w nagłówku"
                               % (nazwa, NAGLOWKI_CSV[nazwa]))
        plik = cel / nazwa
        # Zapis przez plik tymczasowy — przerwane pobranie nie zostawia pliku,
        # który `zapewnij_rejestr` uznałby za gotowy rejestr.
        tymczasowy = cel / (nazwa + ".czesc")
        tymczasowy.write_bytes(csv_bajty)
        (cel / (nazwa + ".sha256")).write_text(
            hashlib.sha256(csv_bajty).hexdigest() + "\n", encoding="utf-8")
        tymczasowy.replace(plik)
        wyniki.append(plik)
    return tuple(wyniki)


def zapewnij_rejestr(katalog_calosc, data, otwieracz=None):
    """Zwraca (terc, simc) — pobiera je, gdy brak (automatyka zależna, WYMAGANIA 9).

    Bieg woła to przed kontrolą kart: rejestr TERYT ma leżeć w repozytorium danych
    (`.dane-kandydat/czesc-3` w orkiestracji), a gdy go nie ma — pobiera się sam
    z eTeryt (zarzut Z13). Awarię pobrania podnosi jako wyjątek — werdykt czerwony.
    """
    cel = Path(katalog_calosc) / "teryt" / data
    terc, simc = cel / "TERC.csv", cel / "SIMC.csv"
    if terc.exists() and simc.exists():
        return terc, simc
    return pobierz(katalog_calosc, data, otwieracz=otwieracz)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Rejestr TERYT (TERC, SIMC) w pobraniach _calosc")
    parser.add_argument("--zapewnij", action="store_true",
                        help="pobierz rejestr w wersji bieżącej, gdy go brak")
    parser.add_argument("--data", default=None, help="stan rejestru (katalog); domyślnie dziś")
    parser.add_argument("--katalog", default=None,
                        help="katalog `_calosc`; domyślnie z położeń (KATALOG_POBRAN)")
    argumenty = parser.parse_args(argv)
    if not argumenty.zapewnij:
        parser.error("podaj --zapewnij")
    katalog = Path(argumenty.katalog) if argumenty.katalog else polozenia.katalog_pobran() / "_calosc"
    terc, simc = zapewnij_rejestr(katalog, argumenty.data or time.strftime("%Y-%m-%d"))
    print("TERC: %s\nSIMC: %s" % (terc, simc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
