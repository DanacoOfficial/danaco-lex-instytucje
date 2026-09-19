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


def _norm_numer(numer):
    """Numer wpisu do porównania — bez odstępów, wielkość liter ujednolicona (R5a)."""
    return re.sub(r"\s+", "", (numer or "")).upper()


def _norm_izba(izba):
    """Nazwa izby do porównania (kontrola izby przy dopasowaniu, zarzut R5d)."""
    return re.sub(r"\s+", " ", (izba or "")).strip().upper()


def _nazwa_miejscowosci(tekst):
    """Nazwa miejscowości z wykazu jako nazwa własna, nie slug (zarzut R5c)."""
    tekst = " ".join((tekst or "").split())
    return tekst.title() if tekst else ""


def _indeks_adwokatow(odswiezone):
    """numer_wpisu (znormalizowany) → rekord odświeżenia z niepustym miejscem."""
    indeks = {}
    for rek in odswiezone:
        numer = _norm_numer(rek.get("numer_wpisu"))
        if numer and rek.get("miejsca_wykonywania"):
            indeks[numer] = rek
    return indeks


def _indeks_radcow(odswiezone):
    """numer_wpisu (znormalizowany) → rekord odświeżenia z wykazu rejestrradcow.pl.

    Dopasowanie po numerze wpisu, nie po imieniu (zarzut R5d) — żaden rekord nie
    trafia do więcej niż jednego wpisu. Numer o niezgodnej izbie w dwóch rekordach
    jest niejednoznaczny i wypada z indeksu (idzie do wykazu, nie do adresu).
    """
    indeks = {}
    sporne = set()
    for rek in odswiezone:
        numer = _norm_numer(rek.get("numer_wpisu"))
        if not numer:
            continue
        if numer in indeks and _norm_izba(indeks[numer].get("izba")) != _norm_izba(
                rek.get("izba")):
            sporne.add(numer)
        indeks[numer] = rek
    for numer in sporne:
        indeks.pop(numer, None)
    return indeks


def _adwokaci_scaleni(wiersze, indeks):
    """Wiersze adwokatów z adresem odświeżonym z rejestru, gdy jest (zarzut R5)."""
    for wiersz in wiersze:
        rek = indeks.get(_norm_numer(wiersz.get("numer_wpisu")))
        if rek:
            wiersz["miejsca_wykonywania"] = json.dumps(
                rek["miejsca_wykonywania"], ensure_ascii=False)
        yield wiersz


def _radcowie_scaleni(wiersze, indeks):
    """Wiersze radców odświeżone z wykazu rejestrradcow.pl (zarzut R5c, R5d, R5f).

    Dopasowanie po numerze wpisu z kontrolą izby. Wykaz podaje miejscowość (nazwę,
    nie slug), ale nie podaje adresu ulicy — uzupełniamy więc tylko miejscowość.
    Niezgodna izba albo brak dopasowania: wiersz zostaje bez zmian (adres z bazy).
    """
    for wiersz in wiersze:
        rek = indeks.get(_norm_numer(wiersz.get("numer_wpisu")))
        if rek and _norm_izba(rek.get("izba")) == _norm_izba(wiersz.get("izba")):
            miasto = _nazwa_miejscowosci(rek.get("miejscowosc"))
            if miasto:
                wiersz["kod_miejscowosc"] = miasto
        yield wiersz


def _dowod_adw(indeks):
    def dowod(karta):
        trafione = [(n, indeks[nn]["url"]) for n in karta.get("numery_wpisu", [])
                    for nn in [_norm_numer(n)] if nn in indeks]
        if trafione:
            return "; adres odświeżony z rejestru — profile: %s" % ", ".join(
                u for _, u in trafione[:20])
        return "; adres z bazy — wpis niepobrany z rejestru (do odświeżenia)"
    return dowod


def _dowod_rad(indeks):
    def dowod(karta):
        trafione = []
        for czlonek in karta.get("czlonkowie", []):
            rek = indeks.get(_norm_numer(czlonek.get("numer_wpisu")))
            if rek and _norm_izba(rek.get("izba")) == _norm_izba(czlonek.get("izba")):
                trafione.append(rek["url"])
        if trafione:
            return ("; odświeżony z rejestru — wykaz: %s (potwierdza wpis, izbę, "
                    "miejscowość i stan; adresu wykonywania zawodu wykaz nie podaje)"
                    % ", ".join(sorted(set(trafione))[:20]))
        return "; adres z bazy — wpis niepotwierdzony z rejestru (do odświeżenia)"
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
