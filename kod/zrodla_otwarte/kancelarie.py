"""Adwokaci i radcowie prawni jako kancelarie (pkt 38, WYMAGANIA-STALE 5.6).

Do repozytorium wchodzą jak komornicy — kancelariami, wyszukiwalnymi po nazwie
(nazwą kancelarii bywa imię i nazwisko) i przez filtr nazwiska. Źródła otwarte:
Krajowy Rejestr Adwokatów (rejestradwokatow.pl) i Krajowy Rejestr Radców Prawnych
KIRP (rejestrradcow.pl) — te same, z których dane są już w bazie.

Program **nie dopisuje kart** — wytwarza zestaw dopisania kart (JSONL, format K4),
który człowiek zatwierdza ręcznie (WYMAGANIA-STALE 2.1, pkt 38). Karta kancelarii
niesie miejsce wykonywania zawodu; kancelarie wieloosobowe i spółki grupują członków
pod jednym adresem — **bez względu na izbę** (członkowie spółki bywają z różnych izb;
zarzut Z14).

Brak danych radców o miejscu wykonywania zawodu (zarzut Z14): masowy wykaz KIRP,
którym dysponujemy, podaje przy radcy wyłącznie nazwisko, numer wpisu, izbę i miasto
**siedziby izby** (19 wartości = 19 izb, wszystkie karty równe siedzibie izby) oraz
znacznik posiadania strony (kolumna `strona` = „1", nie adres). Adresu, telefonu ani
e-maila kancelarii wykaz nie zawiera; nie ma też odnośnika do profilu, z którego dało
by się je odświeżyć. Dlatego miasta izby **nie wpisujemy jako miejsca wykonywania**
(to byłoby zgadywanie, WYMAGANIA-STALE 1.2) — pola adresowe zostają puste do czasu
ustalenia z profilu radcy (do decyzji Operatora, „Kroki wymagające decyzji").
Grupowanie spółek radców działa tą samą regułą adresu co u adwokatów — daje spółki,
gdy tylko pojawi się adres (dziś, przy pustych adresach, każdy radca to osobna karta).
"""

import json
import re
import time

# Formy zbiorowe: kilku prawników pod jednym adresem to jedna kancelaria.
FORMY_ZBIOROWE = {"Spółka", "Oddział spółki", "Zespół adwokacki"}
STATUS_ADWOKAT = "Wykonujący zawód"
STATUS_RADCA = "Wykonuje zawód"
NAZWY_GENERYCZNE = {"", "kancelaria", "kancelaria adwokacka", "kancelaria radcy prawnego"}

_RE_KOD = re.compile(r"\b(\d{2}-\d{3})\b")


def kod_i_miejscowosc(tekst):
    """Rozbija „00-867 Warszawa" na (kod_pocztowy, miejscowość)."""
    tekst = (tekst or "").strip()
    dopasowanie = _RE_KOD.search(tekst)
    if not dopasowanie:
        return "", tekst
    kod = dopasowanie.group(1)
    miejscowosc = (tekst[:dopasowanie.start()] + tekst[dopasowanie.end():]).strip(" ,")
    return kod, miejscowosc


def _imie_nazwisko(wiersz):
    imiona = " ".join(x for x in (wiersz.get("imie"), wiersz.get("imie2")) if x)
    return ("%s %s" % (imiona, wiersz.get("nazwisko", ""))).strip()


def _klucz_kancelarii(miejsce, numer_wpisu):
    """Klucz grupowania — **bez izby** (zarzut Z14). Kancelarie zbiorowe i nazwane

    łączą prawników pod jednym adresem, także z różnych izb; kancelaria jednoosobowa
    o nazwie generycznej („Kancelaria Adwokacka") nie jest łączona z inną pod tym
    samym adresem — to osobne praktyki w jednym budynku, nie spółka. Wtedy do klucza
    wchodzi numer wpisu.
    """
    nazwa = (miejsce.get("nazwa") or "").strip().lower()
    forma = (miejsce.get("forma") or "").strip()
    wspolna = forma in FORMY_ZBIOROWE or nazwa not in NAZWY_GENERYCZNE
    return (
        nazwa,
        (miejsce.get("ulica") or "").strip().lower(),
        (miejsce.get("kod_miejscowosc") or "").strip().lower(),
        "" if wspolna else numer_wpisu,
    )


def _grupuj(wiersze, status_wykonujacy, miejsca_wiersza):
    """Wspólny rdzeń grupowania w kancelarie po adresie (adwokaci i radcowie).

    `miejsca_wiersza(wiersz)` zwraca listę miejsc wykonywania (słowniki z forma,
    nazwa, ulica, kod_miejscowosc, telefony). Grupowanie pomija izbę w kluczu.
    """
    kancelarie = {}
    for wiersz in wiersze:
        if (wiersz.get("status") or "").strip() != status_wykonujacy:
            continue
        czlonek = {
            "imie_nazwisko": _imie_nazwisko(wiersz)
            if wiersz.get("imie") else _imiona_radcy(wiersz),
            "numer_wpisu": (wiersz.get("numer_wpisu") or "").strip(),
            "izba": (wiersz.get("izba") or "").strip(),
            "email": (wiersz.get("email") or "").strip(),
        }
        for miejsce in miejsca_wiersza(wiersz):
            klucz = _klucz_kancelarii(miejsce, czlonek["numer_wpisu"])
            kancelaria = kancelarie.setdefault(klucz, {
                "forma": (miejsce.get("forma") or "Kancelaria").strip(),
                "nazwa": (miejsce.get("nazwa") or "").strip(),
                "ulica": (miejsce.get("ulica") or "").strip(),
                "kod_miejscowosc": (miejsce.get("kod_miejscowosc") or "").strip(),
                "izby": [],
                "telefony": [],
                "czlonkowie": [],
            })
            if czlonek["izba"] and czlonek["izba"] not in kancelaria["izby"]:
                kancelaria["izby"].append(czlonek["izba"])
            for numer in miejsce.get("telefony") or []:
                if numer and numer not in kancelaria["telefony"]:
                    kancelaria["telefony"].append(numer)
            if czlonek not in kancelaria["czlonkowie"]:
                kancelaria["czlonkowie"].append(czlonek)
    return list(kancelarie.values())


def _imiona_radcy(wiersz):
    return ("%s %s" % ((wiersz.get("imiona") or "").title(),
                       (wiersz.get("nazwisko") or "").title())).strip()


def _miejsca_adwokata(wiersz):
    try:
        miejsca = json.loads(wiersz.get("miejsca_wykonywania") or "[]")
    except (ValueError, TypeError):
        miejsca = []
    if not miejsca:
        # Adwokat bez miejsca wykonywania — karta jednoosobowa, adres do ustalenia.
        return [{"forma": "Kancelaria", "nazwa": "", "ulica": "", "kod_miejscowosc": ""}]
    return miejsca


def _miejsca_radcy(wiersz):
    """Miejsca wykonywania radcy z wykazu KIRP.

    Masowy wykaz nie niesie adresu kancelarii (patrz nagłówek modułu), więc miejsce
    jest puste — nigdy miasto siedziby izby. Gdy odświeżenie z profilu poda adres
    (ulica/kod_miejscowosc), ta sama reguła zgrupuje radców w spółki po adresie.
    """
    ulica = (wiersz.get("ulica") or "").strip()
    kod = (wiersz.get("kod_miejscowosc") or "").strip()
    return [{"forma": (wiersz.get("forma") or "Kancelaria").strip(),
             "nazwa": (wiersz.get("nazwa_kancelarii") or "").strip(),
             "ulica": ulica, "kod_miejscowosc": kod,
             "telefony": wiersz.get("telefony") or []}]


def grupuj_adwokatow(wiersze):
    """Grupuje adwokatów po miejscu wykonywania w kancelarie (bez izby w kluczu)."""
    return _grupuj(wiersze, STATUS_ADWOKAT, _miejsca_adwokata)


def grupuj_radcow(wiersze):
    """Grupuje radców po miejscu wykonywania w kancelarie (bez izby w kluczu).

    Przy pustych adresach z wykazu KIRP każdy radca to osobna karta; reguła spółek
    (wspólny adres) włącza się sama, gdy adres zostanie odświeżony (zarzut Z14).
    """
    return _grupuj(wiersze, STATUS_RADCA, _miejsca_radcy)


def _karta(kancelaria, rodzaj_solo, rodzaj_zbior, przedrostek_solo):
    kod, miejscowosc = kod_i_miejscowosc(kancelaria["kod_miejscowosc"])
    zbiorowa = kancelaria["forma"] in FORMY_ZBIOROWE or len(kancelaria["czlonkowie"]) > 1
    nazwa = kancelaria["nazwa"]
    if not nazwa or nazwa.lower() in NAZWY_GENERYCZNE:
        if zbiorowa:
            nazwa = kancelaria["nazwa"] or rodzaj_zbior
        else:
            nazwa = "%s %s" % (przedrostek_solo, kancelaria["czlonkowie"][0]["imie_nazwisko"])
    return {
        "nazwa": nazwa,
        "grupa": "Zawody prawnicze",
        "rodzaj": rodzaj_zbior if zbiorowa else rodzaj_solo,
        "forma": kancelaria["forma"],
        "ulica": kancelaria["ulica"],
        "kod_pocztowy": kod,
        "miejscowosc": miejscowosc,
        "izby": kancelaria.get("izby", []),
        "telefon": "; ".join(kancelaria["telefony"]),
        "email": "; ".join(sorted({c["email"] for c in kancelaria["czlonkowie"] if c["email"]})),
        "czlonkowie": kancelaria["czlonkowie"],
        "numery_wpisu": [c["numer_wpisu"] for c in kancelaria["czlonkowie"] if c["numer_wpisu"]],
    }


def karta_adwokacka(kancelaria):
    """Buduje kartę kancelarii adwokackiej z pogrupowanego wpisu."""
    return _karta(kancelaria, "Kancelaria adwokacka", "Adwokacka spółka lub zespół",
                  "Kancelaria adwokacka")


def karta_radcowska(kancelaria):
    """Buduje kartę kancelarii radcy prawnego z pogrupowanego wpisu.

    Adres pozostaje pusty, nigdy zgadywany z miasta siedziby izby (zarzut Z14,
    WYMAGANIA-STALE 1.2) — do ustalenia z profilu radcy.
    """
    return _karta(kancelaria, "Kancelaria radcy prawnego",
                  "Radcowska spółka lub zespół", "Kancelaria radcy prawnego")


def _klucz_zestawu(karta):
    """Prowizoryczny, stały klucz karty do zestawu (izba+numery wpisu)."""
    izba = "/".join(karta.get("izby") or []) or "?"
    numery = ",".join(sorted(karta.get("numery_wpisu") or [])) or karta["nazwa"]
    return "%s:%s" % (izba, numery)


def wiersz_dopisania(karta, zrodlo_domena, dowod, autor):
    """Wiersz zestawu dopisania karty w formacie K4 (zarzut Z14).

    To nie podmiana pola, lecz cała nowa karta (`akcja` = dopisz_karte), ale niesie
    pola kontraktu: id_zmiany, klucz, ustalono — żeby część 4 i przedsionek (część 2)
    traktowały go jednolicie z podmianami.
    """
    klucz = _klucz_zestawu(karta)
    return {
        "id_zmiany": "kancelarie:%s:%s" % (karta["rodzaj"], klucz),
        "akcja": "dopisz_karte",
        "tabela": "karty",
        "klucz": klucz,
        "pole": "(cała karta)",
        "przed": "",
        "po": karta["nazwa"],
        "karta": karta,
        "zrodlo_domena": zrodlo_domena,
        "dowod": dowod,
        "ustalono": time.strftime("%Y-%m-%d"),
        "autor": autor,
        "uwagi": "dopisanie karty wyłącznie ręcznie, po zatwierdzeniu (pkt 38)",
    }


def zestaw_adwokacki(wiersze):
    """Wiersze dopisania kart adwokackich z tabeli `adwokaci`."""
    for kancelaria in grupuj_adwokatow(wiersze):
        karta = karta_adwokacka(kancelaria)
        dowod = "Krajowy Rejestr Adwokatów, wpisy: %s" % ", ".join(karta["numery_wpisu"][:20])
        yield wiersz_dopisania(karta, "rejestradwokatow.pl", dowod,
                               "przygotowanie kancelarii (pkt 38)")


def zestaw_radcowski(wiersze):
    """Wiersze dopisania kart radcowskich z tabeli `radcowie_prawni`."""
    for kancelaria in grupuj_radcow(wiersze):
        karta = karta_radcowska(kancelaria)
        dowod = "Krajowy Rejestr Radców Prawnych KIRP, wpisy: %s" % ", ".join(
            karta["numery_wpisu"][:20])
        yield wiersz_dopisania(karta, "rejestrradcow.pl", dowod,
                               "przygotowanie kancelarii (pkt 38)")
