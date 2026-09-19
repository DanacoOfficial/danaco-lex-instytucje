# -*- coding: utf-8 -*-
"""API wyszukiwarki instytucji — osobna usługa nad własną bazą indeksu.

Silnik jest odrębny od API repozytorium (`api_instytucje.py`, port 8772): ma
własny indeks słowny, własne trasy i własny port, choć od scalenia obie usługi
czytają tę samą bazę `produkcja/biezaca/instytucje.db` — API repozytorium warstwę
zastaną, wyszukiwarka warstwę scaloną (`karty`).

Okno bez filtrów szuka **wyłącznie po nazwie instytucji** (WYMAGANIA-STALE.md
5.2): słowa w dowolnej kolejności i odmianie, każde musi pasować do nazwy, a
słowo niepasujące daje „brak pozycji w bazie" ze wskazaniem tego słowa. Każde
inne kryterium (NIP, REGON, telefon, e-mail, TERYT, imię i nazwisko) jest
jawnym filtrem `pole=` z wpisem wymuszonym wzorem formatu zapisu w bazie.

Trasy (GET z parametrami w adresie):
    /zdrowie                       kontrola procesu, bez dotykania bazy
    /stan                          liczby kart, rodzajów i wpisów indeksu
    /katalog                       drzewo katalogowe: grupa, podgrupa, rodzaj, liczba
    /szukaj    q, pole, tree, grupa, podgrupa, rodzaj, wojewodztwo, powiat,
               miejscowosc, limit, offset, szer, dl, porzadek
    /podpowiedz q, limit           podpowiedzi nazw do pola wyszukiwania
    /instytucja id                 karta wraz z komórkami i powiązaniami
    /wlasciwe  teryt, gmina, kod   komplet organów właściwych dla miejsca
    /najblizej szer, dl albo teryt gminy, rodzaj, ile — karty wedle odległości
    /narzedzia                     manifest narzędzi dla asystenta na platformie
    /otwarcia                      powitanie i propozycje na start rozmowy

Nieznany parametr kończy się odpowiedzią 400 z jego nazwą — parametr nie ginie
po cichu. `/szukaj` bez `q` i bez filtru odmawia wydania całego wykazu.

Warstwa HTTP: HTTP/1.1 z podtrzymaniem połączenia, kompresja gzip przy
`Accept-Encoding`, `ETag` i `Cache-Control` dla odpowiedzi niezmiennych.
`/katalog` i `/stan` liczone raz i podawane z pamięci przez `OKRES_PAMIECI`.

Uwierzytelnienie: nagłówek X-Danaco-Szukaj-Token = DANACO_SZUKAJ_TOKEN.
Pusty token w środowisku oznacza tryb otwarty — dopuszczalny wyłącznie przy
nasłuchu na 127.0.0.1.

Zmienne środowiskowe:
    DANACO_SZUKAJ_DB     ścieżka bazy (domyślnie instytucje.db obok programu)
    DANACO_SZUKAJ_ADRES  adres nasłuchu (domyślnie 127.0.0.1)
    DANACO_SZUKAJ_PORT   port (domyślnie 8773)
    DANACO_SZUKAJ_TOKEN  token dostępu
"""

import contextlib
import gzip
import hashlib
import hmac
import json
import logging
import os
import signal
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import ModuleType
from urllib.parse import parse_qs, urlsplit

from kod.aktualizacja import zgodnosc
from kod.eksport import postacie
from kod.szukaj import asystent, silnik, slownik_filtrow, wlasciwosc, wydawane, wzory

# Ochrona przed pobieraniem maszynowym pisze część 7 (`produkcja/usluga/ochrona.py`).
# Import warunkowy wedle kontraktu K4: dopóki modułu nie ma, usługa działa bez
# ochrony (nasłuch na pętli zwrotnej), a gdy jest — każde żądanie przechodzi
# przez `sprawdz`, a wydanie karty przez `odnotuj_karte`.
ochrona: ModuleType | None
try:
    from . import ochrona
except ImportError:
    ochrona = None

KATALOG = os.path.dirname(os.path.abspath(__file__))
SCIEZKA_BAZY = os.environ.get("DANACO_SZUKAJ_DB", os.path.join(KATALOG, "instytucje.db"))
TOKEN = os.environ.get("DANACO_SZUKAJ_TOKEN", "")
START = time.time()
OKRES_PAMIECI = 300
PROG_GZIP = 1024

# Sufit wiersza dostępowego w dzienniku. Zapytanie jest przycinane w silniku,
# ale wiersz dostępowy wypisywał cały adres: zapytanie na pięć tysięcy znaków
# dawało w dzienniku wpis tej samej długości, więc anonimowy klient mógł
# zapychać dziennik kosztem bliskim zeru.
SUFIT_WIERSZA_DZIENNIKA = 400

# Nagłówki obrony przeglądarki. Jedno miejsce, bo dotąd stały wypisane osobno
# przy odpowiedzi JSON — a odpowiedź 304 i wydanie pliku ich nie dostawały,
# choć to właśnie `/eksport` oddaje plik do pobrania.
NAGLOWKI_OCHRONNE = (
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "no-referrer"),
)
# Praca silnika jest w całości pythonowa, więc blokada interpretera i tak ją
# szereguje; równoległe wątki dokładają wyłącznie przełączeń. Zmierzone przy
# 32 wątkach klienta: sufit 1 — 88 żądań/s i p95 388 ms, sufit 4 — 26 żądań/s
# i 1537 ms, bez sufitu — 11 żądań/s i 7053 ms. Sufit zamienia tłok na kolejkę.
RUCH_JEDNOCZESNY = int(os.environ.get("DANACO_SZUKAJ_RUCH", "1"))
_dziennik = logging.getLogger("danaco-szukaj-api")
logging.basicConfig(level=logging.INFO, format="%(message)s")

ZASTRZEZENIE_ODLEGLOSCI = (
    "Odległość nie rozstrzyga właściwości. Dla ZUS-u, KRUS-u, ARiMR-u, urzędów"
    " pracy i jednostek Policji właściwość bywa faktyczna i „najbliższy” jest"
    " odpowiedzią właściwą; dla sądów, prokuratur i urzędów skarbowych"
    " właściwość wynika z rozporządzenia — sprawdź ją na trasie /wlasciwe."
    " Pole dokladnosc_polozenia mówi, na czym stoi współrzędna karty:"
    " współrzędna na poziomie miejscowości potrafi mylić o kilka kilometrów."
)

_baza = None
KLUCZE_WYDAWCY =frozenset({"wydawca", "prawa", "witryna", "produkt", "stan_na"})
_WYDAWCA = None
_zamek = threading.Lock()
_przepustka = threading.BoundedSemaphore(max(1, RUCH_JEDNOCZESNY))
_pamiec: dict = {}

FILTRY_SZUKANIA = ("tree", "grupa", "podgrupa", "rodzaj", "wojewodztwo", "powiat", "miejscowosc")
PARAMETRY = {
    # `pole` wybiera jawny filtr zaawansowany (nazwa domyślnie, NIP, REGON,
    # telefon, e-mail, TERYT, imię i nazwisko) — pkt 39.
    "/szukaj": {"q", "pole", "limit", "offset", "szer", "dl", "porzadek"} | set(FILTRY_SZUKANIA),
    "/najblizej": {"szer", "dl", "teryt", "rodzaj", "ile"},
    "/podpowiedz": {"q", "limit"},
    "/instytucja": {"id"},
    "/wlasciwe": {"teryt", "gmina", "kod"},
    # Eksport do pracy kancelaryjnej: `postac` wybiera wytwór, `id` wskazuje
    # kartę, a `q`/`tree`/`pole` wykaz do arkusza.
    "/eksport": {"postac", "id", "q", "pole", "tree", "limit"},
    "/katalog": set(),
    # Powierzchnia dla asystenta na platformie docelowej: manifest narzędzi
    # i otwarcia rozmowy. Trasa `/slownik` wycofana (pkt 42): fakty bierze się
    # z bazy, a przekład słów użytkownika na rodzaj prowadzi model na platformie.
    "/narzedzia": set(),
    "/otwarcia": set(),
    "/stan": set(),
    "/zdrowie": set(),
}


def baza():
    global _baza
    if _baza is None:
        with _zamek:
            if _baza is None:
                _baza = silnik.polacz(SCIEZKA_BAZY)
    return _baza


def z_pamieci(nazwa, wytworz):
    """Odpowiedź liczona raz na `OKRES_PAMIECI` — `/katalog` i `/stan` się nie zmieniają."""
    teraz = time.time()
    wpis = _pamiec.get(nazwa)
    if wpis and teraz - wpis[0] < OKRES_PAMIECI:
        return wpis[1]
    tresc = wytworz()
    _pamiec[nazwa] = (teraz, tresc)
    return tresc


def pierwszy(parametry, nazwa, domyslna=None):
    wartosc = parametry.get(nazwa, [domyslna])[0]
    return wartosc if wartosc not in (None, "") else domyslna


def ulamek(wartosc, nazwa):
    """Liczba dziesiętna z parametru adresu; przecinek dziesiętny też przyjmujemy."""
    if wartosc in (None, ""):
        return None
    try:
        return float(str(wartosc).replace(",", "."))
    except (TypeError, ValueError):
        raise ValueError("parametr %s musi być liczbą" % nazwa) from None


def polozenie_z_parametrow(parametry):
    """Para (szerokość, długość) z parametrów `szer` i `dl`, albo (None, None)."""
    szerokosc = ulamek(pierwszy(parametry, "szer"), "szer")
    dlugosc = ulamek(pierwszy(parametry, "dl"), "dl")
    if (szerokosc is None) != (dlugosc is None):
        raise ValueError("położenie wymaga i szer, i dl")
    return szerokosc, dlugosc


def liczba(wartosc, nazwa, domyslna, sufit):
    if wartosc is None:
        return domyslna
    try:
        wynik = int(wartosc)
    except (TypeError, ValueError):
        raise ValueError("parametr %s musi być liczbą całkowitą" % nazwa) from None
    if wynik < 0:
        raise ValueError("parametr %s nie może być ujemny" % nazwa)
    if wynik > sufit:
        raise ValueError("parametr %s ponad dopuszczalne %d" % (nazwa, sufit))
    return wynik


class Obsluga(BaseHTTPRequestHandler):
    server_version = "danaco-szukaj/2.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, wzor, *argumenty):
        wiersz = (wzor % argumenty) if argumenty else wzor
        if len(wiersz) > SUFIT_WIERSZA_DZIENNIKA:
            wiersz = wiersz[:SUFIT_WIERSZA_DZIENNIKA] + "…(przycięte)"
        _dziennik.info("%s %s", self.address_string(), wiersz)

    def _wydawca(self):
        """Znak wydawcy z metryki bazy — dokładany do każdej odpowiedzi.

        Nota wydawcy nie ma prawa siedzieć w treści kart: stamtąd trafia do
        indeksu i zapytanie o nazwę wydawcy zwraca wszystkie instytucje. Tutaj
        jest widoczna dla klienta, a warstwa indeksowa pozostaje czysta.
        """
        global _WYDAWCA
        if _WYDAWCA is None:
            try:
                wszystko = dict(baza().execute("SELECT klucz, wartosc FROM metryka").fetchall())
                # Metryka niesie też zapisy warsztatowe — znamię reguł indeksu,
                # liczbę zastrzeżeń korekt. To stan naszej kuchni, nie znak
                # wydawcy; klientowi wydajemy wyłącznie oznaczenie pochodzenia.
                _WYDAWCA = {k: w for k, w in wszystko.items() if k in KLUCZE_WYDAWCY}
            except Exception:  # noqa: BLE001
                _WYDAWCA = {}
        return _WYDAWCA

    def _uzytkownik(self):
        """Tożsamość, na którą liczy się budżet kart.

        Platforma łączy się tokenem i przekazuje identyfikator zalogowanego
        człowieka nagłówkiem `X-Danaco-Uzytkownik` — limity liczone per człowiek
        (pkt 58). Nagłówek przyjmujemy wyłącznie od klienta z poprawnym tokenem
        platformy: bez tokenu (`DANACO_SZUKAJ_TOKEN` pusty) dowolny klient mógłby
        podmieniać identyfikator przy każdym żądaniu i zerować budżet, więc
        wtedy liczymy po adresie. Gdy token jest ustawiony, żądanie dociera tu
        dopiero po jego sprawdzeniu w `do_GET`, więc nagłówek jest wiarygodny.
        """
        if TOKEN:
            uzytkownik = (self.headers.get("X-Danaco-Uzytkownik") or "").strip()
            if uzytkownik:
                return uzytkownik
        return self.address_string()

    def _odnotuj_karty(self, publiczne_id):
        """Wlicza wydane karty do budżetu użytkownika po kanonicznym id publicznym.

        Wynik `/szukaj` i `/najblizej` niesie dane kontaktowe kart, więc karty
        muszą liczyć się do budżetu — inaczej zasób da się pobrać filtrami
        rodzaj × obszar bez dotknięcia limitu (pkt 58). `odnotuj_karte` dostaje
        identyfikator publiczny, ten sam, który wyszedł w odpowiedzi.
        """
        if ochrona is None:
            return
        with contextlib.suppress(Exception):
            uzytkownik = self._uzytkownik()
            for pid in publiczne_id:
                if pid:
                    ochrona.odnotuj_karte(uzytkownik, pid)

    def _zadanie_ochrony(self, sciezka, parametry):
        """Opis żądania dla `ochrona.sprawdz` — kształt uzgodniony w K4."""
        return {
            "uzytkownik": self._uzytkownik(),
            "adres": self.address_string(),
            "trasa": sciezka,
            "parametry": {n: w[0] if isinstance(w, list) else w for n, w in parametry.items()},
            "naglowki": self.headers,
        }

    def _odpowiedz_ochrony(self, kod, naglowki, tresc):
        """Odpowiedź podana wprost przez ochronę (np. 429 z czasem ponowienia).

        Nagłówki z ochrony (np. `Retry-After`) przekazujemy także dla treści
        `dict`/`list` — bez tego 429 wychodziło bez czasu ponowienia (pkt 58).
        """
        if isinstance(tresc, (dict, list)):
            self.odpowiedz(kod, tresc, naglowki_dodatkowe=naglowki)
            return
        dane = tresc if isinstance(tresc, bytes) else str(tresc).encode("utf-8")
        self.send_response(kod)
        for nazwa, wartosc in (naglowki or {}).items():
            self.send_header(nazwa, wartosc)
        self.send_header("Content-Length", str(len(dane)))
        for nazwa, wartosc in NAGLOWKI_OCHRONNE:
            self.send_header(nazwa, wartosc)
        self.end_headers()
        if not getattr(self, "tylko_naglowki", False):
            self.wfile.write(dane)

    def odpowiedz(self, kod, tresc, trwala=False, naglowki_dodatkowe=None):
        if isinstance(tresc, dict) and "wydawca" not in tresc:
            tresc = {**tresc, "wydawca": self._wydawca()}
        dane = json.dumps(tresc, ensure_ascii=False).encode("utf-8")
        znacznik = '"%s"' % hashlib.blake2b(dane, digest_size=16).hexdigest()
        if self.headers.get("If-None-Match") == znacznik:
            self.send_response(304)
            self.send_header("ETag", znacznik)
            self.send_header("Content-Length", "0")
            for nazwa, wartosc in NAGLOWKI_OCHRONNE:
                self.send_header(nazwa, wartosc)
            self.end_headers()
            return

        naglowki = [("Content-Type", "application/json; charset=utf-8"), ("ETag", znacznik)]
        # Nagłówki z ochrony (np. Retry-After przy 429) idą razem z treścią JSON.
        for nazwa, wartosc in (naglowki_dodatkowe or {}).items():
            naglowki.append((nazwa, wartosc))
        naglowki.append(
            ("Cache-Control", "public, max-age=%d" % OKRES_PAMIECI if trwala else "no-cache")
        )
        if len(dane) >= PROG_GZIP and "gzip" in (self.headers.get("Accept-Encoding") or ""):
            # Poziom 1, nie 6: przy JSON-ie różnica objętości to około 5 %,
            # a czas pakowania trzykrotny — i idzie pod przepustką
            # RUCH_JEDNOCZESNY, więc blokuje kolejnych klientów.
            dane = gzip.compress(dane, 1)
            naglowki.append(("Content-Encoding", "gzip"))
            naglowki.append(("Vary", "Accept-Encoding"))

        self.send_response(kod)
        for nazwa, wartosc in naglowki:
            self.send_header(nazwa, wartosc)
        self.send_header("Content-Length", str(len(dane)))
        for nazwa, wartosc in NAGLOWKI_OCHRONNE:
            self.send_header(nazwa, wartosc)
        self.end_headers()
        # HEAD ma oddać same nagłówki. Wcześniej `do_HEAD` wołał `do_GET`
        # i wysyłał pełne ciało — za pośrednikiem buforującym to zatrucie
        # odpowiedzi: pośrednik zapamiętuje treść pod pozycją bez treści.
        if getattr(self, "tylko_naglowki", False):
            return
        self.wfile.write(dane)

    def sprawdz_parametry(self, sciezka, parametry):
        dopuszczalne = PARAMETRY.get(sciezka)
        if dopuszczalne is None:
            return
        nieznane = sorted(set(parametry) - dopuszczalne)
        if nieznane:
            raise ValueError("nieznany parametr: %s" % ", ".join(nieznane))

    def obsluz_szukaj(self, parametry):
        # Zapytanie dłuższe niż sufit jest przycinane, nie odrzucane: kto
        # wkleił akapit, ma dostać wynik dla jego początku. Sufit stoi
        # w silniku, tutaj tylko mówimy klientowi, że przycięliśmy.
        fraza = (pierwszy(parametry, "q", "") or "")[: silnik.MAKS_DLUGOSC_ZAPYTANIA]
        pole = (pierwszy(parametry, "pole", "nazwa") or "nazwa").strip().lower()
        if pole not in wzory.POLA:
            raise ValueError("nieznane pole: %s (dozwolone: %s)"
                             % (pole, ", ".join(wzory.POLA)))
        filtry = {n: pierwszy(parametry, n) for n in FILTRY_SZUKANIA}
        filtry = {n: w for n, w in filtry.items() if w}
        if not fraza.strip() and not filtry:
            raise ValueError("podaj q albo co najmniej jeden filtr")
        if pole != "nazwa" and not fraza.strip():
            raise ValueError("filtr %s wymaga wartości w q" % pole)
        zadany = liczba(pierwszy(parametry, "limit"), "limit", 25, 1000)
        if zadany > silnik.MAKS_LIMIT:
            raise ValueError("parametr limit ponad dopuszczalne %d" % silnik.MAKS_LIMIT)
        offset = liczba(pierwszy(parametry, "offset"), "offset", 0, silnik.MAKS_OFFSET)
        # Płytkie stronicowanie (pkt 58): dalej niż sufit wynik ciągnie się
        # wyłącznie po zawężeniu filtrem obszaru albo rodzaju — nie stroną po stronie.
        if offset + (zadany or 25) > silnik.MAKS_OFFSET + silnik.MAKS_LIMIT:
            raise ValueError("głębiej sięgniesz wyłącznie zawężając filtrem obszaru"
                             " albo rodzaju — stronicowanie jest płytkie")
        szerokosc, dlugosc = polozenie_z_parametrow(parametry)
        raport: dict = {}
        ile, wiersze, fasety = silnik.szukaj(
            baza(), fraza, pole=pole, limit=zadany or 25, offset=offset,
            szerokosc=szerokosc, dlugosc=dlugosc,
            porzadek=pierwszy(parametry, "porzadek"), raport=raport, **filtry
        )
        odpowiedz = {
            "liczba": ile,
            "limit": zadany or 25,
            "offset": offset,
            "pole": pole,
            "wyniki": wydawane.wyniki(wiersze),
            "fasety": fasety,
        }
        # Nazwa powtórzona w wielu miejscowościach — podpowiedź filtru obszaru (pkt 47).
        if raport.get("podpowiedz_obszar"):
            odpowiedz["podpowiedz_obszar"] = raport["podpowiedz_obszar"]
        if not ile:
            niepasujace = raport.get("niepasujace")
            if pole != "nazwa":
                # Filtr zaawansowany bez trafienia: wpis przeszedł wzór, ale
                # żadna karta nie ma tej wartości — mówimy to wprost.
                odpowiedz["komunikat"] = (
                    "Brak instytucji o podanej wartości pola %s." % pole)
            elif niepasujace:
                # Słowo, które nie pada w żadnej nazwie, daje „brak pozycji w bazie"
                # ze wskazaniem tego słowa — nie ciche pominięcie (pkt 40, 43).
                odpowiedz["komunikat"] = (
                    "Brak pozycji w bazie: %s nie pasuje do żadnej nazwy instytucji."
                    % ", ".join("»%s«" % s for s in niepasujace))
                odpowiedz["slowa_niepasujace"] = niepasujace
            else:
                # Pusty wynik bez powodu jest dla asystenta zaproszeniem do
                # zmyślania. Mówimy wprost, co się nie zgadza i czym zapytać dalej.
                bliskie = (silnik.podpowiedzi(baza(), fraza, 5)
                           if pole == "nazwa" and fraza.strip() else [])
                odpowiedz.update(asystent.wyjasnij_puste(
                    baza(), dict(filtry, q=fraza), wydawane.podpowiedzi(bliskie)))
            # Wartość filtru spoza słownika — komunikat z poprawną nazwą (pkt 39).
            nieznane = slownik_filtrow.nieznane_wartosci(baza(), filtry)
            if nieznane:
                odpowiedz["komunikat"] = slownik_filtrow.komunikat(nieznane)
                odpowiedz["nieznane_wartosci"] = nieznane
        return odpowiedz

    def obsluz_najblizej(self, parametry):
        """Karty najbliższe punktowi — po współrzędnych albo po TERYT gminy.

        Trasa nie zgaduje rodzaju. Odległość jest odpowiedzią właściwą tam,
        gdzie właściwość placówki jest faktyczna (ZUS, KRUS, ARiMR, urzędy
        pracy, jednostki Policji); tam, gdzie wynika z rozporządzenia, „bliżej"
        nie znaczy „właściwy" — dlatego odpowiedź niesie ostrzeżenie, a nie samą
        listę, i dlatego przy każdej karcie stoi dokładność jej współrzędnej.
        """
        szerokosc, dlugosc = polozenie_z_parametrow(parametry)
        teryt = pierwszy(parametry, "teryt")
        odniesienie = None
        if szerokosc is None and teryt is None:
            raise ValueError("podaj szer i dl albo teryt gminy")
        if szerokosc is None:
            odniesienie = silnik.polozenie_gminy(baza(), teryt)
            if odniesienie is None:
                raise ValueError("nie ma umiejscowionego urzędu gminy o TERYT %s" % teryt)
            szerokosc, dlugosc = odniesienie["szerokosc"], odniesienie["dlugosc"]
        wyniki = silnik.najblizsze(
            baza(), szerokosc, dlugosc,
            rodzaj=parametry.get("rodzaj") or None,
            ile=liczba(pierwszy(parametry, "ile"), "ile", 10, silnik.MAKS_NAJBLIZSZYCH),
        )
        # Białą listą i publicznym id; karty wliczone do budżetu (pkt 58).
        wydane = wydawane.wyniki(wyniki)
        self._odnotuj_karty(w.get("id") for w in wydane)
        odpowiedz = {
            "punkt": {"szerokosc": szerokosc, "dlugosc": dlugosc},
            "odniesienie": odniesienie,
            "zastrzezenie": ZASTRZEZENIE_ODLEGLOSCI,
            "liczba": len(wydane),
            "wyniki": wydane,
        }
        # Rodzaj spoza słownika — komunikat, nie cicha pustka (pkt 39).
        nieznane = slownik_filtrow.nieznane_wartosci(
            baza(), {"rodzaj": parametry.get("rodzaj") or []})
        if nieznane:
            odpowiedz["komunikat"] = slownik_filtrow.komunikat(nieznane)
            odpowiedz["nieznane_wartosci"] = nieznane
        return odpowiedz

    def obsluz_wlasciwe(self, parametry):
        """Komplet organów dla miejsca — po kodzie TERYT, nazwie gminy albo kodzie pocztowym.

        Nazwa gminy i kod pocztowy bywają rozpięte na kilka gmin. Silnik zwraca
        wtedy sam wykaz kandydatów; trasa tego nie prostuje, bo wybór jednej
        gminy za pytającego oznaczałby wskazanie organu, który może nie być
        właściwy dla jego adresu.
        """
        wskazania = {n: pierwszy(parametry, n) for n in ("teryt", "gmina", "kod")}
        if not any(wskazania.values()):
            raise ValueError("podaj teryt, gmina albo kod")
        return wlasciwosc.wlasciwe_dla_zapytania(baza(), **wskazania)

    def obsluz_eksport(self, parametry):
        """Wydaje kartę albo wykaz w postaci do wklejenia do pisma.

        Zwraca krotkę (typ treści, nazwa pliku, bajty) — inaczej niż pozostałe
        trasy, bo wytworem nie jest JSON, tylko plik, który odbiorca zapisuje.
        """
        postac = (pierwszy(parametry, "postac", "") or "").strip().lower()
        if postac not in ("blok", "vcard", "csv"):
            raise ValueError("parametr postac: blok, vcard albo csv")
        polaczenie = baza()
        stan = (self._wydawca() or {}).get("stan_na", "")

        if postac in ("blok", "vcard"):
            surowy = pierwszy(parametry, "id")
            if surowy is None:
                raise ValueError("postać %s wymaga parametru id" % postac)
            try:
                ident = wydawane.wewnetrzny_id(surowy)
            except ValueError:
                raise ValueError("nie znaleziono karty o identyfikatorze %s" % surowy) from None
            karta = silnik.karta(polaczenie, ident)
            if karta is None:
                # Brak karty zgłaszamy jak w pozostałych trasach — przez
                # `ValueError` obsługiwany wyżej; osobnego wyjątku tu nie ma.
                raise ValueError("nie znaleziono karty o identyfikatorze %s" % surowy)
            if ochrona is not None:
                # Eksport karty wlicza się do budżetu kart użytkownika (pkt 50, 58):
                # gdyby był poza budżetem, byłby drogą obejścia limitu.
                with contextlib.suppress(Exception):
                    # Kanoniczny id publiczny, nie surowy parametr — inaczej te
                    # same karty w wariantach zapisu liczyłyby się osobno (pkt 58).
                    ochrona.odnotuj_karte(
                        self._uzytkownik(), wydawane.publiczny_id(ident))
            if postac == "blok":
                return ("text/plain; charset=utf-8", "adresat-%s.txt" % surowy,
                        postacie.blok_adresowy(karta).encode("utf-8"))
            return ("text/vcard; charset=utf-8", "instytucja-%s.vcf" % surowy,
                    postacie.wizytowka(karta, stan).encode("utf-8"))

        fraza = (pierwszy(parametry, "q", "") or "")[: silnik.MAKS_DLUGOSC_ZAPYTANIA]
        pole = (pierwszy(parametry, "pole", "nazwa") or "nazwa").strip().lower()
        tree = pierwszy(parametry, "tree")
        if not fraza.strip() and not tree:
            raise ValueError("wykaz wymaga q albo tree")
        ile = liczba(pierwszy(parametry, "limit"), "limit", 200, silnik.MAKS_LIMIT)
        _, wiersze, _ = silnik.szukaj(
            polaczenie, fraza, pole=pole, limit=ile or 200,
            **({"tree": tree} if tree else {}))
        # Pełne kolumny wykazu — inaczej sześć kolumn (gmina, ePUAP,
        # e-Doręczenia, NIP, REGON, TERYT) wychodziłoby pustych (pkt 50).
        pelne = silnik.karty_do_wykazu(polaczenie, [w["id"] for w in wiersze])
        oczyszczone = wydawane.eksport(pelne)
        if ochrona is not None:
            # Cały wykaz wlicza się do budżetu kart — inaczej stronicowanie
            # eksportu otwierałoby drogę do pobrania całości (pkt 50, 58).
            with contextlib.suppress(Exception):
                for wiersz in oczyszczone:
                    ochrona.odnotuj_karte(self._uzytkownik(), wiersz.get("id"))
        return ("text/csv; charset=utf-8", "wykaz.csv",
                postacie.wykaz_csv(oczyszczone, stan_na=stan).encode("utf-8"))

    def odpowiedz_plikiem(self, typ, nazwa, dane):
        self.send_response(200)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Disposition", 'attachment; filename="%s"' % nazwa)
        self.send_header("Content-Length", str(len(dane)))
        for nazwa, wartosc in NAGLOWKI_OCHRONNE:
            self.send_header(nazwa, wartosc)
        self.end_headers()
        if not getattr(self, "tylko_naglowki", False):
            self.wfile.write(dane)

    def do_HEAD(self):
        self.tylko_naglowki = True
        try:
            self.do_GET()
        finally:
            self.tylko_naglowki = False

    def zapisz_bieg(self, sciezka, parametry, liczba_trafien, czas_ms):
        """Jeden wiersz na żądanie: trasa, czas, liczba trafień, treść zapytania.

        Zbiór zapytań, które zwróciły zero, to najtańsze źródło kolejnych
        skrótów i wyjątków odmiany — dziś ta wiedza przepadała w całości.
        Zapytanie zapisujemy przycięte i tylko po to, żeby dało się je
        policzyć; nie jest kluczem w niczym trwałym.
        """
        # Statystyka nie może wywrócić odpowiedzi — błąd zapisu wpisu pomijamy.
        with contextlib.suppress(TypeError, ValueError):
            _dziennik.info("%s", json.dumps({
                "trasa": sciezka,
                "q": (pierwszy(parametry, "q", "") or "")[:120],
                "trafien": liczba_trafien,
                "ms": round(czas_ms, 1),
                "puste": liczba_trafien == 0,
            }, ensure_ascii=False))

    def do_GET(self):
        # Znacznik czasu na uchwycie, nie w zmiennej lokalnej: rozdział tras
        # siedzi w osobnej metodzie i musi go widzieć.
        self.poczatek_zadania = time.time()
        adres = urlsplit(self.path)
        parametry = parse_qs(adres.query)
        sciezka = adres.path.rstrip("/") or "/"

        if sciezka == "/zdrowie":
            # Kontrola musi dotknąć bazy. Usługa, która wyczerpała deskryptory,
            # odpowiada na trasach danych błędem, a na pustej kontroli — „sprawna";
            # monitoring i krok potwierdzenia wdrożenia widziałyby wtedy zdrowie
            # tam, gdzie go nie ma.
            try:
                polaczenie = baza()
                polaczenie.execute("SELECT 1").fetchone()
                # Niedopasowanie reguł indeksu to awaria cicha: usługa działa,
                # a wyszukuje gorzej. Kontrola zdrowia ma ją widzieć.
                niezgodnosc = silnik.sprawdz_zgodnosc_indeksu(polaczenie)
                if niezgodnosc:
                    self.odpowiedz(503, {"stan": "niesprawna", "przyczyna": niezgodnosc})
                    return
                self.odpowiedz(200, {"stan": "sprawna", "czas_pracy_s": round(time.time() - START)})
            except Exception as blad:  # noqa: BLE001
                _dziennik.exception("kontrola zdrowia nie sięgnęła bazy")
                self.odpowiedz(503, {"stan": "niesprawna", "przyczyna": type(blad).__name__})
            return
        if TOKEN and not hmac.compare_digest(self.headers.get("X-Danaco-Szukaj-Token", ""), TOKEN):
            self.odpowiedz(401, {"blad": "brak uprawnień"})
            return

        # Ochrona przed pobieraniem maszynowym (część 7, K4): wywoływana na
        # wejściu każdego żądania z danymi. Zwraca None (przepuść) albo trójkę
        # (kod, nagłówki, treść) — wtedy odpowiadamy nią i nie dotykamy bazy.
        if ochrona is not None:
            odmowa = None
            with contextlib.suppress(Exception):
                odmowa = ochrona.sprawdz(self._zadanie_ochrony(sciezka, parametry))
            if odmowa is not None:
                kod, naglowki, tresc = odmowa
                self._odpowiedz_ochrony(kod, naglowki, tresc)
                return

        try:
            self.sprawdz_parametry(sciezka, parametry)
            with _przepustka:
                self.obsluz(sciezka, parametry)
        except ValueError as blad:
            self.odpowiedz(400, {"blad": str(blad)})
        except Exception:  # noqa: BLE001
            _dziennik.exception("awaria obsługi %s", sciezka)
            self.odpowiedz(500, {"blad": "awaria usługi"})

    def obsluz(self, sciezka, parametry):
        if sciezka == "/stan":
            self.odpowiedz(200, z_pamieci("stan", lambda: silnik.stan(baza())), trwala=True)
        elif sciezka == "/katalog":
            self.odpowiedz(
                200,
                z_pamieci("katalog",
                          lambda: {"katalog": wydawane.katalog(silnik.katalog(baza()))}),
                trwala=True,
            )
        elif sciezka == "/szukaj":
            tresc = self.obsluz_szukaj(parametry)
            # Karty wydane w wyniku niosą dane kontaktowe — liczą się do budżetu (pkt 58).
            self._odnotuj_karty(w.get("id") for w in tresc.get("wyniki", []))
            self.zapisz_bieg(sciezka, parametry, tresc.get("liczba", 0),
                             (time.time() - getattr(self, "poczatek_zadania",
                                                    time.time())) * 1000)
            self.odpowiedz(200, tresc)
        elif sciezka == "/narzedzia":
            self.odpowiedz(200, asystent.MANIFEST, trwala=True)
        elif sciezka == "/otwarcia":
            self.odpowiedz(200, asystent.otwarcia(), trwala=True)
        elif sciezka == "/podpowiedz":
            podpowiedzi = silnik.podpowiedzi(
                baza(),
                pierwszy(parametry, "q", "") or "",
                liczba(pierwszy(parametry, "limit"), "limit", 10, 50),
            )
            self.odpowiedz(200, {"podpowiedzi": wydawane.wyniki(podpowiedzi)})
        elif sciezka == "/najblizej":
            self.odpowiedz(200, wydawane._zewnetrznie(self.obsluz_najblizej(parametry)))
        elif sciezka == "/eksport":
            typ, nazwa, dane = self.obsluz_eksport(parametry)
            self.odpowiedz_plikiem(typ, nazwa, dane)
            return
        elif sciezka == "/wlasciwe":
            self.odpowiedz(200, wydawane._zewnetrznie(self.obsluz_wlasciwe(parametry)))
        elif sciezka == "/instytucja":
            ident = pierwszy(parametry, "id")
            if ident is None:
                raise ValueError("brak parametru id")
            try:
                wewnetrzny = wydawane.wewnetrzny_id(ident)
            except ValueError:
                self.odpowiedz(404, {"blad": "nie znaleziono"})
                return
            rekord = silnik.karta(baza(), wewnetrzny)
            if rekord is None:
                self.odpowiedz(404, {"blad": "nie znaleziono"})
            else:
                if ochrona is not None:
                    with contextlib.suppress(Exception):
                        # Budżet po kanonicznym id publicznym, nie po surowym
                        # parametrze — warianty (małe litery, wiodące zero) mają
                        # trafiać w jeden wpis (pkt 58).
                        ochrona.odnotuj_karte(
                            self._uzytkownik(), wydawane.publiczny_id(wewnetrzny))
                self.odpowiedz(200, wydawane.karta(rekord))
        else:
            self.odpowiedz(404, {"blad": "nieznana trasa"})


def main():
    adres = os.environ.get("DANACO_SZUKAJ_ADRES", "127.0.0.1")
    port = int(os.environ.get("DANACO_SZUKAJ_PORT", "8773"))
    if not TOKEN and adres != "127.0.0.1":
        raise SystemExit("nasłuch poza 127.0.0.1 wymaga DANACO_SZUKAJ_TOKEN")
    if not os.path.exists(SCIEZKA_BAZY):
        raise SystemExit("brak bazy indeksu: %s" % SCIEZKA_BAZY)
    # Kod wydania nie serwuje bazy spoza swojego wydania (pkt 98).
    zgodnosc.wymus_zgodnosc_albo_wyjdz(Path(SCIEZKA_BAZY))
    class Serwer(ThreadingHTTPServer):
        # Domyślne 5 to cała kolejka oczekujących połączeń — przy przepustce
        # RUCH_JEDNOCZESNY kolejka jest zewnętrzna, w gnieździe, więc szóste
        # połączenie dostawało odmowę zamiast miejsca w kolejce.
        request_queue_size = 128
        daemon_threads = True

        def server_bind(self):
            # SO_REUSEPORT pozwala kilku procesom słuchać jednego portu,
            # a rozdziału połączeń pilnuje jądro. Bez tego drugi proces
            # dostaje „address already in use".
            with contextlib.suppress(OSError, AttributeError):
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            super().server_bind()

    # Praca silnika jest w całości pythonowa, więc blokada interpretera
    # szereguje ją w obrębie procesu — zmierzone: przepustowość nie rośnie
    # z liczbą wątków. Rosnąć może dopiero z liczbą procesów. Baza jest
    # otwierana wyłącznie do odczytu, więc procesy sobie nie przeszkadzają,
    # a strony pliku współdzieli jądro.
    procesow = max(1, int(os.environ.get("DANACO_SZUKAJ_PROCESOW", "1")))
    potomne = []
    for numer in range(1, procesow):
        potomek = os.fork()
        if potomek == 0:
            _dziennik.info("wyszukiwarka instytucji: proces potomny %d", numer)
            break
        potomne.append(potomek)
    else:
        if potomne:
            _dziennik.info("wyszukiwarka instytucji: %d procesów", procesow)

    serwer = Serwer((adres, port), Obsluga)
    serwer.daemon_threads = True
    _dziennik.info("wyszukiwarka instytucji: %s:%d, baza %s", adres, port, SCIEZKA_BAZY)
    try:
        serwer.serve_forever()
    finally:
        # Proces macierzysty zabiera potomne ze sobą — inaczej po zatrzymaniu
        # jednostki zostałyby sieroty trzymające port i deskryptory bazy.
        for potomek in potomne:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.kill(potomek, signal.SIGTERM)


if __name__ == "__main__":
    main()
