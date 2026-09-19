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


def _wykonuje(tekst):
    """Czy stan/status oznacza wykonywanie zawodu (zarzut R5f).

    „Wykonuje zawód" → prawda; „Nie wykonuje zawodu", „Zawieszony" → fałsz.
    Rozróżnia stan z bazy (`status`) i z wykazu (`stan`) do wykrycia rozbieżności.
    """
    t = " ".join((tekst or "").split()).lower()
    if not t or t.startswith("nie ") or t.startswith("zawiesz") or t.startswith("skreśl"):
        return False
    return "wykonuje" in t or "wykonywanie" in t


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

    Dopasowanie po numerze wpisu, nie po imieniu (zarzut R5d). Numer, który w wykazie
    występuje w więcej niż jednym wierszu (choćby tej samej izby, dwie różne osoby),
    jest niejednoznaczny: wypada z indeksu i trafia do pliku wykazu (zarzut R5d),
    nie do adresu żadnej karty. Zwraca (indeks jednoznaczny, {numer: [wiersze wykazu]}).
    """
    wg_numeru = {}
    for rek in odswiezone:
        numer = _norm_numer(rek.get("numer_wpisu"))
        if numer:
            wg_numeru.setdefault(numer, []).append(rek)
    indeks = {}
    niejednoznaczne = {}
    for numer, rekordy in wg_numeru.items():
        if len(rekordy) > 1:
            niejednoznaczne[numer] = rekordy
        else:
            indeks[numer] = rekordy[0]
    return indeks, niejednoznaczne


def _dopasowanie_radcow(wiersze, indeks):
    """Rozstrzygnięcia dopasowania radców z bazy do wykazu (zarzut R5f, stan).

    Dla każdego wiersza bazy z numerem obecnym w indeksie i zgodną izbą sprawdza
    zgodność stanu wykonywania zawodu (baza `status` vs wykaz `stan`). Zwraca:
    - rozstrzygniecia: numer → {"rek": wiersz wykazu, "zgodny": bool},
    - stan_rozne: lista rozbieżności stanu do pliku wykazu,
    - dopasowane: liczba dopasowanych wpisów (nie rozmiar indeksu — zarzut R5f).
    """
    rozstrzygniecia = {}
    stan_rozne = []
    dopasowane = 0
    for wiersz in wiersze:
        numer = _norm_numer(wiersz.get("numer_wpisu"))
        rek = indeks.get(numer)
        if not rek or _norm_izba(rek.get("izba")) != _norm_izba(wiersz.get("izba")):
            continue
        dopasowane += 1
        zgodny = _wykonuje(rek.get("stan")) == _wykonuje(wiersz.get("status"))
        rozstrzygniecia[numer] = {"rek": rek, "zgodny": zgodny}
        if not zgodny:
            stan_rozne.append({
                "powod": "rozbieżność stanu wykonywania zawodu (baza vs wykaz)",
                "numer_wpisu": wiersz.get("numer_wpisu"),
                "izba": wiersz.get("izba"),
                "stan_baza": wiersz.get("status"),
                "stan_wykaz": rek.get("stan"),
                "url": rek.get("url"),
            })
    return rozstrzygniecia, stan_rozne, dopasowane


def _adwokaci_scaleni(wiersze, indeks):
    """Wiersze adwokatów z adresem odświeżonym z rejestru, gdy jest (zarzut R5)."""
    for wiersz in wiersze:
        rek = indeks.get(_norm_numer(wiersz.get("numer_wpisu")))
        if rek:
            wiersz["miejsca_wykonywania"] = json.dumps(
                rek["miejsca_wykonywania"], ensure_ascii=False)
        yield wiersz


def _radcowie_scaleni(wiersze):
    """Wiersze radców bez zmian adresu (regresja Z14, WYMAGANIA-STALE 1.2).

    Wykaz zbiorczy podaje przy radcy tylko miejscowość **siedziby izby** (19 wartości
    na 19 izb), nie miejsce wykonywania zawodu — więc miejscowości z wykazu do karty
    **nie wpisujemy**. Adresu ulicy wykaz też nie niesie. Karta radcy zostaje z pustym
    adresem (do ustalenia z profilu), a dowód pochodzenia buduje `_dowod_rad`.
    """
    for wiersz in wiersze:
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


def _dowod_rad(rozstrzygniecia):
    """Dopisek do dowodu karty radcy na podstawie rozstrzygnięć dopasowania.

    Wpis potwierdzony (dopasowany i stan zgodny) → „potwierdza wpis, izbę i stan".
    Wpis o stanie rozbieżnym → bez słowa „potwierdza" (zarzut R5f, PZ-6057), z adnotacją
    o rozbieżności. Brak dopasowania → „niepotwierdzony z rejestru" (zarzut R5f, encje).
    """
    def dowod(karta):
        potwierdzone, rozbiezne = [], []
        for czlonek in karta.get("czlonkowie", []):
            wynik = rozstrzygniecia.get(_norm_numer(czlonek.get("numer_wpisu")))
            if not wynik:
                continue
            if wynik["zgodny"]:
                potwierdzone.append(wynik["rek"]["url"])
            else:
                rozbiezne.append(wynik["rek"]["url"])
        if potwierdzone and not rozbiezne:
            return ("; odświeżony z rejestru — wykaz: %s (potwierdza wpis, izbę i stan; "
                    "adresu wykonywania zawodu wykaz nie podaje)"
                    % ", ".join(sorted(set(potwierdzone))[:20]))
        if rozbiezne:
            return ("; wpis w wykazie, ale stan wykonywania zawodu rozbieżny z bazą — "
                    "do rozstrzygnięcia (wykaz: %s); adres z bazy"
                    % ", ".join(sorted(set(rozbiezne))[:20]))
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
    rad_indeks, rad_niejedn = _indeks_radcow(
        _wczytaj_odswiezone(rej / "radcowie.jsonl" if rej else ""))

    rad_wiersze = list(_wiersze(argumenty.baza, "radcowie_prawni"))
    rad_rozstrz, rad_stan_rozne, rad_dopasowane = _dopasowanie_radcow(rad_wiersze, rad_indeks)

    adw = _zapisz(wyjscie / "kancelarie-adwokackie.jsonl",
                  kancelarie.zestaw_adwokacki(
                      _adwokaci_scaleni(_wiersze(argumenty.baza, "adwokaci"), adw_indeks),
                      dowod_adresu=_dowod_adw(adw_indeks)))
    rad = _zapisz(wyjscie / "kancelarie-radcowskie.jsonl",
                  kancelarie.zestaw_radcowski(
                      _radcowie_scaleni(rad_wiersze),
                      dowod_adresu=_dowod_rad(rad_rozstrz)))

    # Wpisy wykazu wymagające decyzji człowieka: numery niejednoznaczne (R5d) oraz
    # rozbieżności stanu wykonywania zawodu (R5f). Nie trafiają na kartę.
    wykaz = []
    for numer in sorted(rad_niejedn):
        wykaz.append({"powod": "numer w wykazie w więcej niż jednym wierszu (niejednoznaczny)",
                      "numer_wpisu": rad_niejedn[numer][0].get("numer_wpisu"),
                      "wiersze": rad_niejedn[numer]})
    wykaz.extend(rad_stan_rozne)
    liczba_wykaz = _zapisz(wyjscie / "radcowie-wykaz.jsonl", wykaz)

    podsumowanie = {"kart_adwokackich": adw, "kart_radcowskich": rad,
                    "razem": adw + rad, "wyjscie": str(wyjscie),
                    "adwokatow_odswiezonych": len(adw_indeks),
                    "radcow_dopasowanych": rad_dopasowane,
                    "radcow_w_wykazie_zbiorczym": len(rad_indeks),
                    "radcow_niejednoznacznych": len(rad_niejedn),
                    "radcow_stan_rozny": len(rad_stan_rozne),
                    "wpisow_wykazu": liczba_wykaz}
    (wyjscie / "podsumowanie.json").write_text(
        json.dumps(podsumowanie, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(podsumowanie, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
