"""Jedno wejście biegu kwartalnego: policz podmiany wobec źródła prawdy (kontrakt K4).

    python3 kod/aktualizacja/przygotuj_podmiany.py --bieg <nr> --wyjscie <katalog>

Program pobiera źródła otwarte (Katalog Podmiotów Publicznych, rejestr TERYT —
automatyka zależna), dopasowuje karty do katalogu (pkt 103, wchłania 28), liczy
podmiany pól kontaktowych, adresowych i identyfikacyjnych (NIP i REGON w zakresie)
wobec źródła prawdy — nie wobec kopii produkcji (pkt 95) — wedle reguły pól
wielokrotnych (pkt 87), pomija podmiany wcześniej odrzucone (pkt 97), po czym
zapisuje zestaw zmian (JSONL) i wykaz. Niczego nie zapisuje do bazy ani do źródła
prawdy: zestaw stosuje część 4 po ręcznym zatwierdzeniu, pokazuje część 2.

Kod wyjścia 0 — policzono; inny — awaria (np. nieudane pobranie, którego automatyka
zależna nie naprawiła). `bieg_kwartalny.sh` (część 2) woła wyłącznie ten program.
"""

import argparse
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

_TU = os.path.dirname(os.path.abspath(__file__))
_KOD = os.path.dirname(_TU)
_KORZEN = os.path.dirname(_KOD)
for _p in (os.path.join(_KOD, "zrodla_otwarte"), _KORZEN):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dopasowanie  # noqa: E402
import kpp  # noqa: E402
import odrzucone as modul_odrzucone  # noqa: E402
import polozenia  # noqa: E402
from pola_wielokrotne import scal, scal_ciagi  # noqa: E402

# Pola karty w zakresie biegu (WYMAGANIA-STALE 3.3; NIP i REGON — 3.3, decyzja 19.09).
# Wartość ze źródła (KPP) → pole karty. Rozdział na pojedyncze i wielokrotne
# wynika z reguły pkt 87: wielokrotne łączymy, pojedyncze zastępujemy.
POLA_POJEDYNCZE = ("ulica", "kod_pocztowy", "miejscowosc", "wojewodztwo",
                   "powiat", "gmina", "nip", "regon")
# Telefon i faks bywają wielokrotne (pkt 87, 101) — bieg nie może zgubić numeru
# (np. infolinii) przy podmianie na jeden numer ze źródła.
POLA_TELEFON = ("telefon", "faks")
POLA_WIELOKROTNE = {"email": "tekst", "www": "url", "epuap": "tekst", "edoreczenia": "tekst"}
# KPP nie wydaje osobnego pola e-mail podmiotu (kontakt idzie przez ePUAP/e-Doręczenia),
# więc e-mail zostaje w gestii stron instytucji; tu podmieniamy pola obecne w KPP.
POLA_KPP_WIELOKROTNE = {"www": "url", "epuap": "tekst", "edoreczenia": "tekst"}

DOMENA_KPP = "dane.gov.pl"
# Pola nazw administracyjnych: KPP zapisuje województwo wersalikami, baza — małą
# literą (pkt 101, jeden format). Sprowadzamy do formatu bazy i nie proponujemy
# podmiany, gdy różni wyłącznie wielkość liter — inaczej powstałoby ~18 tys.
# pozornych zmian „mazowieckie → MAZOWIECKIE".
POLA_NAZW = ("wojewodztwo", "powiat", "gmina", "miejscowosc")


def _id_zmiany(bieg, tabela, klucz, pole):
    return "%s:%s:%s:%s" % (bieg, tabela, klucz, pole)


def _do_formatu(pole, wartosc):
    """Sprowadza wartość ze źródła do formatu zapisu bazy (pkt 101)."""
    if pole == "wojewodztwo":
        return wartosc.lower()
    return wartosc


def _rowne(pole, a, b):
    """Czy wartości są tożsame w formacie bazy (nazwy — bez względu na wielkość liter)."""
    if pole in POLA_NAZW:
        return a.strip().casefold() == b.strip().casefold()
    return a == b


def _poprawny_identyfikator(pole, wartosc):
    """NIP 10 cyfr, REGON 9 albo 14 cyfr (pkt 101). Wartości spoza wzoru nie

    proponujemy — nie zgadujemy i nie wpisujemy śmieci ze źródła (WYMAGANIA-STALE 1.2).
    """
    cyfry = "".join(ch for ch in wartosc if ch.isdigit())
    if pole == "nip":
        return len(cyfry) == 10
    if pole == "regon":
        return len(cyfry) in (9, 14)
    return True


def _numery(wartosc):
    """Rozbija pole telefonu na numery, po przecinku i po średniku."""
    czesci = wartosc.replace(";", ",").split(",")
    return [c.strip() for c in czesci if c.strip()]


def _scal_telefon(stara, nowa):
    """Łączy numery wedle reguły pól wielokrotnych (pkt 87); nie gubi numeru.

    Zwraca (wartość_wynikowa, czy_zmienione). Rozdzielacz zachowujemy taki, jaki
    ma karta (', ' albo '; '), nie narzucając formatu pkt 101 (to część 5).
    """
    obecne = [(n, False) for n in _numery(stara)]
    nowe, _ = scal(obecne, _numery(nowa), rodzaj="tekst")
    sep = "; " if ";" in stara else ", "
    wynik = sep.join(n for n, _ in nowe)
    zmienione = {n.strip() for n, _ in nowe} != {n.strip() for n in _numery(stara)}
    return wynik, zmienione


def podmiany_karty(przed, rekord_kpp, bieg, dowod, potwierdzone=None):
    """Wiersze zestawu zmian dla jednej karty wobec rekordu KPP.

    `przed` — obecny stan karty (słownik pól) ze źródła prawdy. `rekord_kpp` —
    dopasowany rekord katalogu. Zwraca listę wierszy w formacie K4. Puste pole
    źródła nie kasuje wartości (WYMAGANIA-STALE 3.4): pomijamy je.
    """
    potwierdzone = potwierdzone or {}
    ustalono = time.strftime("%Y-%m-%d")
    klucz = str(przed.get("id"))
    wiersze = []
    for pole in POLA_POJEDYNCZE:
        nowa = _do_formatu(pole, (rekord_kpp.get(pole) or "").strip())
        if not nowa:
            continue
        if pole in ("nip", "regon") and not _poprawny_identyfikator(pole, nowa):
            continue
        stara = (przed.get(pole) or "").strip()
        if _rowne(pole, nowa, stara):
            continue
        wiersze.append(_wiersz(bieg, "karty", klucz, pole, stara, nowa, dowod, ustalono))
    for pole in POLA_TELEFON:
        nowa = (rekord_kpp.get(pole) or "").strip()
        if not nowa:
            continue
        stara = (przed.get(pole) or "").strip()
        scalona, zmienione = _scal_telefon(stara, nowa)
        if zmienione:
            wiersze.append(_wiersz(bieg, "karty", klucz, pole, stara, scalona, dowod,
                                   ustalono, uwagi="pole wielokrotne (pkt 87)"))
    for pole, rodzaj in POLA_KPP_WIELOKROTNE.items():
        nowa = (rekord_kpp.get(pole) or "").strip()
        if not nowa:
            continue
        stara = (przed.get(pole) or "").strip()
        scalona, zmiany = scal_ciagi(
            stara, [nowa], rodzaj=rodzaj, potwierdzone=potwierdzone.get(pole))
        if scalona.strip() == stara:
            continue
        wiersze.append(_wiersz(bieg, "karty", klucz, pole, stara, scalona, dowod, ustalono,
                               uwagi="pole wielokrotne (pkt 87)"))
    return wiersze


def _wiersz(bieg, tabela, klucz, pole, przed, po, dowod, ustalono, uwagi="",
           zrodlo_domena=DOMENA_KPP):
    return {
        "id_zmiany": _id_zmiany(bieg, tabela, klucz, pole),
        "tabela": tabela,
        "klucz": klucz,
        "pole": pole,
        "przed": przed,
        "po": po,
        "zrodlo_domena": zrodlo_domena,
        "dowod": dowod,
        "ustalono": ustalono,
        "autor": "bieg %s" % bieg,
        "uwagi": uwagi,
    }


# Pola komórek (wydziałów) w zakresie biegu (pkt 93). Nazwy i numery wydziałów
# NIE są aktualizowane (decyzja Operatora 19.09.2026) — nie ma ich na liście.
KOMORKA_POJEDYNCZE = ("ulica", "kod_pocztowy", "miejscowosc", "przewodniczacy")
KOMORKA_TELEFON = ("telefon", "faks")
KOMORKA_WIELOKROTNE = {"email": "email", "www": "url"}


def podmiany_komorki(przed, ze_strony, bieg, dowod, domena):
    """Podmiany dla jednej komórki (wydziału) wobec danych ze strony instytucji (pkt 93).

    `przed` — obecny stan komórki (z instytucja_id i numer). `ze_strony` — dane
    kontaktowe wydziału ze strony. Klucz komórki to instytucja_id i numer; nazwy
    i numeru nie ruszamy. Osoby funkcyjne komórki idą przez `podmiany_osoby`.
    """
    ustalono = time.strftime("%Y-%m-%d")
    klucz = "%s/%s" % (przed.get("instytucja_id"), przed.get("numer"))
    wiersze = []
    for pole in KOMORKA_POJEDYNCZE:
        nowa = (ze_strony.get(pole) or "").strip()
        stara = (przed.get(pole) or "").strip()
        if nowa and nowa != stara:
            wiersze.append(_wiersz(bieg, "komorki", klucz, pole, stara, nowa, dowod,
                                   ustalono, zrodlo_domena=domena))
    for pole in KOMORKA_TELEFON:
        nowa = (ze_strony.get(pole) or "").strip()
        if not nowa:
            continue
        stara = (przed.get(pole) or "").strip()
        scalona, zmienione = _scal_telefon(stara, nowa)
        if zmienione:
            wiersze.append(_wiersz(bieg, "komorki", klucz, pole, stara, scalona, dowod,
                                   ustalono, uwagi="pole wielokrotne (pkt 87)",
                                   zrodlo_domena=domena))
    for pole, rodzaj in KOMORKA_WIELOKROTNE.items():
        nowa = (ze_strony.get(pole) or "").strip()
        if not nowa:
            continue
        stara = (przed.get(pole) or "").strip()
        scalona, _ = scal_ciagi(stara, [nowa], rodzaj=rodzaj)
        if scalona.strip() != stara:
            wiersze.append(_wiersz(bieg, "komorki", klucz, pole, stara, scalona, dowod,
                                   ustalono, uwagi="pole wielokrotne (pkt 87)",
                                   zrodlo_domena=domena))
    return wiersze


OSOBA_POLA = ("imie", "nazwisko", "telefon", "email")


def podmiany_osoby(przed, ze_strony, bieg, dowod, domena):
    """Podmiany dla jednej osoby funkcyjnej wobec danych ze strony (pkt 94).

    Dopasowanie po funkcji w obrębie instytucji. Zakres: wszystkie osoby
    funkcyjne (nie tylko kierownictwo). Puste pole źródła nie kasuje wartości.
    """
    ustalono = time.strftime("%Y-%m-%d")
    klucz = "%s/%s" % (przed.get("instytucja_id"), przed.get("funkcja"))
    wiersze = []
    for pole in OSOBA_POLA:
        nowa = (ze_strony.get(pole) or "").strip()
        if not nowa:
            continue
        stara = (przed.get(pole) or "").strip()
        if pole in ("imie", "nazwisko"):
            # Imię i nazwisko podmieniamy razem, gdy zmienia się obsada.
            if (ze_strony.get("imie"), ze_strony.get("nazwisko")) == \
                    (przed.get("imie"), przed.get("nazwisko")):
                continue
        if nowa != stara:
            wiersze.append(_wiersz(bieg, "osoby", klucz, pole, stara, nowa, dowod,
                                   ustalono, zrodlo_domena=domena))
    return wiersze


def _karty_zrodla_prawdy(baza_sciezka):
    """Obecny stan kart ze źródła prawdy (część 4) albo — dopóki go nie ma —

    z bazy w trybie tylko do odczytu (pomost, pkt 95). Zwraca listę słowników.
    """
    try:
        import zrodlo  # noqa: F401  (część 4; dostępne po scaleniu)

        return list(zrodlo.wczytaj("karty"))
    except Exception:
        pass
    if not baza_sciezka or not Path(baza_sciezka).exists():
        return []
    kolumny = ("id", "nazwa", "nazwa_norm", "nip", "regon", "teryt_siedziby",
               "wojewodztwo", "powiat", "gmina", "miejscowosc", "kod_pocztowy",
               "ulica", "telefon", "faks", "email", "www", "epuap", "edoreczenia")
    polaczenie = sqlite3.connect("file:%s?mode=ro" % baza_sciezka, uri=True)
    try:
        wiersze = polaczenie.execute(
            "SELECT %s FROM karty" % ", ".join(kolumny)).fetchall()
    finally:
        polaczenie.close()
    return [dict(zip(kolumny, w, strict=True)) for w in wiersze]


def policz(karty, rekordy_kpp, bieg, dowod, odrzucone):
    """Rdzeń biegu: dopasowanie kart do KPP i policzenie podmian.

    Zwraca (wiersze_zestawu, statystyki). `karty` — stan ze źródła prawdy,
    `rekordy_kpp` — lista rekordów katalogu, `odrzucone` — zbiór kluczy
    odrzuconych podmian (pkt 97).
    """
    indeks = kpp.indeksuj(rekordy_kpp)
    indeks_nazw = dopasowanie.indeks_po_nazwie(rekordy_kpp)
    dopasowania, niedopasowane, licznik_metod = dopasowanie.dopasuj(
        karty, indeks, indeks_nazw)
    po_id = {k["id"]: k for k in karty}
    wiersze = []
    pominietych_odrzuconych = 0
    for karta_id, trafienie in dopasowania.items():
        for wiersz in podmiany_karty(po_id[karta_id], trafienie["kpp"], bieg, dowod):
            if modul_odrzucone.czy_odrzucona(
                    odrzucone, wiersz["tabela"], wiersz["klucz"],
                    wiersz["pole"], wiersz["po"]):
                pominietych_odrzuconych += 1
                continue
            wiersze.append(wiersz)
    statystyki = {
        "kart_w_zrodle": len(karty),
        "kart_dopasowanych": len(dopasowania),
        "kart_niedopasowanych": len(niedopasowane),
        "metody_dopasowania": licznik_metod,
        "podmian": len(wiersze),
        "podmian_pominietych_odrzuconych": pominietych_odrzuconych,
        "kart_pominietych_bez_dopasowania": len(niedopasowane),
        # Liczba pominiętych kart do zapisu w `biegi_aktualizacji` (pkt 8) —
        # część 2 (`wejscie_na_produkcje.ostempluj`) bierze ją stąd.
        "pominietych_kart": len(niedopasowane),
    }
    return wiersze, statystyki, niedopasowane


def _wczytaj_jsonl(sciezka):
    if not sciezka or not Path(sciezka).exists():
        return []
    with open(sciezka, encoding="utf-8") as strumien:
        return [json.loads(w) for w in strumien if w.strip()]


def _stan_komorek(baza_sciezka):
    """Obecny stan komórek z bazy-pomostu: (instytucja_id, numer) → wiersz."""
    if not baza_sciezka or not Path(baza_sciezka).exists():
        return {}
    kol = ("instytucja_id", "numer", "nazwa", "telefon", "faks", "email", "www",
           "przewodniczacy", "ulica", "kod_pocztowy", "miejscowosc")
    polaczenie = sqlite3.connect("file:%s?mode=ro" % baza_sciezka, uri=True)
    try:
        wiersze = polaczenie.execute("SELECT %s FROM komorki" % ", ".join(kol)).fetchall()
    finally:
        polaczenie.close()
    return {(str(w[0]), str(w[1])): dict(zip(kol, w, strict=True)) for w in wiersze}


def _stan_osob(baza_sciezka):
    """Obecny stan osób funkcyjnych: (instytucja_id, funkcja) → wiersz."""
    if not baza_sciezka or not Path(baza_sciezka).exists():
        return {}
    kol = ("instytucja_id", "funkcja", "imie", "nazwisko", "telefon", "email")
    polaczenie = sqlite3.connect("file:%s?mode=ro" % baza_sciezka, uri=True)
    try:
        wiersze = polaczenie.execute("SELECT %s FROM osoby" % ", ".join(kol)).fetchall()
    finally:
        polaczenie.close()
    return {(str(w[0]), str(w[1])): dict(zip(kol, w, strict=True)) for w in wiersze}


def policz_komorki_osoby(baza, zrodlo_komorek, zrodlo_osob, bieg, odrzucone):
    """Podmiany komórek (pkt 93) i osób funkcyjnych (pkt 94) ze stron instytucji.

    Źródło to rekordy zebrane ze stron (np. sądów): dla komórki instytucja_id,
    numer i pola kontaktowe oraz `zrodlo_domena`/`dowod`; dla osoby instytucja_id,
    funkcja i dane. Dopasowanie po kluczu; brak dopasowania → do wykazu, nie do
    podmiany (bieg nie dodaje ani nie kasuje — WYMAGANIA-STALE 3.2).
    """
    stan_komorek = _stan_komorek(baza)
    stan_osob = _stan_osob(baza)
    wiersze = []
    bez_dopasowania = []
    for rekord in zrodlo_komorek:
        klucz = (str(rekord.get("instytucja_id")), str(rekord.get("numer")))
        przed = stan_komorek.get(klucz)
        if przed is None:
            bez_dopasowania.append({"typ": "komorka", **{k: rekord.get(k) for k in
                                    ("instytucja_id", "numer", "nazwa")}})
            continue
        domena = rekord.get("zrodlo_domena", "")
        dowod = rekord.get("dowod", "strona instytucji")
        for wiersz in podmiany_komorki(przed, rekord, bieg, dowod, domena):
            if not modul_odrzucone.czy_odrzucona(odrzucone, wiersz["tabela"],
                                                 wiersz["klucz"], wiersz["pole"], wiersz["po"]):
                wiersze.append(wiersz)
    for rekord in zrodlo_osob:
        klucz = (str(rekord.get("instytucja_id")), str(rekord.get("funkcja")))
        przed = stan_osob.get(klucz)
        if przed is None:
            bez_dopasowania.append({"typ": "osoba", **{k: rekord.get(k) for k in
                                    ("instytucja_id", "funkcja")}})
            continue
        domena = rekord.get("zrodlo_domena", "")
        dowod = rekord.get("dowod", "strona instytucji")
        for wiersz in podmiany_osoby(przed, rekord, bieg, dowod, domena):
            if not modul_odrzucone.czy_odrzucona(odrzucone, wiersz["tabela"],
                                                 wiersz["klucz"], wiersz["pole"], wiersz["po"]):
                wiersze.append(wiersz)
    return wiersze, bez_dopasowania


def zapisz(wyjscie, bieg, wiersze, statystyki, niedopasowane):
    """Zapisuje zestaw zmian, wykaz i podsumowanie do katalogu wyjścia."""
    kat = Path(wyjscie)
    kat.mkdir(parents=True, exist_ok=True)
    zestaw = kat / ("zestaw-zmian-%s.jsonl" % bieg)
    with zestaw.open("w", encoding="utf-8") as plik:
        for wiersz in wiersze:
            plik.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
    (kat / ("niedopasowane-%s.jsonl" % bieg)).write_text(
        "".join(json.dumps({"karta_id": i}, ensure_ascii=False) + "\n" for i in niedopasowane),
        encoding="utf-8")
    (kat / ("podsumowanie-%s.json" % bieg)).write_text(
        json.dumps(statystyki, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return zestaw


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bieg", required=True, help="numer biegu, np. 20261227T040000Z")
    parser.add_argument("--wyjscie", required=True, help="katalog na zestaw zmian i wykaz")
    parser.add_argument("--baza", default="", help="baza źródła prawdy (pomost do części 4)")
    parser.add_argument("--kpp", default="", help="gotowy plik KPP; brak → pobranie z dane.gov.pl")
    parser.add_argument("--pobrania", default="", help="katalog pobrań _calosc (dowód)")
    parser.add_argument("--odrzucone", default="", help="lista odrzuconych podmian (pkt 97)")
    parser.add_argument("--komorki-zrodlo", default="",
                        help="jsonl danych wydziałów ze stron instytucji (pkt 93)")
    parser.add_argument("--osoby-zrodlo", default="",
                        help="jsonl osób funkcyjnych ze stron instytucji (pkt 94)")
    parser.add_argument("--bez-pobierania", action="store_true",
                        help="nie sięgaj do sieci — użyj tylko wskazanych plików")
    argumenty = parser.parse_args(argv)

    # Pobrania (dowód) poza gitem kodu — do `.dane-robocze/czesc-3` (kontrakt K2).
    pobrania = Path(argumenty.pobrania) if argumenty.pobrania \
        else polozenia.dane_robocze_czesci() / "pobrania" / "_calosc"
    plik_kpp = Path(argumenty.kpp) if argumenty.kpp else None
    data_kpp = ""
    if plik_kpp is None:
        if argumenty.bez_pobierania:
            print("brak pliku KPP i wyłączone pobieranie", file=sys.stderr)
            return 1
        try:
            data_kpp, url = kpp.najnowszy_zasob()
            plik_kpp = kpp.pobierz(pobrania, data=data_kpp, url=url)
        except Exception as blad:  # automatyka zależna: brak pobrania = awaria biegu
            print("pobranie KPP nie powiodło się: %s" % blad, file=sys.stderr)
            return 1
    dowod = "Katalog Podmiotów Publicznych (dane.gov.pl, zbiór %d%s)" % (
        kpp.ZBIOR, ", %s" % data_kpp if data_kpp else "")

    rekordy_kpp = list(kpp.wczytaj(plik_kpp))
    karty = _karty_zrodla_prawdy(argumenty.baza or None)
    if not karty:
        print("brak kart w źródle prawdy i w bazie — nie ma wobec czego liczyć",
              file=sys.stderr)
        return 1
    odrzucone = modul_odrzucone.wczytaj(argumenty.odrzucone) if argumenty.odrzucone else set()

    wiersze, statystyki, niedopasowane = policz(
        karty, rekordy_kpp, argumenty.bieg, dowod, odrzucone)
    statystyki["rekordow_kpp"] = len(rekordy_kpp)
    statystyki["plik_kpp"] = str(plik_kpp)

    # Komórki (wydziały) i osoby funkcyjne ze stron instytucji (pkt 93, 94).
    # Bez wskazanego źródła krok pomijany — źródła rodzaj po rodzaju do ustalenia;
    # dla sądów źródłem są ich strony (rozszerzenie `pobierz_prezesow`).
    kom = _wczytaj_jsonl(argumenty.komorki_zrodlo)
    osoby = _wczytaj_jsonl(argumenty.osoby_zrodlo)
    if kom or osoby:
        wiersze_ko, bez_dop = policz_komorki_osoby(
            argumenty.baza or None, kom, osoby, argumenty.bieg, odrzucone)
        wiersze += wiersze_ko
        statystyki["podmian_komorek_i_osob"] = len(wiersze_ko)
        statystyki["komorek_osob_bez_dopasowania"] = len(bez_dop)
        statystyki["podmian"] = len(wiersze)

    zestaw = zapisz(argumenty.wyjscie, argumenty.bieg, wiersze, statystyki, niedopasowane)
    statystyki["zestaw"] = str(zestaw)
    print(json.dumps(statystyki, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
