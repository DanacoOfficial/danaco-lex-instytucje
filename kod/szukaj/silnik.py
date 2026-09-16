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
    "grupa",
    "rodzaj",
    "miejscowosc",
    "miejscowosc_norm",
    "wojewodztwo",
    "powiat",
    "ulica",
)

MAKS_LIMIT = 200
MAKS_OFFSET = 10000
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
WAGA_FTS = 12.0
GLEBOKOSC_FTS = 300

WAGI_POL_DOKLADNYCH = {"nazwa_norm": 9.0, "miejscowosc_norm": 7.0, "rodzaj": 5.0, "ulica": 4.0}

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
    ("ratusz", "urzad miasta"),
    ("ratusz", "urzad miejski"),
    ("magistrat", "urzad miasta"),
    ("sady", "sad"),
)

_zamek = threading.Lock()


class Wynik(list):
    """Odczytane wiersze udające kursor — `fetchone` i `fetchall` jak w sqlite3."""

    def fetchone(self):
        return self[0] if self else None

    def fetchall(self):
        return list(self)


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
    SUFIT_POLACZEN = 8

    def __init__(self, sciezka):
        self.sciezka = sciezka
        self._wolne = queue.LifoQueue()
        self._rygiel = threading.Lock()
        self._otwartych = 0
        self._skroty = None
        self._galezie = None
        self._karty = None
        self._liczba_kart = None
        self._dlugosc_klucza = None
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
                    slownik.setdefault(bez_znakow(skrot), []).append(slowa(rozwiniecie))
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


def _oceny_zapytania(baza, zapytanie):
    """Zwraca słownik karta → ocena wstępna albo None, gdy zapytanie puste."""
    czlony_tekstu = [s for s in slowa(zapytanie) if len(s) >= 2]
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
    if trafione_w_nazwie == len(czlony):
        punkty += PREMIA_KOMPLET_W_NAZWIE
    if nazwa_norm.startswith(czlony[0]):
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


def _fasety_z_wierszy(wiersze):
    fasety = {}
    for pole, nazwa in FASETY:
        licznik = {}
        for wiersz in wiersze:
            wartosc = wiersz[pole]
            if wartosc:
                licznik[wartosc] = licznik.get(wartosc, 0) + 1
        fasety[nazwa] = [
            {"wartosc": w, "liczba": n}
            for w, n in sorted(licznik.items(), key=lambda p: (-p[1], p[0]))[:20]
        ]
    return fasety


def _przegladaj(baza, filtry, limit, offset):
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
    wiersze = baza.execute(
        "SELECT %s FROM karty%s ORDER BY rodzaj, nazwa LIMIT ? OFFSET ?"
        % (", ".join(KOLUMNY_SKROTU), gdzie),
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


def szukaj(baza, zapytanie, limit=25, offset=0, **filtry):
    """Zwraca (liczba_wszystkich, wiersze, fasety) dla zapytania słownego.

    Filtry: tree, grupa, podgrupa, rodzaj, wojewodztwo, powiat, miejscowosc.
    Nieznana nazwa filtru kończy się `ValueError` — parametr nie może ginąć
    po cichu, jak działo się z `wojewodztwo`.
    """
    limit = max(1, min(int(limit or 25), MAKS_LIMIT))
    offset = max(0, min(int(offset or 0), MAKS_OFFSET))

    czynne = {}
    for nazwa, wartosc in filtry.items():
        if nazwa not in FILTRY:
            raise ValueError("nieznany parametr filtru: %s" % nazwa)
        if wartosc in (None, ""):
            continue
        czynne[nazwa] = bez_znakow(wartosc) if nazwa in FILTRY_UPROSZCZONE else wartosc

    fraza = _fraza_w_cudzyslowie(zapytanie)
    if fraza:
        oceny, czlony = _oceny_frazy(baza, fraza)
    else:
        oceny, czlony = _oceny_zapytania(baza, zapytanie)
    if oceny is None:
        # Zapytanie niepuste, z którego nie da się złożyć członu (`.`, `a`, `-`)
        # to nadal zapytanie: oddajemy pustkę. Zejście do przeglądania wydawało
        # w takim razie cały wykaz i omijało regułę odmowy usługi.
        if (zapytanie or "").strip():
            return 0, [], {"grupy": [], "rodzaje": [], "miejscowosci": []}
        return _przegladaj(baza, czynne, limit, offset)
    if not oceny:
        return 0, [], {"grupy": [], "rodzaje": [], "miejscowosci": []}

    wiersze = _wiersze_doboru(baza, oceny)
    galezie = baza.galezie_dodatkowe() if "tree" in czynne else None
    pasujace = [
        wiersze[i] for i in oceny
        if i in wiersze and _spelnia(wiersze[i], czynne, galezie)
    ]
    if not pasujace:
        return 0, [], {"grupy": [], "rodzaje": [], "miejscowosci": []}

    pasujace.sort(key=lambda w: -oceny[w["id"]])
    oczekiwana_nazwa = " ".join(czlony)
    koncowe = dict(oceny)
    for wiersz in pasujace[:SUFIT_DOKLADNYCH]:
        koncowe[wiersz["id"]] += _premie_dokladne(wiersz, czlony, oczekiwana_nazwa)

    pasujace.sort(key=lambda w: (-koncowe[w["id"]], len(w["nazwa"] or ""), w["nazwa"] or ""))
    widoczne = pasujace[offset : offset + limit]
    identyfikatory = [w["id"] for w in widoczne]
    pelne = _wiersze_pelne(baza, identyfikatory)
    return len(pasujace), [pelne[i] for i in identyfikatory if i in pelne], _fasety_z_wierszy(pasujace)


def _wiersze_pelne(baza, identyfikatory):
    if not identyfikatory:
        return {}
    znaki = ",".join("?" * len(identyfikatory))
    return {
        w["id"]: dict(w)
        for w in baza.execute(
            "SELECT %s FROM karty WHERE id IN (%s)" % (", ".join(KOLUMNY_SKROTU), znaki),
            list(identyfikatory),
        )
    }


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

    kandydaci = [
        w[0]
        for w in baza.execute(
            "SELECT DISTINCT instytucja_id FROM slowa_pelne WHERE slowo >= ? AND slowo < ? LIMIT ?",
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
    znak = znak_wydawcy(baza)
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
    liczby["grupy"] = [
        {"grupa": w[0], "liczba": w[1]}
        for w in baza.execute("SELECT grupa, COUNT(*) FROM karty GROUP BY 1 ORDER BY 2 DESC")
    ]
    return liczby
