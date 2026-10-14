"""Wypis jednostek wymienionych w akcie oraz dat z jego treści.

Powiązania karty z aktem nie zgadujemy z rodzaju karty: bierzemy z tekstu aktu
wykaz organów, które akt istotnie wymienia, i dopiero po nazwie wiążemy go
z kartą. Dlatego każdy parser zwraca nazwę tak, jak stoi w akcie, wraz z
jednostką redakcyjną, w której stoi — prawnik ma móc otworzyć akt na tym
paragrafie i zobaczyć to samo.

Dziennik Ustaw wstawia w wykazach odnośniki bezpośrednio po numeracji
(„300" i odnośnik „5)" zlepiają się w „3005)"), więc każdy wzorzec numeracji
dopuszcza doklejony odnośnik. Wykaz w PDF-ie bywa powtórzony przez warstwy
tekstowe pliku, dlatego wynik jest zbiorem par, nie listą.
"""

import re

MIESIACE = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
    "lipca": 7, "sierpnia": 8, "września": 9, "października": 10,
    "listopada": 11, "grudnia": 12,
}

# Numeracja pozycji wykazu wraz z ewentualnym odnośnikiem doklejonym przez skład.
PUNKT = r"\d{1,3}\)(?:\d{1,2}\))?"
LITERA = r"[a-z]{1,2}\)(?:\d{1,2}\))?"
WIERSZ_TABELI = r"\b(\d{1,3})(?:\d{1,2}\))?\s*"

WEJSCIE_W_ZYCIE = re.compile(
    r"(„?)§\s*\d+[a-z]?\.\s*(?:Niniejsze\s+)?[Rr]ozporządzenie\s+wchodzi\s+w\s+życie\s+"
    r"z\s+dniem\s+(\d{1,2})\s+(%s)\s+(\d{4})\s*r\." % "|".join(MIESIACE)
)


def wejscie_w_zycie(tekst):
    """Data wejścia w życie rozporządzenia odczytana z jego przepisu końcowego.

    Obwieszczenie o tekście jednolitym przytacza w cudzysłowie przepisy końcowe
    rozporządzeń zmieniających — te daty dotyczą nowelizacji, nie aktu, więc
    przytoczenia pomijamy. Zostaje przepis samego rozporządzenia.
    """
    for cudzyslow, dzien, miesiac, rok in WEJSCIE_W_ZYCIE.findall(tekst):
        if cudzyslow:
            continue
        return "%s-%02d-%02d" % (rok, MIESIACE[miesiac], int(dzien))
    return None


def _wytnij(tekst, poczatek, koniec):
    """Fragment aktu od jednego nagłówka do następnego, z pierwszej warstwy tekstu."""
    od = tekst.index(poczatek)
    do = tekst.index(koniec, od)
    return tekst[od:do]


def _wykaz(fragment, numeracja, nazwa, zakonczenie):
    # Odstęp po rodzaju organu jest wymagany, bo nazwa własna bywa zbudowana
    # z tego samego słowa co zakończenie wykazu: „Prokuraturę Rejonową dla
    # Wrocławia-Fabryczna we Wrocławiu dla części miasta…". Bez niego wzorzec
    # kończyłby nazwę na pierwszym „dla" i zwracał sam rodzaj organu.
    wzorzec = re.compile(r"%s\s*(%s\s+.*?)\s+%s" % (numeracja, nazwa, zakonczenie))
    return {re.sub(r"\s+", " ", x).strip() for x in wzorzec.findall(fragment)}


def sady_powszechne(tekst):
    """Sądy apelacyjne, okręgowe i rejonowe z rozporządzenia o siedzibach sądów."""
    wynik = {}
    for nagl, koniec, numeracja, rodzaj in (
        ("§ 1. Ustala się siedziby", "§ 2. Ustala się siedziby", PUNKT, "Sąd Apelacyjny"),
        ("§ 2. Ustala się siedziby", "§ 3. Ustala się siedziby", LITERA, "Sąd Okręgowy"),
        ("§ 3. Ustala się siedziby", "§ 3a.", LITERA, "Sąd Rejonowy"),
    ):
        jednostka = nagl.split(".")[0]
        for nazwa in _wykaz(_wytnij(tekst, nagl, koniec), numeracja, rodzaj, "–"):
            wynik[nazwa] = jednostka
    return wynik


def prokuratury(tekst):
    """Prokuratury regionalne, okręgowe i rejonowe — nazwy sprowadzone do mianownika.

    Rozporządzenie wymienia je w bierniku („tworzy się Prokuraturę Rejonową…"),
    a karta niesie mianownik. Obszar prokuratury rejonowej jest opisany bez
    myślnika, wprost po nazwie, więc wykaz rejonowych kończy się na „dla".
    """
    wynik = {}
    kroje = (
        ("§ 2. Tworzy się następujące prokuratury regionalne",
         "§ 3. Ustala się siedziby i obszary właściwości prokuratur okręgowych",
         PUNKT, "Prokuraturę Regionalną", "–", "§ 2"),
        ("§ 3. Ustala się siedziby i obszary właściwości prokuratur okręgowych",
         "§ 4. Ustala się siedziby i obszary właściwości prokuratur rejonowych",
         LITERA, "Prokuraturę Okręgową", "–", "§ 3"),
        ("§ 4. Ustala się siedziby i obszary właściwości prokuratur rejonowych",
         "§ 5. Rozporządzenie wchodzi",
         LITERA, "Prokuraturę Rejonową", r"(?:dla|obejmującą)\s", "§ 4"),
    )
    for nagl, koniec, numeracja, rodzaj, zakonczenie, jednostka in kroje:
        for nazwa in _wykaz(_wytnij(tekst, nagl, koniec), numeracja, rodzaj, zakonczenie):
            wynik[mianownik_prokuratury(nazwa)] = jednostka
    return wynik


BIERNIK = (
    ("Prokuraturę Regionalną", "Prokuratura Regionalna"),
    ("Prokuraturę Okręgową", "Prokuratura Okręgowa"),
    ("Prokuraturę Rejonową", "Prokuratura Rejonowa"),
)


def mianownik_prokuratury(nazwa):
    for biernik, mianownik in BIERNIK:
        if nazwa.startswith(biernik):
            return mianownik + nazwa[len(biernik):]
    return nazwa


def sady_administracyjne(tekst):
    """Wojewódzkie sądy administracyjne z rozporządzenia Prezydenta RP."""
    fragment = _wytnij(tekst, "§ 1. Tworzy się następujące wojewódzkie sądy administracyjne",
                       "§ 2. Rozporządzenie wchodzi")
    return {nazwa: "§ 1" for nazwa in
            _wykaz(fragment, PUNKT, "Wojewódzki Sąd Administracyjny", "–")}


ZASIEG = r"(?:powiat|część|części|miast|gmin|obszar|województw|terytorium|teren|całe|dzielnic)"
NACZELNIK = re.compile(
    WIERSZ_TABELI + r"(Naczelnik\s+.+?)\s+" + ZASIEG
)


def urzedy_skarbowe(tekst):
    """Urzędy skarbowe z załącznika nr 2 — wraz z numerem pozycji wykazu.

    Załącznik jest tabelą: numer pozycji, nazwa i siedziba naczelnika, zasięg
    terytorialny. Nazwa kończy się tam, gdzie zaczyna się opis zasięgu, bo
    oba pola stoją w jednym ciągu tekstu wydobytym z PDF-u.
    """
    fragment = _wytnij(tekst, "Lp. Nazwa i siedziba naczelnika urzędu skarbowego",
                       "Załącznik nr 3")
    wynik = {}
    for pozycja, nazwa in NACZELNIK.findall(fragment):
        wynik[mianownik_urzedu(re.sub(r"\s+", " ", nazwa).strip())] = \
            "załącznik nr 2 lp. %s" % pozycja
    return wynik


DOPELNIACZ = (
    ("Urzędu Skarbowego", "Urząd Skarbowy"),
    ("Pierwszego", "Pierwszy"), ("Drugiego", "Drugi"), ("Trzeciego", "Trzeci"),
)


def mianownik_urzedu(nazwa):
    """Sprowadza „Naczelnik Drugiego Urzędu Skarbowego w X" do nazwy urzędu."""
    nazwa = re.sub(r"^Naczelnika?\s+", "", nazwa)
    for dopelniacz, mianownik in DOPELNIACZ:
        nazwa = nazwa.replace(dopelniacz, mianownik)
    return nazwa


ZMIANA_POZYCJI = re.compile(
    r"w\s+załączniku\s+nr\s+(\d+).{0,120}?lp\.\s*(\d+)\s+otrzymuje\s+brzmienie:\s*\d+\s*"
    r"(Naczelnik\s+.+?)\s+" + ZASIEG,
    re.S,
)


def zmiana_urzedu_skarbowego(tekst):
    """Pozycja wykazu urzędów skarbowych zmieniona rozporządzeniem nowelizującym."""
    wynik = {}
    for zalacznik, pozycja, nazwa in ZMIANA_POZYCJI.findall(tekst):
        wynik[mianownik_urzedu(re.sub(r"\s+", " ", nazwa).strip())] = \
            "§ 1 (załącznik nr %s lp. %s)" % (zalacznik, pozycja)
    return wynik
