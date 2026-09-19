"""Adwokaci i radcowie prawni jako kancelarie (pkt 38, WYMAGANIA-STALE 5.6).

Do repozytorium wchodzą jak komornicy — kancelariami, wyszukiwalnymi po nazwie
(nazwą kancelarii bywa imię i nazwisko) i przez filtr nazwiska. Źródła otwarte:
Krajowy Rejestr Adwokatów (rejestradwokatow.pl) i Krajowy Rejestr Radców Prawnych
KIRP (rejestrradcow.pl) — te same, z których dane są już w bazie.

Program **nie dopisuje kart** — wytwarza zestaw dopisania kart (JSONL), który
człowiek zatwierdza ręcznie (WYMAGANIA-STALE 2.1, pkt 38). Karta kancelarii niesie
miejsce wykonywania zawodu; kancelarie wieloosobowe i spółki grupują członków
pod jednym adresem.
"""

import json
import re

# Formy zbiorowe: kilku prawników pod jednym adresem to jedna kancelaria.
FORMY_ZBIOROWE = {"Spółka", "Oddział spółki", "Zespół adwokacki"}
STATUS_ADWOKAT = "Wykonujący zawód"
STATUS_RADCA = "Wykonuje zawód"
NAZWY_GENERYCZNE = {"", "kancelaria", "kancelaria adwokacka"}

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


def _klucz_kancelarii(izba, miejsce, numer_wpisu):
    """Klucz grupowania. Kancelarie zbiorowe i nazwane łączą prawników pod jednym

    adresem; kancelaria jednoosobowa o nazwie generycznej („Kancelaria Adwokacka")
    nie jest łączona z inną pod tym samym adresem — to osobne praktyki w jednym
    budynku, nie spółka. Wtedy do klucza wchodzi numer wpisu.
    """
    nazwa = (miejsce.get("nazwa") or "").strip().lower()
    forma = (miejsce.get("forma") or "").strip()
    wspolna = forma in FORMY_ZBIOROWE or nazwa not in NAZWY_GENERYCZNE
    return (
        (izba or "").strip().lower(),
        nazwa,
        (miejsce.get("ulica") or "").strip().lower(),
        (miejsce.get("kod_miejscowosc") or "").strip().lower(),
        "" if wspolna else numer_wpisu,
    )


def grupuj_adwokatow(wiersze):
    """Grupuje adwokatów po miejscu wykonywania w kancelarie.

    `wiersze` — słowniki z kolumn tabeli `adwokaci` (miejsca_wykonywania jako
    tekst JSON). Zwraca listę kancelarii: adres, forma, członkowie, kontakt.
    """
    kancelarie = {}
    for wiersz in wiersze:
        if (wiersz.get("status") or "").strip() != STATUS_ADWOKAT:
            continue
        try:
            miejsca = json.loads(wiersz.get("miejsca_wykonywania") or "[]")
        except (ValueError, TypeError):
            miejsca = []
        czlonek = {
            "imie_nazwisko": _imie_nazwisko(wiersz),
            "numer_wpisu": (wiersz.get("numer_wpisu") or "").strip(),
            "izba": (wiersz.get("izba") or "").strip(),
            "email": (wiersz.get("email") or "").strip(),
        }
        if not miejsca:
            miejsca = [{"forma": "Kancelaria", "nazwa": "", "ulica": "",
                        "kod_miejscowosc": (wiersz.get("miejscowosc") or "").strip()}]
        for miejsce in miejsca:
            klucz = _klucz_kancelarii(wiersz.get("izba"), miejsce, czlonek["numer_wpisu"])
            kancelaria = kancelarie.setdefault(klucz, {
                "forma": (miejsce.get("forma") or "Kancelaria").strip(),
                "nazwa": (miejsce.get("nazwa") or "").strip(),
                "ulica": (miejsce.get("ulica") or "").strip(),
                "kod_miejscowosc": (miejsce.get("kod_miejscowosc") or "").strip(),
                "izba": (wiersz.get("izba") or "").strip(),
                "telefony": [],
                "czlonkowie": [],
            })
            for numer in miejsce.get("telefony") or []:
                if numer and numer not in kancelaria["telefony"]:
                    kancelaria["telefony"].append(numer)
            if czlonek not in kancelaria["czlonkowie"]:
                kancelaria["czlonkowie"].append(czlonek)
    return list(kancelarie.values())


def karta_adwokacka(kancelaria):
    """Buduje kartę kancelarii adwokackiej z pogrupowanego wpisu."""
    kod, miejscowosc = kod_i_miejscowosc(kancelaria["kod_miejscowosc"])
    zbiorowa = kancelaria["forma"] in FORMY_ZBIOROWE or len(kancelaria["czlonkowie"]) > 1
    nazwa = kancelaria["nazwa"]
    if not nazwa or nazwa.lower() in ("kancelaria adwokacka", "kancelaria"):
        if zbiorowa:
            nazwa = kancelaria["nazwa"] or "Kancelaria adwokacka"
        else:
            nazwa = "Kancelaria adwokacka %s" % kancelaria["czlonkowie"][0]["imie_nazwisko"]
    return {
        "nazwa": nazwa,
        "grupa": "Zawody prawnicze",
        "rodzaj": "Kancelaria adwokacka" if not zbiorowa else "Adwokacka spółka lub zespół",
        "forma": kancelaria["forma"],
        "ulica": kancelaria["ulica"],
        "kod_pocztowy": kod,
        "miejscowosc": miejscowosc,
        "izba": kancelaria["izba"],
        "telefon": "; ".join(kancelaria["telefony"]),
        "email": "; ".join(sorted({c["email"] for c in kancelaria["czlonkowie"] if c["email"]})),
        "czlonkowie": kancelaria["czlonkowie"],
        "numery_wpisu": [c["numer_wpisu"] for c in kancelaria["czlonkowie"] if c["numer_wpisu"]],
    }


def karta_radcowska(wiersz):
    """Kartę radcy prawnego wykonującego zawód (rejestr nie podaje adresu kancelarii).

    Adres kancelarii uzupełni odświeżenie profilu przed dopisaniem (pkt 38) —
    tu zostaje pusty, nigdy zgadywany (WYMAGANIA-STALE 1.2).
    """
    if (wiersz.get("status") or "").strip() != STATUS_RADCA:
        return None
    imie_nazwisko = ("%s %s" % (
        (wiersz.get("imiona") or "").title(),
        (wiersz.get("nazwisko") or "").title())).strip()
    return {
        "nazwa": "Kancelaria radcy prawnego %s" % imie_nazwisko,
        "grupa": "Zawody prawnicze",
        "rodzaj": "Kancelaria radcy prawnego",
        "forma": "Kancelaria",
        "ulica": "",
        "kod_pocztowy": "",
        "miejscowosc": (wiersz.get("miejscowosc") or "").title(),
        "izba": (wiersz.get("izba") or "").strip(),
        "telefon": "",
        "email": "",
        "czlonkowie": [{"imie_nazwisko": imie_nazwisko,
                        "numer_wpisu": (wiersz.get("numer_wpisu") or "").strip(),
                        "izba": (wiersz.get("izba") or "").strip(), "email": ""}],
        "numery_wpisu": [(wiersz.get("numer_wpisu") or "").strip()],
    }


def wiersz_dopisania(karta, zrodlo_domena, dowod):
    """Wiersz zestawu dopisania karty (nie podmiany pola — cała nowa karta)."""
    return {
        "akcja": "dopisz_karte",
        "tabela": "karty",
        "karta": karta,
        "zrodlo_domena": zrodlo_domena,
        "dowod": dowod,
        "autor": "przygotowanie kancelarii (pkt 38)",
    }


def zestaw_adwokacki(wiersze):
    """Wiersze dopisania kart adwokackich z tabeli `adwokaci`."""
    for kancelaria in grupuj_adwokatow(wiersze):
        karta = karta_adwokacka(kancelaria)
        dowod = "Krajowy Rejestr Adwokatów, wpisy: %s" % ", ".join(karta["numery_wpisu"][:20])
        yield wiersz_dopisania(karta, "rejestradwokatow.pl", dowod)


def zestaw_radcowski(wiersze):
    """Wiersze dopisania kart radcowskich z tabeli `radcowie_prawni`."""
    for wiersz in wiersze:
        karta = karta_radcowska(wiersz)
        if karta is None:
            continue
        dowod = "Krajowy Rejestr Radców Prawnych KIRP, wpis: %s" % (
            karta["numery_wpisu"][0] if karta["numery_wpisu"] else "")
        yield wiersz_dopisania(karta, "rejestrradcow.pl", dowod)
