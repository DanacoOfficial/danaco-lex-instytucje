"""Rejestr TERYT z GUS — TERC (jednostki) i SIMC (miejscowości), pkt 29.

Plik źródłowy z datą, w repozytorium danych, w postaci CSV (XML wyklucza
`.gitignore`). Służy kontroli w bramce (warta części 1): kod siedziby istnieje,
nazwa gminy się zgadza, województwo i powiat zgodne z kartą — dziś 22 446 kodów
siedzib nigdy nie porównanych.

Tu mieszka wczytanie rejestru i sama kontrola karty; wpięcie kontroli w bramkę
należy do części 1 (funkcja `sprawdz_karte` gotowa do wywołania). Pobranie pełnego
pliku z eteryt.stat.gov.pl wymaga wskazania adresu (zmienne środowiskowe albo
`kod/ustawienia.py`) — patrz `pobierz`.
"""

import csv
import os
import sys
import urllib.request
from pathlib import Path

_TU = os.path.dirname(os.path.abspath(__file__))
_KOD = os.path.dirname(_TU)
for _p in (os.path.join(_KOD, "szukaj"),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from normalizacja import bez_znakow  # noqa: E402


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


def pobierz(katalog_calosc, data, url_terc=None, url_simc=None):
    """Pobiera pełne pliki TERC/SIMC do `katalog_calosc/teryt/<data>/`.

    Adresy z argumentów albo ze zmiennych DANACO_TERYT_TERC_URL /
    DANACO_TERYT_SIMC_URL. Pełne pliki GUS z eteryt.stat.gov.pl wymagają
    wskazania adresu — bez niego program nie zgaduje, tylko zgłasza brak.
    Zwraca (ścieżka_terc, ścieżka_simc).
    """
    url_terc = url_terc or os.environ.get("DANACO_TERYT_TERC_URL")
    url_simc = url_simc or os.environ.get("DANACO_TERYT_SIMC_URL")
    brakujace = [n for n, u in (("TERC", url_terc), ("SIMC", url_simc)) if not u]
    if brakujace:
        raise RuntimeError(
            "brak adresu pobrania rejestru TERYT (%s). Wskaż DANACO_TERYT_TERC_URL "
            "i DANACO_TERYT_SIMC_URL albo złóż pliki CSV ręcznie w %s/teryt/%s/"
            % (", ".join(brakujace), katalog_calosc, data))
    cel = Path(katalog_calosc) / "teryt" / data
    cel.mkdir(parents=True, exist_ok=True)
    wyniki = []
    for nazwa, url in (("TERC.csv", url_terc), ("SIMC.csv", url_simc)):
        plik = cel / nazwa
        with urllib.request.urlopen(url, timeout=300) as odpowiedz:  # noqa: S310
            plik.write_bytes(odpowiedz.read())
        wyniki.append(plik)
    return tuple(wyniki)
