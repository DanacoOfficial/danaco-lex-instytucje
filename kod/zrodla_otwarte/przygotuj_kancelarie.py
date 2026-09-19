"""Wytwarza zestaw dopisania kart kancelarii adwokackich i radcowskich (pkt 38).

    python3 kod/zrodla_otwarte/przygotuj_kancelarie.py --baza <db> --wyjscie <katalog>

Czyta tabele `adwokaci` i `radcowie_prawni` (dane z rejestrów otwartych), grupuje
adwokatów w kancelarie (wieloosobowe i spółki — pod jednym adresem) i zapisuje
zestaw dopisania kart do wskazanego katalogu (domyślnie `.dane-robocze/czesc-3`).
**Kart nie dopisuje** — to robi człowiek po zatwierdzeniu (WYMAGANIA-STALE 2.1).
"""

import argparse
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

_TU = os.path.dirname(os.path.abspath(__file__))
if _TU not in sys.path:
    sys.path.insert(0, _TU)

import kancelarie  # noqa: E402
import polozenia  # noqa: E402


def _wiersze(baza, tabela):
    polaczenie = sqlite3.connect("file:%s?mode=ro" % baza, uri=True)
    polaczenie.row_factory = sqlite3.Row
    try:
        for wiersz in polaczenie.execute("SELECT * FROM %s" % tabela):
            yield dict(wiersz)
    finally:
        polaczenie.close()


def _zapisz(sciezka, wiersze):
    liczba = 0
    with open(sciezka, "w", encoding="utf-8") as plik:
        for wiersz in wiersze:
            plik.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
            liczba += 1
    return liczba


def _wczytaj_odswiezone(sciezka):
    """Rekordy odświeżenia z JSONL pobieracza rejestrów (albo pusto, gdy brak pliku)."""
    if not sciezka or not Path(sciezka).exists():
        return []
    wynik = []
    with open(sciezka, encoding="utf-8") as plik:
        for wiersz in plik:
            wiersz = wiersz.strip()
            if wiersz:
                wynik.append(json.loads(wiersz))
    return wynik


def _klucz_osoby(*czesci):
    """Klucz osoby niezależny od kolejności i wielkości liter imion i nazwiska."""
    tekst = " ".join(str(c or "") for c in czesci).lower()
    return frozenset(t for t in re.split(r"[\s,]+", tekst) if t)


def _indeks_adwokatow(odswiezone):
    """numer_wpisu → rekord odświeżenia z niepustym miejscem (adres z rejestru)."""
    indeks = {}
    for rek in odswiezone:
        numer = (rek.get("numer_wpisu") or "").strip()
        if numer and rek.get("miejsca_wykonywania"):
            indeks[numer] = rek
    return indeks


def _indeks_radcow(odswiezone):
    """klucz osoby → rekord odświeżenia z adresem (ulica albo kod)."""
    indeks = {}
    for rek in odswiezone:
        if not (rek.get("ulica") or rek.get("kod_pocztowy")):
            continue
        indeks.setdefault(_klucz_osoby(rek.get("imie_nazwisko")), rek)
    return indeks


def _adwokaci_scaleni(wiersze, indeks):
    """Wiersze adwokatów z adresem odświeżonym z rejestru, gdy jest (zarzut R5)."""
    for wiersz in wiersze:
        rek = indeks.get((wiersz.get("numer_wpisu") or "").strip())
        if rek:
            wiersz["miejsca_wykonywania"] = json.dumps(
                rek["miejsca_wykonywania"], ensure_ascii=False)
        yield wiersz


def _radcowie_scaleni(wiersze, indeks):
    """Wiersze radców z adresem odświeżonym z profilu, gdy jest; inaczej bez zmian."""
    for wiersz in wiersze:
        rek = indeks.get(_klucz_osoby(wiersz.get("nazwisko"), wiersz.get("imiona")))
        if rek:
            wiersz["ulica"] = rek.get("ulica") or ""
            kod = rek.get("kod_pocztowy") or ""
            miasto = rek.get("miejscowosc") or ""
            wiersz["kod_miejscowosc"] = (" ".join(x for x in (kod, miasto) if x)).strip()
            if rek.get("nazwa_kancelarii"):
                wiersz["nazwa_kancelarii"] = rek["nazwa_kancelarii"]
        yield wiersz


def _dowod_adw(indeks):
    def dowod(karta):
        trafione = [(n, indeks[n]["url"]) for n in karta.get("numery_wpisu", [])
                    if n in indeks]
        if trafione:
            return "; adres odświeżony z rejestru — profile: %s" % ", ".join(
                u for _, u in trafione[:20])
        return "; adres z bazy — wpis niepobrany z rejestru (do odświeżenia)"
    return dowod


def _dowod_rad(indeks):
    def dowod(karta):
        trafione = []
        for czlonek in karta.get("czlonkowie", []):
            rek = indeks.get(_klucz_osoby(czlonek.get("imie_nazwisko")))
            if rek:
                trafione.append(rek["url"])
        if trafione:
            return "; adres odświeżony z rejestru — profile: %s" % ", ".join(trafione[:20])
        return "; adres z bazy — wpis niepobrany z rejestru (do odświeżenia)"
    return dowod


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baza", required=True)
    parser.add_argument("--wyjscie", default="")
    parser.add_argument("--rejestry", default="",
                        help="katalog z adwokaci.jsonl/radcowie.jsonl (odświeżenie, zarzut R5)")
    argumenty = parser.parse_args(argv)

    wyjscie = Path(argumenty.wyjscie) if argumenty.wyjscie \
        else polozenia.dane_robocze_czesci() / "kancelarie"
    wyjscie.mkdir(parents=True, exist_ok=True)

    rej = Path(argumenty.rejestry) if argumenty.rejestry else None
    adw_indeks = _indeks_adwokatow(
        _wczytaj_odswiezone(rej / "adwokaci.jsonl" if rej else ""))
    rad_indeks = _indeks_radcow(
        _wczytaj_odswiezone(rej / "radcowie.jsonl" if rej else ""))

    adw = _zapisz(wyjscie / "kancelarie-adwokackie.jsonl",
                  kancelarie.zestaw_adwokacki(
                      _adwokaci_scaleni(_wiersze(argumenty.baza, "adwokaci"), adw_indeks),
                      dowod_adresu=_dowod_adw(adw_indeks)))
    rad = _zapisz(wyjscie / "kancelarie-radcowskie.jsonl",
                  kancelarie.zestaw_radcowski(
                      _radcowie_scaleni(_wiersze(argumenty.baza, "radcowie_prawni"), rad_indeks),
                      dowod_adresu=_dowod_rad(rad_indeks)))
    podsumowanie = {"kart_adwokackich": adw, "kart_radcowskich": rad,
                    "razem": adw + rad, "wyjscie": str(wyjscie),
                    "adwokatow_odswiezonych": len(adw_indeks),
                    "radcow_odswiezonych": len(rad_indeks)}
    (wyjscie / "podsumowanie.json").write_text(
        json.dumps(podsumowanie, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(podsumowanie, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
