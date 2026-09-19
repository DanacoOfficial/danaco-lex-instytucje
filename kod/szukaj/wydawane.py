# -*- coding: utf-8 -*-
"""Biała lista pól wydawanych użytkownikowi oraz identyfikatory publiczne.

Dwie zasady Operatora (19.09.2026) spotykają się tutaj, tuż przed wyjściem
odpowiedzi z usługi:

* **Biała lista pól (pkt 54).** Na produkcji użytkownik widzi wyłącznie pola
  użytkowe. Nie widzi pól wewnętrznych (`nazwa_norm`, `id_zastany`, `tekst`…)
  ani **żadnych opisów pochodzenia danych i tekstów licencyjnych**
  (`zrodla`, `zrodlo_polozenia`, `zrodlo_url`, `telefon_zrodlowy`). Znak wydawcy
  zostaje. Jedyny wyjątek od zakazu pochodzenia: pole domeny źródła dla stopki.
* **Stopka źródła (pkt 102).** Usługa wydaje jedno pole `zrodlo_domena` —
  domenę **źródła instytucjonalnego** danych kontaktowych karty (strona
  instytucji albo oficjalny rejestr), nigdy serwisu pośredniczącego. Dopóki
  bieg (część 3) nie zapisze źródła instytucjonalnego przy wartościach, pole
  jest puste — stopka staje się obowiązkowa od pierwszej aktualizacji
  (27.12.2026), a zgadywanie domeny z pośrednika byłoby wprost zakazane.
* **Identyfikatory niekolejne (pkt 58).** Każdy identyfikator karty wychodzący
  z usługi jest zamieniany na publiczny (`identyfikatory.publiczny`), żeby
  skrypt nie przeszedł kolejnych numerów.
"""

import contextlib
from urllib.parse import urlsplit

from kod.szukaj import identyfikatory, mapa

# Pola skrócone wydawane w wyniku wyszukiwania i w podpowiedziach. Zbiór
# zamknięty — nowe pole techniczne nie wycieknie, bo nie ma go na liście.
POLA_WYNIKU = frozenset({
    "id", "nazwa", "nazwa_skrocona", "grupa", "podgrupa", "rodzaj",
    "ulica", "kod_pocztowy", "miejscowosc", "wojewodztwo", "powiat", "gmina",
    "telefon", "faks", "email", "www", "epuap", "edoreczenia",
    "nip", "regon", "teryt_siedziby",
    "szerokosc", "dlugosc", "dokladnosc_polozenia", "odleglosc_km",
})

# Pola skalarne pełnej karty. Struktury zagnieżdżone (komórki, osoby,
# właściwość, podstawy prawne, ścieżka odwoławcza, powiązania, rachunki) oraz
# znak wydawcy przechodzą osobno, poniżej.
POLA_KARTY = POLA_WYNIKU | frozenset({
    "rachunki", "uwagi", "potwierdzono", "telefon_dopisek", "faks_dopisek",
})

# Znak wydawcy — wymaganie stałe, zostaje na karcie mimo zakazu pochodzenia.
POLA_WYDAWCY = frozenset({"wydawca", "prawa", "witryna", "produkt", "stan_na"})

# Biała lista pól każdej struktury zagnieżdżonej i wykaz kluczy, które są
# odnośnikami do KART (zamieniane na identyfikator publiczny). Identyfikatory
# komórek i wierszy (`komorki[].id`, `instytucja_id`, `komorka_odwolawcza_id`)
# nie są kartami: nie wychodzą i nie są przeliczane permutacją kart (pkt 58).
# Pola pochodzenia (`zrodl*`, `pobrano`) i wewnętrzne (`*_norm`) nie są na
# żadnej z list, więc się nie przedostają (pkt 54).
POLA_KOMORKI = frozenset({
    "numer", "nazwa", "rodzaj_spraw", "rodzaj_spraw_nazwa", "ulica",
    "kod_pocztowy", "miejscowosc", "telefon", "faks", "email", "www",
    "przewodniczacy", "uwagi", "jednostka_odwolawcza", "komorka_odwolawcza",
    "telefon_dopisek", "faks_dopisek",
})
POLA_OSOBY = frozenset({
    "funkcja", "kieruje", "tytul", "imie", "nazwisko", "od_kiedy", "telefon", "email",
    "telefon_dopisek",
})
POLA_WLASCIWOSC = frozenset({"obszar", "rodzaj_obszaru", "teryt", "zakres", "zakres_dane"})
POLA_PODSTAWY = frozenset({
    "eli", "jednostka_redakcyjna", "tytul", "adres_publikacyjny", "rocznik",
    "pozycja", "data_ogloszenia", "data_wejscia_w_zycie", "status", "w_mocy",
    "tekst_jednolity_dla", "zakres", "nazwa_w_akcie",
})
POLA_POWIAZANIA = frozenset({"rola", "cel_nazwa"})
POLA_JEDNOSTKA = frozenset({"nazwa", "rodzaj", "miejscowosc"})
POLA_RACHUNKI = frozenset({"rodzaj_rachunku", "numer", "opis"})
POLA_KROK = frozenset({
    "krok", "warunek", "tryb", "organ_nazwa", "podstawa_prawna", "pewnosc", "uwaga",
})
POLA_TERMIN = frozenset({"nazwa", "termin", "liczony_od", "podstawa_prawna", "uwaga"})
POLA_KATALOG = frozenset({"tree", "grupa", "podgrupa", "rodzaj", "kolejnosc", "liczba"})

# (biała lista pól, klucze będące odnośnikami do kart) dla struktur prostych.
STRUKTURY_PROSTE = {
    "komorki": (POLA_KOMORKI, frozenset({"jednostka_odwolawcza_id"})),
    "osoby": (POLA_OSOBY, frozenset()),
    "kierownictwo": (POLA_OSOBY, frozenset()),
    "wlasciwosc": (POLA_WLASCIWOSC, frozenset()),
    "podstawy_prawne": (POLA_PODSTAWY, frozenset()),
    "powiazania": (POLA_POWIAZANIA, frozenset({"cel_id"})),
    "jednostki_podlegle": (POLA_JEDNOSTKA, frozenset({"id"})),
    "rachunki_wykaz": (POLA_RACHUNKI, frozenset()),
}

# Klucze niosące identyfikator karty na poziomie głównym — zamieniane na
# publiczny przy wyjściu i odczytywane jako publiczne przy wejściu.
KLUCZE_ID = ("id", "jednostka_nadrzedna_id")


def domena(url):
    """Sama domena z adresu — bez schematu, ścieżki i „www."."""
    if not url:
        return ""
    adres = str(url).strip()
    if "//" not in adres:
        adres = "//" + adres
    host = (urlsplit(adres).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _publiczny(wartosc):
    if wartosc is None:
        return None
    with contextlib.suppress(ValueError, TypeError):
        return identyfikatory.publiczny(int(wartosc))
    return None


def _zewnetrznie(obiekt):
    """Zamienia identyfikatory na publiczne w słowniku albo liście — w miejscu."""
    if isinstance(obiekt, dict):
        for klucz, wartosc in list(obiekt.items()):
            if klucz in KLUCZE_ID and isinstance(wartosc, int):
                obiekt[klucz] = _publiczny(wartosc)
            else:
                _zewnetrznie(wartosc)
    elif isinstance(obiekt, list):
        for element in obiekt:
            _zewnetrznie(element)
    return obiekt


def wynik(wiersz):
    """Wiersz wyniku wyszukiwania oczyszczony do białej listy, z publicznym id."""
    oczyszczony = {k: w for k, w in wiersz.items() if k in POLA_WYNIKU}
    if "id" in oczyszczony:
        oczyszczony["id"] = _publiczny(oczyszczony["id"])
    return oczyszczony


def wyniki(wiersze):
    return [wynik(w) for w in wiersze]


# Pola podpowiedzi: nazwa, miejscowość, rodzaj i publiczne id — bez danych
# kontaktowych. Podpowiedź to autouzupełnianie pola, nie karta; dzięki temu
# nie wydaje telefonów ani adresów i nie musi liczyć się do budżetu (pkt 58).
POLA_PODPOWIEDZI = frozenset({"nazwa", "miejscowosc", "rodzaj", "id"})


def podpowiedzi(wiersze):
    """Podpowiedzi oczyszczone do nazwy, miejscowości i rodzaju — bez kontaktów."""
    oczyszczone = []
    for wiersz in wiersze:
        wpis = {k: w for k, w in wiersz.items() if k in POLA_PODPOWIEDZI}
        if "id" in wpis:
            wpis["id"] = _publiczny(wpis["id"])
        oczyszczone.append(wpis)
    return oczyszczone


def _oczysc_wpis(wpis, dozwolone, id_kart):
    """Jeden wiersz struktury: tylko pola z białej listy; odnośniki kart → publiczne."""
    if not isinstance(wpis, dict):
        return {}
    out = {}
    for klucz, wartosc in wpis.items():
        if klucz in id_kart:
            out[klucz] = _publiczny(wartosc) if isinstance(wartosc, int) else None
        elif klucz in dozwolone:
            out[klucz] = wartosc
    return out


def _oczysc_sciezke(warianty):
    """Ścieżka odwoławcza: warianty, kroki i zagnieżdżony termin — białą listą."""
    oczyszczone = []
    for wariant in warianty or ():
        if not isinstance(wariant, dict):
            continue
        kroki = []
        for krok in wariant.get("kroki") or ():
            wpis = _oczysc_wpis(krok, POLA_KROK, frozenset({"organ_id"}))
            termin = krok.get("termin_zaskarzenia") if isinstance(krok, dict) else None
            wpis["termin_zaskarzenia"] = (
                _oczysc_wpis(termin, POLA_TERMIN, frozenset())
                if isinstance(termin, dict) else termin)
            kroki.append(wpis)
        oczyszczone.append({
            "wariant": wariant.get("wariant"),
            "warunek": wariant.get("warunek"),
            "kroki": kroki,
        })
    return oczyszczone


def karta(rekord):
    """Pełna karta oczyszczona do białej listy, ze stopką źródła i publicznymi id.

    Biała lista działa też na strukturach zagnieżdżonych (pkt 54): każdą
    przepuszczamy wpis po wpisie, zostawiając wyłącznie pola użytkowe. Pola
    pochodzenia (`zrodl*`, `pobrano`) i wewnętrzne (`*_norm`, wewnętrzne `*_id`)
    nie mają wstępu; odnośniki do kart wychodzą jako identyfikator publiczny,
    a identyfikatory komórek i wierszy nie wychodzą wcale (pkt 58).
    """
    wydawane = {k: w for k, w in rekord.items() if k in POLA_KARTY or k in POLA_WYDAWCY}
    if "id" in wydawane:
        wydawane["id"] = _publiczny(wydawane["id"])
    if "jednostka_nadrzedna_id" in rekord and isinstance(rekord["jednostka_nadrzedna_id"], int):
        wydawane["jednostka_nadrzedna_id"] = _publiczny(rekord["jednostka_nadrzedna_id"])
    for nazwa, (dozwolone, id_kart) in STRUKTURY_PROSTE.items():
        if nazwa in rekord and isinstance(rekord[nazwa], list):
            wydawane[nazwa] = [_oczysc_wpis(w, dozwolone, id_kart) for w in rekord[nazwa]]
    nadrzedna = rekord.get("jednostka_nadrzedna")
    if isinstance(nadrzedna, dict):
        wydawane["jednostka_nadrzedna"] = _oczysc_wpis(
            nadrzedna, POLA_JEDNOSTKA, frozenset({"id"}))
    elif "jednostka_nadrzedna" in rekord:
        wydawane["jednostka_nadrzedna"] = None
    if "sciezka_odwolawcza" in rekord:
        wydawane["sciezka_odwolawcza"] = _oczysc_sciezke(rekord["sciezka_odwolawcza"])
    # Stopka źródła: domena źródła instytucjonalnego, gdy bieg ją zapisał.
    # `zrodlo_url` to dziś serwis pośredniczący — nie wolno go pokazać (pkt 102).
    wydawane["zrodlo_domena"] = domena(rekord.get("zrodlo_domena"))
    # Pole mapy (pkt 110): nazwa z adresem i współrzędne, bez adresów Google.
    wydawane["mapa"] = mapa.pole_mapy(rekord)
    return wydawane


def katalog(wiersze):
    """Drzewo katalogowe oczyszczone do białej listy — bez opisu źródła (pkt 54)."""
    return [{k: w for k, w in wiersz.items() if k in POLA_KATALOG} for wiersz in wiersze]


def eksport(wiersze):
    """Wiersze wykazu do CSV: białą listą, z publicznym id i kolumną `zrodlo`.

    Kolumna `zrodlo` ma tę samą ochronę co stopka karty (pkt 50, 102): niesie
    domenę źródła instytucjonalnego, a nie serwis pośredniczący; dopóki bieg jej
    nie zapisze, jest pusta.
    """
    oczyszczone = []
    for wiersz in wiersze:
        wpis = {k: w for k, w in wiersz.items() if k in POLA_WYNIKU}
        if "id" in wpis:
            wpis["id"] = _publiczny(wpis["id"])
        wpis["zrodlo"] = domena(wiersz.get("zrodlo_domena"))
        oczyszczone.append(wpis)
    return oczyszczone


def wewnetrzny_id(publiczny_id):
    """Numer wewnętrzny z identyfikatora publicznego; `ValueError` przy złym wpisie."""
    return identyfikatory.wewnetrzny(publiczny_id)


def publiczny_id(wewnetrzny):
    """Kanoniczny identyfikator publiczny numeru wewnętrznego karty.

    Postać kanoniczna doboru budżetu: warianty tego samego wpisu (małe litery,
    wiodące zero alfabetu base32) prowadzą do jednego numeru wewnętrznego, więc
    do budżetu liczy się to, co wyszło w odpowiedzi, a nie surowy parametr id.
    """
    return identyfikatory.publiczny(wewnetrzny)
