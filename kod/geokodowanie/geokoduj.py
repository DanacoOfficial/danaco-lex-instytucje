# -*- coding: utf-8 -*-
"""Geokodowanie kart po adresie — punkty adresowe PRG przez usługę GUGiK-a.

Źródło współrzędnych: Państwowy Rejestr Granic i Powierzchni Jednostek
Podziałów Terytorialnych Kraju (GUGiK). Nie pobieramy całego zbioru punktów
adresowych — sięgamy po nie usługą uniwersalnej geokodacji GUGiK-a, która stoi
nad tym samym rejestrem i oddaje pojedynczy punkt wraz z identyfikatorem SIMC
miejscowości i identyfikatorem ULIC ulicy. Zbiór w całości to kilkanaście
gigabajtów GML-a na 6,5 mln punktów, z czego potrzebujemy 24 tysięcy.

Drabina dokładności — schodzimy nią tylko w dół, nigdy nie zgadujemy w górę:

    punkt adresowy   trafiony numer domu przy właściwej ulicy
    ulica            trafiona ulica, numeru domu w rejestrze nie ma
    miejscowosc      trafiona wyłącznie miejscowość
    nieustalona      karta bez adresu albo adres nierozpoznany

Współrzędna na poziomie miejscowości odsuwa punkt od faktycznej siedziby
nawet o kilka kilometrów — w dużym mieście o kilkanaście. Dlatego oznaczenie
dokładności jedzie razem ze współrzędną do każdej odpowiedzi usługi: kto
liczy „najbliższy urząd", ma widzieć, na czym ta odległość stoi.

Karta bez miejscowości zostaje bez współrzędnej. Środek gminy podany jako
siedziba urzędu byłby danymi wymyślonymi, a te są gorsze niż puste pole.

Odpowiedzi usługi zapisujemy do pamięci podręcznej w `robocza/zrodla/`, więc
powtórny bieg — po przebudowie bazy — nie dotyka sieci.

Wywołanie:
    python3 kod/geokodowanie/geokoduj.py --baza .danaco/robocze/geo.db
    python3 kod/geokodowanie/geokoduj.py --baza ... --tylko-z-pamieci
"""

import argparse
import json
import os
import queue
import re
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KORZEN, "kod", "szukaj"))
from normalizacja import bez_znakow  # noqa: E402
from silnik import odleglosc_km  # noqa: E402

USLUGA = os.environ.get("DANACO_GEOKODER", "https://services.gugik.gov.pl/uug/")
ZRODLO = "PRG — punkty adresowe (GUGiK, usługa uniwersalnej geokodacji)"
PAMIEC = os.path.join(KORZEN, "robocza", "zrodla", "2026-09-17-geokodowanie", "odpowiedzi.jsonl")
WYNIKI = os.path.join(KORZEN, "robocza", "zrodla", "2026-09-17-geokodowanie", "polozenia.csv")

KOLUMNY = (
    ("szerokosc", "REAL"),
    ("dlugosc", "REAL"),
    ("dokladnosc_polozenia", "TEXT"),
    ("zrodlo_polozenia", "TEXT"),
)

PUNKT = "punkt adresowy"
ULICA = "ulica"
MIEJSCOWOSC = "miejscowosc"
NIEUSTALONA = "nieustalona"

# Przedrostki rodzaju ulicy. W rejestrze stoją rozwinięte („ulica Szamocka",
# „aleja Jana Pawła II"), w naszych kartach bywają skrócone albo żadne.
PRZEDROSTKI = {
    "ul", "ulica", "al", "aleja", "aleje", "pl", "plac", "os", "osiedle",
    "rondo", "skwer", "bulwar", "park", "droga", "szosa", "wybrzeze",
}
# Skróty tytułów i godności. Rejestr rozwija je w całości, karta prawie nigdy.
SKROTY_TYTULOW = {
    "gen", "generala", "plk", "pulkownika", "mjr", "majora", "kpt", "kapitana",
    "ks", "ksiedza", "sw", "swietego", "swietej", "prof", "profesora",
    "dr", "doktora", "marsz", "marszalka", "kard", "kardynala", "bp", "biskupa",
    "hm", "harcmistrza", "im", "imienia", "papieza", "krola", "ksiecia",
}
NAJKROTSZY_CZLON = 4

# Kropki i cudzysłowy w nazwie ulicy („Jana Pawła II", „Fieldorfa »Nila«")
# rozjeżdżają porównanie, a przecinek rozkłada zapytanie usługi.
ROZBIERZ = re.compile(r"[^0-9a-z]+")
NUMER_NA_KONCU = re.compile(
    r"\s(\d+\s?[a-zA-Z]?(?:\s*[/\-]\s*\d+\s?[a-zA-Z]?)*)\s*$"
)
# Zapis odwrócony: „Piłsudskiego Józefa, aleja 66". Rodzaj ulicy stoi po
# przecinku, a numer domu za nim — bez tej reguły przecinek ucinałby numer.
ODWROCONY = re.compile(
    r"^(?P<nazwa>[^,]+),\s*(?:ulica|aleja|aleje|osiedle|plac|rondo|ul|al|os|pl)\.?(?=\s|$)"
    r"\s*(?P<reszta>.*)$",
    re.IGNORECASE,
)
DOPISKI = re.compile(
    r"\s*(?:lok\.?|lokal|m\.|mieszk\.?|pok\.?|piętro|p\.|bud\.?|wejście)\s*[\w/.-]*\s*$",
    re.IGNORECASE,
)
NAWIAS = re.compile(r"\([^)]*\)")

# Rozrzut, powyżej którego kilka jednakowo dobrych trafień przestaje być jednym
# miejscem. Dwa punkty adresowe pod tym samym numerem w jednej miejscowości
# dzieli najwyżej kilkaset metrów; kilometry znaczą, że to dwa różne adresy
# i nie wiemy który — wtedy schodzimy poziom niżej zamiast zgadywać.
ROZRZUT_KM = 2.0

# Punkty rozstrzygania sporu o miejscowość. Nazw miejscowości Polska powtarza
# tysiące — samo „Warszawa" opisuje dziesięć miejsc, z czego jedno jest
# stolicą, a dwa przysiółkami pod Wolbromiem.
PUNKTY_SIMC = 8
PUNKTY_WOJEWODZTWA = 4
PUNKTY_KODU = 3
PUNKTY_POWIATU = 2
PUNKTY_SIEDZIBY_GMINY = 1


def czlony(nazwa):
    """Znaczące człony nazwy ulicy: bez przedrostka rodzaju, bez tytułów."""
    wynik = []
    for czlon in ROZBIERZ.split(bez_znakow(nazwa or "")):
        if not czlon or czlon in PRZEDROSTKI or czlon in SKROTY_TYTULOW:
            continue
        wynik.append(czlon)
    return wynik


def ulica_zgodna(nasza, rejestrowa):
    """Czy nazwa z rejestru to ta sama ulica, co nasza.

    Jedna nazwa bywa dłuższa od drugiej i raz dłuższa jest nasza („Braci
    Śniadeckich" wobec rejestrowego „Śniadeckich"), raz rejestrowa („aleja
    Marszałka Józefa Piłsudskiego" wobec naszej „Aleja Piłsudskiego").
    Wymagamy więc, by jeden zbiór członów zawierał się w drugim — w którąkolwiek
    stronę. Samo „większość członów się zgadza" byłoby za słabe: pod „Wojska
    Polskiego" weszłaby „Polskiego Czerwonego Krzyża". Za słaba jest też miara
    podobieństwa usługi, która pod „Aleja Piłsudskiego" wydaje „Aleja Bzów".
    """
    nasze = czlony(nasza)
    ich = czlony(rejestrowa)
    if not nasze or not ich:
        return False
    nasze_znaczace = {c for c in nasze if len(c) >= NAJKROTSZY_CZLON}
    ich_znaczace = {c for c in ich if len(c) >= NAJKROTSZY_CZLON}
    if not nasze_znaczace or not ich_znaczace:
        # Nazwa z samych krótkich członów („Rynek", „3 Maja") — musi zgadzać
        # się cała, bo nie ma czego z czego wyłuskać.
        return set(nasze) == set(ich)
    return nasze_znaczace <= ich_znaczace or ich_znaczace <= nasze_znaczace


def rozloz_adres(ulica):
    """Rozkłada pole `ulica` na nazwę i numer domu.

    Pole niesie jedno i drugie razem („Szamocka 3,5", „Rynek 40 lok. 221"),
    a usługa adresowa przyjmuje numer pojedynczy i bez przecinków.
    Zwraca (nazwa, numer_pelny, numer_glowny).
    """
    tekst = (ulica or "").strip()
    if not tekst:
        return "", "", ""
    tekst = NAWIAS.sub(" ", tekst)
    tekst = DOPISKI.sub("", tekst).strip()
    odwrocony = ODWROCONY.match(tekst)
    if odwrocony:
        tekst = "%s %s" % (odwrocony.group("nazwa").strip(), odwrocony.group("reszta").strip())
    # „Szamocka 3,5" to dwa numery jednej siedziby — bierzemy pierwszy.
    tekst = tekst.split(",")[0].strip()
    # Po odcięciu dopisku zostaje ogon rozdzielacza („Schroegera 82/").
    tekst = tekst.rstrip("/-. ").strip()
    dopasowanie = NUMER_NA_KONCU.search(tekst)
    if not dopasowanie:
        return tekst, "", ""
    numer = re.sub(r"\s+", "", dopasowanie.group(1))
    nazwa = tekst[: dopasowanie.start()].strip()
    glowny = re.split(r"[/\-]", numer)[0]
    return nazwa, numer, glowny


def pytania(karta):
    """Kolejne zapytania do usługi, od najdokładniejszego.

    Zwraca listę par (poziom, adres). Wyczerpanie listy bez trafienia znaczy
    „nieustalona" — nie schodzimy niżej niż miejscowość.
    """
    miejscowosc = (karta.get("miejscowosc") or "").strip()
    if not miejscowosc:
        return []
    nazwa, numer, glowny = rozloz_adres(karta.get("ulica"))
    kolejka = []
    if numer:
        if nazwa and bez_znakow(nazwa) != bez_znakow(miejscowosc):
            kolejka.append((PUNKT, "%s, %s %s" % (miejscowosc, nazwa, numer)))
            if glowny != numer:
                kolejka.append((PUNKT, "%s, %s %s" % (miejscowosc, nazwa, glowny)))
        else:
            # Wieś bez ulic: numer porządkowy stoi przy nazwie miejscowości.
            kolejka.append((PUNKT, "%s %s" % (miejscowosc, numer)))
            if glowny != numer:
                kolejka.append((PUNKT, "%s %s" % (miejscowosc, glowny)))
    if nazwa and bez_znakow(nazwa) != bez_znakow(miejscowosc):
        kolejka.append((ULICA, "%s, %s" % (miejscowosc, nazwa)))
    kolejka.append((MIEJSCOWOSC, miejscowosc))
    return kolejka


def _liczba(wartosc):
    try:
        return float(wartosc)
    except (TypeError, ValueError):
        return None


def _jednostka(wynik):
    """Przynależność terytorialna wyniku: (województwo, powiat, gmina).

    Odpowiedź adresowa podaje ją jednym napisem `{Polska,mazowieckie,...}`,
    odpowiedź miejscowościowa osobnymi polami. Sprowadzamy do jednej postaci.
    """
    czesci = re.sub(r"[{}]", "", wynik.get("jednostka") or "").split(",")
    czesci = [c.strip() for c in czesci]
    if len(czesci) >= 4:
        return czesci[1], czesci[2], czesci[3]
    return (wynik.get("voivodeship") or "", wynik.get("county") or "",
            wynik.get("commune") or "")


def _punkty_zgodnosci(wynik, karta, kod):
    """Ile znanych nam cech karty potwierdza ten wynik."""
    wojewodztwo, powiat, gmina = _jednostka(wynik)
    miasto = bez_znakow(wynik.get("city") or "")
    punkty = 0
    if (karta.get("teryt_miejscowosci") or "").strip() == (wynik.get("simc") or "").strip():
        punkty += PUNKTY_SIMC
    if karta.get("wojewodztwo") and bez_znakow(karta["wojewodztwo"]) == bez_znakow(wojewodztwo):
        punkty += PUNKTY_WOJEWODZTWA
    if kod and re.sub(r"\D", "", wynik.get("code") or "") == kod:
        punkty += PUNKTY_KODU
    if karta.get("powiat") and bez_znakow(karta["powiat"]) == bez_znakow(powiat):
        punkty += PUNKTY_POWIATU
    if miasto and miasto == bez_znakow(gmina):
        # Miejscowość będąca siedzibą gminy: urząd stoi w niej częściej niż
        # w przysiółku o tej samej nazwie. Znak słaby, więc waży najmniej.
        punkty += PUNKTY_SIEDZIBY_GMINY
    return punkty


def wybierz(odpowiedz, poziom, karta, nazwa_ulicy):
    """Wybiera wynik usługi zgodny z kartą albo nic.

    Zgodność sprawdzamy sami, nie ufając mierze podobieństwa usługi: ona
    oddaje „najbliższe co do liter" — pod „Aleja Piłsudskiego" potrafi wydać
    „Aleja Bzów" — a my potrzebujemy „to samo".

    Gdy po odsiewie zostaje kilka jednakowo dobrych trafień oddalonych od
    siebie o kilometry, nie wybieramy żadnego. Losowanie spośród dziesięciu
    miejscowości o nazwie „Warszawa" dałoby współrzędną wyglądającą na pewną
    i fałszywą — schodzimy wtedy poziom niżej albo zostawiamy pustkę.
    """
    if not isinstance(odpowiedz, dict):
        return None
    wyniki = odpowiedz.get("results") or {}
    if not wyniki:
        return None
    oczekiwany = {PUNKT: "address", ULICA: "street", MIEJSCOWOSC: "city"}[poziom]
    if odpowiedz.get("type") != oczekiwany:
        return None

    simc = (karta.get("teryt_miejscowosci") or "").strip()
    kod = re.sub(r"\D", "", karta.get("kod_pocztowy") or "")
    _, numer, glowny = rozloz_adres(karta.get("ulica"))

    dobre = []
    for wynik in wyniki.values():
        if not isinstance(wynik, dict):
            continue
        if simc and (wynik.get("simc") or "").strip() and wynik["simc"].strip() != simc:
            # SIMC rozstrzyga spór o miejscowość ostatecznie: „Nowa Wieś"
            # jest w Polsce kilkaset razy, jej identyfikator raz.
            continue
        if bez_znakow(wynik.get("city") or "") != bez_znakow(karta.get("miejscowosc")):
            continue
        if karta.get("wojewodztwo"):
            nasze = bez_znakow(karta["wojewodztwo"])
            ich = bez_znakow(_jednostka(wynik)[0])
            if ich and nasze != ich:
                continue
        if poziom in (PUNKT, ULICA) and not ulica_zgodna(nazwa_ulicy, wynik.get("street")):
            continue
        if poziom == PUNKT:
            ich_numer = re.sub(r"\s+", "", (wynik.get("number") or "")).lower()
            if ich_numer not in (numer.lower(), glowny.lower()):
                continue
        szerokosc, dlugosc = _liczba(wynik.get("y")), _liczba(wynik.get("x"))
        if szerokosc is None or dlugosc is None:
            continue
        if not (49.0 <= szerokosc <= 55.0 and 14.0 <= dlugosc <= 24.2):
            # Poza prostokątem obejmującym Polskę — odpowiedź w innym układzie
            # współrzędnych albo pomyłka usługi; jedno i drugie do odrzucenia.
            continue
        dobre.append((_punkty_zgodnosci(wynik, karta, kod), szerokosc, dlugosc))
    if not dobre:
        return None

    najlepsze = max(p for p, _, _ in dobre)
    grono = [(s, d) for p, s, d in dobre if p == najlepsze]
    for szerokosc, dlugosc in grono[1:]:
        if odleglosc_km(grono[0][0], grono[0][1], szerokosc, dlugosc) > ROZRZUT_KM:
            return None
    return {"szerokosc": grono[0][0], "dlugosc": grono[0][1], "dokladnosc": poziom}


class Pamiec:
    """Odpowiedzi usługi zapisane na dysku — bieg powtórny nie rusza sieci."""

    def __init__(self, sciezka):
        self.sciezka = sciezka
        self.wpisy = {}
        self._rygiel = threading.Lock()
        if sciezka and os.path.exists(sciezka):
            with open(sciezka, encoding="utf-8") as plik:
                for wiersz in plik:
                    wiersz = wiersz.strip()
                    if not wiersz:
                        continue
                    try:
                        wpis = json.loads(wiersz)
                    except ValueError:
                        continue
                    self.wpisy[wpis["adres"]] = wpis["odpowiedz"]

    def __contains__(self, adres):
        return adres in self.wpisy

    def get(self, adres):
        return self.wpisy.get(adres)

    def dopisz(self, adres, odpowiedz):
        with self._rygiel:
            self.wpisy[adres] = odpowiedz
            if not self.sciezka:
                return
            os.makedirs(os.path.dirname(self.sciezka), exist_ok=True)
            with open(self.sciezka, "a", encoding="utf-8") as plik:
                plik.write(json.dumps(
                    {"adres": adres, "odpowiedz": odpowiedz}, ensure_ascii=False) + "\n")


def pobierz_z_uslugi(adres, prob=3, odstep=1.0):
    """Jedno pytanie do usługi GUGiK-a, z ponowieniem przy błędzie przejściowym."""
    zapytanie = urllib.parse.urlencode(
        {"request": "GetAddress", "address": adres, "srid": "4326"})
    for proba in range(prob):
        try:
            with urllib.request.urlopen(USLUGA + "?" + zapytanie, timeout=30) as strumien:
                return json.loads(strumien.read().decode("utf-8"))
        except (urllib.error.URLError, ValueError, OSError):
            if proba == prob - 1:
                return None
            time.sleep(odstep * (proba + 1))
    return None


class Geokoder:
    """Drabina zapytań nad wstrzykiwanym pobieraniem — w testach bez sieci."""

    def __init__(self, pobierz=pobierz_z_uslugi, pamiec=None):
        self.pobierz = pobierz
        self.pamiec = pamiec if pamiec is not None else Pamiec(None)
        self.tylko_z_pamieci = False

    def _odpowiedz(self, adres):
        if adres in self.pamiec:
            return self.pamiec.get(adres)
        if self.tylko_z_pamieci:
            return None
        odpowiedz = self.pobierz(adres)
        self.pamiec.dopisz(adres, odpowiedz)
        return odpowiedz

    def umiejscow(self, karta):
        """Współrzędne karty wraz z oznaczeniem dokładności; nigdy zgadywane."""
        nazwa_ulicy = rozloz_adres(karta.get("ulica"))[0]
        for poziom, adres in pytania(karta):
            trafienie = wybierz(self._odpowiedz(adres), poziom, karta, nazwa_ulicy)
            if trafienie:
                trafienie["zrodlo"] = ZRODLO
                return trafienie
        return {"szerokosc": None, "dlugosc": None,
                "dokladnosc": NIEUSTALONA, "zrodlo": ""}


def dopisz_kolumny(baza):
    """Dokłada kolumny położenia bazie zbudowanej przed tą zmianą."""
    obecne = {w[1] for w in baza.execute("PRAGMA table_info(karty)")}
    for nazwa, typ in KOLUMNY:
        if nazwa not in obecne:
            baza.execute("ALTER TABLE karty ADD COLUMN %s %s" % (nazwa, typ))
    baza.execute(
        "CREATE INDEX IF NOT EXISTS i_inst_polozenie ON karty(szerokosc, dlugosc)")


def karty_do_umiejscowienia(baza, ponow=False):
    warunek = "" if ponow else " WHERE dokladnosc_polozenia IS NULL"
    return [dict(w) for w in baza.execute(
        "SELECT id, ulica, kod_pocztowy, miejscowosc, wojewodztwo, teryt_miejscowosci"
        " FROM karty%s ORDER BY id" % warunek)]


def przebiegnij(baza, geokoder, karty, watki=4, na_bieżąco=None):
    """Umiejscawia karty równolegle i zapisuje wynik; zwraca licznik poziomów."""
    zadania = queue.Queue()
    for karta in karty:
        zadania.put(karta)
    wyniki = []
    rygiel = threading.Lock()

    def pracuj():
        while True:
            try:
                karta = zadania.get_nowait()
            except queue.Empty:
                return
            trafienie = geokoder.umiejscow(karta)
            with rygiel:
                wyniki.append((karta["id"], trafienie))
                if na_bieżąco and len(wyniki) % 500 == 0:
                    na_bieżąco(len(wyniki))

    robotnicy = [threading.Thread(target=pracuj, daemon=True) for _ in range(max(1, watki))]
    for robotnik in robotnicy:
        robotnik.start()
    for robotnik in robotnicy:
        robotnik.join()

    licznik = {PUNKT: 0, ULICA: 0, MIEJSCOWOSC: 0, NIEUSTALONA: 0}
    for karta_id, trafienie in wyniki:
        licznik[trafienie["dokladnosc"]] = licznik.get(trafienie["dokladnosc"], 0) + 1
        baza.execute(
            "UPDATE karty SET szerokosc = ?, dlugosc = ?, dokladnosc_polozenia = ?,"
            " zrodlo_polozenia = ? WHERE id = ?",
            (trafienie["szerokosc"], trafienie["dlugosc"],
             trafienie["dokladnosc"], trafienie["zrodlo"], karta_id),
        )
    baza.commit()
    return licznik


def zapisz_wyniki(baza, sciezka):
    """Wykaz współrzędnych obok bazy — żeby przebudowa nie zaczynała od zera."""
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    with open(sciezka, "w", encoding="utf-8") as plik:
        plik.write("id;nazwa;szerokosc;dlugosc;dokladnosc\n")
        for wiersz in baza.execute(
            "SELECT id, nazwa, szerokosc, dlugosc, dokladnosc_polozenia FROM karty"
            " WHERE dokladnosc_polozenia IS NOT NULL ORDER BY id"
        ):
            plik.write("%s;%s;%s;%s;%s\n" % (
                wiersz[0], (wiersz[1] or "").replace(";", ","),
                "" if wiersz[2] is None else "%.7f" % wiersz[2],
                "" if wiersz[3] is None else "%.7f" % wiersz[3],
                wiersz[4]))


def wczytaj_wyniki(baza, sciezka):
    """Nanosi współrzędne z wykazu — przebudowana baza nie musi pytać usługi.

    Scalenie buduje `karty` od nowa i kolumny położenia wstają puste. Wykaz
    zapisany poprzednim biegiem odtwarza je bez sieci; karty, których w wykazie
    nie ma (nowe od poprzedniego biegu), zostają puste i weźmie je zwykły bieg.
    """
    naniesione, nieznane = 0, 0
    with open(sciezka, encoding="utf-8") as plik:
        naglowek = plik.readline()
        if not naglowek.startswith("id;"):
            raise ValueError("to nie jest wykaz położeń: %s" % sciezka)
        for wiersz in plik:
            czesci = wiersz.rstrip("\n").split(";")
            if len(czesci) < 5:
                continue
            ident, _, szerokosc, dlugosc, dokladnosc = czesci[:5]
            zmienione = baza.execute(
                "UPDATE karty SET szerokosc = ?, dlugosc = ?, dokladnosc_polozenia = ?,"
                " zrodlo_polozenia = ? WHERE id = ?",
                (float(szerokosc) if szerokosc else None,
                 float(dlugosc) if dlugosc else None,
                 dokladnosc, ZRODLO if szerokosc else "", int(ident)),
            ).rowcount
            naniesione += zmienione
            nieznane += 1 - zmienione
    baza.commit()
    return naniesione, nieznane


def main():
    parser = argparse.ArgumentParser(description="Geokodowanie kart po adresie (PRG/GUGiK)")
    parser.add_argument("--baza", required=True)
    parser.add_argument("--pamiec", default=PAMIEC)
    parser.add_argument("--wyniki", default=WYNIKI)
    parser.add_argument("--watki", type=int, default=4)
    parser.add_argument("--ile", type=int, default=0, help="próbka; 0 znaczy wszystkie")
    parser.add_argument("--ponow", action="store_true", help="licz od nowa także umiejscowione")
    parser.add_argument("--tylko-z-pamieci", action="store_true")
    parser.add_argument("--z-wykazu", metavar="PLIK",
                        help="nanieś położenia z wykazu i zakończ — bez sieci")
    opcje = parser.parse_args()

    baza = sqlite3.connect(opcje.baza)
    baza.row_factory = sqlite3.Row
    dopisz_kolumny(baza)
    baza.commit()
    if opcje.z_wykazu:
        naniesione, nieznane = wczytaj_wyniki(baza, opcje.z_wykazu)
        print("naniesiono %d położeń; %d wpisów wykazu bez karty w bazie"
              % (naniesione, nieznane))
        baza.close()
        return
    karty = karty_do_umiejscowienia(baza, opcje.ponow)
    if opcje.ile:
        karty = karty[: opcje.ile]
    geokoder = Geokoder(pamiec=Pamiec(opcje.pamiec))
    geokoder.tylko_z_pamieci = opcje.tylko_z_pamieci
    poczatek = time.time()
    licznik = przebiegnij(
        baza, geokoder, karty, opcje.watki,
        lambda ile: print("  %d/%d" % (ile, len(karty)), flush=True),
    )
    zapisz_wyniki(baza, opcje.wyniki)
    wszystkie = sum(licznik.values()) or 1
    print("umiejscowiono %d kart w %.0f s" % (len(karty), time.time() - poczatek))
    for poziom in (PUNKT, ULICA, MIEJSCOWOSC, NIEUSTALONA):
        print("  %-16s %6d  %5.1f%%" % (
            poziom, licznik.get(poziom, 0), 100.0 * licznik.get(poziom, 0) / wszystkie))
    baza.close()


if __name__ == "__main__":
    main()
