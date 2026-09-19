"""Odczyt kierownictwa sądów ze stron własnych i biuletynów informacji publicznej.

Dla każdego sądu program szuka strony z kierownictwem, a na niej funkcji prezesa,
wiceprezesa i dyrektora wraz z imieniem i nazwiskiem. Zapisuje wyłącznie odczyty
pewne — funkcja i nazwisko w jednym miejscu tekstu — wraz z adresem strony.

Odczyt prowadzony jest wierszami treści, nie oknem znaków. Blok metryki biuletynu
(„Wytworzył", „Opublikował", „Rejestr zmian" i pokrewne) zostaje wycięty z tekstu
przed szukaniem osób, ponieważ niesie nazwiska redaktorów strony, nie kierownictwa.
Nazwisko przyjmowane jest wyłącznie wtedy, gdy stoi przy samej nazwie funkcji —
w tym samym wierszu albo w najbliższych wierszach poniżej.
"""

import argparse
import html
import json
import os
import re
import shutil
import sqlite3
import ssl
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from kod.szukaj.normalizacja import bez_znakow
from kod.korekty.pola_tekstowe import kanoniczny_telefon
from kod.zasilanie.wspolne import ulica_bez_przedrostka

_TU = os.path.dirname(os.path.abspath(__file__))
_KOD = os.path.dirname(_TU)


NAGLOWKI = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) danaco-lex-instytucje/1.0",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "pl,en;q=0.7",
}
ETYKIETY = re.compile(
    r"(?i)(kierownictw|prezes|wiceprezes|struktur|o[\s\-]s[aą]dzie|informacje[\s\-]o[\s\-]s[aą]dzie"
    r"|w[lł]adze|dyrektor|kadra|organy)"
)
SCIEZKI = (
    "/kierownictwo",
    "/informacje-o-sadzie/kierownictwo",
    "/o-sadzie/kierownictwo",
    "/sad/kierownictwo",
    "/informacje/kierownictwo",
    "/organy-sadu",
    "/prezes",
    "/prezes-sadu",
    "/o-sadzie",
    "/informacje-o-sadzie",
    "/struktura-organizacyjna",
)

# Wiersz metryki biuletynu — nazwiska w takim wierszu należą do redakcji strony.
METRYKA = re.compile(
    r"(?i)^[\W\d]{0,3}("
    r"wytworzy[łl]|wytworzenie|opublikowa[łl]|publikacja|zmodyfikowa[łl]|modyfikacja"
    r"|podmiot\s+(udost[eę]pniaj[aą]cy|odpowiedzialny|publikuj[aą]cy)"
    r"|osoba\s+(odpowiedzialna|publikuj[aą]ca|wytwarzaj[aą]ca|udost[eę]pniaj[aą]ca)"
    r"|data\s+(wytworzenia|publikacji|modyfikacji|udost[eę]pnienia|ostatniej)"
    r"|rejestr\s+zmian|rozwi[nń]\s+rejestr|metryka|metryczka|informacje\s+o\s+(artykule|dokumencie|publikacji)"
    r"|autor(\s+informacji)?|redaktor|wprowadzi[łl]|udost[eę]pni[łl]|zatwierdzi[łl]"
    r"|dokument\s+z\s+dnia|liczba\s+(wy[sś]wietle[nń]|ods[lł]on)|ods[lł]on|zmiany|podejrzyj"
    r"|drukuj\s+informacj|wersja\s+do\s+druku"
    r")\b\s*:?\s*"
)
# Wiersz przerywający szukanie osoby poniżej nazwy funkcji.
PRZERWA = re.compile(
    r"(?i)^[\W\d]{0,3}("
    r"sekretariat|tel|fax|faks|e[\-\s]?mail|godziny|przyj[eę]cia|adres|ul\.|al\.|pl\.|pok"
    r"|dane\s+kontaktowe|zakres\s+czynno[sś]ci|podzia[lł]\s+czynno[sś]ci|kompetencj"
    r"|zadania|obowi[aą]zki|skarg|wnios|kontakt|struktura|wydzia[lł]|oddzia[lł]|biuro"
    r"|kierownik|przewodnicz|rzecznik|inspektor|g[lł][oó]wny\s+ksi[eę]gowy|audytor"
    r")\b"
)
ROLA = re.compile(
    r"(?i)^[\W\d]{0,3}(?:p\.?\s*o\.?\s+)?(wiceprezes|prezes|dyrektor)(?:a|em|i|ow[iy]|[oó]w)?\b"
)
# Dopowiedzenie urzędowe po nazwie funkcji: „Sądu Okręgowego w Olsztynie".
DOPOWIEDZENIE = re.compile(
    r"(?i)^\s*s[aą]d(?:u|em|owi)?"
    r"(?:\s+(?:okr[eę]gowego|rejonowego|apelacyjnego|wojew[oó]dzkiego|najwy[zż]szego"
    r"|administracyjnego|garnizonowego|wojskowego|okr[eę]gowym|rejonowym))?"
)
MIEJSCE = re.compile(r"^\s*(?:w|we|dla)\s+([A-ZĄĆĘŁŃÓŚŹŻ][\w\-]*)((?:\s+[A-ZĄĆĘŁŃÓŚŹŻ][\w\-]*)?)")
ZAKRES = re.compile(r"(?i)^\s*(?:ds\.|do\s+spraw|d/s)\b[^\n]{0,90}")
ZNACZNIK = re.compile(r"<[^>]+>")
CZLON = r"[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]{1,}(?:-[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)*"
WYRAZ = re.compile(CZLON)
TYTULY = {"SSO", "SSA", "SSR", "SR", "SO", "SA", "Sędzia", "sędzia", "Pan", "Pani", "dr", "prof"}
FUNKCJE_NAZWY = {
    "prezes": "Prezes Sądu",
    "wiceprezes": "Wiceprezes Sądu",
    "dyrektor": "Dyrektor Sądu",
}
OKNO_WIERSZY = 4
OKNO_ZNAKOW = 220
NIE_NAZWISKO = {
    "dane", "sad", "sadu", "sady", "sadem", "wydzial", "biuro", "kontakt", "kontaktowe",
    "informacje", "adres", "telefon", "sekretariat", "oddzial", "referat", "godziny",
    "strona", "portal", "ogloszenia", "konta", "rachunki", "skargi", "wnioski", "zespol",
    "obslugi", "interesantow", "okregowego", "rejonowego", "apelacyjnego", "okregowy",
    "rejonowy", "apelacyjny", "wojewodzki", "wojewodzkiego", "administracyjny",
    "administracyjnego", "najwyzszy", "najwyzszego", "sprawy", "pomoc", "prawna",
    "deklaracja", "dostepnosc", "dostepnosci", "menu", "serwisu", "mapa", "ochrona",
    "danych", "osobowych", "elektroniczna", "skrzynka", "podawcza", "zamowienia",
    "publiczne", "praca", "oferty", "prezes", "wiceprezes", "dyrektor", "kierownik",
    "przewodniczacy", "rzecznik", "sedzia", "sedziego", "zastepca", "pelnomocnik",
    "wizytator", "kurator", "komornik", "notariusz", "struktura", "organizacyjna",
    "kierownictwo", "organy", "witamy", "aktualnosci", "komunikat", "komunikaty",
    "zarzadzenie", "obwieszczenie", "ogloszenie", "pdf", "plik", "pliku", "rozmiar",
    "czynnosci", "zakres", "podzial", "wykaz", "lista", "listy", "poniedzialek",
    "wtorek", "sroda", "czwartek", "piatek", "budynek", "pietro", "pokoj", "gmach",
    "sekcja", "sekcji", "samodzielna", "samodzielny", "kolegium", "zgromadzenie",
    "samorzad", "delegatura", "archiwum", "ksiegowosc", "kadry", "statystyka",
    "finansowy", "gospodarczy", "wizytacyjny", "cywilny", "karny", "rodzinny",
}

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "imiona.json"), encoding="utf-8") as _plik:
    IMIONA = set(json.load(_plik))

_luzny = ssl.create_default_context()
_luzny.check_hostname = False
_luzny.verify_mode = ssl.CERT_NONE

_PRZEGLADARKA = os.environ.get("DANACO_PRZEGLADARKA", "")


def _uprosc(wyraz):
    return wyraz.lower().translate(str.maketrans("ąćęłńóśźż", "acelnoszz"))


def _rozkoduj(dane, typ):
    """Rozkodowuje treść strony wedle nagłówka, znacznika meta i próby kolejnych stron kodowych."""
    kodowania = []
    dopasowanie = re.search(r"(?i)charset=[\"']?([\w\-]+)", typ or "")
    if dopasowanie:
        kodowania.append(dopasowanie.group(1))
    w_tresci = re.search(rb"(?i)charset=[\"']?([\w\-]+)", dane[:4096])
    if w_tresci:
        kodowania.append(w_tresci.group(1).decode("ascii", "ignore"))
    kodowania += ["utf-8", "cp1250", "iso-8859-2"]
    for kodowanie in kodowania:
        try:
            return dane.decode(kodowanie)
        except (UnicodeDecodeError, LookupError):
            continue
    return dane.decode("utf-8", "replace")


def pobierz(adres, limit_b=900_000):
    zadanie = urllib.request.Request(adres, headers=NAGLOWKI)
    for kontekst in (None, _luzny):
        try:
            with urllib.request.urlopen(zadanie, timeout=12, context=kontekst) as odp:
                typ = odp.headers.get("Content-Type", "")
                if "html" not in typ and typ:
                    return ""
                dane = odp.read(limit_b)
            return _rozkoduj(dane, typ)
        except (urllib.error.URLError, OSError, ValueError):
            continue
    return ""


def pobierz_przegladarka(adres):
    """Droga zapasowa — strona budowana skryptem, pobrana sterowaną przeglądarką."""
    if not _PRZEGLADARKA:
        return ""
    try:
        wynik = subprocess.run(
            [_PRZEGLADARKA, adres],
            capture_output=True,
            timeout=35,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if wynik.returncode != 0:
        return ""
    return wynik.stdout.decode("utf-8", "replace")


def na_tekst(strona):
    """Zamienia stronę na wiersze treści z wyciętym blokiem metryki biuletynu."""
    tresc = re.sub(r"(?is)<(script|style|nav|footer|head).*?</\1>", " ", strona)
    tresc = re.sub(r"(?is)<!--.*?-->", " ", tresc)
    tresc = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d|td|tr|dt|dd|span|a|strong|b)>", "\n", tresc)
    tresc = ZNACZNIK.sub(" ", tresc)
    tresc = html.unescape(tresc)
    tresc = re.sub(r"[ \t\u00a0]+", " ", tresc)
    wiersze = [w.strip(" \t\r\n\u00a0") for w in tresc.split("\n")]
    # Wiersz bez litery i bez cyfry nie niesie treści — same kreski, przecinki, znaki podziału.
    return bez_metryki([w for w in wiersze if re.search(r"\w", w)])


def bez_metryki(wiersze):
    """Usuwa wiersze metryki wraz z wartościami i ucina ogonowy blok rejestru zmian."""
    metryczne = [i for i, w in enumerate(wiersze) if METRYKA.match(w)]
    koniec = len(wiersze)
    for i in metryczne:
        # Zbity blok metryki — trzy etykiety w bliskim sąsiedztwie — kończy treść strony.
        if sum(1 for j in metryczne if i < j <= i + 14) >= 3:
            koniec = i
            break
    wiersze = wiersze[:koniec]

    wynik = []
    pomin = False
    for wiersz in wiersze:
        dopasowanie = METRYKA.match(wiersz)
        if dopasowanie:
            # Etykieta bez wartości w tym samym wierszu — wartość stoi w następnym.
            pomin = not wiersz[dopasowanie.end():].strip(" :-–—")
            continue
        if pomin:
            pomin = False
            continue
        wynik.append(wiersz)
    return wynik


def odnosniki(strona, adres):
    wynik = []
    wagi = {}
    for dopasowanie in re.finditer(
        r"<a[^>]*href=[\"']([^\"'#]+)[\"'][^>]*>(.{0,400}?)</a>", strona, re.S | re.I
    ):
        etykieta = html.unescape(ZNACZNIK.sub(" ", dopasowanie.group(2))).strip()
        if not ETYKIETY.search(etykieta) and not ETYKIETY.search(dopasowanie.group(1)):
            continue
        cel = urllib.parse.urljoin(adres, dopasowanie.group(1))
        if urllib.parse.urlparse(cel).netloc != urllib.parse.urlparse(adres).netloc:
            continue
        if cel.lower().endswith((".pdf", ".doc", ".docx", ".jpg", ".png", ".zip")):
            continue
        if cel not in wagi:
            wagi[cel] = waga_odnosnika(cel, etykieta)
            wynik.append(cel)
    return [(wagi[cel], cel) for cel in sorted(wynik, key=lambda cel: wagi[cel])]


def waga_odnosnika(cel, etykieta):
    """Im niższa waga, tym wcześniej odnośnik trafia do kolejki.

    Wiadomości i zarządzenia noszą w adresie słowo „prezesa", a bywa ich na stronie
    głównej kilkadziesiąt — bez uszeregowania zasłaniają odnośnik do kierownictwa.
    """
    tekst = (cel + " " + etykieta).lower()
    if re.search(r"(?i),new,|komunikat|og[lł]oszenie|zarz[aą]dzenie|aktualno|wiadomo|archiwum", tekst):
        return 3
    if re.search(r"(?i)kierownictw|organy[\-\s]s[aą]du|w[lł]adze|prezes[\-\s]s[aą]du|prezesi", tekst):
        return 0
    if re.search(r"(?i)struktur|o[\-\s]s[aą]dzie|informacje[\-\s]o[\-\s]s[aą]dzie|kadra|dyrektor", tekst):
        return 1
    return 2


def poprawne_nazwisko(nazwisko):
    """Odrzuca wyrazy pospolite i człony za krótkie, by być nazwiskiem."""
    czlon = nazwisko.split("-")[0]
    if len(czlon) < 3 or len(nazwisko) < 3:
        return False
    uproszczone = _uprosc(czlon)
    if uproszczone in NIE_NAZWISKO:
        return False
    return _uprosc(nazwisko) not in NIE_NAZWISKO


def osoba_w_wierszu(wiersz):
    """Zwraca pierwszą parę „imię nazwisko" w wierszu; imię musi stać w wykazie imion.

    Wyrazy są przeglądane pojedynczo, więc wyraz stojący przed imieniem nie zasłania
    pary, a nazwisko brane jest w całości — nie do granicy okna znaków.
    """
    wyrazy = [w.group(0) for w in WYRAZ.finditer(wiersz)]
    for i, wyraz in enumerate(wyrazy):
        if wyraz not in IMIONA or i + 1 >= len(wyrazy):
            continue
        nastepny = wyrazy[i + 1]
        # Drugie imię — nazwisko stoi o wyraz dalej.
        if nastepny in IMIONA and i + 2 < len(wyrazy) and poprawne_nazwisko(wyrazy[i + 2]):
            return wyraz, wyrazy[i + 2]
        if poprawne_nazwisko(nastepny):
            return wyraz, nastepny
    return None


def obetnij_dopowiedzenie(reszta):
    """Zdejmuje z wiersza urzędowe dopowiedzenie funkcji, zostawiając miejsce na nazwisko."""
    dopasowanie = DOPOWIEDZENIE.match(reszta)
    if dopasowanie:
        reszta = reszta[dopasowanie.end():]
        miejsce = MIEJSCE.match(reszta)
        if miejsce:
            # Drugi wyraz nazwy miejscowej bierzemy tylko wtedy, gdy nie jest imieniem.
            koniec = miejsce.end() if miejsce.group(2).strip() not in IMIONA else miejsce.end(1)
            reszta = reszta[koniec:]
    zakres = ZAKRES.match(reszta)
    if zakres:
        reszta = reszta[zakres.end():]
    return reszta.lstrip(" \t-–—:,.·•|/")


def wyczytaj_osoby(wiersze, adres):
    """Wyszukuje funkcje kierownicze wraz z osobą, która je pełni.

    Nazwisko musi stać przy nazwie funkcji: w tym samym wierszu albo w kilku wierszach
    poniżej, zanim padnie inna funkcja albo wiersz z danymi kontaktowymi.
    """
    dopasowania = [(i, ROLA.match(w)) for i, w in enumerate(wiersze)]
    role = [(i, m.group(1).lower()) for i, m in dopasowania if m]
    numery_rol = {i for i, _ in role}

    znalezione: dict = {}
    for numer, rola in role:
        if rola in znalezione:
            continue
        wiersz = wiersze[numer]
        dopasowanie_roli = ROLA.match(wiersz)
        if dopasowanie_roli is None:
            continue
        reszta = obetnij_dopowiedzenie(wiersz[dopasowanie_roli.end():])
        osoba = osoba_w_wierszu(reszta) if reszta else None
        if osoba is None and not reszta:
            # Wiersz jest samą nazwą funkcji — nazwisko może stać poniżej.
            zebrane = 0
            for dalej in range(numer + 1, min(numer + 1 + OKNO_WIERSZY, len(wiersze))):
                nastepny = wiersze[dalej]
                if dalej in numery_rol or PRZERWA.match(nastepny) or zebrane > OKNO_ZNAKOW:
                    break
                zebrane += len(nastepny)
                osoba = osoba_w_wierszu(nastepny)
                if osoba:
                    break
        if osoba is None:
            continue
        if any((wpis["imie"], wpis["nazwisko"]) == osoba for wpis in znalezione.values()):
            continue
        znalezione[rola] = {
            "funkcja": FUNKCJE_NAZWY[rola],
            "imie": osoba[0],
            "nazwisko": osoba[1],
            "zrodlo_url": adres,
        }
    return [znalezione[r] for r in ("prezes", "wiceprezes", "dyrektor") if r in znalezione]


def zbadaj_sad(nazwa, www, odstep, przegladarka=False):
    """Przechodzi stronę sądu i podstrony z kierownictwem, aż znajdzie prezesa."""
    if not www:
        return [], "brak adresu"
    adres = www if www.startswith("http") else "https://" + www
    strona = pobierz(adres)
    if not strona and przegladarka:
        strona = pobierz_przegladarka(adres)
    if not strona:
        return [], "strona nie odpowiada"
    odwiedzone = {adres}
    osoby = wyczytaj_osoby(na_tekst(strona), adres)
    if any(o["funkcja"] == "Prezes Sądu" for o in osoby):
        return osoby, ""

    rozbior = urllib.parse.urlparse(adres)
    korzen = "%s://%s" % (rozbior.scheme, rozbior.netloc)
    kolejka = odnosniki(strona, adres)[:14] + [(2, korzen + s) for s in SCIEZKI]
    glebokosc = {cel: 1 for _, cel in kolejka}
    # Kolejka jest uszeregowana wagą, nie kolejnością znalezienia: strona kierownictwa
    # znaleziona o poziom głębiej wyprzedza wiadomość ze strony głównej.
    while kolejka and len(odwiedzone) <= 16:
        kolejka.sort(key=lambda para: para[0])
        waga, cel = kolejka.pop(0)
        if cel in odwiedzone:
            continue
        odwiedzone.add(cel)
        time.sleep(odstep)
        podstrona = pobierz(cel)
        if not podstrona:
            continue
        for znaleziona in wyczytaj_osoby(na_tekst(podstrona), cel):
            if not any(o["funkcja"] == znaleziona["funkcja"] for o in osoby):
                osoby.append(znaleziona)
        if any(o["funkcja"] == "Prezes Sądu" for o in osoby):
            break
        if glebokosc.get(cel, 1) < 3:
            for waga_dalej, dalszy in odnosniki(podstrona, cel)[:8]:
                if dalszy not in odwiedzone and dalszy not in glebokosc:
                    glebokosc[dalszy] = glebokosc.get(cel, 1) + 1
                    kolejka.append((waga_dalej, dalszy))
    return osoby, "" if osoby else "nie znaleziono kierownictwa"


# ------------------------------------------------------------------------------
# Czytnik wydziałów sądów (pkt 93, 94; zarzuty Z10, Z12)
#
# Ze strony sądu wyczytuje dane kontaktowe wydziałów (komórek) i osoby przy nich:
# telefon, faks, e-mail, adres, pokój, przewodniczący, kierownik sekretariatu,
# pozostałe osoby. Każdy wydział dopasowany do bazy po numerze w obrębie sądu daje
# rekord z jednoznacznym `id` komórki (kontrakt K4, `przygotuj_podmiany`); wydział
# nieznaleziony w bazie idzie do wykazu (bieg nie dodaje — WYMAGANIA-STALE 3.2).
# ------------------------------------------------------------------------------

WYDZIAL_NAGLOWEK = re.compile(r"(?i)^\s*([IVXLC]{1,7})\s+Wydzia[łl]\b(.*)$")
POKOJ = re.compile(r"(?i)\bpok(?:[oó]j|oje)?\.?\s*(?:nr)?\s*:?\s*([\w\-/]{1,12}(?:\s*,\s*\d+)*)")
TELEFON_RE = re.compile(r"(?i)\btel\w*\.?\s*:?\s*([+()\d][\d\s\-()/,;]{5,})")
FAKS_RE = re.compile(r"(?i)\b(?:fax|faks)\.?\s*:?\s*([+()\d][\d\s\-()/,;]{5,})")
EMAIL_RE = re.compile(r"[\w.\-]+@[\w.\-]+\.[a-z]{2,}")
ADRES_RE = re.compile(r"(?i)^\s*((?:ul\.|al\.|pl\.|aleja|plac|os\.)\s+.+)$")
PRZEWOD_RE = re.compile(r"(?i)przewodnicz\w*")
KIEROWNIK_RE = re.compile(r"(?i)kierownik\w*\s+sekretariatu")
# Koniec listy wydziałów: stopka, biuro obsługi interesantów, metryka BIP, menu.
# Ostatni blok wydziału inaczej sięgałby stopki i brał adres oraz e-mail całego
# sądu (BOI) jako dane wydziału (zarzut R4).
KONIEC_WYDZIALOW = re.compile(
    r"(?i)(biuro\s+obs[lł]ugi\s+interesant|^\s*boi\b|punkt\s+informacyjn"
    r"|deklaracja\s+dost[eę]pno|mapa\s+strony|rejestr\s+zmian|polityka\s+(prywatno|cookie)"
    r"|wszelkie\s+prawa|copyright|created\s+by|wykonanie\s*:|wytworzy[lł]"
    r"|redaktor|kontakt\s+z\s+s[aą]dem|dane\s+teleadresowe\s+s[aą]du"
    # Nawigacja BIP kończąca listę wydziałów: „więcej o…", „na skróty", odnośniki
    # do jednostek i sekcji ogólnych — po nich idzie kontakt całego sądu, nie wydziału.
    r"|wi[eę]cej\s+o\b|na\s+skr[oó]ty|^\s*informacje\s*$|jednostk[ai]\s+(nadrz[eę]dn|podleg)"
    r"|godziny\s+urz[eę]dowania|numery\s+rachunk[oó]w|e[\-\s]?wokanda|portal\s+(orzecze|informacyjn)"
    r"|formularz\s+kontaktowy|praca\s+w\s+s[aą]dzie)")
# Kod pocztowy i miasto doklejone do ulicy — obcinamy, bo pole ulicy ma nieść
# samą ulicę z numerem, nie cały adres (zarzut R4).
_KOD_MIASTO = re.compile(r",?\s*\d{2}-\d{3}\b.*$")


def _norm_nazwa(nazwa):
    """Postać porównawcza nazwy wydziału — do dopasowania po nazwie (zarzut R4)."""
    return " ".join(bez_znakow((nazwa or "").strip().lower()).split())


def _numer_z_nazwy(nazwa):
    """Numer rzymski z początku nazwy wydziału („XI Wydział…").

    Komórka z pustym numerem w bazie, ale numerem rzymskim w nazwie (np. wydziały
    XI–XIV SR dla m.st. Warszawy) jest wtedy rozpoznawana jako obecna na stronie po
    numerze, a nie zgłaszana jako „w bazie, nieobecna na stronie" (zarzut R4).
    """
    dop = WYDZIAL_NAGLOWEK.match(nazwa or "")
    return dop.group(1).upper() if dop else ""


def _oczysc_adres(adres):
    """Ulica wydziału w zapisie bazy: bez przedrostka i bez doklejonego kodu i miasta."""
    adres = _KOD_MIASTO.sub("", adres or "").strip(" ,;")
    return ulica_bez_przedrostka(adres)


def _telefon_k4(wartosc):
    """Numer wydziału sprowadzony do formatu K4; gdy się nie da — zapis źródłowy."""
    wartosc = (wartosc or "").strip()
    if not wartosc:
        return ""
    return kanoniczny_telefon(wartosc) or wartosc


def _osoba_z_wierszy(wiersze):
    """Pierwsza para imię-nazwisko z listy wierszy (albo None)."""
    for wiersz in wiersze:
        osoba = osoba_w_wierszu(wiersz)
        if osoba:
            return osoba
    return None


def czytaj_wydzialy(wiersze):
    """Wyłuskuje z wierszy treści strony bloki wydziałów wraz z ich polami.

    Zwraca listę słowników: numer, telefon, faks, email, adres, pokoj,
    przewodniczacy (imię nazwisko), kierownik_sekretariatu (imię nazwisko),
    pozostali (lista imię nazwisko). Blok wydziału ciągnie się do następnego
    nagłówka wydziału.
    """
    granice = [i for i, w in enumerate(wiersze) if WYDZIAL_NAGLOWEK.match(w)]
    # Pierwszy wiersz stopki/BOI/nawigacji PO pierwszym wydziale — granica, poza
    # którą blok wydziału nie sięga (inaczej ostatni wydział brałby adres i e-mail
    # całego sądu, zarzut R4). Marker sprzed pierwszego wydziału (okruszki, menu)
    # nie ucina listy.
    stopka = len(wiersze)
    if granice:
        for i in range(granice[0] + 1, len(wiersze)):
            if KONIEC_WYDZIALOW.search(wiersze[i]):
                stopka = i
                break
    wydzialy = []
    for poz, poczatek in enumerate(granice):
        if poczatek >= stopka:
            break
        koniec = granice[poz + 1] if poz + 1 < len(granice) else len(wiersze)
        koniec = min(koniec, stopka)
        naglowek = WYDZIAL_NAGLOWEK.match(wiersze[poczatek])
        if naglowek is None:
            continue
        blok = wiersze[poczatek:koniec]
        rekord = {
            "numer": naglowek.group(1).upper(),
            "nazwa": wiersze[poczatek].strip(),
            "telefon": "", "faks": "", "email": "", "adres": "", "pokoj": "",
            "przewodniczacy": "", "kierownik_sekretariatu": "", "pozostali": [],
        }
        emaile = []
        for i, wiersz in enumerate(blok):
            dop = FAKS_RE.search(wiersz)
            if dop and not rekord["faks"]:
                rekord["faks"] = " ".join(dop.group(1).split()).strip(" ,;")
            else:
                dop = TELEFON_RE.search(wiersz)
                if dop and not rekord["telefon"]:
                    rekord["telefon"] = " ".join(dop.group(1).split()).strip(" ,;")
            for adres_e in EMAIL_RE.findall(wiersz):
                if adres_e not in emaile:
                    emaile.append(adres_e)
            dop = ADRES_RE.match(wiersz)
            if dop and not rekord["adres"]:
                rekord["adres"] = _oczysc_adres(" ".join(dop.group(1).split()))
            dop = POKOJ.search(wiersz)
            if dop and not rekord["pokoj"]:
                rekord["pokoj"] = " ".join(dop.group(1).split())
            if KIEROWNIK_RE.search(wiersz) and not rekord["kierownik_sekretariatu"]:
                osoba = _osoba_z_wierszy([wiersz] + blok[i + 1:i + 3])
                if osoba:
                    rekord["kierownik_sekretariatu"] = "%s %s" % osoba
            elif PRZEWOD_RE.search(wiersz) and not rekord["przewodniczacy"]:
                osoba = _osoba_z_wierszy([wiersz] + blok[i + 1:i + 3])
                if osoba:
                    rekord["przewodniczacy"] = "%s %s" % osoba
        rekord["email"] = "; ".join(emaile)
        wydzialy.append(rekord)
    return wydzialy


def linki_wydzialow(strona, adres):
    """Odnośniki do podstron poszczególnych wydziałów: numer rzymski → adres.

    Spis wydziałów w BIP sądów okręgowych bywa samym wykazem nazw — telefon,
    e-mail i adres leżą na osobnej podstronie każdego wydziału. Bierzemy odnośniki,
    których etykieta zaczyna się od „<numer> Wydział…" i prowadzą w obrębie sądu
    (zarzut R4). Pierwsze wystąpienie numeru wygrywa.
    """
    wynik: dict = {}
    baza_netloc = urllib.parse.urlparse(adres).netloc
    for dop in re.finditer(
        r"<a[^>]*href=[\"']([^\"'#]+)[\"'][^>]*>(.{0,160}?)</a>", strona, re.S | re.I
    ):
        etykieta = html.unescape(ZNACZNIK.sub(" ", dop.group(2))).strip()
        naglowek = WYDZIAL_NAGLOWEK.match(etykieta)
        if not naglowek:
            continue
        cel = urllib.parse.urljoin(adres, dop.group(1))
        if urllib.parse.urlparse(cel).netloc != baza_netloc:
            continue
        if cel.lower().endswith((".pdf", ".doc", ".docx", ".jpg", ".png", ".zip")):
            continue
        wynik.setdefault(naglowek.group(1).upper(), cel)
    return wynik


def _bogactwo_rekordu(wydzial):
    """Ile pól kontaktowych niesie jeden wydział — do wyboru najbogatszego bloku."""
    return sum(bool(wydzial.get(p)) for p in
               ("telefon", "faks", "email", "adres", "przewodniczacy",
                "kierownik_sekretariatu"))


def _wydzial_ze_strony(strona, numer):
    """Najbogatszy blok danego wydziału z jego podstrony (albo None).

    Podstrona wydziału niesie w treści i nagłówek okruszka („… - Sąd Okręgowy"),
    i właściwy blok z danymi — bierzemy blok o największej liczbie pól (zarzut R4).
    """
    wszystkie = czytaj_wydzialy(na_tekst(strona))
    kandydaci = [w for w in wszystkie if w["numer"] == numer] or wszystkie
    if not kandydaci:
        return None
    return max(kandydaci, key=_bogactwo_rekordu)


def _uzupelnij_z_podstron(wydzialy, strona, adres, odstep):
    """Dobiera dane kontaktowe wydziałów z ich podstron, gdy spis ich nie niesie.

    Podstronę wydziału bierzemy tylko wtedy, gdy w spisie brak jego danych — strona
    płaska (wszystko w jednym bloku) nie powoduje dodatkowych pobrań (zarzut R4).
    """
    linki = linki_wydzialow(strona, adres)
    if not linki:
        return wydzialy
    for wydzial in wydzialy:
        if _bogactwo_rekordu(wydzial) or wydzial["numer"] not in linki:
            continue
        time.sleep(odstep)
        podstrona = pobierz(linki[wydzial["numer"]])
        if not podstrona:
            continue
        bogaty = _wydzial_ze_strony(podstrona, wydzial["numer"])
        if not bogaty:
            continue
        for pole in ("telefon", "faks", "email", "adres", "pokoj",
                     "przewodniczacy", "kierownik_sekretariatu"):
            if not wydzial[pole] and bogaty[pole]:
                wydzial[pole] = bogaty[pole]
        if bogaty.get("pozostali") and not wydzial.get("pozostali"):
            wydzial["pozostali"] = bogaty["pozostali"]
    return wydzialy


def _komorki_sadu(baza, instytucja_id):
    """Komórki sądu do dopasowania: mapy po numerze i po nazwie oraz stan pełny.

    Dopasowanie po numerze zawodzi dla 652 komórek z pustym numerem — wtedy
    ratuje dopasowanie po nazwie (zarzut R4). Stan pełny służy dopisaniu do wykazu
    komórek z bazy nieobecnych na stronie (Z12).
    """
    po_numerze: dict = {}
    po_nazwie: dict = {}
    wszystkie: dict = {}
    for kid, numer, nazwa in baza.execute(
        "SELECT id, numer, nazwa FROM komorki WHERE instytucja_id = ?", (instytucja_id,)
    ):
        numer_n = (numer or "").strip().upper()
        nazwa_raw = (nazwa or "").strip()
        nazwa_n = _norm_nazwa(nazwa)
        # Pusty numer w bazie, ale numer rzymski w nazwie — używamy go do dopasowania
        # i do sprawdzenia obecności na stronie (zarzut R4). Numer jawny ma pierwszeństwo.
        numer_efekt = numer_n or _numer_z_nazwy(nazwa_raw)
        if numer_n:
            po_numerze[numer_n] = kid
        elif numer_efekt:
            po_numerze.setdefault(numer_efekt, kid)
        if nazwa_n:
            po_nazwie.setdefault(nazwa_n, kid)
        wszystkie[kid] = {"numer": numer_efekt, "nazwa": nazwa_raw}
    return {"po_numerze": po_numerze, "po_nazwie": po_nazwie, "wszystkie": wszystkie}


def _osoby_sadu(baza, instytucja_id):
    """funkcja (małą literą) → id osoby dla danego sądu."""
    mapa: dict = {}
    for oid, funkcja in baza.execute(
        "SELECT id, funkcja FROM osoby WHERE instytucja_id = ?", (instytucja_id,)
    ):
        if funkcja:
            mapa.setdefault(funkcja.strip().lower(), oid)
    return mapa


def rekordy_wydzialow(instytucja_id, wydzialy, komorki, osoby_bazy, domena, dowod):
    """Zamienia wydziały ze strony na rekordy dla `--komorki-zrodlo`/`--osoby-zrodlo`.

    Zwraca (rekordy_komorek, rekordy_osob, wykaz). Rekord komórki niesie
    jednoznaczny `id` (zarzut Z11); dopasowanie po numerze, a przy pustym numerze —
    po nazwie (zarzut R4). Telefon i faks sprowadzone do formatu K4, adres bez
    kodu i miasta. Przewodniczący wydziału to pole komórki (`komorki.przewodniczacy`),
    nie osobny wiersz w `osoby`. Kierownik sekretariatu i pozostałe osoby nie mają
    w bazie ani kolumny, ani funkcji — trafiają do wykazu z opisem, bieg ich nie
    dodaje (pkt 94, zarzut R4). Komórki z bazy nieobecne na stronie także idą do
    wykazu (Z12); pokój nie ma kolumny w bazie — patrz raport.
    """
    rek_kom, rek_os, wykaz = [], [], []
    dopasowane = set()
    rek_po_kid: dict = {}
    # Numery i nazwy wydziałów wymienionych na stronie — komórka z bazy o tym numerze
    # albo tej nazwie jest na stronie obecna, choćby dopasowanie po numerze przypadło
    # jej duplikatowi (komórka z pustym numerem i jej odpowiednik z numerem). Bez tego
    # taki duplikat szedł do wykazu jako „nieobecna na stronie", choć sąd go wymienia
    # (zarzut R4).
    numery_na_stronie = {w["numer"] for w in wydzialy if w["numer"]}
    nazwy_na_stronie = {_norm_nazwa(w["nazwa"]) for w in wydzialy}
    for wydzial in wydzialy:
        kid = komorki["po_numerze"].get(wydzial["numer"])
        if kid is None:
            kid = komorki["po_nazwie"].get(_norm_nazwa(wydzial["nazwa"]))
        if kid is None:
            wykaz.append({"typ": "komorka", "stan": "na stronie, nieobecna w bazie",
                          "instytucja_id": instytucja_id, "numer": wydzial["numer"],
                          "nazwa": wydzial["nazwa"], "zrodlo_domena": domena})
            continue
        nowy = {
            "id": kid, "instytucja_id": instytucja_id, "numer": wydzial["numer"],
            "telefon": _telefon_k4(wydzial["telefon"]),
            "faks": _telefon_k4(wydzial["faks"]),
            "email": wydzial["email"], "ulica": wydzial["adres"],
            "przewodniczacy": wydzial["przewodniczacy"],
            "zrodlo_domena": domena, "dowod": dowod,
        }
        if kid in dopasowane:
            # Ten sam wydział wymieniony na spisie dwukrotnie (np. I Wydział SO
            # Katowice) dawał dwa rekordy o tym samym `id` → dublet id_zmiany
            # (zarzut R4). Nie tworzymy drugiego rekordu; uzupełniamy tylko brakujące
            # pola z bogatszego wystąpienia, osób z duplikatu nie dublujemy.
            istniejacy = rek_po_kid[kid]
            for pole in ("telefon", "faks", "email", "ulica", "przewodniczacy"):
                if not istniejacy.get(pole) and nowy.get(pole):
                    istniejacy[pole] = nowy[pole]
            continue
        dopasowane.add(kid)
        rek_po_kid[kid] = nowy
        rek_kom.append(nowy)
        # Kierownik sekretariatu i pozostałe osoby: dopasowanie do funkcji istniejącej
        # w bazie, a gdy jej nie ma — do wykazu z opisem (nie fałszywa funkcja).
        osoby_wydzialu = [("Kierownik sekretariatu", wydzial["kierownik_sekretariatu"])]
        osoby_wydzialu += [("Osoba wydziału", o) for o in wydzial.get("pozostali", [])]
        for funkcja_nazwa, osoba in osoby_wydzialu:
            if not osoba:
                continue
            imie, _, nazwisko = osoba.partition(" ")
            oid = osoby_bazy.get(funkcja_nazwa.lower())
            if oid is None:
                wykaz.append({"typ": "osoba",
                              "stan": "funkcja nieobecna w tabeli osób",
                              "instytucja_id": instytucja_id, "numer": wydzial["numer"],
                              "funkcja": funkcja_nazwa, "imie": imie, "nazwisko": nazwisko,
                              "zrodlo_domena": domena})
                continue
            rek_os.append({"id": oid, "instytucja_id": instytucja_id,
                           "funkcja": funkcja_nazwa, "imie": imie, "nazwisko": nazwisko,
                           "zrodlo_domena": domena, "dowod": dowod})
    # Z12: komórki z bazy, których nie było na stronie — do wykazu, nie do podmian.
    # Komórkę wymienioną na stronie (po numerze albo po nazwie) pomijamy, nawet gdy
    # dopasowanie przypadło jej duplikatowi (zarzut R4).
    for kid, info in komorki["wszystkie"].items():
        if kid in dopasowane:
            continue
        if info["numer"] in numery_na_stronie or _norm_nazwa(info["nazwa"]) in nazwy_na_stronie:
            continue
        wykaz.append({"typ": "komorka", "stan": "w bazie, nieobecna na stronie",
                      "id": kid, "instytucja_id": instytucja_id,
                      "numer": info["numer"], "nazwa": info["nazwa"],
                      "zrodlo_domena": domena})
    return rek_kom, rek_os, wykaz


def strony_wydzialow(www):
    """Adresy podstron z wydziałami do przejścia (heurystyka jak dla prezesów)."""
    adres = www if www.startswith("http") else "https://" + www
    rozbior = urllib.parse.urlparse(adres)
    korzen = "%s://%s" % (rozbior.scheme, rozbior.netloc)
    return [korzen + s for s in ("/wydzialy", "/struktura-organizacyjna",
                                 "/informacje-o-sadzie/wydzialy", "/o-sadzie/wydzialy")]


def _bogactwo(wydzialy):
    """Ile pól kontaktowych niosą wydziały — do wyboru najlepszej podstrony."""
    return sum(bool(w[p]) for w in wydzialy
               for p in ("telefon", "faks", "email", "adres", "przewodniczacy"))


def zbadaj_wydzialy(instytucja_id, www, baza, odstep, dowod_domena=""):
    """Przechodzi stronę sądu po wydziały i zwraca (komorki, osoby, wykaz, powod).

    Spośród podstron wybieramy tę, na której wydziały niosą najwięcej danych
    kontaktowych — sam spis nazw wydziałów (menu) nie zasłania strony z telefonami.
    """
    komorki_bazy = _komorki_sadu(baza, instytucja_id)
    osoby_bazy = _osoby_sadu(baza, instytucja_id)
    if not www:
        return [], [], [], "brak adresu"
    domena = dowod_domena or urllib.parse.urlparse(
        www if www.startswith("http") else "https://" + www).netloc
    korzen = "%s://%s" % (
        urllib.parse.urlparse(www if www.startswith("http") else "https://" + www).scheme,
        domena)
    najlepsze = None
    # Kandydaci: znane ścieżki, a nadto strona główna, z której bierzemy odnośnik
    # „Wydziały" — BIP sądów okręgowych trzyma spis pod adresem z przecinkami
    # („/wydzialy,m,m1,395,240"), którego stały wykaz ścieżek nie zna (zarzut R4).
    strona_glowna = pobierz(korzen + "/")
    kandydaci = list(strony_wydzialow(www))
    if strona_glowna:
        kandydaci += _adresy_spisu_wydzialow(strona_glowna, korzen + "/")
    kandydaci.append(www if www.startswith("http") else "https://" + www)
    widziane = set()
    for adres in kandydaci:
        if adres in widziane:
            continue
        widziane.add(adres)
        strona = pobierz(adres)
        if not strona:
            continue
        wydzialy = czytaj_wydzialy(na_tekst(strona))
        if not wydzialy:
            time.sleep(odstep)
            continue
        # Spis nazw bez danych kontaktowych — dobierz je z podstron wydziałów.
        if not _bogactwo(wydzialy):
            wydzialy = _uzupelnij_z_podstron(wydzialy, strona, adres, odstep)
        ocena = _bogactwo(wydzialy)
        if najlepsze is None or ocena > najlepsze[0]:
            najlepsze = (ocena, wydzialy, adres)
        if ocena:  # strona z danymi kontaktowymi — nie szukamy dalej
            break
        time.sleep(odstep)
    if najlepsze is None:
        return [], [], [], "nie znaleziono wydziałów"
    _, wydzialy, adres = najlepsze
    rk, ro, wy = rekordy_wydzialow(instytucja_id, wydzialy, komorki_bazy,
                                   osoby_bazy, domena, adres)
    return rk, ro, wy, ""


def _adresy_spisu_wydzialow(strona, adres):
    """Adresy podstron-spisów wydziałów z odnośników strony (etykieta „Wydziały")."""
    wynik = []
    baza_netloc = urllib.parse.urlparse(adres).netloc
    for dop in re.finditer(
        r"<a[^>]*href=[\"']([^\"'#]+)[\"'][^>]*>(.{0,120}?)</a>", strona, re.S | re.I
    ):
        etykieta = html.unescape(ZNACZNIK.sub(" ", dop.group(2))).strip()
        cel = dop.group(1)
        if not re.search(r"(?i)wydzia[lł]", etykieta + " " + cel):
            continue
        # Odnośnik do jednego wydziału („I Wydział Cywilny") to nie spis — pomijamy,
        # spis nosi etykietę „Wydziały".
        if WYDZIAL_NAGLOWEK.match(etykieta):
            continue
        pelny = urllib.parse.urljoin(adres, cel)
        if urllib.parse.urlparse(pelny).netloc != baza_netloc:
            continue
        if pelny.lower().endswith((".pdf", ".doc", ".docx", ".jpg", ".png", ".zip")):
            continue
        if pelny not in wynik:
            wynik.append(pelny)
    return wynik


def main_wydzialy(argumenty):
    """Bieg czytnika wydziałów: zapisuje pliki dla --komorki-zrodlo i --osoby-zrodlo."""
    baza = sqlite3.connect("file:%s?mode=ro" % argumenty.baza, uri=True)
    sady = baza.execute(
        """
        SELECT DISTINCT k.id, k.nazwa, k.www FROM karty k JOIN komorki m
          ON m.instytucja_id = k.id
         WHERE k.rodzaj_zastany = 'sad'
            OR k.tree IN ('wsr_1','wso_2','wsa_3','sn_4','sadyadmin_5','nsa_6')
         ORDER BY k.id
        """
    ).fetchall()
    if argumenty.tylko:
        wybrane = {int(x) for x in argumenty.tylko.split(",")}
        sady = [s for s in sady if s[0] in wybrane]
    if argumenty.limit:
        sady = sady[: argumenty.limit]

    baza_zapis = sqlite3.connect("file:%s?mode=ro" % argumenty.baza, uri=True)
    katalog = os.path.dirname(os.path.abspath(argumenty.wyjscie))
    os.makedirs(katalog, exist_ok=True)
    plik_kom = argumenty.wyjscie
    plik_os = os.path.join(katalog, "osoby-wydzialow.jsonl")
    plik_wykaz = os.path.join(katalog, "wykaz-wydzialow.jsonl")
    liczby = {"sadow": 0, "wydzialow": 0, "osob": 0, "wykaz": 0, "bez_wydzialow": 0}
    with open(plik_kom, "w", encoding="utf-8") as wk, \
            open(plik_os, "w", encoding="utf-8") as wo, \
            open(plik_wykaz, "w", encoding="utf-8") as ww:
        for ident, nazwa, www in sady:
            liczby["sadow"] += 1
            rk, ro, wy, powod = zbadaj_wydzialy(ident, www, baza_zapis, argumenty.odstep)
            if powod:
                liczby["bez_wydzialow"] += 1
            for r in rk:
                wk.write(json.dumps(r, ensure_ascii=False) + "\n")
            for r in ro:
                wo.write(json.dumps(r, ensure_ascii=False) + "\n")
            for r in wy:
                ww.write(json.dumps(r, ensure_ascii=False) + "\n")
            liczby["wydzialow"] += len(rk)
            liczby["osob"] += len(ro)
            liczby["wykaz"] += len(wy)
            print("%-55s wydziałów: %d osób: %d %s"
                  % (nazwa[:55], len(rk), len(ro), powod), flush=True)
    baza.close()
    baza_zapis.close()
    print(json.dumps(liczby, ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baza", required=True)
    parser.add_argument("--wyjscie", required=True)
    parser.add_argument("--odstep", type=float, default=0.3)
    parser.add_argument("--udzial", default="")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--tylko", default="", help="wykaz identyfikatorów kart po przecinku")
    parser.add_argument("--przegladarka", action="store_true", help="droga zapasowa przez Playwright")
    parser.add_argument("--wydzialy", action="store_true",
                        help="czytaj wydziały (komórki) i osoby zamiast kierownictwa (pkt 93, 94)")
    argumenty = parser.parse_args()

    if argumenty.wydzialy:
        raise SystemExit(main_wydzialy(argumenty))

    if argumenty.przegladarka and not shutil.which(_PRZEGLADARKA or "nie-ma"):
        parser.error("brak uruchamiacza przeglądarki — ustaw DANACO_PRZEGLADARKA")

    baza = sqlite3.connect("file:%s?mode=ro" % argumenty.baza, uri=True)
    sady = baza.execute(
        """
        SELECT id, nazwa, www FROM karty
         WHERE rodzaj_zastany = 'sad' OR tree IN ('wsr_1','wso_2','wsa_3','sn_4','sadyadmin_5','nsa_6')
         ORDER BY id
        """
    ).fetchall()
    baza.close()

    if argumenty.tylko:
        wybrane = {int(x) for x in argumenty.tylko.split(",")}
        sady = [s for s in sady if s[0] in wybrane]
    if argumenty.udzial:
        numer, ile = (int(x) for x in argumenty.udzial.split("/"))
        sady = [s for i, s in enumerate(sady) if i % ile == numer]
    if argumenty.limit:
        sady = sady[: argumenty.limit]

    os.makedirs(os.path.dirname(os.path.abspath(argumenty.wyjscie)), exist_ok=True)
    with open(argumenty.wyjscie, "w", encoding="utf-8") as wyjscie:
        for ident, nazwa, www in sady:
            osoby, powod = zbadaj_sad(nazwa, www, argumenty.odstep, argumenty.przegladarka)
            wyjscie.write(
                json.dumps(
                    {"karta_id": ident, "nazwa": nazwa, "www": www, "osoby": osoby, "powod": powod},
                    ensure_ascii=False,
                )
                + "\n"
            )
            wyjscie.flush()
            print(
                "%-60s %s"
                % (
                    nazwa[:60],
                    ", ".join("%s: %s %s" % (o["funkcja"], o["imie"], o["nazwisko"]) for o in osoby)
                    or "— %s" % powod,
                ),
                flush=True,
            )


if __name__ == "__main__":
    main()
