"""Silnik wyszukiwarki instytucji — dobór, ocena trafności i stronicowanie.

Zapytanie rozkładamy na człony. Każdy człon dopasowujemy trzema torami, o
malejącej pewności i malejącej wadze:

    dokładnie   pełne słowo z `slowa_pelne` albo z pól dobranej karty  (×3)
    rdzeniowo   klucz indeksu, czyli rdzeń obcięty do stałej długości  (×1)
    przedrostkowo  krótszy przedrostek klucza, wyłącznie gdy dwa
                   poprzednie tory nic nie dały                        (×0,3)

Tor przedrostkowy nie schodzi poniżej czterech znaków: niżej przestaje
odróżniać słowa i to on zamieniał „SR Warszawa” w wykaz urzędów skarbowych.

Wagę pola mnożymy przez odwrotną częstość członu w korpusie, więc słowo
obecne na kilkunastu tysiącach kart nie waży tyle, co nazwisko. Człony
pospolite przestają zawężać dobór — dokładają tylko punkty.

Skróty („SR”, „US”, „ZUS”, „skarbówka”, „ratusz”) czyta tabela `skroty`
w bazie. Rozwinięcie nie zastępuje oryginału: staje się jego wariantem
z premią, a karta trafia do wyniku, gdy pasuje do któregokolwiek wariantu.

Połączenie z bazą jest osobne dla każdego wątku; żadna tabela tymczasowa nie
jest współdzielona, więc równoległe żądania nie mieszają sobie wyników.
"""

import contextlib
import hashlib
import math
import os
import sqlite3
import sys
import queue
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from odmiana_miejscowosci import mianownik as mianownik_miejscowosci  # noqa: E402
import wzory  # noqa: E402
from normalizacja import (  # noqa: E402
    DLUGOSC_KLUCZA,
    KONCOWKI,
    NAJKROTSZY_PRZEDROSTEK,
    NIETYKALNE,
    WERSJA_REGUL,
    bez_znakow,
    klucz,
    przedrostki,
    rdzen,
    slowa,
    zakres,
)

KOLUMNY_SKROTU = (
    "id",
    "nazwa",
    "grupa",
    "podgrupa",
    "rodzaj",
    "ulica",
    "kod_pocztowy",
    "miejscowosc",
    "wojewodztwo",
    "powiat",
    "telefon",
    "email",
    "www",
)
KOLUMNY_DOBORU = (
    "id",
    "tree",
    "nazwa",
    "nazwa_norm",
    "nazwa_skrocona",
    "grupa",
    "rodzaj",
    "miejscowosc",
    "miejscowosc_norm",
    "wojewodztwo",
    "powiat",
    "ulica",
)

# Sufity zapytania. Koszt doboru rośnie z liczbą członów bez własnego
# ograniczenia, więc zapytanie z pięciu tysięcy słów zrywało połączenie,
# a przy przepustce RUCH_JEDNOCZESNY cztery takie wątki windowały zwykłe
# zapytanie z czterech milisekund do minuty. Anonimowy klient wyłączał
# wyszukiwarkę kosztem bliskim zeru.
#
# 200 znaków mieści najdłuższą nazwę urzędową w bazie z zapasem; 12 członów
# to więcej, niż ma jakakolwiek nazwa instytucji wraz z miejscowością.
MAKS_DLUGOSC_ZAPYTANIA = 200
MAKS_CZLONOW = 12

MAKS_LIMIT = 200
# Płytkie stronicowanie (pkt 58): dalej niż tutaj wynik ciągnie się wyłącznie
# przez zawężenie filtrem obszaru albo rodzaju. Głębokie przewijanie otwierało
# drogę do przejścia całego zasobu stroną po stronie, więc offset jest płytki.
MAKS_OFFSET = 200
SUFIT_KANDYDATOW = 20000
SUFIT_DOKLADNYCH = 400
PROG_POSPOLITOSCI = 0.30
WAGA_POLA_SMIECIOWEGO = 2

MNOZNIK_DOKLADNY = 3.0
MNOZNIK_RDZENIA = 1.0
MNOZNIK_PRZEDROSTKA = 0.3
PREMIA_WARIANTU = 1.2

PREMIA_POCZATEK_NAZWY = 14.0
PREMIA_PELNA_NAZWA = 26.0
PREMIA_KOMPLET_W_NAZWIE = 10.0
# Premii za pokrycie nazwy zapytaniem tu NIE ma i to jest decyzja, nie
# przeoczenie. Pomysł był taki, żeby krótsza nazwa wyczerpana zapytaniem biła
# dłuższą („ZUS Kraków" ma oddać Oddział w Krakowie, nie jego inspektoraty).
# Zmierzone: MRR spada z 96,6 % na 96,0 %, a rodzina zapytań o miejscowość
# ze 100 % na 90 % — krótkie nazwy zaczynają wygrywać same z siebie. Jedno
# zapytanie naprawione kosztem pięciu zepsutych to strata, więc premii nie ma.
WAGA_FTS = 12.0
# Udział toru pełnotekstowego w ocenie zapytania słownego. Dobierany miernikiem,
# nie na oko: zbyt wysoki psuje rodzinę zapytań oczekujących ciszy.
PREMIA_KOLEJNOSCI = 0.35
GLEBOKOSC_FTS = 300

WAGI_POL_DOKLADNYCH = {"nazwa_norm": 9.0, "miejscowosc_norm": 7.0, "rodzaj": 5.0, "ulica": 4.0}

# Kolumny położenia dokłada warstwa geokodowania. Baza zbudowana przed nią ich
# nie ma, a usługa ma na niej działać dalej — stąd sprawdzenie w `Polaczenie`.
KOLUMNY_POLOZENIA = ("szerokosc", "dlugosc", "dokladnosc_polozenia")
PROMIEN_ZIEMI_KM = 6371.0088
# Kolejne promienie wstępnego odsiewu prostokątem. Zaczynamy ciasno, bo w
# mieście najbliższy urząd stoi o kilometr; rozszerzamy, dopóki nie zbierze się
# żądana liczba kart. Ostatni krok obejmuje Polskę w całości.
PROMIENIE_SZUKANIA_KM = (10.0, 30.0, 80.0, 200.0, 900.0)
MAKS_NAJBLIZSZYCH = 100

FASETY = (("grupa", "grupy"), ("rodzaj", "rodzaje"), ("miejscowosc", "miejscowosci"))
FILTRY = {
    "tree": "tree",
    "grupa": "grupa",
    "rodzaj": "rodzaj",
    "podgrupa": "podgrupa",
    "wojewodztwo": "wojewodztwo",
    "powiat": "powiat",
    "miejscowosc": "miejscowosc_norm",
}
FILTRY_UPROSZCZONE = {"miejscowosc"}

PUSTE_FASETY = {"grupy": [], "rodzaje": [], "miejscowosci": []}

# Od tylu różnych miejscowości w wyniku okna bez filtru obszaru podpowiadamy
# filtr obszaru: nazwa powtarza się w wielu miastach i użytkownik zawęzi wynik
# filtrem szybciej, niż przewijając strony (pkt 47).
PROG_PODPOWIEDZI_OBSZARU = 3

SKROTY_WBUDOWANE = (
    ("sr", "sad rejonowy"),
    ("so", "sad okregowy"),
    ("sa", "sad apelacyjny"),
    ("sn", "sad najwyzszy"),
    ("nsa", "naczelny sad administracyjny"),
    ("wsa", "wojewodzki sad administracyjny"),
    ("sko", "samorzadowe kolegium odwolawcze"),
    ("pr", "prokuratura rejonowa"),
    ("po", "prokuratura okregowa"),
    ("pk", "prokuratura krajowa"),
    ("us", "urzad skarbowy"),
    ("ias", "izba administracji skarbowej"),
    ("kas", "krajowa administracja skarbowa"),
    ("skarbowka", "urzad skarbowy"),
    ("zus", "zaklad ubezpieczen spolecznych"),
    ("krus", "kasa rolniczego ubezpieczenia spolecznego"),
    ("nfz", "narodowy fundusz zdrowia"),
    ("krs", "krajowy rejestr sadowy"),
    ("krk", "krajowy rejestr karny"),
    ("krrp", "krajowa rada radcow prawnych"),
    ("pup", "powiatowy urzad pracy"),
    ("wup", "wojewodzki urzad pracy"),
    ("mops", "miejski osrodek pomocy spolecznej"),
    ("gops", "gminny osrodek pomocy spolecznej"),
    ("pcpr", "powiatowe centrum pomocy rodzinie"),
    ("psp", "panstwowa straz pozarna"),
    ("kpp", "komenda powiatowa policji"),
    ("kmp", "komenda miejska policji"),
    ("kwp", "komenda wojewodzka policji"),
    ("pinb", "powiatowy inspektorat nadzoru budowlanego"),
    ("wsse", "wojewodzka stacja sanitarno epidemiologiczna"),
    ("psse", "powiatowa stacja sanitarno epidemiologiczna"),
    ("arimr", "agencja restrukturyzacji i modernizacji rolnictwa"),
    ("pip", "panstwowa inspekcja pracy"),
    ("ipn", "instytut pamieci narodowej"),
    ("usc", "urzad stanu cywilnego"),
    ("um", "urzad miasta"),
    ("ug", "urzad gminy"),
    ("sady", "sad"),
)

# Formy potoczne wycofane ze słownika silnika (Operator 19.09.2026,
# WYMAGANIA-STALE.md 5.4): okno szuka wyłącznie po nazwie, a nazwa potoczna
# („skarbówka", „pośredniak", „ratusz") daje „brak pozycji w bazie". Skróty
# oficjalne rodzajów (SR, US, ZUS) zostają — to nazwy własne, nie formy potoczne.
# Zestaw zamknięty: jeżeli tablica `skroty` niesie którąś z tych form,
# odsiewamy ją przy wczytaniu, żeby nie wróciła tylnymi drzwiami.
SKROTY_POTOCZNE = frozenset({
    "skarbowka", "ratusz", "magistrat", "posredniak", "posredniaku",
})

_zamek = threading.Lock()


class Wynik(list):
    """Odczytane wiersze udające kursor — `fetchone` i `fetchall` jak w sqlite3."""

    def fetchone(self):
        return self[0] if self else None

    def fetchall(self):
        return list(self)


import bisect


class NazwaIndeks:
    """Indeks słowny zbudowany wyłącznie z nazwy instytucji.

    Okno wyszukiwania bez filtrów szuka wyłącznie po nazwie instytucji
    (WYMAGANIA-STALE.md 5.2). Wspólny indeks `slowa` obejmuje też miejscowość,
    rodzaj, adres i nazwiska osób funkcyjnych, więc na jego podstawie okno
    trafiałoby w kartę przez słowo spoza nazwy — nazwisko urzędnika, ulicę.
    Ten indeks bierze tokeny wyłącznie z `nazwa_norm` i `nazwa_skrocona`, dzięki
    czemu dobór po nazwie jest dokładnie tym, czym ma być, a słowo, które nie
    pada w żadnej nazwie, daje się rozpoznać i wskazać (pkt 40).
    """

    def __init__(self, wiersze, dlugosc_klucza):
        self.pelne = {}
        self.klucze = {}
        self.surowe = {}
        self.nazwy = {}
        self.rdzenie = {}
        for wiersz in wiersze.values():
            ident = wiersz["id"]
            nazwa_norm = wiersz["nazwa_norm"] or ""
            tokeny = slowa(nazwa_norm)
            for token in slowa(wiersz["nazwa_skrocona"] or ""):
                if token not in tokeny:
                    tokeny.append(token)
            self.nazwy[ident] = nazwa_norm
            self.rdzenie[ident] = [rdzen(t) for t in tokeny]
            for token in set(tokeny):
                if len(token) < 2:
                    continue
                self.pelne.setdefault(token, set()).add(ident)
                self.klucze.setdefault(klucz(token, dlugosc_klucza), set()).add(ident)
                self.surowe.setdefault(token, set()).add(ident)
        self._klucze_sorted = sorted(self.klucze)
        self._surowe_sorted = sorted(self.surowe)

    def po_kluczu(self, kl, dokladnie):
        if not kl:
            return set()
        if dokladnie:
            return self.klucze.get(kl, set())
        granice = zakres(kl)
        if granice is None:
            return self.klucze.get(kl, set())
        lewa = bisect.bisect_left(self._klucze_sorted, granice[0])
        prawa = bisect.bisect_left(self._klucze_sorted, granice[1])
        wynik = set()
        for i in range(lewa, prawa):
            wynik |= self.klucze[self._klucze_sorted[i]]
        return wynik

    def po_przedrostku_surowym(self, slowo):
        """Karty, których słowo nazwy zaczyna się od zapytania (bez rdzeniowania).

        Ratunek dla wyrazów, którym stemmer obcina człon rdzenia jak końcówkę:
        „Radom" → „rad" mija „Radomiu", choć miasto jest to samo. Porównanie na
        formach surowych (zapytanie jest przedrostkiem słowa nazwy) trafia
        „Radom" w „Radomiu", a zarazem nie łączy form potocznych („skarbówka"
        nie jest przedrostkiem „skarbowy") ani literówek.
        """
        granice = zakres(slowo)
        if granice is None:
            return set()
        lewa = bisect.bisect_left(self._surowe_sorted, granice[0])
        prawa = bisect.bisect_left(self._surowe_sorted, granice[1])
        wynik = set()
        for i in range(lewa, prawa):
            wynik |= self.surowe[self._surowe_sorted[i]]
        return wynik


class Polaczenie:
    """Uchwyt bazy: osobne połączenie SQLite w każdym wątku, wspólny słownik skrótów.

    Dawny silnik trzymał jedno połączenie z `check_same_thread=False` i wspólną
    tabelę tymczasową, którą czyścił przy każdym zapytaniu. Pod
    `ThreadingHTTPServer` kończyło się to awariami i — groźniej — cudzymi
    wynikami w odpowiedziach z kodem 200.
    """

    # Pula o ustalonym rozmiarze, nie połączenie na wątek. Serwer zakłada wątek
    # na połączenie HTTP i porzuca go po obsłużeniu — połączenie przypięte do
    # wątku nigdy by się nie zwolniło i po kilkuset żądaniach proces wyczerpałby
    # deskryptory, pozostając „sprawny" dla monitoringu.
    # Sufit połączeń w puli. Przy przepustce RUCH_JEDNOCZESNY pracuje naraz
    # jedno, więc reszta tylko trzyma bufory po 8 MiB — a po rozbiciu usługi
    # na procesy ta pamięć mnoży się przez ich liczbę. Trzy wystarczają na
    # zapytanie, podpowiedź i kontrolę zdrowia w locie.
    SUFIT_POLACZEN = int(os.environ.get("DANACO_SZUKAJ_POLACZEN", "3"))

    def __init__(self, sciezka):
        self.sciezka = sciezka
        self._wolne = queue.LifoQueue()
        self._rygiel = threading.Lock()
        self._otwartych = 0
        self._skroty = None
        self._galezie = None
        self._karty = None
        self._nazwa_indeks = None
        self._liczba_kart = None
        self._dlugosc_klucza = None
        self._polozenie = None
        self._polozenia = None
        self._idf = {}

    def _otworz(self):
        baza = sqlite3.connect("file:%s?mode=ro" % self.sciezka, uri=True, check_same_thread=False)
        baza.row_factory = sqlite3.Row
        # Bufor liczony na połączenie, więc przy puli ośmiu daje 64 MiB łącznie,
        # a nie 64 MiB na każdy wątek, jaki kiedykolwiek przeszedł przez usługę.
        baza.execute("PRAGMA cache_size = -8192")
        baza.execute("PRAGMA mmap_size = 268435456")
        baza.execute("PRAGMA temp_store = MEMORY")
        baza.execute("PRAGMA query_only = 1")
        return baza

    @contextlib.contextmanager
    def wypozycz(self):
        """Wydaje połączenie z puli i przyjmuje je z powrotem — zawsze."""
        try:
            baza = self._wolne.get_nowait()
        except queue.Empty:
            with self._rygiel:
                if self._otwartych < self.SUFIT_POLACZEN:
                    self._otwartych += 1
                    baza = self._otworz()
                else:
                    baza = None
            if baza is None:
                baza = self._wolne.get(timeout=30)
        try:
            yield baza
        finally:
            self._wolne.put(baza)

    def polaczenie(self):
        """Połączenie do jednorazowego odczytu — na czas jednego zapytania."""
        with self.wypozycz() as baza:
            return baza

    def execute(self, zapytanie, parametry=()):
        """Zapytanie na połączeniu z puli; wiersze pobrane przed jego zwrotem.

        Wiersze muszą zostać odczytane, zanim połączenie wróci do puli — kursor
        po zwrocie byłby już cudzy. Wynik udaje kursor, żeby wołający nie musiał
        wiedzieć, że pod spodem jest pula.
        """
        with self.wypozycz() as baza:
            return Wynik(baza.execute(zapytanie, parametry).fetchall())

    def close(self):
        """Zamyka wszystkie połączenia z puli."""
        while True:
            try:
                self._wolne.get_nowait().close()
            except queue.Empty:
                break
        with self._rygiel:
            self._otwartych = 0

    def liczba_kart(self):
        if self._liczba_kart is None:
            with _zamek:
                self._liczba_kart = self.execute("SELECT COUNT(*) FROM karty").fetchone()[0] or 1
        return self._liczba_kart

    def dlugosc_klucza(self):
        """Długość klucza faktycznie zbudowanego indeksu, nie ta z kodu.

        Indeks bywa starszy od silnika. Gdy klucze mają sześć znaków, a silnik
        liczyłby osiem, żadne dłuższe słowo nie trafiłoby w nic.
        """
        if self._dlugosc_klucza is None:
            with _zamek:
                zmierzona = self.execute("SELECT MAX(LENGTH(klucz)) FROM slowa").fetchone()[0]
                self._dlugosc_klucza = int(zmierzona or DLUGOSC_KLUCZA)
        return self._dlugosc_klucza

    def ma_polozenie(self):
        """Czy baza niesie kolumny współrzędnych.

        Usługa bywa wznawiana na bazie starszej niż kod. Brak kolumn nie może
        kończyć się awarią każdego zapytania — kończy się brakiem odległości
        w odpowiedzi i odmową na trasie „najbliższy".
        """
        if self._polozenie is None:
            with _zamek:
                obecne = {w[1] for w in self.execute("PRAGMA table_info(karty)")}
                self._polozenie = all(k in obecne for k in KOLUMNY_POLOZENIA)
        return self._polozenie

    def kolumny_skrotu(self):
        """Kolumny wydawane przy karcie — z położeniem, gdy baza je ma."""
        if self.ma_polozenie():
            return KOLUMNY_SKROTU + KOLUMNY_POLOZENIA
        return KOLUMNY_SKROTU

    def polozenia(self):
        """Współrzędne wszystkich kart, wczytane raz na proces.

        Ten sam rachunek co przy `karty_doboru`: zbiór waży poniżej megabajta,
        nie zmienia się w czasie życia procesu, a porządkowanie po odległości
        musi objąć cały dobór, nie tylko widoczną stronę — więc sięganie do
        bazy przy każdym żądaniu byłoby najdroższym krokiem zapytania.
        """
        if self._polozenia is None:
            with _zamek:
                if self._polozenia is None:
                    slownik = {}
                    if self.ma_polozenie():
                        for wiersz in self.execute(
                            "SELECT id, szerokosc, dlugosc, dokladnosc_polozenia FROM karty"
                            " WHERE szerokosc IS NOT NULL AND dlugosc IS NOT NULL"
                        ):
                            slownik[wiersz[0]] = (wiersz[1], wiersz[2], wiersz[3])
                    self._polozenia = slownik
        return self._polozenia

    def karty_doboru(self):
        """Wiersze doboru wszystkich kart, wczytane raz na proces.

        Dobór sięga `SUFIT_KANDYDATOW` kart, więc każde szerokie zapytanie
        („sąd", „urząd") ciągnęło z bazy kilkanaście tysięcy wierszy po
        jedenaście kolumn — to był najdroższy krok zapytania i całe źródło
        ogona ponad medianą. Cały zbiór waży kilka megabajtów i nie zmienia
        się w czasie życia procesu: usługa otwiera bazę tylko do odczytu,
        a po wejściu nowej bazy na produkcję i tak jest wznawiana.
        """
        if self._karty is None:
            with _zamek:
                if self._karty is None:
                    slownik = {}
                    for wiersz in self.execute(
                        "SELECT %s FROM karty" % ", ".join(KOLUMNY_DOBORU)
                    ):
                        slownik[wiersz["id"]] = dict(wiersz)
                    self._karty = slownik
        return self._karty

    def nazwa_indeks(self):
        """Indeks słowny z samych nazw — budowany raz na proces (pkt 40, 43)."""
        if self._nazwa_indeks is None:
            # Wejścia pobierane poza ryglem: `karty_doboru` i `dlugosc_klucza`
            # same sięgają po `_zamek`, a jest nierekurencyjny — trzymanie go tutaj
            # zakleszczyłoby proces.
            wiersze = self.karty_doboru()
            dlugosc = self.dlugosc_klucza()
            indeks = NazwaIndeks(wiersze, dlugosc)
            with _zamek:
                if self._nazwa_indeks is None:
                    self._nazwa_indeks = indeks
        return self._nazwa_indeks

    def galezie_dodatkowe(self):
        """Karty należące do gałęzi innej niż własna — zwykle kilkanaście.

        Izba komornicza stoi w katalogu pod „Sądy i komornicy" i pod organami
        korporacji zawodowych, Sąd Najwyższy pod własnym rodzajem i pod
        urzędami centralnymi. Karta jest jedna, przynależności dwie, więc filtr
        gałęzi musi patrzeć poza kolumnę `tree` samej karty.
        """
        if self._galezie is None:
            with _zamek:
                slownik = {}
                with contextlib.suppress(sqlite3.Error):
                    for karta_id, tree in self.execute(
                        "SELECT karta_id, tree FROM karty_katalog WHERE glowna = 0"
                    ):
                        slownik.setdefault(karta_id, set()).add(tree)
                self._galezie = slownik
        return self._galezie

    def nazwy(self, identyfikatory):
        """Nazwy wskazanych kart — potrzebne do sprawdzenia sąsiedztwa członów."""
        wszystkie = self.karty_doboru()
        return {
            i: wszystkie[i]["nazwa"] for i in identyfikatory if i in wszystkie
        }

    def skroty(self):
        """Słownik skrótów z tabeli `skroty`; wbudowany zestaw, gdy tabeli brak."""
        if self._skroty is None:
            with _zamek:
                pary = list(SKROTY_WBUDOWANE)
                with contextlib.suppress(sqlite3.Error):
                    pary = [
                        (w[0], w[1])
                        for w in self.execute(
                            "SELECT skrot, rozwiniecie FROM skroty WHERE rozwiniecie <> ''"
                        )
                    ] or pary
                slownik = {}
                for skrot, rozwiniecie in pary:
                    klucz_skrotu = bez_znakow(skrot)
                    if klucz_skrotu in SKROTY_POTOCZNE:
                        continue
                    slownik.setdefault(klucz_skrotu, []).append(slowa(rozwiniecie))
                self._skroty = slownik
        return self._skroty

    def idf(self, czlon, liczba_trafien):
        """Odwrotna częstość członu, w przedziale (0; 1]."""
        zapamietana = self._idf.get(czlon)
        if zapamietana is None:
            wszystkie = self.liczba_kart()
            zapamietana = math.log((wszystkie + 1.0) / (liczba_trafien + 1.0)) / math.log(wszystkie + 1.0)
            zapamietana = max(0.02, min(1.0, zapamietana))
            self._idf[czlon] = zapamietana
        return zapamietana


def polacz(sciezka):
    return Polaczenie(sciezka)


def _po_kluczu(baza, kl, dokladnie):
    """Karty spod klucza indeksu: dokładnie albo zakresem przedrostkowym."""
    if not kl:
        return {}
    if dokladnie:
        wiersze = baza.execute(
            "SELECT instytucja_id, waga FROM slowa WHERE klucz = ?", (kl,)
        )
    else:
        granice = zakres(kl)
        if granice is None:
            return {}
        wiersze = baza.execute(
            "SELECT instytucja_id, MAX(waga) FROM slowa WHERE klucz >= ? AND klucz < ? GROUP BY instytucja_id",
            granice,
        )
    wynik = {}
    for ident, waga in wiersze:
        if waga > wynik.get(ident, 0):
            wynik[ident] = waga
    return wynik


def _po_pelnym(baza, slowo):
    """Karty, na których pada dokładnie to słowo — bez skracania rdzenia."""
    return {
        w[0]: 1
        for w in baza.execute("SELECT instytucja_id FROM slowa_pelne WHERE slowo = ?", (slowo,))
    }


def _dopasuj_slowo(baza, slowo):
    """Trzy tory dopasowania jednego słowa. Zwraca (punkty kart, najwyższa waga pola)."""
    dlugosc = baza.dlugosc_klucza()
    kl = klucz(slowo, dlugosc)
    punkty = {}
    najwyzsza = 0

    def dodaj(trafienia, mnoznik):
        wierzch = 0
        for ident, waga in trafienia.items():
            ocena = waga * mnoznik
            if ocena > punkty.get(ident, 0.0):
                punkty[ident] = ocena
            wierzch = max(wierzch, waga)
        return wierzch

    dokladnie = len(kl) < NAJKROTSZY_PRZEDROSTEK or len(kl) >= dlugosc
    najwyzsza = max(najwyzsza, dodaj(_po_kluczu(baza, kl, dokladnie), MNOZNIK_RDZENIA))

    for ident in _po_pelnym(baza, slowo):
        punkty[ident] = max(punkty.get(ident, 0.0), 8 * MNOZNIK_DOKLADNY)
        najwyzsza = max(najwyzsza, 8)

    if not punkty:
        # Czwarty tor, najtańszy i najwęższy: nieregularna odmiana nazwy
        # miejscowej. „Łodzi" nie sprowadza się regułą do „Łódź", więc bez
        # tego kroku „sąd w Łodzi" mijał się z całym miastem.
        prosto = mianownik_miejscowosci(slowo)
        if prosto:
            trafienia = _po_pelnym(baza, prosto)
            for ident in trafienia:
                punkty[ident] = max(punkty.get(ident, 0.0), 6 * MNOZNIK_DOKLADNY)
                najwyzsza = max(najwyzsza, 6)

    if not punkty:
        for przedrostek in przedrostki(kl):
            krotsze = _po_kluczu(baza, przedrostek, dokladnie=False)
            if krotsze:
                najwyzsza = max(najwyzsza, dodaj(krotsze, MNOZNIK_PRZEDROSTKA))
                break
    return punkty, najwyzsza


class Czlon:
    """Jeden człon zapytania wraz z wariantami rozwinięcia skrótu."""

    def __init__(self, tekst):
        self.tekst = tekst
        self.karty = {}
        self.najwyzsza_waga = 0
        self.pospolity = False
        self.smieciowy = False

    def dolicz(self, karty, wspolczynnik):
        for ident, punkty in karty.items():
            self.karty[ident] = self.karty.get(ident, 0.0) + punkty * wspolczynnik


def _sasiadujace(nazwa, rdzenie_rozwiniecia):
    """Czy rdzenie rozwinięcia stoją w nazwie obok siebie, w tej kolejności?

    Skrót jest nazwą własną, nie zbiorem słów. Bez tego warunku „KRS"
    (krajowy rejestr sądowy) trafiał w „Punkt Informacyjny Krajowego Rejestru
    Karnego przy Sądzie Okręgowym" — trzy człony rozwinięcia padały w trzech
    różnych miejscach jednej długiej nazwy i oddawały rejestr karny zamiast
    sądowego.
    """
    slowa_nazwy = [rdzen(s) for s in slowa(nazwa or "")]
    szukane = list(rdzenie_rozwiniecia)
    if not szukane or len(slowa_nazwy) < len(szukane):
        return False
    for poczatek in range(len(slowa_nazwy) - len(szukane) + 1):
        if slowa_nazwy[poczatek:poczatek + len(szukane)] == szukane:
            return True
    return False


def _zloz_czlon(baza, tekst, skroty):
    czlon = Czlon(tekst)
    warianty = [([tekst], 1.0)]
    for rozwiniecie in skroty.get(tekst, []):
        if rozwiniecie and rozwiniecie != [tekst]:
            warianty.append((rozwiniecie, PREMIA_WARIANTU))

    for skladniki, premia in warianty:
        czesciowe = None
        for slowo in skladniki:
            punkty, najwyzsza = _dopasuj_slowo(baza, slowo)
            czlon.najwyzsza_waga = max(czlon.najwyzsza_waga, najwyzsza)
            if czesciowe is None:
                czesciowe = punkty
            else:
                czesciowe = {i: czesciowe[i] + p for i, p in punkty.items() if i in czesciowe}
            if not czesciowe:
                break
        if czesciowe and premia != 1.0 and len(skladniki) > 1:
            # Rozwinięcie skrótu uznajemy wyłącznie tam, gdzie jego człony
            # stoją w nazwie obok siebie — patrz `_sasiadujace`.
            rdzenie_rozw = [rdzen(s) for s in skladniki]
            nazwy = baza.nazwy(list(czesciowe))
            czesciowe = {
                i: p for i, p in czesciowe.items()
                if _sasiadujace(nazwy.get(i, ""), rdzenie_rozw)
            }
        if czesciowe:
            czlon.dolicz(czesciowe, premia / max(1, len(skladniki)))
    return czlon


def przytnij_zapytanie(zapytanie):
    """Zapytanie sprowadzone do rozmiaru, który wolno policzyć.

    Odcinamy, zamiast odmawiać: użytkownik, który wkleił akapit, ma dostać
    wynik dla początku swojego tekstu, a nie komunikat o błędzie.
    """
    tekst = (zapytanie or "")[:MAKS_DLUGOSC_ZAPYTANIA]
    czlony, widziane = [], set()
    for czlon in slowa(tekst):
        if czlon in widziane:
            continue
        widziane.add(czlon)
        czlony.append(czlon)
        if len(czlony) >= MAKS_CZLONOW:
            break
    return tekst, czlony


def _oceny_zapytania(baza, zapytanie):
    """Zwraca słownik karta → ocena wstępna albo None, gdy zapytanie puste."""
    _, czlony_przyciete = przytnij_zapytanie(zapytanie)
    czlony_tekstu = [s for s in czlony_przyciete if len(s) >= 2]
    if not czlony_tekstu:
        return None, []

    skroty = baza.skroty()
    wszystkie = baza.liczba_kart()
    czlony = [_zloz_czlon(baza, tekst, skroty) for tekst in czlony_tekstu]
    for czlon in czlony:
        czlon.pospolity = len(czlon.karty) > wszystkie * PROG_POSPOLITOSCI
        # Człon pospolity, który pada wyłącznie w polu `tekst` albo w adresie,
        # to resztka indeksu — `https`, `www`, `com`, prefiks telefoniczny `48`.
        czlon.smieciowy = czlon.pospolity and czlon.najwyzsza_waga <= WAGA_POLA_SMIECIOWEGO
    if all(c.smieciowy for c in czlony if c.karty) and any(c.karty for c in czlony):
        return {}, czlony_tekstu
    czlony = [c for c in czlony if not c.smieciowy]
    if not czlony:
        return {}, czlony_tekstu

    zawezajace = [c for c in czlony if c.karty and not c.pospolity]
    if not zawezajace:
        zawezajace = [c for c in czlony if c.karty]
    if not zawezajace:
        return {}, czlony_tekstu

    zbior = None
    for czlon in sorted(zawezajace, key=lambda c: len(c.karty)):
        zbior = set(czlon.karty) if zbior is None else (zbior & set(czlon.karty))
        if not zbior:
            break
    if not zbior:
        # Literówka albo człon spoza zasobu: schodzimy do najliczniejszego
        # podzbioru, zamiast oddawać pustkę.
        licznik = {}
        for czlon in zawezajace:
            for ident in czlon.karty:
                licznik[ident] = licznik.get(ident, 0) + 1
        if not licznik:
            return _po_fts(baza, " AND ".join('"%s"*' % c for c in czlony_tekstu)), czlony_tekstu
        najlepsze = max(licznik.values())
        if najlepsze < 2 and len(zawezajace) > 1:
            return {}, czlony_tekstu
        zbior = {i for i, n in licznik.items() if n == najlepsze}

    if len(zbior) > SUFIT_KANDYDATOW:
        zbior = set(sorted(zbior, key=lambda i: -sum(c.karty.get(i, 0) for c in czlony))[:SUFIT_KANDYDATOW])

    oceny = dict.fromkeys(zbior, 0.0)
    for czlon in czlony:
        waga_czlonu = baza.idf(czlon.tekst, len(czlon.karty) or wszystkie)
        for ident in zbior:
            punkty = czlon.karty.get(ident)
            if punkty:
                oceny[ident] += punkty * waga_czlonu

    # Tor pełnotekstowy jako stały, trzeci sygnał — nie tylko awaryjny.
    # Indeks słowny nie zna kolejności słów, a `karty_szukaj` ją zna; to ta
    # klasa różnic, która dzieli „Sąd Rejonowy w Pile" od „Sąd Rejonowy
    # Pilski". Waga jest ułamkiem wagi toru głównego i domieszka nie wprowadza
    # kart spoza zbioru — podnosi tylko te, które już przeszły dobór; inaczej
    # rodzina zapytań oczekujących ciszy zaczęłaby coś zwracać.
    if len(czlony_tekstu) >= 2 and zbior:
        fraza = " ".join('"%s"' % c for c in czlony_tekstu)
        for ident, punkty in _po_fts(baza, "NEAR(%s, 6)" % fraza, GLEBOKOSC_FTS).items():
            if ident in oceny:
                oceny[ident] += punkty * PREMIA_KOLEJNOSCI
    return oceny, czlony_tekstu


def _oceny_frazy(baza, fraza):
    """Dobór po frazie w podanej kolejności — wyłącznie torem pełnotekstowym.

    Fraza idzie do indeksu w całości, z jednoliterowymi członami włącznie:
    w polskich nazwach urzędowych „w" jest częścią frazy („Sąd Rejonowy w Pile"),
    a jego pominięcie daje ciąg, który w treści nie występuje i nie znajduje nic.
    Człony krótkie odsiewa się przy zapytaniu słownym, nie przy frazie.
    """
    czlony = slowa(fraza)
    if not czlony:
        return None, []
    znaczace = [s for s in czlony if len(s) >= 2]
    return _po_fts(baza, '"%s"' % " ".join(czlony), SUFIT_DOKLADNYCH), znaczace or czlony


def sprawdz_zgodnosc_indeksu(baza):
    """Czy indeks zbudowano tymi samymi regułami, którymi pyta silnik.

    Zmiana `KONCOWKI` albo `DLUGOSC_KLUCZA` bez przebudowy indeksu daje usługę,
    która wstaje, odpowiada kodem 200 i wyszukuje gorzej — awaria niewidoczna
    dla żadnego czujnika. Zamiast tego odmawiamy głośno.
    """
    try:
        wiersz = baza.execute(
            "SELECT wartosc FROM metryka WHERE klucz = 'indeks_wersja'"
        ).fetchone()
    except sqlite3.DatabaseError:
        return ""
    if not wiersz:
        # Baza starszego pokolenia nie niesie znamienia — nie mamy z czym
        # porównywać, więc nie zatrzymujemy usługi.
        return ""
    zapisana = wiersz[0]
    biezaca = wersja_regul()
    if zapisana != biezaca:
        return ("indeks zbudowano innymi regułami niż te, którymi pyta silnik"
                " (indeks %s, silnik %s) — przebuduj indeks" % (zapisana, biezaca))
    return ""


def wersja_regul():
    """Znamię reguł rdzeniowania — musi zgadzać się ze składaniem bazy."""
    return hashlib.sha256(
        ("%s|%d|%s|%s" % (WERSJA_REGUL, DLUGOSC_KLUCZA,
                          ",".join(sorted(KONCOWKI)), ",".join(sorted(NIETYKALNE))
                          )).encode("utf-8")
    ).hexdigest()[:12]


def _wiersze_doboru(baza, identyfikatory):
    wszystkie = baza.karty_doboru()
    return {i: wszystkie[i] for i in identyfikatory if i in wszystkie}


def _premie_dokladne(wiersz, czlony, oczekiwana_nazwa):
    """Premia za dosłowne wystąpienie członów w polach samej karty."""
    punkty = 0.0
    nazwa_norm = wiersz["nazwa_norm"] or ""
    slowa_nazwy = set(slowa(nazwa_norm))
    slowa_pol = [(waga, set(slowa(wiersz[pole] or ""))) for pole, waga in WAGI_POL_DOKLADNYCH.items()]
    trafione_w_nazwie = 0
    for czlon in czlony:
        for waga, zbior in slowa_pol:
            if czlon in zbior:
                punkty += waga
        if czlon in slowa_nazwy:
            trafione_w_nazwie += 1
    if czlony and trafione_w_nazwie == len(czlony):
        punkty += PREMIA_KOMPLET_W_NAZWIE
    if czlony and nazwa_norm.startswith(czlony[0]):
        punkty += PREMIA_POCZATEK_NAZWY
    if nazwa_norm == oczekiwana_nazwa:
        punkty += PREMIA_PELNA_NAZWA
    return punkty


def _po_fts(baza, wyrazenie, glebokosc=GLEBOKOSC_FTS):
    """Karty z indeksu pełnotekstowego, w porządku BM25.

    `karty_szukaj` był zbudowany i nigdy nieodpytywany. Umie to, czego indeks
    słowny nie umie: dopasować frazę w podanej kolejności. Silnik sięga po
    niego w dwóch miejscach — przy zapytaniu ujętym w cudzysłów i wtedy, gdy
    tor słowny nie dobrał niczego.
    """
    try:
        wiersze = baza.execute(
            "SELECT rowid FROM karty_szukaj WHERE karty_szukaj MATCH ? "
            "ORDER BY bm25(karty_szukaj, 10.0, 6.0, 4.0, 3.0, 1.0) LIMIT ?",
            (wyrazenie, glebokosc),
        ).fetchall()
    except sqlite3.Error:
        return {}
    return {w[0]: WAGA_FTS / (1.0 + miejsce / 12.0) for miejsce, w in enumerate(wiersze, 1)}


def _fraza_w_cudzyslowie(zapytanie):
    """Zapytanie ujęte w cudzysłów w całości — żądanie dopasowania frazy."""
    oczyszczone = (zapytanie or "").strip()
    if len(oczyszczone) > 2 and oczyszczone[0] in '"„' and oczyszczone[-1] in '"”':
        return oczyszczone[1:-1].strip()
    return ""


def _spelnia(wiersz, filtry, galezie=None):
    for nazwa, wartosc in filtry.items():
        if (wiersz[FILTRY[nazwa]] or "") == wartosc:
            continue
        # Gałąź katalogu to jedyny filtr, który karta może spełniać poza własną
        # kolumną — przez przynależność dodatkową.
        if nazwa == "tree" and wartosc in (galezie or {}).get(wiersz["id"], ()):
            continue
        return False
    return True


# Faseta to nawigacja, nie statystyka: różnica w kolejności trzech wiodących
# wartości przy dwudziestu tysiącach wierszy jest żadna, a koszt przejścia po
# wszystkich płaci każde zapytanie, niezależnie od żądanego limitu.
SUFIT_FASETY = 3000


def _fasety_z_wierszy(wiersze, przed_filtrem=None, czynne=None):
    """Fasety wyniku; faseta pola filtrowanego liczona bez własnego filtru.

    Faseta policzona po zastosowaniu filtru gasi samą siebie: po wybraniu
    województwa pokazuje jedną wartość i użytkownik nie ma jak przełączyć się
    na inne. Dla pola, po którym właśnie filtrujemy, liczymy więc ze zbioru
    sprzed jego nałożenia — wtedy widać, dokąd jeszcze można pójść.
    """
    czynne = czynne or {}
    fasety = {}
    for pole, nazwa in FASETY:
        zrodlo = wiersze
        if pole in czynne and przed_filtrem is not None:
            zrodlo = [
                w for w in przed_filtrem
                if all(pole != inne and (w[FILTRY[inne]] or "") == wartosc
                       for inne, wartosc in czynne.items() if inne != pole)
            ]
        licznik = {}
        for wiersz in zrodlo[:SUFIT_FASETY]:
            wartosc = wiersz[pole]
            if wartosc:
                licznik[wartosc] = licznik.get(wartosc, 0) + 1
        fasety[nazwa] = [
            {"wartosc": w, "liczba": n}
            for w, n in sorted(licznik.items(), key=lambda p: (-p[1], p[0]))[:20]
        ]
    return fasety


def _przegladaj(baza, filtry, limit, offset, polozenie=None):
    """Ścieżka bez zapytania słownego — wykaz wedle filtrów."""
    warunki = []
    parametry = []
    for nazwa, wartosc in filtry.items():
        if nazwa == "tree":
            # Przynależność dodatkowa: karta bywa w gałęzi, której nie ma
            # w jej własnej kolumnie.
            warunki.append(
                "(tree = ? OR id IN (SELECT karta_id FROM karty_katalog WHERE tree = ?))")
            parametry.extend([wartosc, wartosc])
            continue
        warunki.append("%s = ?" % FILTRY[nazwa])
        parametry.append(wartosc)
    gdzie = (" WHERE " + " AND ".join(warunki)) if warunki else ""
    ile = baza.execute("SELECT COUNT(*) FROM karty" + gdzie, parametry).fetchone()[0]
    if polozenie:
        # Porządek po odległości musi objąć cały dobór, nie tylko stronę, więc
        # stronicowanie dzieje się po posortowaniu, a nie w zapytaniu SQL.
        identyfikatory = [w[0] for w in baza.execute(
            "SELECT id FROM karty" + gdzie, parametry)]
        identyfikatory.sort(key=_porzadek_odleglosci(baza.polozenia(), *polozenie))
        strona = identyfikatory[offset : offset + limit]
        pelne = _wiersze_pelne(baza, strona)
        wiersze = [pelne[i] for i in strona if i in pelne]
    else:
        wiersze = baza.execute(
            "SELECT %s FROM karty%s ORDER BY rodzaj, nazwa LIMIT ? OFFSET ?"
            % (", ".join(baza.kolumny_skrotu()), gdzie),
            parametry + [limit, offset],
        ).fetchall()
    fasety = {}
    for pole, nazwa in FASETY:
        fasety[nazwa] = [
            {"wartosc": w[0], "liczba": w[1]}
            for w in baza.execute(
                "SELECT %s, COUNT(*) FROM karty%s GROUP BY 1 ORDER BY 2 DESC LIMIT 20" % (pole, gdzie),
                parametry,
            )
            if w[0]
        ]
    return ile, [dict(w) for w in wiersze], fasety


def _dopasuj_nazwa(indeks, slowo, dlugosc):
    """Dwa tory dopasowania słowa do nazwy: dokładnie i rdzeniowo.

    Toru przedrostkowego, który skraca klucz zapytania, tu nie ma i to jest
    decyzja: skracał „skarbowk" (skarbówka) do „skarbow" i trafiał w „skarbowy",
    zamieniając formę potoczną w wynik (pkt 43). Odmiana fleksyjna (sądy → sąd,
    Wrocławiu → Wrocław) mieści się w torze rdzeniowym; forma potoczna,
    o innym rdzeniu, ma dawać „brak pozycji".
    """
    kl = klucz(slowo, dlugosc)
    punkty = {}
    for ident in indeks.pelne.get(slowo, ()):  # pełne słowo nazwy
        punkty[ident] = MNOZNIK_DOKLADNY
    # Krótsze zapytanie (partial) dopasowujemy zakresem: nazwa zaczyna się od
    # klucza zapytania. Pełny klucz (długości maksymalnej) porównujemy dokładnie.
    dokladnie = len(kl) < NAJKROTSZY_PRZEDROSTEK or len(kl) >= dlugosc
    for ident in indeks.po_kluczu(kl, dokladnie):  # rdzeń
        punkty[ident] = max(punkty.get(ident, 0.0), MNOZNIK_RDZENIA)
    if len(slowo) >= NAJKROTSZY_PRZEDROSTEK:
        # Dopasowanie przedrostkowe na formie surowej — tor stały, nie awaryjny:
        # stemmer bywa obcina człon rdzenia jak końcówkę (Radom → rad, trafiając
        # w „Rada" i gubiąc „Radomiu"). Trafienie surowe waży jak dokładne, żeby
        # „Radomiu" stało wyżej niż przypadkowe „rada" spod nadgorliwego rdzenia.
        for ident in indeks.po_przedrostku_surowym(slowo):
            punkty[ident] = max(punkty.get(ident, 0.0), MNOZNIK_DOKLADNY)
    return punkty


def _kolejnosc_w_nazwie(rdzenie_nazwy, rdzenie_zapytania):
    """Czy rdzenie zapytania padają w nazwie w tej samej kolejności (podciąg).

    Premia za kolejność liczona na rdzeniach (pkt 45): „sąd rejonowy Wrocław"
    ma stać wyżej dla „Sąd Rejonowy dla Wrocławia" niż dla nazwy, w której te
    człony padają w innym porządku.
    """
    if len(rdzenie_zapytania) < 2:
        return False
    i = 0
    for rdz in rdzenie_nazwy:
        if i < len(rdzenie_zapytania) and rdz == rdzenie_zapytania[i]:
            i += 1
    return i == len(rdzenie_zapytania)


def _dobor_nazwa(baza, zapytanie, raport=None):
    """Dobór po nazwie instytucji. Zwraca (oceny, człony).

    `oceny` to słownik karta → ocena wstępna; `None`, gdy z zapytania nie da
    się złożyć żadnego członu; `{}`, gdy zapytanie ma człony, ale nic nie pasuje.
    Słowa, które nie padają w żadnej nazwie, trafiają do `raport["niepasujace"]`
    — usługa mówi wtedy „brak pozycji w bazie" ze wskazaniem tego słowa (pkt 40).
    """
    _, czlony_przyciete = przytnij_zapytanie(zapytanie)
    czlony = [s for s in czlony_przyciete if len(s) >= 2]
    if not czlony:
        return None, []
    indeks = baza.nazwa_indeks()
    skroty = baza.skroty()
    dlugosc = baza.dlugosc_klucza()
    wszystkie = baza.liczba_kart()

    trafienia = []
    niepasujace = []
    for czlon in czlony:
        warianty = [([czlon], 1.0)]
        for rozwiniecie in skroty.get(czlon, []):
            if rozwiniecie and rozwiniecie != [czlon]:
                warianty.append((rozwiniecie, PREMIA_WARIANTU))
        laczne = {}
        for skladniki, premia in warianty:
            czesciowe = None
            for slowo in skladniki:
                punkty = _dopasuj_nazwa(indeks, slowo, dlugosc)
                if czesciowe is None:
                    czesciowe = dict(punkty)
                else:
                    czesciowe = {i: czesciowe[i] + p for i, p in punkty.items() if i in czesciowe}
                if not czesciowe:
                    break
            if czesciowe and premia != 1.0 and len(skladniki) > 1:
                rdzenie_rozw = [rdzen(s) for s in skladniki]
                czesciowe = {
                    i: p for i, p in czesciowe.items()
                    if _sasiadujace(indeks.nazwy.get(i, ""), rdzenie_rozw)
                }
            for ident, p in (czesciowe or {}).items():
                laczne[ident] = max(laczne.get(ident, 0.0), p * (premia / max(1, len(skladniki))))
        if not laczne:
            niepasujace.append(czlon)
        trafienia.append(laczne)

    if niepasujace:
        if raport is not None:
            raport["niepasujace"] = niepasujace
        return {}, czlony

    zbior = None
    for laczne in sorted(trafienia, key=len):
        biezacy = set(laczne)
        zbior = biezacy if zbior is None else (zbior & biezacy)
        if not zbior:
            break
    if not zbior:
        return {}, czlony

    if len(zbior) > SUFIT_KANDYDATOW:
        zbior = set(sorted(
            zbior, key=lambda i: -sum(t.get(i, 0.0) for t in trafienia))[:SUFIT_KANDYDATOW])

    oceny = dict.fromkeys(zbior, 0.0)
    for czlon, laczne in zip(czlony, trafienia, strict=True):
        waga = baza.idf(czlon, len(laczne) or wszystkie)
        for ident in zbior:
            oceny[ident] += laczne.get(ident, 0.0) * waga

    rdzenie_zapytania = [rdzen(c) for c in czlony]
    if len(rdzenie_zapytania) >= 2:
        indeks_rdzeni = baza.nazwa_indeks().rdzenie
        for ident in zbior:
            if _kolejnosc_w_nazwie(indeks_rdzeni.get(ident, ()), rdzenie_zapytania):
                oceny[ident] += PREMIA_KOLEJNOSCI * len(rdzenie_zapytania)
    return oceny, czlony


def _dobor_pole(baza, pole, wartosc):
    """Dobór po jawnym filtrze wartości: NIP, REGON, TERYT, telefon, e-mail, nazwisko.

    Wpis jest sprawdzany wzorem wcześniej (`wzory.sprawdz`); tutaj tylko szukamy
    kart, w których pole ma dokładnie tę wartość. Pole z kilkoma numerami albo
    adresami daje trafienie, gdy pasuje którykolwiek z nich (pkt 39).
    """
    identy = set()
    if pole == "nip":
        identy = {w[0] for w in baza.execute(
            "SELECT id FROM karty WHERE nip = ?", (wartosc,))}
    elif pole == "regon":
        identy = {w[0] for w in baza.execute(
            "SELECT id FROM karty WHERE regon = ?", (wartosc,))}
    elif pole == "teryt":
        # Kolumny TERYT bywają różne w bazie starszego pokolenia — pytamy tylko
        # o te, które istnieją, żeby filtr nie wywracał się na starszym schemacie.
        obecne = {w[1] for w in baza.execute("PRAGMA table_info(karty)")}
        kolumny = [k for k in ("teryt_siedziby", "teryt_jednostki", "teryt_miejscowosci")
                   if k in obecne]
        if kolumny:
            warunek = " OR ".join("%s = ?" % k for k in kolumny)
            identy = {w[0] for w in baza.execute(
                "SELECT id FROM karty WHERE " + warunek, [wartosc] * len(kolumny))}
    elif pole == "telefon":
        for ident, telefon, faks in baza.execute(
                "SELECT id, telefon, faks FROM karty"
                " WHERE telefon LIKE ? OR faks LIKE ?",
                ("%" + wartosc + "%", "%" + wartosc + "%")):
            numery = _wartosci_pola(telefon) | _wartosci_pola(faks)
            if wartosc in numery:
                identy.add(ident)
    elif pole == "email":
        for ident, email in baza.execute(
                "SELECT id, email FROM karty WHERE lower(email) LIKE ?",
                ("%" + wartosc + "%",)):
            if wartosc in {a.lower() for a in _wartosci_pola(email)}:
                identy.add(ident)
    elif pole == "imie_nazwisko":
        identy = _po_nazwisku(baza, wartosc)
    return identy


def _wartosci_pola(surowe):
    """Rozbija pole wielokrotne na wartości — rozdzielane `; ` albo przecinkiem."""
    if not surowe:
        return set()
    czesci = set()
    for kawalek in str(surowe).replace(",", ";").split(";"):
        kawalek = kawalek.strip()
        if kawalek:
            czesci.add(kawalek)
    return czesci


def _po_nazwisku(baza, wartosc):
    """Karty dobrane po nazwisku: osoby funkcyjne oraz kancelarie z nazwiskiem w nazwie.

    Filtr nazwiska jest jawny i dozwolony (Operator 19.09.2026): komornik,
    notariusz albo adwokat o danym nazwisku. Nazwisko bywa i osobą funkcyjną
    jednostki, i członem nazwy kancelarii — bierzemy oba tory.
    """
    szukane = bez_znakow(wartosc).strip()
    czlony = [c for c in szukane.split() if c]
    if not czlony:
        return set()
    nazwisko = czlony[-1]
    identy = set()
    with contextlib.suppress(sqlite3.DatabaseError):
        for ident, in baza.execute(
                "SELECT DISTINCT instytucja_id FROM osoby"
                " WHERE lower(nazwisko) = ?", (nazwisko,)):
            identy.add(ident)
    indeks = baza.nazwa_indeks()
    identy |= indeks.pelne.get(nazwisko, set())
    if len(czlony) > 1:
        imie = czlony[0]
        with contextlib.suppress(sqlite3.DatabaseError):
            dozwolone = {w[0] for w in baza.execute(
                "SELECT DISTINCT instytucja_id FROM osoby"
                " WHERE lower(nazwisko) = ? AND lower(imie) = ?", (nazwisko, imie))}
            dozwolone |= (indeks.pelne.get(nazwisko, set()) & indeks.pelne.get(imie, set()))
            identy &= dozwolone if dozwolone else identy
    return identy


def szukaj(baza, zapytanie, pole="nazwa", limit=25, offset=0, szerokosc=None, dlugosc=None,
           porzadek=None, raport=None, **filtry):
    """Zwraca (liczba_wszystkich, wiersze, fasety) dla zapytania słownego.

    Filtry: tree, grupa, podgrupa, rodzaj, wojewodztwo, powiat, miejscowosc.
    Nieznana nazwa filtru kończy się `ValueError` — parametr nie może ginąć
    po cichu, jak działo się z `wojewodztwo`.

    Gdy zapytanie niesie położenie (`szerokosc`, `dlugosc`), każdy wiersz
    dostaje `odleglosc_km` wraz z dokładnością własnej współrzędnej, a przy
    `porzadek="odleglosc"` wyniki idą od najbliższego. Porządek po odległości
    nie zastępuje trafności: gdy pytanie jest słowne, to wołający rozstrzyga,
    co jest ważniejsze — czy „Sąd Rejonowy w Oleśnie" ma stać wyżej dlatego,
    że pasuje do zapytania, czy dlatego, że jest bliżej.
    """
    limit = max(1, min(int(limit or 25), MAKS_LIMIT))
    offset = max(0, min(int(offset or 0), MAKS_OFFSET))
    polozenie = None
    if szerokosc is not None or dlugosc is not None:
        if szerokosc is None or dlugosc is None:
            raise ValueError("położenie wymaga i szerokości, i długości")
        polozenie = _sprawdz_polozenie(szerokosc, dlugosc)
    if porzadek not in (None, "", "trafnosc", "odleglosc"):
        raise ValueError("nieznany porządek: %s" % porzadek)
    if porzadek == "odleglosc" and polozenie is None:
        raise ValueError("porządek po odległości wymaga położenia")
    wedle_odleglosci = porzadek == "odleglosc" and baza.ma_polozenie()

    czynne = {}
    for nazwa, wartosc in filtry.items():
        if nazwa not in FILTRY:
            raise ValueError("nieznany parametr filtru: %s" % nazwa)
        if wartosc in (None, ""):
            continue
        czynne[nazwa] = bez_znakow(wartosc) if nazwa in FILTRY_UPROSZCZONE else wartosc

    if pole not in wzory.POLA:
        raise ValueError("nieznane pole filtru: %s" % pole)

    if pole != "nazwa":
        # Filtr zaawansowany: wpis wymuszony wzorem, żadnego przekształcania
        # (pkt 39). Niezgodność wzoru albo cyfry kontrolnej to `BladWzoru`
        # (podklasa ValueError) — usługa zwraca komunikat o wzorze, nie „brak".
        wpis = wzory.sprawdz(pole, zapytanie or "")
        if not wpis:
            raise wzory.BladWzoru("filtr %s wymaga wartości" % pole)
        oceny = dict.fromkeys(_dobor_pole(baza, pole, wpis), 1.0)
        czlony = []
    else:
        fraza = _fraza_w_cudzyslowie(zapytanie)
        oceny, czlony = _dobor_nazwa(baza, fraza or zapytanie, raport)
        if fraza and oceny:
            # Fraza w cudzysłowie — dopasowanie dosłowne: rdzenie muszą paść
            # w nazwie w tej samej kolejności.
            rdzenie_frazy = [rdzen(c) for c in czlony]
            indeks_rdzeni = baza.nazwa_indeks().rdzenie
            oceny = {i: s for i, s in oceny.items()
                     if _kolejnosc_w_nazwie(indeks_rdzeni.get(i, ()), rdzenie_frazy)}
        if oceny is None:
            # Zapytanie niepuste, z którego nie da się złożyć członu (`.`, `a`, `-`)
            # to nadal zapytanie: oddajemy pustkę. Zejście do przeglądania wydawało
            # w takim razie cały wykaz i omijało regułę odmowy usługi.
            if (zapytanie or "").strip():
                return 0, [], dict(PUSTE_FASETY)
            ile, wiersze, fasety = _przegladaj(
                baza, czynne, limit, offset, polozenie if wedle_odleglosci else None)
            if polozenie:
                polozenia = baza.polozenia()
                wiersze = [_z_odlegloscia(w, polozenia, *polozenie) for w in wiersze]
            return ile, wiersze, fasety
    if not oceny:
        return 0, [], dict(PUSTE_FASETY)

    wiersze = _wiersze_doboru(baza, oceny)
    galezie = baza.galezie_dodatkowe() if "tree" in czynne else None
    # Zbiór sprzed nałożenia filtrów zostaje, bo faseta pola filtrowanego liczy
    # się z niego — inaczej gasi samą siebie.
    wszystkie_dobrane = [wiersze[i] for i in oceny if i in wiersze]
    pasujace = [
        w for w in wszystkie_dobrane if _spelnia(w, czynne, galezie)
    ]
    if not pasujace:
        return 0, [], {"grupy": [], "rodzaje": [], "miejscowosci": []}

    pasujace.sort(key=lambda w: -oceny[w["id"]])
    oczekiwana_nazwa = " ".join(czlony)
    koncowe = dict(oceny)
    for wiersz in pasujace[:SUFIT_DOKLADNYCH]:
        koncowe[wiersz["id"]] += _premie_dokladne(wiersz, czlony, oczekiwana_nazwa)

    pasujace.sort(key=lambda w: (-koncowe[w["id"]], len(w["nazwa"] or ""), w["nazwa"] or ""))
    # Nazwa powtórzona w wielu miejscowościach: podpowiadamy filtr obszaru
    # zamiast kazać przewijać strony (pkt 47). Podpowiedź tylko wtedy, gdy sam
    # użytkownik nie zawęził jeszcze obszaru.
    if (raport is not None and pole == "nazwa"
            and not ({"miejscowosc", "powiat", "wojewodztwo"} & set(czynne))):
        rozklad = {}
        for wiersz in pasujace:
            nazwa_miejsca = wiersz["miejscowosc"]
            if nazwa_miejsca:
                rozklad[nazwa_miejsca] = rozklad.get(nazwa_miejsca, 0) + 1
        if len(pasujace) > limit and len(rozklad) >= PROG_PODPOWIEDZI_OBSZARU:
            raport["podpowiedz_obszar"] = [
                {"miejscowosc": m, "liczba": n}
                for m, n in sorted(rozklad.items(), key=lambda p: (-p[1], p[0]))[:10]
            ]
    if wedle_odleglosci:
        klucz_odleglosci = _porzadek_odleglosci(baza.polozenia(), *polozenie)
        pasujace.sort(key=lambda w: klucz_odleglosci(w["id"]))
    widoczne = pasujace[offset : offset + limit]
    identyfikatory = [w["id"] for w in widoczne]
    pelne = _wiersze_pelne(baza, identyfikatory)
    wydawane = [pelne[i] for i in identyfikatory if i in pelne]
    if polozenie:
        polozenia = baza.polozenia()
        wydawane = [_z_odlegloscia(w, polozenia, *polozenie) for w in wydawane]
    return (len(pasujace), wydawane,
            _fasety_z_wierszy(pasujace, wszystkie_dobrane, czynne))


KOLUMNY_WYKAZU = (
    "id", "nazwa", "nazwa_skrocona", "rodzaj", "grupa", "podgrupa",
    "ulica", "kod_pocztowy", "miejscowosc", "wojewodztwo", "powiat", "gmina",
    "telefon", "faks", "email", "www", "epuap", "edoreczenia",
    "nip", "regon", "teryt_siedziby", "zrodlo_domena",
)


def karty_do_wykazu(baza, identyfikatory):
    """Pełne wiersze do wykazu CSV — z kolumnami, których nie ma dobór skrócony.

    Wynik wyszukiwania niesie wyłącznie kolumny skrótu, więc eksport miał sześć
    pustych kolumn (gmina, ePUAP, e-Doręczenia, NIP, REGON, TERYT). Tu bierzemy
    komplet kolumn użytkowych w kolejności podanych identyfikatorów; kolumny
    spoza schematu starszej bazy pomijamy, żeby eksport nie wywracał się na niej.
    """
    if not identyfikatory:
        return []
    obecne = {w[1] for w in baza.execute("PRAGMA table_info(karty)")}
    kolumny = [k for k in KOLUMNY_WYKAZU if k in obecne]
    znaki = ",".join("?" * len(identyfikatory))
    wiersze = {
        w["id"]: dict(w)
        for w in baza.execute(
            "SELECT %s FROM karty WHERE id IN (%s)" % (", ".join(kolumny), znaki),
            list(identyfikatory),
        )
    }
    return [wiersze[i] for i in identyfikatory if i in wiersze]


def _wiersze_pelne(baza, identyfikatory):
    if not identyfikatory:
        return {}
    znaki = ",".join("?" * len(identyfikatory))
    return {
        w["id"]: dict(w)
        for w in baza.execute(
            "SELECT %s FROM karty WHERE id IN (%s)" % (", ".join(baza.kolumny_skrotu()), znaki),
            list(identyfikatory),
        )
    }


# Ile kandydatów bierzemy z materializowanego rankingu. Więcej niż potrzeba
# na wynik, bo wcześniejsze człony zapytania jeszcze je odsieją.
KROTNOSC_KANDYDATOW_PODPOWIEDZI = 12


def _kandydaci_z_przedrostkow(baza, przedrostek, limit):
    """Kandydaci z tablicy `przedrostki_nazw` albo None, gdy tablicy brak."""
    klucz = przedrostek[:4]
    try:
        wiersze = baza.execute(
            "SELECT instytucja_id FROM przedrostki_nazw WHERE przedrostek = ?"
            " ORDER BY ranga DESC LIMIT ?",
            (klucz, max(limit, 1) * KROTNOSC_KANDYDATOW_PODPOWIEDZI),
        )
    except sqlite3.DatabaseError:
        return None
    return [w[0] for w in wiersze]


def podpowiedzi(baza, zapytanie, limit=10):
    """Podpowiedzi nazw: przedrostek ostatniego członu, uporządkowany trafnością.

    Dawny porządek po długości nazwy stawiał na czele „BondSpot S.A.”, bo była
    najkrótsza. Teraz liczy się, czy słowo zaczyna nazwę, jak rzadkie jest
    w korpusie i czy wcześniejsze człony zapytania też pasują.
    """
    limit = max(1, min(int(limit or 10), 50))
    czlony = slowa(zapytanie)
    if not czlony:
        return []
    ostatnie = czlony[-1]
    granice = zakres(ostatnie)
    if granice is None:
        return []

    # Najpierw materializowany ranking przedrostków: jeden przegląd zakresu
    # zamiast czterech tysięcy kandydatów ocenianych w Pythonie. Gdy tabeli
    # brak — baza starszego pokolenia — schodzimy do dawnej drogi, tak samo
    # jak `skroty()` wraca do zestawu wbudowanego.
    kandydaci = _kandydaci_z_przedrostkow(baza, ostatnie, limit)
    if kandydaci is None:
        kandydaci = [
            w[0]
            for w in baza.execute(
                "SELECT DISTINCT instytucja_id FROM slowa_pelne"
                " WHERE slowo >= ? AND slowo < ? LIMIT ?",
                (granice[0], granice[1], 4000),
            )
        ]
    if not kandydaci:
        return []

    poprzednie = czlony[:-1]
    wiersze = _wiersze_doboru(baza, kandydaci)
    oceny = {}
    for ident, wiersz in wiersze.items():
        nazwa_norm = wiersz["nazwa_norm"] or ""
        slowa_nazwy = slowa(nazwa_norm)
        punkty = 0.0
        if nazwa_norm.startswith(ostatnie):
            punkty += 12.0
        if any(s.startswith(ostatnie) for s in slowa_nazwy):
            punkty += 6.0
        if (wiersz["miejscowosc_norm"] or "").startswith(ostatnie):
            punkty += 4.0
        for czlon in poprzednie:
            if czlon in slowa_nazwy:
                punkty += 8.0
            elif czlon in slowa(wiersz["miejscowosc_norm"] or ""):
                punkty += 6.0
            else:
                punkty -= 6.0
        oceny[ident] = punkty
    najlepsze = sorted(
        oceny, key=lambda i: (-oceny[i], len(wiersze[i]["nazwa"] or ""), wiersze[i]["nazwa"] or "")
    )[:limit]
    return [
        {
            "nazwa": wiersze[i]["nazwa"],
            "miejscowosc": wiersze[i]["miejscowosc"],
            "rodzaj": wiersze[i]["rodzaj"],
            "id": i,
        }
        for i in najlepsze
    ]


def znak_wydawcy(baza):
    """Znak wydawcy z metryki bazy — dokładany do każdej wydawanej karty.

    Kto pobierze kartę, pobierze razem z nią oznaczenie pochodzenia. Znak nie
    wchodzi do indeksu: nota powielona w treści 24 tysięcy kart zwracałaby całą
    bazę na zapytanie o nazwę wydawcy — tak właśnie wpadł poprzedni wydawca.
    """
    try:
        return dict(baza.execute("SELECT klucz, wartosc FROM metryka").fetchall())
    except Exception:  # noqa: BLE001
        return {}


ZAPYTANIE_PODSTAW = """
SELECT eli, jednostka_redakcyjna, tytul, adres_publikacyjny, rocznik, pozycja,
       data_ogloszenia, data_wejscia_w_zycie, zrodlo_daty, status, w_mocy,
       tekst_jednolity_dla, zakres, nazwa_w_akcie, pobrano
  FROM podstawy_prawne
 WHERE instytucja_id = ? AND w_mocy = 1
 ORDER BY rocznik, pozycja, jednostka_redakcyjna
"""


def podstawy_prawne(baza, ident):
    """Akty, które ustalają siedzibę albo obszar właściwości tej jednostki.

    Wydajemy wyłącznie akty w mocy: odesłanie do uchylonego rozporządzenia
    myli mocniej niż jego brak. Bazę zbudowaną przed tą warstwą obsługujemy
    pustym wykazem, żeby starsza produkcja nie przestała wydawać kart.
    """
    try:
        return [dict(w) for w in baza.execute(ZAPYTANIE_PODSTAW, (ident,))]
    except sqlite3.DatabaseError:
        return []


def _terminy_wg_trybu(baza):
    """Słownik tryb → termin zaskarżenia; pusty, gdy baza nie niesie tablicy.

    Termin jest wystawiany przy każdym kroku drogi odwoławczej (pkt 15): bez
    tego asystent nie odpowie na pytanie o termin, bo fakty bierze wyłącznie
    z bazy. Dopóki część 5 nie uzupełni brakujących trybów, krok o trybie bez
    wiersza dostaje `termin: null` — luka jest widoczna, nie zmyślana.
    """
    try:
        return {
            wiersz["tryb"]: {
                "nazwa": wiersz["nazwa"],
                "termin": wiersz["termin"],
                "liczony_od": wiersz["liczony_od"],
                "podstawa_prawna": wiersz["podstawa_prawna"],
                "uwaga": wiersz["uwaga"],
            }
            for wiersz in baza.execute(
                "SELECT tryb, nazwa, termin, liczony_od, podstawa_prawna, uwaga"
                " FROM terminy_zaskarzenia")
        }
    except sqlite3.DatabaseError:
        return {}


def sciezka_odwolawcza(baza, ident):
    """Droga odwołania od rozstrzygnięcia tej jednostki, wariantami i krokami.

    Wariant to odrębna droga — inna dla decyzji, inna dla czynności materialno-
    technicznej — więc kroki grupujemy wariantami, a nie sypiemy jednym ciągiem.
    Każdy krok niesie termin zaskarżenia dobrany po jego trybie (pkt 15).
    Bazę złożoną przed tą warstwą obsługujemy pustym wykazem, żeby starsza
    produkcja dalej wydawała karty.
    """
    try:
        wiersze = baza.execute(
            "SELECT wariant, krok, warunek, tryb, organ_id, organ_nazwa,"
            " podstawa_prawna, pewnosc, uwaga FROM sciezki_odwolawcze"
            " WHERE instytucja_id = ? ORDER BY wariant, krok", (int(ident),)
        ).fetchall()
    except sqlite3.DatabaseError:
        return []
    terminy = _terminy_wg_trybu(baza)
    warianty = {}
    for wiersz in wiersze:
        krok = dict(wiersz)
        numer = krok.pop("wariant")
        # Termin zaskarżenia dla trybu kroku — wystawiony wprost przy kroku,
        # żeby asystent nie musiał go składać z osobnego wykazu ani zgadywać.
        krok["termin_zaskarzenia"] = terminy.get(krok.get("tryb"))
        wariant = warianty.setdefault(
            numer, {"wariant": numer, "warunek": krok.get("warunek"), "kroki": []})
        wariant["kroki"].append(krok)
    return [warianty[n] for n in sorted(warianty)]


def karta(baza, ident):
    """Pełna karta: dane jednostki, komórki, osoby, właściwość, rachunki, powiązania."""
    wiersz = baza.execute("SELECT * FROM karty WHERE id = ?", (int(ident),)).fetchone()
    if wiersz is None:
        return None
    rekord = dict(wiersz)

    rekord["komorki"] = [
        dict(k)
        for k in baza.execute(
            """
            SELECT k.*, jo.nazwa AS jednostka_odwolawcza, ko.nazwa AS komorka_odwolawcza
              FROM komorki AS k
              LEFT JOIN karty AS jo ON jo.id = k.jednostka_odwolawcza_id
              LEFT JOIN komorki AS ko ON ko.id = k.komorka_odwolawcza_id
             WHERE k.instytucja_id = ? ORDER BY k.id
            """,
            (ident,),
        )
    ]
    rekord["osoby"] = [
        dict(o)
        for o in baza.execute(
            """
            SELECT funkcja, kieruje, tytul, imie, nazwisko, od_kiedy, telefon, email
              FROM osoby WHERE instytucja_id = ? ORDER BY kieruje DESC, nazwisko
            """,
            (ident,),
        )
    ]
    rekord["kierownictwo"] = [o for o in rekord["osoby"] if o["kieruje"]]

    nadrzedna = None
    if rekord.get("jednostka_nadrzedna_id"):
        nadrzedna = baza.execute(
            "SELECT id, nazwa, rodzaj, miejscowosc FROM karty WHERE id = ?",
            (rekord["jednostka_nadrzedna_id"],),
        ).fetchone()
    rekord["jednostka_nadrzedna"] = dict(nadrzedna) if nadrzedna else None

    rekord["jednostki_podlegle"] = [
        dict(p)
        for p in baza.execute(
            "SELECT id, nazwa, rodzaj, miejscowosc FROM karty WHERE jednostka_nadrzedna_id = ? ORDER BY nazwa LIMIT 200",
            (ident,),
        )
    ]
    rekord["powiazania"] = [
        dict(p)
        for p in baza.execute(
            "SELECT cel_id, rola, cel_nazwa FROM powiazania WHERE instytucja_id = ? AND rola <> 'jednostka podległa'",
            (ident,),
        )
    ]
    rekord["wlasciwosc"] = [
        dict(w)
        for w in baza.execute(
            "SELECT obszar, rodzaj_obszaru, teryt, zakres FROM wlasciwosc WHERE instytucja_id = ? ORDER BY rodzaj_obszaru, obszar",
            (ident,),
        )
    ]
    rekord["podstawy_prawne"] = podstawy_prawne(baza, ident)
    rekord["sciezka_odwolawcza"] = sciezka_odwolawcza(baza, ident)
    znak = znak_wydawcy(baza)
    # Świeżość karty, nie całej bazy: odbiorca ma widzieć, kiedy sprawdzano
    # właśnie tę jednostkę, a nie kiedy składano bazę.
    rekord["potwierdzono"] = rekord.get("potwierdzono") or znak.get("stan_na", "")
    rekord["prawa"] = znak.get("prawa", "© Danaco Holding Group")
    rekord["wydawca"] = znak.get("wydawca", "Danaco LEX")
    rekord["witryna"] = znak.get("witryna", "danaco-lex.pl")
    rekord["rachunki_wykaz"] = [
        dict(r)
        for r in baza.execute(
            "SELECT rodzaj_rachunku, numer, opis FROM rachunki WHERE instytucja_id = ? ORDER BY rodzaj_rachunku",
            (ident,),
        )
    ]
    return rekord


def odleglosc_km(szerokosc_a, dlugosc_a, szerokosc_b, dlugosc_b):
    """Odległość po ortodromie — najkrótszy łuk na kuli o promieniu Ziemi.

    Wzór haversine'a, nie płaski Pitagoras na stopniach: w Polsce stopień
    długości geograficznej to około 65 km, stopień szerokości 111 km, więc
    rachunek płaski myliłby się o kilkadziesiąt procent, i to niejednakowo
    na północy i na południu kraju. Elipsoidalnego Vincenty'ego nie ma po co
    wołać — przy tych odległościach różnica wobec kuli nie przekracza 0,3 %,
    a niepewność samej współrzędnej jest o rzędy wielkości większa.
    """
    fi_a = math.radians(float(szerokosc_a))
    fi_b = math.radians(float(szerokosc_b))
    d_fi = fi_b - fi_a
    d_lambda = math.radians(float(dlugosc_b) - float(dlugosc_a))
    skladnik = (
        math.sin(d_fi / 2) ** 2
        + math.cos(fi_a) * math.cos(fi_b) * math.sin(d_lambda / 2) ** 2
    )
    return 2 * PROMIEN_ZIEMI_KM * math.asin(min(1.0, math.sqrt(skladnik)))


def _sprawdz_polozenie(szerokosc, dlugosc):
    """Sprawdza parę współrzędnych i zwraca ją jako liczby albo zgłasza błąd."""
    try:
        szerokosc, dlugosc = float(szerokosc), float(dlugosc)
    except (TypeError, ValueError):
        raise ValueError("szerokość i długość muszą być liczbami") from None
    if not -90.0 <= szerokosc <= 90.0:
        raise ValueError("szerokość poza zakresem od -90 do 90")
    if not -180.0 <= dlugosc <= 180.0:
        raise ValueError("długość poza zakresem od -180 do 180")
    return szerokosc, dlugosc


def _z_odlegloscia(wiersz, polozenia, szerokosc, dlugosc):
    """Dokłada do wiersza odległość i dokładność współrzędnej karty.

    Odległość bez oznaczenia dokładności byłaby liczbą udającą pewność, której
    nie ma: karta umiejscowiona na poziomie miejscowości leży gdzieś w jej
    obrębie, a nie pod wskazanym adresem.
    """
    wpis = polozenia.get(wiersz["id"])
    if not wpis:
        wiersz["odleglosc_km"] = None
        return wiersz
    wiersz["odleglosc_km"] = round(odleglosc_km(szerokosc, dlugosc, wpis[0], wpis[1]), 3)
    wiersz.setdefault("szerokosc", wpis[0])
    wiersz.setdefault("dlugosc", wpis[1])
    wiersz.setdefault("dokladnosc_polozenia", wpis[2])
    return wiersz


def _porzadek_odleglosci(polozenia, szerokosc, dlugosc):
    """Klucz porządkowania: karty bez współrzędnej idą na koniec, nie na początek."""
    def klucz_wiersza(ident):
        wpis = polozenia.get(ident)
        if not wpis:
            return (1, 0.0)
        return (0, odleglosc_km(szerokosc, dlugosc, wpis[0], wpis[1]))
    return klucz_wiersza


def najblizsze(baza, szerokosc, dlugosc, rodzaj=None, ile=10):
    """Karty najbliższe wskazanemu punktowi, od najbliższej.

    Dla ZUS-u, KRUS-u, ARiMR-u, urzędów pracy i placówek Policji właściwość
    bywa faktyczna, nie prawna: przepis nie przypisuje obywatela do placówki,
    więc odpowiedzią właściwą jest „najbliższa". Tam, gdzie właściwość wynika
    z rozporządzenia — sądy, prokuratury, urzędy skarbowe — odległość jest
    wskazówką, nie rozstrzygnięciem, i tak trzeba ją czytać.

    `rodzaj` zawęża do jednego rodzaju albo do ich zbioru; pominięty obejmuje
    wszystko. Wynik niesie `odleglosc_km` i `dokladnosc_polozenia` każdej karty.
    Karta bez współrzędnej nie trafia do wyniku — nie ma czego liczyć.
    """
    szerokosc, dlugosc = _sprawdz_polozenie(szerokosc, dlugosc)
    ile = max(1, min(int(ile or 10), MAKS_NAJBLIZSZYCH))
    if not baza.ma_polozenie():
        raise ValueError("baza nie niesie współrzędnych — potrzebny bieg geokodowania")

    rodzaje = [rodzaj] if isinstance(rodzaj, str) else list(rodzaj or ())
    rodzaje = [r for r in rodzaje if r]
    warunek, parametry = "", []
    if rodzaje:
        warunek = " AND rodzaj IN (%s)" % ",".join("?" * len(rodzaje))
        parametry = list(rodzaje)

    # Odsiew prostokątem po indeksie, zanim policzymy ortodromę. Rachunek dla
    # wszystkich 24 tysięcy kart przy każdym żądaniu byłby stratą; prostokąt
    # celowo jest szerszy od promienia, więc nie odcina nikogo przedwcześnie.
    zebrane = []
    for promien in PROMIENIE_SZUKANIA_KM:
        margines_szerokosci = promien / 111.0
        stopien_dlugosci = 111.0 * max(0.2, math.cos(math.radians(szerokosc)))
        margines_dlugosci = promien / stopien_dlugosci
        wiersze = baza.execute(
            "SELECT id, szerokosc, dlugosc FROM karty"
            " WHERE szerokosc BETWEEN ? AND ? AND dlugosc BETWEEN ? AND ?" + warunek,
            [szerokosc - margines_szerokosci, szerokosc + margines_szerokosci,
             dlugosc - margines_dlugosci, dlugosc + margines_dlugosci] + parametry,
        )
        zebrane = []
        for w in wiersze:
            odleglosc = odleglosc_km(szerokosc, dlugosc, w[1], w[2])
            if odleglosc <= promien:
                zebrane.append((odleglosc, w[0]))
        if len(zebrane) >= ile or promien == PROMIENIE_SZUKANIA_KM[-1]:
            break

    zebrane.sort()
    identyfikatory = [ident for _, ident in zebrane[:ile]]
    if not identyfikatory:
        return []
    pelne = _wiersze_pelne(baza, identyfikatory)
    odleglosci = dict((ident, odl) for odl, ident in zebrane)
    wynik = []
    for ident in identyfikatory:
        if ident not in pelne:
            continue
        wiersz = pelne[ident]
        wiersz["odleglosc_km"] = round(odleglosci[ident], 3)
        wynik.append(wiersz)
    return wynik


def polozenie_gminy(baza, teryt):
    """Punkt odniesienia dla gminy: siedziba jej urzędu, nie środek obszaru.

    Środka geometrycznego gminy w bazie nie ma i nie ma go skąd wziąć uczciwie
    — granic nie trzymamy. Siedziba urzędu gminy jest punktem prawdziwym,
    wziętym z tej samej warstwy geokodowania co reszta, a dla pytania „jaki
    urząd mam najbliżej" zwykle lepszym niż środek obszaru: obywatel i tak
    zaczyna drogę od swojej miejscowości, a ta zwykle leży bliżej siedziby.

    Przyjmuje kod gminy siedmioznakowy (TERC z cyfrą rodzaju) albo
    sześcioznakowy. Zwraca `None`, gdy gminy nie ma albo urząd nie ma
    współrzędnej — zgadywanie środka byłoby wymyślaniem danych.
    """
    kod = "".join(z for z in str(teryt or "") if z.isdigit())
    if len(kod) not in (6, 7):
        raise ValueError("TERYT gminy ma sześć albo siedem cyfr")
    if not baza.ma_polozenie():
        raise ValueError("baza nie niesie współrzędnych — potrzebny bieg geokodowania")
    obecne = {w[1] for w in baza.execute("PRAGMA table_info(karty)")}
    if "teryt_jednostki" not in obecne:
        return None
    wiersz = baza.execute(
        "SELECT id, nazwa, szerokosc, dlugosc, dokladnosc_polozenia, miejscowosc"
        "  FROM karty"
        " WHERE substr(teryt_jednostki, 1, ?) = ? AND szerokosc IS NOT NULL"
        "   AND rodzaj IN ('Urzędy gmin', 'Urzędy miast na prawach powiatu')"
        " ORDER BY length(teryt_jednostki), id LIMIT 1",
        (len(kod), kod),
    ).fetchone()
    if wiersz is None:
        return None
    return {
        "teryt": kod,
        "karta_id": wiersz[0],
        "nazwa": wiersz[1],
        "szerokosc": wiersz[2],
        "dlugosc": wiersz[3],
        "dokladnosc_polozenia": wiersz[4],
        "miejscowosc": wiersz[5],
    }


def katalog(baza):
    return [dict(w) for w in baza.execute("SELECT * FROM katalog ORDER BY kolejnosc")]


def stan(baza):
    liczby = {
        "karty": baza.liczba_kart(),
        "komorki": baza.execute("SELECT COUNT(*) FROM komorki").fetchone()[0],
        "powiazania": baza.execute("SELECT COUNT(*) FROM powiazania").fetchone()[0],
        "rodzaje": baza.execute("SELECT COUNT(*) FROM katalog").fetchone()[0],
        "wpisy_indeksu": baza.execute("SELECT COUNT(*) FROM slowa").fetchone()[0],
        "miejscowosci": baza.execute("SELECT COUNT(DISTINCT miejscowosc_norm) FROM karty").fetchone()[0],
        "osoby": baza.execute("SELECT COUNT(*) FROM osoby").fetchone()[0],
        "kierownictwo": baza.execute("SELECT COUNT(*) FROM osoby WHERE kieruje = 1").fetchone()[0],
        "obszary_wlasciwosci": baza.execute("SELECT COUNT(*) FROM wlasciwosc").fetchone()[0],
        "dlugosc_klucza_indeksu": baza.dlugosc_klucza(),
    }
    # Pokrycie podawane wprost. Warstwy prawne obejmują część zasobu, a nie
    # całość, i odbiorca ma to wiedzieć od razu, a nie odkryć na karcie, która
    # ich nie ma. Milczenie o pokryciu sprawia wrażenie kompletności, którego
    # ta baza nie ma prawa robić.
    wszystkie = liczby["karty"] or 1
    liczby["pokrycie"] = {}
    for nazwa, zapytanie in (
        ("sciezka_odwolawcza",
         "SELECT COUNT(DISTINCT instytucja_id) FROM sciezki_odwolawcze"),
        ("podstawa_prawna",
         "SELECT COUNT(DISTINCT instytucja_id) FROM podstawy_prawne"),
        ("wlasciwosc_miejscowa",
         "SELECT COUNT(DISTINCT instytucja_id) FROM wlasciwosc"),
        ("polozenie", "SELECT COUNT(*) FROM karty WHERE szerokosc IS NOT NULL"),
        ("edoreczenia", "SELECT COUNT(*) FROM karty WHERE IFNULL(TRIM(edoreczenia),'') <> ''"),
        ("nip", "SELECT COUNT(*) FROM karty WHERE IFNULL(TRIM(nip),'') <> ''"),
        ("jednostka_nadrzedna",
         "SELECT COUNT(*) FROM karty WHERE jednostka_nadrzedna_id IS NOT NULL"),
    ):
        try:
            ile = baza.execute(zapytanie).fetchone()[0]
        except sqlite3.DatabaseError:
            continue
        liczby["pokrycie"][nazwa] = {
            "kart": ile, "udzial_procent": round(100.0 * ile / wszystkie, 1)}

    liczby["grupy"] = [
        {"grupa": w[0], "liczba": w[1]}
        for w in baza.execute("SELECT grupa, COUNT(*) FROM karty GROUP BY 1 ORDER BY 2 DESC")
    ]
    return liczby
