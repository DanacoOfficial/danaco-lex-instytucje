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

Brak danych radców o miejscu wykonywania zawodu (zarzut Z14, R5): adresu nie brak
w KIRP, brak go w **wykazie zbiorczym** rejestrradcow.pl, którym dysponujemy — ten
podaje przy radcy wyłącznie nazwisko, imiona, numer wpisu, izbę (OIRP), miejscowość
(siedzibę izby) i stan wykonywania zawodu, **nie adres ulicy** (sprostowanie R5f:
serwis nie przekierowuje, HTTP 200, brak robots.txt, wykaz `POST /Home/GetDataW`,
ok. 3 836 stron). Adres wykonywania zawodu jest wyłącznie na profilu radcy w katalogu
szukajradcy.pl, którego wyszukiwarka `/search` jest zabroniona przez robots.txt tamtego
hosta — dlatego adresu ulicy radcy nie pobieramy. Miejscowość bierzemy z wykazu (nazwa
własna, nie slug — zarzut R5c); ulica pozostaje pusta, nigdy zgadywana (WYMAGANIA 1.2).
Grupowanie spółek radców działa tą samą regułą adresu co u adwokatów — daje spółki,
gdy tylko pojawi się adres (dziś, przy pustych adresach, każdy radca to osobna karta).
"""

import json
import os
import re
import sys
import time

_TU = os.path.dirname(os.path.abspath(__file__))
_KOD = os.path.dirname(_TU)
for _p in (os.path.join(_KOD, "korekty"), os.path.join(_KOD, "zasilanie")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from pola_tekstowe import kanoniczny_telefon  # noqa: E402
from wspolne import ulica_bez_przedrostka  # noqa: E402

# Formy zbiorowe: kilku prawników pod jednym adresem to jedna kancelaria.
FORMY_ZBIOROWE = {"Spółka", "Oddział spółki", "Zespół adwokacki"}
STATUS_ADWOKAT = "Wykonujący zawód"
STATUS_RADCA = "Wykonuje zawód"
# Nazwy generyczne (bez imienia i nazwiska) — karta dostaje wtedy nazwę z osoby,
# żeby była wyszukiwalna po nazwisku i nie zlewała różnych adwokatów (zarzut R5).
# Filia to druga placówka tej samej praktyki, nie odrębna kancelaria — jej nazwa
# także jest generyczna.
NAZWY_GENERYCZNE = {"", "kancelaria", "kancelaria adwokacka", "kancelaria radcy prawnego",
                    "filia", "filia kancelarii", "filia kancelarii adwokackiej",
                    "filia kancelarii radcy prawnego"}

_RE_KOD = re.compile(r"\b(\d{2}-\d{3})\b")
# Ścisły format telefonu K4 (pkt 101) — jak w kpp.py.
_TELEFON_K4 = re.compile(r"^\+48 (?:\d{2} \d{3} \d{2} \d{2}|\d{3} \d{3} \d{3})$")


def _telefony_k4(numery):
    """Numery sprowadzone do formatu K4, bez powtórzeń; śmieć i adres e-mail w polu

    telefonu (zdarza się w wykazie) odpada — nie wpisujemy go do karty (zarzut R5).
    """
    wynik = []
    for surowy in numery or []:
        kanoniczny = kanoniczny_telefon(surowy or "")
        if not kanoniczny:
            continue
        for czlon in kanoniczny.split(","):
            czlon = czlon.strip()
            if _TELEFON_K4.match(czlon) and czlon not in wynik:
                wynik.append(czlon)
    return wynik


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
                "klucz": "|".join(str(c) for c in klucz),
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


def _etykieta_czlonkow(czlonkowie):
    """Nazwiska członków do nazwy kancelarii zbiorowej: „Kowalski", „Kowalski i

    Nowak", „Kowalski i inni" — po nazwisku ma się dać ją znaleźć (zarzut R5).
    """
    nazwiska = []
    for czlonek in czlonkowie:
        imie_nazwisko = (czlonek.get("imie_nazwisko") or "").split()
        nazwisko = imie_nazwisko[-1] if imie_nazwisko else ""
        if nazwisko and nazwisko not in nazwiska:
            nazwiska.append(nazwisko)
    if not nazwiska:
        return ""
    if len(nazwiska) == 1:
        return nazwiska[0]
    if len(nazwiska) == 2:
        return " i ".join(nazwiska)
    return "%s i inni" % nazwiska[0]


def _karta(kancelaria, rodzaj_solo, rodzaj_zbior, przedrostek_solo):
    kod, miejscowosc = kod_i_miejscowosc(kancelaria["kod_miejscowosc"])
    zbiorowa = kancelaria["forma"] in FORMY_ZBIOROWE or len(kancelaria["czlonkowie"]) > 1
    nazwa = kancelaria["nazwa"]
    if not nazwa or nazwa.lower() in NAZWY_GENERYCZNE:
        if zbiorowa:
            # Nazwa generyczna („Filia…", puste) zbiorowej kancelarii → z nazwisk
            # członków, żeby karta była wyszukiwalna, nie „Filia Kancelarii" (R5).
            nazwa = "%s %s" % (przedrostek_solo, _etykieta_czlonkow(kancelaria["czlonkowie"]))
            nazwa = nazwa.strip() if nazwa.strip() != przedrostek_solo else rodzaj_zbior
        else:
            nazwa = "%s %s" % (przedrostek_solo, kancelaria["czlonkowie"][0]["imie_nazwisko"])
    return {
        "nazwa": nazwa,
        "grupa": "Zawody prawnicze",
        "rodzaj": rodzaj_zbior if zbiorowa else rodzaj_solo,
        "forma": kancelaria["forma"],
        "ulica": ulica_bez_przedrostka(kancelaria["ulica"]),
        "kod_pocztowy": kod,
        "miejscowosc": miejscowosc,
        "izby": kancelaria.get("izby", []),
        "telefon": "; ".join(_telefony_k4(kancelaria["telefony"])),
        "email": "; ".join(sorted({c["email"] for c in kancelaria["czlonkowie"] if c["email"]})),
        "czlonkowie": kancelaria["czlonkowie"],
        "numery_wpisu": [c["numer_wpisu"] for c in kancelaria["czlonkowie"] if c["numer_wpisu"]],
        "klucz_grupy": kancelaria.get("klucz", ""),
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
    """Stały, **jednoznaczny** klucz karty do zestawu.

    Bierzemy klucz grupowania kancelarii (nazwa|ulica|kod|numer) — jest różny dla
    każdej kancelarii, więc `id_zmiany` nie powtarza się (zarzut R5): adwokat z filią
    daje dwie kancelarie o różnych adresach, a karta bez numeru wpisu różni się
    adresem, nie zlewa się w „izba:nazwa". Zapasowo (starsze wywołania bez klucza
    grupy) — izba i numery wpisu.
    """
    if karta.get("klucz_grupy"):
        return karta["klucz_grupy"]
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


def zestaw_adwokacki(wiersze, dowod_adresu=None):
    """Wiersze dopisania kart adwokackich z tabeli `adwokaci`.

    `dowod_adresu(karta)` — opcjonalny dopisek do dowodu o pochodzeniu adresu
    (odświeżenie z rejestru z URL albo adres z bazy), gdy adresy odświeżono z
    rejestru przed wytworzeniem zestawu (zarzut R5).
    """
    for kancelaria in grupuj_adwokatow(wiersze):
        karta = karta_adwokacka(kancelaria)
        dowod = "Krajowy Rejestr Adwokatów, wpisy: %s" % ", ".join(karta["numery_wpisu"][:20])
        if dowod_adresu:
            dowod += dowod_adresu(karta)
        yield wiersz_dopisania(karta, "rejestradwokatow.pl", dowod,
                               "przygotowanie kancelarii (pkt 38)")


def zestaw_radcowski(wiersze, dowod_adresu=None):
    """Wiersze dopisania kart radcowskich z tabeli `radcowie_prawni`.

    `dowod_adresu(karta)` — jak w `zestaw_adwokacki` (zarzut R5).
    """
    for kancelaria in grupuj_radcow(wiersze):
        karta = karta_radcowska(kancelaria)
        dowod = "Krajowy Rejestr Radców Prawnych KIRP, wpisy: %s" % ", ".join(
            karta["numery_wpisu"][:20])
        if dowod_adresu:
            dowod += dowod_adresu(karta)
        yield wiersz_dopisania(karta, "rejestrradcow.pl", dowod,
                               "przygotowanie kancelarii (pkt 38)")
