"""Jedno wejście biegu kwartalnego: policz podmiany wobec źródła prawdy (kontrakt K4).

    python3 kod/aktualizacja/przygotuj_podmiany.py --bieg <nr> --wyjscie <katalog>

Program pobiera Katalog Podmiotów Publicznych (automatyka zależna), dopasowuje
karty do katalogu (pkt 103, wchłania 28), liczy podmiany pól kontaktowych,
adresowych i identyfikacyjnych (NIP i REGON w zakresie) wobec źródła prawdy —
nie wobec kopii produkcji (pkt 95) — wedle reguły pól wielokrotnych (pkt 87),
pomija podmiany wcześniej odrzucone (pkt 97), po czym zapisuje zestaw zmian
(JSONL) i wykaz. Niczego nie zapisuje do bazy ani do źródła prawdy: zestaw
stosuje część 4 po ręcznym zatwierdzeniu, pokazuje część 2.

Rejestru TERYT bieg NIE pobiera i NIE używa: to źródło kontroli w bramce (warta
części 1), nie źródło podmian. Pobranie i kontrolę niesie `kod/zrodla_otwarte/teryt.py`
(`zapewnij_rejestr`, `sprawdz_baze`); część 1 woła je z datą wersji bieżącej —
patrz „Zmiany wymagane u innych" w `dokumentacja/naprawa/CZESC-3.md` (zarzut R10).

Kod wyjścia 0 — policzono; inny — awaria (np. nieudane pobranie KPP, którego
automatyka zależna nie naprawiła). `bieg_kwartalny.sh` (część 2) woła wyłącznie
ten program.
"""

import argparse
import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

_TU = os.path.dirname(os.path.abspath(__file__))
_KOD = os.path.dirname(_TU)
_KORZEN = os.path.dirname(_KOD)
# `_KOD` na ścieżce, żeby dostępny był pakiet źródła prawdy `kod/zrodlo` (część 4).
# Bez tego import zawodził, a bieg po cichu przełączał się na bazę (zarzut Z7).
for _p in (os.path.join(_KOD, "zrodla_otwarte"), _KOD, _KORZEN):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dopasowanie  # noqa: E402
import kpp  # noqa: E402
import odrzucone as modul_odrzucone  # noqa: E402
import polozenia  # noqa: E402
from pola_wielokrotne import scal, scal_ciagi, tozsamosc  # noqa: E402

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


# Przedrostek rodzaju drogi na początku adresu — skrót z kropką („ul.", „al.",
# „pl.", „os.") albo pełne słowo („ulica", „aleja", „aleje", „plac", „osiedle").
_ULICA_PRZEDROSTEK = re.compile(
    r"(?i)^(?:ul\.|al\.|pl\.|os\.|ulica|aleja|aleje|plac|osiedle)\s*")
# Zapis przecinkowy („Wolności, plac 12A", „Jana Pawła II, aleja 36") — ten sam
# adres co „Plac Wolności 12A", „Aleje Jana Pawła II 36" (zarzut R2).
_ULICA_PRZECINEK = re.compile(r"(?i),\s*(?:aleja|aleje|plac|osiedle|ulica)\s+")
_ULICA_DIAKRYTYKI = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")


def _ulica_klucz(wartosc):
    """Postać porównawcza ulicy: bez przedrostka rodzaju drogi, wielkości liter
    i znaków diakrytycznych.

    „pl. Plac Wolności 6", „Plac Wolności 6", „PLAC WOLNOŚCI 6" i „Wolności, plac 6"
    to jeden adres — inny zapis (sam przedrostek albo jego położenie) nie jest
    podmianą (zarzut R2). Diakrytyki zdejmujemy, żeby „pl. Świętego Jana" wobec
    „Plac Swietego Jana" też nie było pozorną zmianą.
    """
    tekst = " ".join((wartosc or "").split()).translate(_ULICA_DIAKRYTYKI).lower()
    # Przedrostek zdejmujemy tyle razy, ile stoi — „pl. Plac Wolności" niesie skrót
    # i jego rozwinięcie, oba są rodzajem drogi, nie nazwą własną (zarzut R2).
    while True:
        skrocony = _ULICA_PRZEDROSTEK.sub("", tekst, count=1)
        if skrocony == tekst:
            break
        tekst = skrocony
    tekst = _ULICA_PRZECINEK.sub(" ", tekst)
    return " ".join(tekst.split())


def _rowne(pole, a, b):
    """Czy wartości są tożsame w formacie bazy (nazwy — bez względu na wielkość liter)."""
    if pole in POLA_NAZW:
        return a.strip().casefold() == b.strip().casefold()
    if pole == "ulica":
        return _ulica_klucz(a) == _ulica_klucz(b)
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


def _numer_zredagowany(numer):
    """Czy numer niesie redakcję (numer wewnętrzny albo objaśnienie) — wtedy jest

    wartością wypracowaną, nie liczbą do zastąpienia bez potwierdzenia (Z5).
    """
    return bool(re.search(r"[^\d\s+()/.-]", numer))


def _scal_telefon(stara, nowa):
    """Łączy numery wedle reguły pól wielokrotnych (pkt 87); nie gubi numeru.

    Numer o tym samym rdzeniu (te same cyfry przed „wew.") to ten sam numer, więc
    inny zapis nie jest podmianą. Numer z dopiskiem („wew.", objaśnienie) jest
    chroniony — nowy numer ze źródła dopisze się obok, nie zastąpi go (zarzut Z5).
    Zwraca (wartość_wynikowa, czy_zmienione). Rozdzielacz zachowujemy taki, jaki
    ma karta (', ' albo '; '), nie narzucając formatu pkt 101 (to część 5).
    """
    obecne = [(n, _numer_zredagowany(n)) for n in _numery(stara)]
    nowe, _ = scal(obecne, _numery(nowa), rodzaj="telefon")
    sep = "; " if ";" in stara else ", "
    wynik = sep.join(n for n, _ in nowe)
    zmienione = [n for n, _ in nowe] != _numery(stara)
    return wynik, zmienione


def _kanoniczne_www(wartosc):
    """Sprowadza adres strony do zapisu bazy: schemat http(s) obowiązkowy (Z5)."""
    wartosc = (wartosc or "").strip()
    if not wartosc:
        return ""
    if not re.match(r"(?i)^https?://", wartosc):
        wartosc = "https://" + wartosc.lstrip("/")
    return wartosc


def _tylko_numer(wartosc):
    """Adres złożony z samego numeru budynku (bez nazwy ulicy) — niepełny (Z5)."""
    return not re.search(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]", wartosc)


def _dowod_rekordu(dowod, rekord_kpp):
    """Dokłada do dowodu KPPID i numer wiersza oryginału (zarzut Z6)."""
    kpp_id = (rekord_kpp.get("kpp_id") or "").strip()
    wiersz = rekord_kpp.get("wiersz_zrodla")
    czesci = [dowod] if dowod else []
    if kpp_id:
        czesci.append("KPPID %s" % kpp_id)
    if wiersz:
        czesci.append("wiersz oryginału %s" % wiersz)
    return ", ".join(czesci)


def _potwierdzone_pola(przed, pole):
    """Słownik tożsamość → data potwierdzenia wartości pola w stanie „przed".

    Potwierdzenie przez stronę instytucji jest **wyłącznie jawne**: źródło prawdy
    (część 4, K4) niesie `potwierdzone` — słownik pole → wartości potwierdzone.
    Każda wartość niesie datę swojego potwierdzenia (zarzut R3), więc przy braku
    podobieństwa zastępowana jest wartość potwierdzona najdawniej, nie pierwsza
    w komórce. Zapis wartości przyjmujemy w dwóch postaciach: słownik
    wartość → data albo lista pozycji `{"wartosc", "data"}`; sama lista wartości
    (bez dat) znaczy „potwierdzone bez daty". Data `potwierdzono` karty to jej
    rodowód (kiedy pobrano rekord warstwy zastanej), NIE potwierdzenie wartości
    przez stronę — traktowanie jej jako potwierdzenia dopisywało co kwartał drugi
    adres i nigdy nie zastępowało nieaktualnej wartości (pkt 87 „nieaktualny
    zostaje na zawsze").
    """
    jawne = (przed.get("potwierdzone") or {}).get(pole)
    if jawne is None:
        return {}
    rodzaj = POLA_KPP_WIELOKROTNE.get(pole, "tekst")
    if isinstance(jawne, dict):
        return {tozsamosc(rodzaj, w): data for w, data in jawne.items()}
    wynik = {}
    for pozycja in jawne:
        if isinstance(pozycja, dict):
            wynik[tozsamosc(rodzaj, pozycja.get("wartosc"))] = pozycja.get("data")
        else:
            wynik[tozsamosc(rodzaj, pozycja)] = None
    return wynik


def podmiany_karty(przed, rekord_kpp, bieg, dowod, potwierdzone=None):
    """Wiersze zestawu zmian dla jednej karty wobec rekordu KPP.

    `przed` — obecny stan karty (słownik pól) ze źródła prawdy. `rekord_kpp` —
    dopasowany rekord katalogu. Zwraca listę wierszy w formacie K4. Puste pole
    źródła nie kasuje wartości (WYMAGANIA-STALE 3.4): pomijamy je.
    """
    ustalono = time.strftime("%Y-%m-%d")
    dowod = _dowod_rekordu(dowod, rekord_kpp)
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
        # Ulica ze źródła złożona z samego numeru budynku (bez nazwy) przy niepustym
        # adresie karty pogorszyłaby wartość — nie proponujemy (Z5, „naprawiać nie usuwać").
        if pole == "ulica" and stara and _tylko_numer(nowa):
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
        surowa = (rekord_kpp.get(pole) or "").strip()
        if not surowa:
            continue
        nowa = _kanoniczne_www(surowa) if rodzaj == "url" else surowa
        stara = (przed.get(pole) or "").strip()
        scalona, zmiany = scal_ciagi(
            stara, [nowa], rodzaj=rodzaj, potwierdzone=_potwierdzone_pola(przed, pole))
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

    `przed` — obecny stan komórki (z `id`). `ze_strony` — dane kontaktowe wydziału
    ze strony. Klucz komórki to jej **jednoznaczny `id`** (nie para
    instytucja_id/numer, która zlewała 652 komórki z pustym numerem — zarzut Z11);
    nazwy i numeru nie ruszamy. Osoby funkcyjne komórki idą przez `podmiany_osoby`.
    """
    ustalono = time.strftime("%Y-%m-%d")
    klucz = str(przed.get("id"))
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
        surowa = (ze_strony.get(pole) or "").strip()
        if not surowa:
            continue
        nowa = _kanoniczne_www(surowa) if rodzaj == "url" else surowa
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

    Klucz osoby to jej **jednoznaczny `id`** (nie para instytucja_id/funkcja,
    która zlewała 1 620 osób w 761 grup i przy dwóch wiceprezesach dawała fałszywe
    podmiany — zarzut Z11). Zakres: wszystkie osoby funkcyjne (nie tylko
    kierownictwo). Puste pole źródła nie kasuje wartości.
    """
    ustalono = time.strftime("%Y-%m-%d")
    klucz = str(przed.get("id"))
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


KOLUMNY_KARTY = ("id", "nazwa", "nazwa_norm", "grupa", "podgrupa", "rodzaj",
                 "nip", "regon", "teryt_siedziby", "wojewodztwo", "powiat",
                 "gmina", "miejscowosc", "kod_pocztowy", "ulica", "telefon",
                 "faks", "email", "www", "epuap", "edoreczenia", "potwierdzono")


def _przez_zrodlo():
    """Zwraca moduł źródła prawdy (`kod/zrodlo`, część 4), gdy jest dostępny.

    Brak samego modułu to jedyny powód pominięcia go: łapiemy wyłącznie
    `ImportError` o `name == "zrodlo"`. Błąd zgłoszony z wnętrza `kod/zrodlo`
    (brak zależności, wada modułu) ma inne `name` — przepuszczamy go, bieg
    zawodzi, zamiast po cichu przełączać się na bazę (zarzuty Z7, R7).
    """
    try:
        import zrodlo
    except ImportError as blad:
        if blad.name == "zrodlo":
            return None
        raise
    return zrodlo


def _karty_zrodla_prawdy(baza_sciezka):
    """Obecny stan kart ze źródła prawdy (część 4) albo — dopóki go nie ma —

    z bazy w trybie tylko do odczytu (pomost, pkt 95). Zwraca listę słowników.
    """
    zrodlo = _przez_zrodlo()
    if zrodlo is not None:
        return list(zrodlo.wczytaj("karty"))
    if not baza_sciezka or not Path(baza_sciezka).exists():
        return []
    polaczenie = sqlite3.connect("file:%s?mode=ro" % baza_sciezka, uri=True)
    try:
        wiersze = polaczenie.execute(
            "SELECT %s FROM karty" % ", ".join(KOLUMNY_KARTY)).fetchall()
    finally:
        polaczenie.close()
    return [dict(zip(KOLUMNY_KARTY, w, strict=True)) for w in wiersze]


def policz(karty, rekordy_kpp, bieg, dowod, odrzucone):
    """Rdzeń biegu: dopasowanie kart do KPP i policzenie podmian.

    Zwraca (wiersze_zestawu, statystyki, niedopasowane, konflikty). `karty` —
    stan ze źródła prawdy, `rekordy_kpp` — lista rekordów katalogu, `odrzucone` —
    zbiór kluczy odrzuconych podmian (pkt 97). Karty o dopasowaniu wątpliwym
    (cudzy identyfikator, obcy obszar) nie idą do podmian, lecz do konfliktów
    (zarzuty Z3, Z4).
    """
    indeks = kpp.indeksuj(rekordy_kpp)
    indeks_nazw = dopasowanie.indeks_po_nazwie(rekordy_kpp)
    dopasowania, niedopasowane, licznik_metod, konflikty = dopasowanie.dopasuj(
        karty, indeks, indeks_nazw)
    po_id = {k["id"]: k for k in karty}
    wiersze = []
    wykaz_pol = []
    pominietych_odrzuconych = 0
    for karta_id, trafienie in dopasowania.items():
        rekord_kpp = trafienie["kpp"]
        # Wartości pól KPP spoza formatu K4 (telefon w zapisie wykładniczym itp.)
        # nie idą do podmian — trafiają do wykazu do decyzji człowieka (zarzut R1).
        for odrzucone_pole in rekord_kpp.get("pola_odrzucone") or ():
            wykaz_pol.append({
                "typ": "pole KPP", "stan": "wartość spoza formatu K4",
                "karta_id": karta_id, "kpp_id": rekord_kpp.get("kpp_id"),
                "pole": odrzucone_pole["pole"], "wartosc": odrzucone_pole["wartosc"]})
        potwierdzone = po_id[karta_id].get("potwierdzone")
        for wiersz in podmiany_karty(po_id[karta_id], rekord_kpp, bieg, dowod,
                                     potwierdzone=potwierdzone):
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
        "kart_w_konflikcie": len(konflikty),
        "metody_dopasowania": licznik_metod,
        "podmian": len(wiersze),
        "podmian_pominietych_odrzuconych": pominietych_odrzuconych,
        "kart_pominietych_bez_dopasowania": len(niedopasowane),
        # Liczba pominiętych kart do zapisu w `biegi_aktualizacji` (pkt 8) —
        # część 2 (`wejscie_na_produkcje.ostempluj`) bierze ją stąd.
        "pominietych_kart": len(niedopasowane),
        "pol_kpp_spoza_formatu": len(wykaz_pol),
    }
    return wiersze, statystyki, niedopasowane, konflikty, dopasowania, wykaz_pol


def _wczytaj_jsonl(sciezka):
    if not sciezka or not Path(sciezka).exists():
        return []
    with open(sciezka, encoding="utf-8") as strumien:
        return [json.loads(w) for w in strumien if w.strip()]


KOL_KOMORKI = ("id", "instytucja_id", "numer", "nazwa", "telefon", "faks",
               "email", "www", "przewodniczacy", "ulica", "kod_pocztowy", "miejscowosc")
KOL_OSOBY = ("id", "instytucja_id", "funkcja", "imie", "nazwisko", "telefon", "email")


def _stan_tabeli(baza_sciezka, tabela, kolumny):
    """Obecny stan tabeli po jednoznacznym `id`: id → wiersz.

    Ze źródła prawdy (`kod/zrodlo`), a dopóki go nie ma — z bazy-pomostu. Klucz
    to `id`, nie para instytucja_id/numer|funkcja, która zlewa wiele wierszy (Z11).
    """
    zrodlo = _przez_zrodlo()
    if zrodlo is not None:
        return {str(w["id"]): w for w in zrodlo.wczytaj(tabela)}
    if not baza_sciezka or not Path(baza_sciezka).exists():
        return {}
    polaczenie = sqlite3.connect("file:%s?mode=ro" % baza_sciezka, uri=True)
    try:
        wiersze = polaczenie.execute("SELECT %s FROM %s" % (", ".join(kolumny), tabela)).fetchall()
    finally:
        polaczenie.close()
    return {str(w[0]): dict(zip(kolumny, w, strict=True)) for w in wiersze}


def policz_komorki_osoby(baza, zrodlo_komorek, zrodlo_osob, bieg, odrzucone):
    """Podmiany komórek (pkt 93) i osób funkcyjnych (pkt 94) ze stron instytucji.

    Źródło to rekordy zebrane ze stron (np. sądów): każdy rekord niesie `id`
    komórki albo osoby (ustalone przez czytnik przy dopasowaniu do bazy), pola
    kontaktowe oraz `zrodlo_domena`/`dowod`. Dopasowanie po `id`; brak dopasowania
    → do wykazu, nie do podmiany (bieg nie dodaje ani nie kasuje — WYMAGANIA-STALE
    3.2). Zwraca (wiersze, bez_dopasowania) — drugie to wykaz nowych/nieznalezionych
    do decyzji człowieka (pkt 93/94, zarzut Z12).
    """
    stan_komorek = _stan_tabeli(baza, "komorki", KOL_KOMORKI)
    stan_osob = _stan_tabeli(baza, "osoby", KOL_OSOBY)
    wiersze = []
    bez_dopasowania = []
    for rekord in zrodlo_komorek:
        przed = stan_komorek.get(str(rekord.get("id")))
        if przed is None:
            bez_dopasowania.append({"typ": "komorka", "stan": "nieznaleziona w bazie",
                                    **{k: rekord.get(k) for k in
                                       ("id", "instytucja_id", "numer", "nazwa")}})
            continue
        domena = rekord.get("zrodlo_domena", "")
        dowod = rekord.get("dowod", "strona instytucji")
        for wiersz in podmiany_komorki(przed, rekord, bieg, dowod, domena):
            if not modul_odrzucone.czy_odrzucona(odrzucone, wiersz["tabela"],
                                                 wiersz["klucz"], wiersz["pole"], wiersz["po"]):
                wiersze.append(wiersz)
    for rekord in zrodlo_osob:
        przed = stan_osob.get(str(rekord.get("id")))
        if przed is None:
            bez_dopasowania.append({"typ": "osoba", "stan": "nieznaleziona w bazie",
                                    **{k: rekord.get(k) for k in
                                       ("id", "instytucja_id", "funkcja", "imie", "nazwisko")}})
            continue
        domena = rekord.get("zrodlo_domena", "")
        dowod = rekord.get("dowod", "strona instytucji")
        for wiersz in podmiany_osoby(przed, rekord, bieg, dowod, domena):
            if not modul_odrzucone.czy_odrzucona(odrzucone, wiersz["tabela"],
                                                 wiersz["klucz"], wiersz["pole"], wiersz["po"]):
                wiersze.append(wiersz)
    return wiersze, bez_dopasowania


def _slug(*czesci):
    """Nazwa katalogu bez polskich znaków i spacji (układ drzewa, K4/pkt 89)."""
    from normalizacja import bez_znakow
    tekst = " ".join(c for c in czesci if c)
    tekst = bez_znakow(tekst.strip().lower())
    tekst = re.sub(r"[^a-z0-9]+", "-", tekst).strip("-")
    return tekst or "bez-rodzaju"


def _suma_pliku(sciezka):
    import hashlib
    skrot = hashlib.sha256()
    with open(sciezka, "rb") as plik:
        for kawalek in iter(lambda: plik.read(1 << 20), b""):
            skrot.update(kawalek)
    return skrot.hexdigest()


def zapisz_wyciagi(katalog_pobran, data, plik_kpp, po_id, dopasowania):
    """Wycina z oryginału KPP wyciągi według gałęzi drzewa (grupa/podgrupa/rodzaj).

    Układ: `pobrania/<grupa>/[<podgrupa>/]<rodzaj>/kpp/<data>/wyciag.jsonl`
    (WYMAGANIA-STALE 2.4, K4, zarzut Z6). Każdy wyciąg niesie sumę kontrolną
    oryginału i numery wierszy oryginału, z których powstał — dowód pozostaje
    sprawdzalny, oryginał w `_calosc/` nietknięty. Zwraca liczbę wyciągów.
    """
    if not data or not plik_kpp or not Path(plik_kpp).exists():
        return 0
    suma = _suma_pliku(plik_kpp)
    wedle_galezi = {}
    for karta_id, trafienie in dopasowania.items():
        karta = po_id[karta_id]
        galaz = (_slug(karta.get("grupa")), _slug(karta.get("podgrupa")), _slug(karta.get("rodzaj")))
        wedle_galezi.setdefault(galaz, []).append((karta_id, trafienie["kpp"]))
    korzen = Path(katalog_pobran)
    zapisanych = 0
    for (grupa, podgrupa, rodzaj), pozycje in wedle_galezi.items():
        czlony = [grupa] + ([podgrupa] if podgrupa != "bez-rodzaju" else []) + [rodzaj]
        cel = korzen.joinpath(*czlony, "kpp", data)
        cel.mkdir(parents=True, exist_ok=True)
        with (cel / "wyciag.jsonl").open("w", encoding="utf-8") as plik:
            for karta_id, rekord in pozycje:
                plik.write(json.dumps({
                    "karta_id": karta_id,
                    "kpp_id": rekord.get("kpp_id"),
                    "wiersz_oryginalu": rekord.get("wiersz_zrodla"),
                    "nazwa": rekord.get("nazwa"),
                }, ensure_ascii=False) + "\n")
        (cel / "wyciag.jsonl.zrodlo").write_text(json.dumps({
            "oryginal": str(plik_kpp), "sha256_oryginalu": suma,
            "data": data, "wierszy_wyciagu": len(pozycje),
        }, ensure_ascii=False) + "\n", encoding="utf-8")
        zapisanych += 1
    return zapisanych


def zapisz(wyjscie, bieg, wiersze, statystyki, niedopasowane, konflikty=(), wykaz=()):
    """Zapisuje zestaw zmian, wykazy, konflikty i podsumowanie do katalogu wyjścia."""
    kat = Path(wyjscie)
    kat.mkdir(parents=True, exist_ok=True)
    zestaw = kat / ("zestaw-zmian-%s.jsonl" % bieg)
    with zestaw.open("w", encoding="utf-8") as plik:
        for wiersz in wiersze:
            plik.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
    (kat / ("niedopasowane-%s.jsonl" % bieg)).write_text(
        "".join(json.dumps({"karta_id": i}, ensure_ascii=False) + "\n" for i in niedopasowane),
        encoding="utf-8")
    # Karty o dopasowaniu wątpliwym (Z3, Z4) — do rozstrzygnięcia przez człowieka.
    (kat / ("konflikty-%s.jsonl" % bieg)).write_text(
        "".join(json.dumps(k, ensure_ascii=False) + "\n" for k in konflikty),
        encoding="utf-8")
    # Wykaz nowych i nieznalezionych wydziałów i osób (pkt 93/94, Z12).
    (kat / ("wykaz-%s.jsonl" % bieg)).write_text(
        "".join(json.dumps(w, ensure_ascii=False) + "\n" for w in wykaz),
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
    parser.add_argument("--data-kpp", default="",
                        help="data oryginału KPP dla układu wyciągów (domyślnie z nazwy katalogu)")
    argumenty = parser.parse_args(argv)

    # Pobrania (dowód) w układzie drzewa — domyślnie KATALOG_POBRAN/_calosc
    # (część 2, `kod/ustawienia.py`; zarzut Z8), nie ścieżka wpisana na sztywno.
    pobrania = Path(argumenty.pobrania) if argumenty.pobrania \
        else polozenia.katalog_pobran() / "_calosc"
    plik_kpp = Path(argumenty.kpp) if argumenty.kpp else None
    data_kpp = argumenty.data_kpp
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
    if not data_kpp:
        # Data z nazwy katalogu oryginału (…/kpp/<data>/export_gov.csv).
        rodzic = plik_kpp.parent.name
        data_kpp = rodzic if re.match(r"\d{4}-\d{2}-\d{2}", rodzic) else ""
    dowod = "Katalog Podmiotów Publicznych (dane.gov.pl, zbiór %d%s)" % (
        kpp.ZBIOR, ", %s" % data_kpp if data_kpp else "")

    rekordy_kpp = list(kpp.wczytaj(plik_kpp))
    karty = _karty_zrodla_prawdy(argumenty.baza or None)
    if not karty:
        print("brak kart w źródle prawdy i w bazie — nie ma wobec czego liczyć",
              file=sys.stderr)
        return 1
    po_id = {k["id"]: k for k in karty}
    # Lista odrzuconych (pkt 97): jawnie wskazana albo z położenia domyślnego,
    # żeby wywołanie z kontraktu K4 (bez --odrzucone) i tak ją czytało (zarzut Z9).
    lista_odrzucen = argumenty.odrzucone or str(modul_odrzucone.polozenie_domyslne())
    odrzucone = modul_odrzucone.wczytaj(lista_odrzucen)

    wiersze, statystyki, niedopasowane, konflikty, dopasowania, wykaz_pol = policz(
        karty, rekordy_kpp, argumenty.bieg, dowod, odrzucone)
    statystyki["rekordow_kpp"] = len(rekordy_kpp)
    statystyki["plik_kpp"] = str(plik_kpp)
    statystyki["lista_odrzucen"] = lista_odrzucen

    # Wyciągi KPP według gałęzi drzewa z sumą oryginału i numerami wierszy (Z6).
    statystyki["wyciagow_kpp"] = zapisz_wyciagi(
        pobrania.parent if pobrania.name == "_calosc" else pobrania,
        data_kpp, plik_kpp, po_id, dopasowania)

    # Komórki (wydziały) i osoby funkcyjne ze stron instytucji (pkt 93, 94).
    # Bez wskazanego źródła krok pomijany — źródła rodzaj po rodzaju do ustalenia;
    # dla sądów źródłem są ich strony (rozszerzenie `pobierz_prezesow`).
    kom = _wczytaj_jsonl(argumenty.komorki_zrodlo)
    osoby = _wczytaj_jsonl(argumenty.osoby_zrodlo)
    wykaz = list(wykaz_pol)
    if kom or osoby:
        wiersze_ko, bez_dop = policz_komorki_osoby(
            argumenty.baza or None, kom, osoby, argumenty.bieg, odrzucone)
        wiersze += wiersze_ko
        wykaz += bez_dop
        statystyki["podmian_komorek_i_osob"] = len(wiersze_ko)
        statystyki["komorek_osob_bez_dopasowania"] = len(bez_dop)
        statystyki["podmian"] = len(wiersze)

    zestaw = zapisz(argumenty.wyjscie, argumenty.bieg, wiersze, statystyki,
                    niedopasowane, konflikty, wykaz)
    statystyki["zestaw"] = str(zestaw)
    print(json.dumps(statystyki, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
