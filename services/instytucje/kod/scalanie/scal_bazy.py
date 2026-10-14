"""Scalenie warstwy katalogowej z bazą zastaną w jedną bazę instytucji.

Baza wynikowa niesie obie warstwy: tabele zastane bez zmian (API repozytorium
korzysta z nich dalej) oraz warstwę scaloną — karty ułożone wedle drzewa
katalogowego, wzbogacone identyfikatorami, właściwością, wydziałami, osobami
funkcyjnymi i jednostką nadrzędną z bazy zastanej.

Dopasowanie kart: klucz z nazwy i miejscowości sprowadzonych do postaci bez
znaków diakrytycznych, z pominięciem wyrazów pobocznych i z posortowanymi
członami. Rekord zastany bez odpowiednika w katalogu wchodzi do rodzaju wedle
mapy `mapa_rodzajow.json`.
"""

import argparse
import glob
import json
import hashlib
import os
import re
import sqlite3

from kod.szukaj.normalizacja import bez_znakow
from kod.zrodlo.uklad import rozdziel_zakres
from kod.szukaj.normalizacja import DLUGOSC_KLUCZA, KONCOWKI, NIETYKALNE, WERSJA_REGUL

KATALOG_KODU = os.path.dirname(os.path.abspath(__file__))
SZUM = re.compile(r"\b(w|we|dla|z|ze|przy|siedziba|siedziba|im|imienia|nr|sp|zoo)\b")
GRUPA_SPOZA = "Instytucje spoza drzewa katalogowego"
WARSTWA_SCALONA = (
    "katalog", "karty", "karty_katalog", "komorki", "osoby", "wlasciwosc",
    "rachunki", "powiazania", "podstawy_prawne", "metryka", "skroty", "slowa",
    "slowa_pelne", "karty_szukaj",
)

FUNKCJE_KIERUJACE = (
    "prokurator rejonowy",
    "prokurator okregowy",
    "prokurator regionalny",
    "prokurator krajowy",
    "prezes sadu",
    "prezes",
    "naczelnik urzedu skarbowego",
    "naczelnik",
    "dyrektor izby administracji skarbowej",
    "dyrektor",
    "kierownik",
    "starosta",
    "prezydent miasta",
    "burmistrz",
    "wojt",
    "marszalek wojewodztwa",
    "wojewoda",
    "komendant",
    "dziekan rady",
    "przewodniczacy",
    "przewodnicząca",
    "rzecznik",
    "notariusz",
    "komornik",
)

SCHEMAT = """
CREATE TABLE katalog (
    tree TEXT PRIMARY KEY, grupa TEXT, podgrupa TEXT, rodzaj TEXT,
    kolejnosc INTEGER, liczba INTEGER, zrodlo TEXT
);
CREATE TABLE karty_katalog (
    karta_id INTEGER NOT NULL,
    tree TEXT NOT NULL,
    glowna INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (karta_id, tree)
) WITHOUT ROWID;
CREATE TABLE karty (
    id INTEGER PRIMARY KEY, tree TEXT, rodzaj_zastany TEXT, szczebel TEXT, kategoria TEXT,
    nazwa TEXT, nazwa_glowna TEXT, nazwa_norm TEXT, nazwa_skrocona TEXT,
    grupa TEXT, podgrupa TEXT, rodzaj TEXT,
    ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT, miejscowosc_norm TEXT,
    wojewodztwo TEXT, powiat TEXT, gmina TEXT, teryt_siedziby TEXT,
    -- Kod TERYT obszaru, którym jednostka zarządza, wobec kodu jej adresu.
    -- Zasilanie zapisuje go od początku (`POLA_KARTY`), a trasa właściwości
    -- na nim stoi — brak w schemacie znaczył, że baza złożona wyłącznie tym
    -- schematem wywracała `/wlasciwe` na „no such column".
    teryt_jednostki TEXT,
    telefon TEXT, faks TEXT, email TEXT, www TEXT, epuap TEXT,
    edoreczenia TEXT, nip TEXT, regon TEXT, rachunki TEXT, uwagi TEXT,
    jednostka_nadrzedna_id INTEGER, tabela_zastana TEXT, id_zastany TEXT,
    zrodlo_id INTEGER, kind TEXT, zrodlo_url TEXT, zrodla TEXT, tekst TEXT,
    -- Dzień, w którym pola karty zostały ostatnio potwierdzone u źródła.
    -- Globalne `stan_na` mówi, kiedy składano bazę, a nie kiedy sprawdzano
    -- konkretną kartę — i przez to ukrywa rekordy nieruszane od roku.
    potwierdzono TEXT NOT NULL DEFAULT '',
    szerokosc REAL, dlugosc REAL, dokladnosc_polozenia TEXT, zrodlo_polozenia TEXT
);
CREATE TABLE komorki (
    id INTEGER PRIMARY KEY, instytucja_id INTEGER, numer TEXT, nazwa TEXT, nazwa_norm TEXT,
    rodzaj_spraw TEXT, rodzaj_spraw_nazwa TEXT, ulica TEXT, kod_pocztowy TEXT, miejscowosc TEXT,
    telefon TEXT, faks TEXT, email TEXT, www TEXT, przewodniczacy TEXT,
    uwagi TEXT, jednostka_odwolawcza_id INTEGER, komorka_odwolawcza_id INTEGER, zrodla TEXT
);
CREATE TABLE osoby (
    id INTEGER PRIMARY KEY, instytucja_id INTEGER, funkcja TEXT, funkcja_norm TEXT,
    kieruje INTEGER, tytul TEXT, imie TEXT, nazwisko TEXT, od_kiedy TEXT,
    telefon TEXT, email TEXT, zrodlo_url TEXT
);
CREATE TABLE wlasciwosc (
    instytucja_id INTEGER, obszar TEXT, rodzaj_obszaru TEXT, teryt TEXT, zakres TEXT
);
CREATE TABLE wlasciwosc_rzeczowa (
    instytucja_id INTEGER, obszar TEXT, teryt TEXT, zakres TEXT, zakres_dane TEXT
);
CREATE TABLE rachunki (
    instytucja_id INTEGER, rodzaj_rachunku TEXT, numer TEXT, opis TEXT
);
CREATE TABLE powiazania (
    instytucja_id INTEGER, cel_id INTEGER, rola TEXT, cel_nazwa TEXT
);
CREATE TABLE podstawy_prawne (
    instytucja_id INTEGER NOT NULL,
    eli TEXT NOT NULL,
    jednostka_redakcyjna TEXT NOT NULL DEFAULT '',
    tytul TEXT, adres_publikacyjny TEXT, rocznik INTEGER, pozycja INTEGER,
    data_ogloszenia TEXT, data_wejscia_w_zycie TEXT, zrodlo_daty TEXT,
    status TEXT, w_mocy INTEGER, tekst_jednolity_dla TEXT,
    zakres TEXT, nazwa_w_akcie TEXT, pobrano TEXT,
    PRIMARY KEY (instytucja_id, eli, jednostka_redakcyjna)
) WITHOUT ROWID;
CREATE TABLE metryka (
    klucz TEXT PRIMARY KEY, wartosc TEXT
) WITHOUT ROWID;
CREATE TABLE skroty (
    skrot TEXT NOT NULL, rozwiniecie TEXT NOT NULL, uwaga TEXT,
    PRIMARY KEY (skrot, rozwiniecie)
) WITHOUT ROWID;
CREATE TABLE slowa (
    klucz TEXT, instytucja_id INTEGER, waga INTEGER,
    PRIMARY KEY (klucz, instytucja_id)
) WITHOUT ROWID;
CREATE TABLE slowa_pelne (
    slowo TEXT, instytucja_id INTEGER, PRIMARY KEY (slowo, instytucja_id)
) WITHOUT ROWID;
CREATE INDEX i_inst_tree ON karty(tree);
CREATE INDEX i_inst_miejsce ON karty(miejscowosc_norm);
-- Nazwa znormalizowana jest kluczem tożsamości przy dokładaniu zbiorów
-- zewnętrznych i przy wiązaniu jednostek nadrzędnych po nazwie. Bez tego
-- indeksu każde sprawdzenie „czy ta karta już jest" przeglądało całą tabelę.
CREATE INDEX i_inst_nazwa_norm ON karty(nazwa_norm);
CREATE INDEX i_inst_regon ON karty(regon);
CREATE INDEX i_inst_nip ON karty(nip);
CREATE INDEX i_inst_nadrzedna ON karty(jednostka_nadrzedna_id);
CREATE INDEX i_inst_zastany ON karty(tabela_zastana, id_zastany);
CREATE INDEX i_inst_polozenie ON karty(szerokosc, dlugosc);
CREATE INDEX i_kom_inst ON komorki(instytucja_id);
CREATE INDEX i_osoby_inst ON osoby(instytucja_id);
CREATE INDEX i_osoby_nazwisko ON osoby(nazwisko);
CREATE INDEX i_wlasc_inst ON wlasciwosc(instytucja_id);
CREATE INDEX i_rach_inst ON rachunki(instytucja_id);
CREATE INDEX i_pow_inst ON powiazania(instytucja_id);
CREATE INDEX i_podst_inst ON podstawy_prawne(instytucja_id);
CREATE VIRTUAL TABLE karty_szukaj USING fts5(
    nazwa, miejscowosc, rodzaj, osoby, tresc,
    content='', tokenize='unicode61 remove_diacritics 2'
);
"""


WOJEWODZTWA = (
    "dolnośląskie", "kujawsko-pomorskie", "lubelskie", "lubuskie", "łódzkie", "małopolskie",
    "mazowieckie", "opolskie", "podkarpackie", "podlaskie", "pomorskie", "śląskie",
    "świętokrzyskie", "warmińsko-mazurskie", "wielkopolskie", "zachodniopomorskie",
)
WEDLE_POSTACI_UPROSZCZONEJ = {bez_znakow(w): w for w in WOJEWODZTWA}
SKRYTKA = re.compile(r"[A-Za-z0-9_.\-]*(?:/[A-Za-z0-9_.\-]+)+")
ADRES_DORECZEN = re.compile(r"AE:PL-[0-9A-Z\-]+", re.I)


def nazwa_wojewodztwa(wartosc):
    """Sprowadza zapis województwa do postaci urzędowej z polskimi znakami."""
    return WEDLE_POSTACI_UPROSZCZONEJ.get(bez_znakow(wartosc or "").strip(), wartosc or "")


NUMER_RACHUNKU = re.compile(r"\b\d{2}(?:[ \-]?\d{4}){6}\b")


def rozbierz_rachunki(tekst):
    """Rozkłada opis rachunków na pary: przeznaczenie rachunku i jego numer."""
    wynik = []
    opis = ""
    for wiersz_surowy in re.split(r"\n+", tekst or ""):
        wiersz = wiersz_surowy.strip()
        if not wiersz:
            continue
        numery = NUMER_RACHUNKU.findall(wiersz)
        if not numery:
            opis = wiersz.rstrip(":")
            continue
        for numer in numery:
            dopisek = re.search(r"\(([^)]+)\)", wiersz)
            wynik.append(
                {
                    "rodzaj": opis or "rachunek bankowy",
                    "numer": re.sub(r"\s+", " ", numer).strip(),
                    "opis": dopisek.group(1) if dopisek else "",
                }
            )
    return wynik


def rozbierz_skrzynki(*wartosci):
    """Rozdziela skrytki ePUAP i adresy do e-Doręczeń, odrzucając etykiety źródła."""
    skrytki: list = []
    doreczenia = []
    for wartosc in wartosci:
        tekst = (wartosc or "").replace("<br />", " ").replace("&nbsp;", " ")
        tekst = re.sub(r"https?://\S+", " ", tekst)
        for adres in ADRES_DORECZEN.findall(tekst):
            if adres.upper() not in doreczenia:
                doreczenia.append(adres.upper())
        tekst = ADRES_DORECZEN.sub(" ", tekst)
        for skrytka_surowy in SKRYTKA.findall(tekst):
            skrytka = skrytka_surowy if skrytka_surowy.startswith("/") else "/" + skrytka_surowy
            if skrytka.lower() not in {x.lower() for x in skrytki}:
                skrytki.append(skrytka)
        bez_skrytek = SKRYTKA.sub(" ", tekst)
        for czlon_surowy in re.split(r"[;\n]+", bez_skrytek):
            czlon = re.sub(r"(?i)^\s*\d\)\s*", "", czlon_surowy)
            czlon = re.sub(r"(?i).*?(skrytk[ai]?|adres(y)?)?\s*(na\s+)?e-?puap\s*:?", "", czlon).strip(" .,:")
            if czlon and re.fullmatch(r"[A-Za-z0-9_.\-]{4,}", czlon) and czlon not in skrytki:
                skrytki.append("/" + czlon if not czlon.startswith("/") else czlon)
    return "; ".join(skrytki), "; ".join(doreczenia)


NAZWY_OBSZAROW = {
    "gmina": "gmina",
    "miejscowosc": "miejscowość",
    "powiat": "powiat",
    "dzielnica": "dzielnica",
    "wojewodztwo": "województwo",
    "kraj": "kraj",
    "zakres spraw": "zakres spraw",
}


def nazwa_obszaru(rodzaj):
    """Sprowadza rodzaj obszaru właściwości do zapisu z polskimi znakami."""
    return NAZWY_OBSZAROW.get((rodzaj or "").strip(), rodzaj or "")


def klucz_nazwy(nazwa, miejscowosc=""):
    tekst = bez_znakow("%s %s" % (nazwa or "", miejscowosc or ""))
    tekst = re.sub(r"\([^)]*\)", " ", tekst)
    tekst = re.sub(r"[^a-z0-9 ]+", " ", tekst)
    tekst = SZUM.sub(" ", tekst)
    return " ".join(sorted(set(tekst.split())))


def wczytaj_mape():
    with open(os.path.join(KATALOG_KODU, "mapa_rodzajow.json"), encoding="utf-8") as plik:
        return json.load(plik)


def tree_zastanego(mapa, rodzaj, szczebel):
    wedle = mapa["wedle_szczebla"].get(rodzaj)
    if wedle and szczebel in wedle:
        return wedle[szczebel]
    return (mapa["rodzaje"].get(rodzaj) or {}).get("tree", "")


SKROTY_FUNKCJI = {"i": "i", "do": "do", "spraw": "spraw", "ds": "ds.", "w": "w", "na": "na", "oraz": "oraz"}


def nazwa_funkcji(funkcja):
    """Sprowadza zapis funkcji do postaci do wyświetlenia."""
    tekst = (funkcja or "").replace("_", " ").strip(" -–—:")
    tekst = re.sub(r"\s+", " ", tekst)
    if not tekst:
        return ""
    if tekst != tekst.lower():
        return tekst
    czlony = tekst.split(" ")
    return " ".join(
        SKROTY_FUNKCJI.get(czlon, czlon[:1].upper() + czlon[1:]) if numer else czlon[:1].upper() + czlon[1:]
        for numer, czlon in enumerate(czlony)
    )


def kieruje(funkcja):
    norm = bez_znakow(funkcja or "").replace("_", " ").strip(" -")
    if norm.startswith("zastepca") or norm.startswith("wice"):
        return 0, norm
    return (1 if norm in FUNKCJE_KIERUJACE else 0), norm


def przenies_zastane(baza, sciezka_zastanej):
    """Kopiuje tabele bazy zastanej bez zmian — API repozytorium pracuje na nich dalej."""
    baza.execute("ATTACH DATABASE ? AS zastana", (sciezka_zastanej,))
    wpisy = baza.execute(
        "SELECT name, sql FROM zastana.sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    wpisy = [
        w for w in wpisy if w[0] not in WARSTWA_SCALONA and not w[0].startswith("karty_szukaj_")
    ]
    wirtualne = [w for w in wpisy if (w[1] or "").upper().startswith("CREATE VIRTUAL TABLE")]
    cienie: set = set()
    for nazwa, _ in wirtualne:
        cienie.update(w[0] for w in wpisy if w[0].startswith(nazwa + "_"))
    zwykle = [w for w in wpisy if w[0] not in cienie and w not in wirtualne]

    tabele = []
    for nazwa, budowa in zwykle:
        baza.execute(budowa)
        baza.execute('INSERT INTO "%s" SELECT * FROM zastana."%s"' % (nazwa, nazwa))
        tabele.append(nazwa)
    for nazwa, budowa in wirtualne:
        baza.execute(budowa)
        for cien in sorted(c for c in cienie if c.startswith(nazwa + "_")):
            baza.execute('DELETE FROM "%s"' % cien)
            baza.execute('INSERT INTO "%s" SELECT * FROM zastana."%s"' % (cien, cien))
        tabele.append(nazwa)
    for wiersz in baza.execute(
        "SELECT sql FROM zastana.sqlite_master WHERE type IN ('index','view') AND sql IS NOT NULL"
    ).fetchall():
        try:
            baza.execute(wiersz[0])
        except sqlite3.OperationalError:
            continue
    return tabele


def wczytaj_katalogowe(baza, sciezka_katalogowej):
    baza.execute("ATTACH DATABASE ? AS katalogowa", (sciezka_katalogowej,))
    for wiersz in baza.execute("SELECT * FROM katalogowa.katalog ORDER BY kolejnosc"):
        baza.execute(
            "INSERT INTO katalog VALUES (?,?,?,?,?,0,'')",
            (wiersz[0], wiersz[1], wiersz[2], wiersz[3], wiersz[4]),
        )
    karty = baza.execute(
        """
        SELECT id, tree, kind, zrodlo_id, nazwa, nazwa_glowna, wojewodztwo, powiat,
               grupa, podgrupa, rodzaj, ulica, kod_pocztowy, miejscowosc, telefon, faks,
               email, www, epuap, rachunki, uwagi, zrodlo_url, tekst
          FROM katalogowa.instytucje ORDER BY id
        """
    ).fetchall()
    komorki: dict = {}
    for wiersz in baza.execute(
        """
        SELECT instytucja_id, nazwa, ulica, kod_pocztowy, miejscowosc, telefon, faks,
               email, www, uwagi FROM katalogowa.komorki ORDER BY id
        """
    ):
        komorki.setdefault(wiersz[0], []).append(wiersz)
    powiazania: dict = {}
    for wiersz in baza.execute(
        "SELECT instytucja_id, cel_zrodlo_id, cel_kind, cel_nazwa FROM katalogowa.powiazania"
    ):
        powiazania.setdefault(wiersz[0], []).append(wiersz[1:])
    return karty, komorki, powiazania


def wykaz_zastanych(baza):
    """Rekordy bazy zastanej w jednej postaci, zgrupowane kluczem nazwy."""
    zastane = []
    for wiersz in baza.execute(
        """
        SELECT 'jednostki', id, rodzaj, COALESCE(szczebel,''), '', nazwa, COALESCE(nazwa_skrocona,''),
               ulica, COALESCE(nr_domu,''), kod_pocztowy, miejscowosc, COALESCE(wojewodztwo,''), '', '',
               telefon, faks, email, www, COALESCE(epuap,''), COALESCE(nip,''), COALESCE(regon,''),
               COALESCE(jednostka_nadrzedna_id,''), COALESCE(zrodlo_url,''), ''
          FROM jednostki
        """
    ):
        zastane.append(list(wiersz))
    for wiersz in baza.execute(
        """
        SELECT 'urzedy', id, rodzaj, COALESCE(szczebel,''), COALESCE(kategoria,''), nazwa,
               COALESCE(nazwa_skrocona,''), ulica, COALESCE(nr_domu,''), kod_pocztowy, miejscowosc,
               COALESCE(wojewodztwo,''), COALESCE(powiat,''), COALESCE(gmina,''),
               telefon, faks, email, www, COALESCE(epuap,''), COALESCE(nip,''), COALESCE(regon,''),
               COALESCE(jednostka_nadrzedna_id,''), COALESCE(zrodlo_url,''), COALESCE(teryt_siedziby,'')
          FROM urzedy
        """
    ):
        zastane.append(list(wiersz))
    for wiersz in baza.execute(
        """
        SELECT 'izby_komornicze', id, 'izba_komornicza', 'terenowy', '', nazwa, '', '', '',
               kod_pocztowy, miejscowosc, '', '', '', telefon, '', email, www, '', '', '', '',
               COALESCE(zrodlo_url,''), ''
          FROM izby_komornicze
        """
    ):
        zastane.append(list(wiersz))
    return zastane


# Kolumny wypełniane przy scaleniu, wymienione z nazwy. Zapis pozycyjny
# („INSERT INTO karty VALUES") wiązał kolejność wstawiania z kolejnością
# kolumn w tabeli, więc każda kolumna dopisana na końcu — dziś położenie —
# wywracała scalenie. Kolumny spoza tego wykazu wypełniają kolejne kroki biegu.
POLA_KARTY_SCALANE = (
    "id", "tree", "rodzaj_zastany", "szczebel", "kategoria",
    "nazwa", "nazwa_glowna", "nazwa_norm", "nazwa_skrocona",
    "grupa", "podgrupa", "rodzaj",
    "ulica", "kod_pocztowy", "miejscowosc", "miejscowosc_norm",
    "wojewodztwo", "powiat", "gmina", "teryt_siedziby",
    "telefon", "faks", "email", "www", "epuap", "edoreczenia",
    "nip", "regon", "rachunki", "uwagi",
    "jednostka_nadrzedna_id", "tabela_zastana", "id_zastany",
    "zrodlo_id", "kind", "zrodlo_url", "zrodla", "tekst",
)

POLA_ZASTANE = (
    "tabela", "id", "rodzaj", "szczebel", "kategoria", "nazwa", "nazwa_skrocona", "ulica",
    "nr_domu", "kod_pocztowy", "miejscowosc", "wojewodztwo", "powiat", "gmina", "telefon",
    "faks", "email", "www", "epuap", "nip", "regon", "nadrzedna", "zrodlo_url", "teryt",
)


def slownik_zastanego(wiersz):
    return dict(zip(POLA_ZASTANE, wiersz, strict=True))


def adres_zastanego(rekord):
    return " ".join(x for x in (rekord["ulica"], rekord["nr_domu"]) if x).strip()


def pierwsze(*wartosci):
    for wartosc in wartosci:
        if wartosc:
            return wartosc
    return ""


def zloz_karty(baza, mapa, karty, komorki_katalogu, powiazania_katalogu):
    """Składa karty scalone: katalogowe wzbogacone o zastane, potem zastane bez pary."""
    zastane = [slownik_zastanego(w) for w in wykaz_zastanych(baza)]
    wedle_klucza: dict = {}
    for rekord in zastane:
        wedle_klucza.setdefault(klucz_nazwy(rekord["nazwa"], rekord["miejscowosc"]), []).append(rekord)

    zuzyte = set()
    karty_scalone = []
    for karta in karty:
        (
            stary_id, tree, kind, zrodlo_id, nazwa, nazwa_glowna, wojewodztwo, powiat,
            grupa, podgrupa, rodzaj, ulica, kod, miejscowosc, telefon, faks, email, www,
            epuap, rachunki, uwagi, zrodlo_url, tekst,
        ) = karta
        kandydaci = wedle_klucza.get(klucz_nazwy(nazwa_glowna or nazwa, miejscowosc), [])
        wolni = [k for k in kandydaci if (k["tabela"], k["id"]) not in zuzyte]
        wybrany = None
        for kandydat in wolni:
            if tree_zastanego(mapa, kandydat["rodzaj"], kandydat["szczebel"]) == tree:
                wybrany = kandydat
                break
        if wybrany is None and wolni:
            wybrany = wolni[0]
        if wybrany is not None:
            zuzyte.add((wybrany["tabela"], wybrany["id"]))
        karty_scalone.append(
            {
                "katalog_id": stary_id,
                "tree": tree,
                "kind": kind,
                "zrodlo_id": zrodlo_id,
                "nazwa": nazwa,
                "nazwa_glowna": nazwa_glowna or nazwa,
                "wojewodztwo": nazwa_wojewodztwa(pierwsze(wojewodztwo, (wybrany or {}).get("wojewodztwo", ""))),
                "powiat": pierwsze(powiat, (wybrany or {}).get("powiat", "")),
                "grupa": grupa,
                "podgrupa": podgrupa,
                "rodzaj": rodzaj,
                "ulica": pierwsze(ulica, adres_zastanego(wybrany) if wybrany else ""),
                "kod_pocztowy": pierwsze(kod, (wybrany or {}).get("kod_pocztowy", "")),
                "miejscowosc": pierwsze(miejscowosc, (wybrany or {}).get("miejscowosc", "")),
                "telefon": pierwsze(telefon, (wybrany or {}).get("telefon", "")),
                "faks": pierwsze(faks, (wybrany or {}).get("faks", "")),
                "email": pierwsze(email, (wybrany or {}).get("email", "")),
                "www": pierwsze(www, (wybrany or {}).get("www", "")),
                "epuap": epuap,
                "epuap_zastany": (wybrany or {}).get("epuap", ""),
                "rachunki": rachunki,
                "uwagi": uwagi,
                "zrodlo_url": zrodlo_url,
                "tekst": tekst,
                "zastany": wybrany,
                "powiazania": powiazania_katalogu.get(stary_id, []),
                "komorki": komorki_katalogu.get(stary_id, []),
            }
        )

    for rekord in zastane:
        if (rekord["tabela"], rekord["id"]) in zuzyte:
            continue
        tree = tree_zastanego(mapa, rekord["rodzaj"], rekord["szczebel"])
        opis = mapa["rodzaje"].get(rekord["rodzaj"]) or {"nazwa": rekord["rodzaj"]}
        if not tree:
            tree = "poza_%s" % re.sub(r"[^a-z0-9]+", "_", bez_znakow(opis["nazwa"]))
        karty_scalone.append(
            {
                "katalog_id": None,
                "tree": tree,
                "kind": "",
                "zrodlo_id": None,
                "nazwa": rekord["nazwa"],
                "nazwa_glowna": rekord["nazwa"],
                "wojewodztwo": nazwa_wojewodztwa(rekord["wojewodztwo"]),
                "powiat": rekord["powiat"],
                "grupa": "",
                "podgrupa": "",
                "rodzaj": opis["nazwa"],
                "ulica": adres_zastanego(rekord),
                "kod_pocztowy": rekord["kod_pocztowy"],
                "miejscowosc": rekord["miejscowosc"],
                "telefon": rekord["telefon"],
                "faks": rekord["faks"],
                "email": rekord["email"],
                "www": rekord["www"],
                "epuap": rekord["epuap"],
                "epuap_zastany": "",
                "rachunki": "",
                "uwagi": "",
                "zrodlo_url": rekord["zrodlo_url"],
                "tekst": "",
                "zastany": rekord,
                "powiazania": [],
                "komorki": [],
            }
        )
    return karty_scalone


def zapisz_karty(baza, karty_scalone, mapa):
    """Zapisuje karty, dokłada rodzaje spoza drzewa i identyfikatory z bazy zastanej."""
    identyfikatory = {
        w[0]: w[1:]
        for w in baza.execute(
            "SELECT jednostka_id, teryt_siedziby, COALESCE(ade,'') FROM jednostki_identyfikatory"
        )
    }
    ade_urzedow = {
        w[0]: w[1] for w in baza.execute("SELECT id, COALESCE(ade,'') FROM urzedy WHERE ade <> ''")
    }
    kolejnosc = baza.execute("SELECT COALESCE(MAX(kolejnosc),0) FROM katalog").fetchone()[0]
    znane = {w[0] for w in baza.execute("SELECT tree FROM katalog")}
    klucze_zastanych = {}

    for numer, karta in enumerate(karty_scalone, 1):
        karta["id"] = numer
        zastany = karta["zastany"]
        if karta["tree"] not in znane:
            kolejnosc += 1
            baza.execute(
                "INSERT INTO katalog VALUES (?,?,?,?,?,0,'')",
                (karta["tree"], GRUPA_SPOZA, "", karta["rodzaj"], kolejnosc),
            )
            znane.add(karta["tree"])
        if not karta["grupa"]:
            wiersz = baza.execute(
                "SELECT grupa, podgrupa, rodzaj FROM katalog WHERE tree = ?", (karta["tree"],)
            ).fetchone()
            karta["grupa"], karta["podgrupa"], karta["rodzaj"] = wiersz

        teryt = ""
        ade = ""
        if zastany:
            klucze_zastanych[(zastany["tabela"], zastany["id"])] = numer
            teryt = zastany.get("teryt") or ""
            if zastany["tabela"] == "jednostki":
                dodatkowe = identyfikatory.get(zastany["id"])
                if dodatkowe:
                    teryt = teryt or (dodatkowe[0] or "")
                    ade = dodatkowe[1] or ""
            elif zastany["tabela"] == "urzedy":
                ade = ade_urzedow.get(zastany["id"], "")
        skrytki, doreczenia = rozbierz_skrzynki(
            karta["epuap"], karta.get("epuap_zastany", ""), karta["uwagi"]
        )
        doreczenia = doreczenia or ade
        # Pole `zrodla` zostaje puste: opis pochodzenia danych jest zakazany
        # (pkt 54), a frazy w rodzaju „drzewo katalogowe" zajmowały miejsce
        # dowodu. Dowód wartości niesie wiersz zestawu zmian.
        zrodla: list[str] = []

        baza.execute(
            "INSERT INTO karty(%s) VALUES (%s)"
            % (", ".join(POLA_KARTY_SCALANE), ",".join("?" * len(POLA_KARTY_SCALANE))),
            (
                numer,
                karta["tree"],
                (zastany or {}).get("rodzaj", ""),
                (zastany or {}).get("szczebel", ""),
                (zastany or {}).get("kategoria", ""),
                karta["nazwa"],
                karta["nazwa_glowna"],
                bez_znakow(karta["nazwa"]),
                (zastany or {}).get("nazwa_skrocona", ""),
                karta["grupa"],
                karta["podgrupa"],
                karta["rodzaj"],
                karta["ulica"],
                karta["kod_pocztowy"],
                karta["miejscowosc"],
                bez_znakow(karta["miejscowosc"]),
                karta["wojewodztwo"],
                karta["powiat"],
                (zastany or {}).get("gmina", ""),
                teryt,
                karta["telefon"],
                karta["faks"],
                karta["email"],
                karta["www"],
                skrytki,
                doreczenia,
                (zastany or {}).get("nip", ""),
                (zastany or {}).get("regon", ""),
                karta["rachunki"],
                karta["uwagi"],
                None,
                (zastany or {}).get("tabela", ""),
                (zastany or {}).get("id", ""),
                karta["zrodlo_id"],
                karta["kind"],
                karta["zrodlo_url"],
                "; ".join(zrodla),
                karta["tekst"],
            ),
        )
    return klucze_zastanych


def zwiaz_nadrzedne(baza, karty_scalone, klucze_zastanych):
    """Ustala jednostkę nadrzędną: najpierw wskazanie bazy zastanej, potem karta katalogu."""
    wedle_zrodla = {
        (k["kind"], k["zrodlo_id"]): k["id"] for k in karty_scalone if k["zrodlo_id"] is not None
    }
    zwiazane = 0
    for karta in karty_scalone:
        zastany = karta["zastany"]
        cel = None
        if zastany and zastany.get("nadrzedna"):
            cel = klucze_zastanych.get((zastany["tabela"], zastany["nadrzedna"]))
            if cel is None:
                cel = klucze_zastanych.get(("jednostki", zastany["nadrzedna"]))
            if cel is None:
                cel = klucze_zastanych.get(("urzedy", zastany["nadrzedna"]))
        for cel_zrodlo_id, cel_kind, cel_nazwa in karta["powiazania"]:
            cel_katalogu = wedle_zrodla.get((cel_kind, cel_zrodlo_id))
            baza.execute(
                "INSERT INTO powiazania VALUES (?,?,?,?)",
                (karta["id"], cel_katalogu, "jednostka odwoławcza", cel_nazwa),
            )
            if cel is None:
                cel = cel_katalogu
        if cel:
            baza.execute("UPDATE karty SET jednostka_nadrzedna_id = ? WHERE id = ?", (cel, karta["id"]))
            zwiazane += 1
    baza.execute(
        """
        INSERT INTO powiazania (instytucja_id, cel_id, rola, cel_nazwa)
        SELECT podrzedna.jednostka_nadrzedna_id, podrzedna.id, 'jednostka podległa', podrzedna.nazwa
          FROM karty AS podrzedna WHERE podrzedna.jednostka_nadrzedna_id IS NOT NULL
        """
    )
    return zwiazane


NAZWY_SPRAW = {
    "cywilny": "cywilne",
    "karny": "karne",
    "rodzinny": "rodzinne i nieletnich",
    "pracy": "z zakresu prawa pracy",
    "ubezpieczen": "z ubezpieczeń społecznych",
    "pracy_ubezpieczen": "z zakresu prawa pracy i ubezpieczeń społecznych",
    "gospodarczy": "gospodarcze",
    "ksiag_wieczystych": "ksiąg wieczystych",
    "wykonawczy": "wykonawcze",
    "penitencjarny": "penitencjarne",
    "upadlosciowy": "upadłościowe i restrukturyzacyjne",
    "krs": "gospodarcze — Krajowy Rejestr Sądowy",
    "rejestr_zastawow": "rejestru zastawów",
    "odwolawczy_cywilny": "cywilne odwoławcze",
    "odwolawczy_karny": "karne odwoławcze",
    "wizytacyjny": "wizytacyjne",
    "wlasnosci_intelektualnej": "własności intelektualnej",
    "sluzba_pracownicza": "administracyjne",
    "inny": "pozostałe",
    "sadowoadministracyjny": "sądowoadministracyjne",
    "sadowoadm_finansowy": "sądowoadministracyjne — finansowe",
    "sadowoadm_ogolny": "sądowoadministracyjne — ogólnoadministracyjne",
    "sadowoadm_gospodarczy": "sądowoadministracyjne — gospodarcze",
    "informacji_sadowej": "informacji sądowej",
    "kontroli_nadzwyczajnej": "kontroli nadzwyczajnej i spraw publicznych",
    "odpowiedzialnosci_zawodowej": "odpowiedzialności zawodowej",
    "postepowanie_przygotowawcze": "postępowania przygotowawcze",
    "przestepczosc_gospodarcza": "przestępczość gospodarcza",
    "przestepczosc_finansowo_skarbowa": "przestępczość finansowo-skarbowa",
    "cyberprzestepczosc": "cyberprzestępczość",
    "przestepczosc_zorganizowana": "przestępczość zorganizowana i korupcja",
    "wojskowy": "sprawy wojskowe",
    "postepowanie_sadowe": "postępowania sądowe",
    "organizacyjno_sadowy": "organizacyjno-sądowe",
    "grodzki": "grodzkie",
    "egzekucyjny": "egzekucyjne",
}


def nazwa_spraw(kod):
    """Zamienia kod rodzaju spraw na nazwę do wyświetlenia."""
    return NAZWY_SPRAW.get((kod or "").strip(), (kod or "").replace("_", " "))


def popraw_rodzaj_spraw(kod, nazwa_komorki):
    """Zdejmuje przypisanie odwoławcze z wydziału, który odwoławczy nie jest.

    Baza zastana oznacza tak część wydziałów pierwszej instancji; rozstrzyga
    nazwa własna wydziału, bo to ona mówi, czy wydział rozpoznaje odwołania.
    """
    kod = (kod or "").strip()
    if kod.startswith("odwolawczy_") and "odwolaw" not in bez_znakow(nazwa_komorki or ""):
        return kod[len("odwolawczy_") :]
    return kod


ODWOLAWCZE = {
    "cywilny": (("odwolaw", "cywiln"),),
    "rodzinny": (("odwolaw", "cywiln"),),
    "ksiag_wieczystych": (("odwolaw", "cywiln"),),
    "egzekucyjny": (("odwolaw", "cywiln"),),
    "karny": (("odwolaw", "karn"),),
    "wykonawczy": (("odwolaw", "karn"),),
    "gospodarczy": (("odwolaw", "gospodarcz"),),
    "pracy": (("pracy", "ubezpiecz"), ("odwolaw", "pracy")),
    "ubezpieczen": (("pracy", "ubezpiecz"), ("odwolaw", "pracy")),
}


def zloz_komorki(baza, karty_scalone, klucze_zastanych):
    """Scalá wydziały: komórki z katalogu i wydziały z bazy zastanej, po nazwie."""
    wydzialy: dict = {}
    for wiersz in baza.execute(
        """
        SELECT jednostka_id, numer, nazwa, rodzaj_spraw, ulica, COALESCE(nr_domu,''),
               kod_pocztowy, miejscowosc, telefon, faks, email, przewodniczacy
          FROM wydzialy
        """
    ):
        wydzialy.setdefault(wiersz[0], []).append(wiersz)

    numer_komorki = 0
    for karta in karty_scalone:
        zastany = karta["zastany"]
        z_bazy = wydzialy.get(zastany["id"], []) if zastany and zastany["tabela"] == "jednostki" else []
        wedle_nazwy = {}
        for komorka in karta["komorki"]:
            klucz = bez_znakow(komorka[1]).replace("wydzial", "").strip()
            wedle_nazwy[klucz] = {
                "numer": "",
                "nazwa": komorka[1],
                "rodzaj_spraw": "",
                "ulica": komorka[2],
                "kod_pocztowy": komorka[3],
                "miejscowosc": komorka[4],
                "telefon": komorka[5],
                "faks": komorka[6],
                "email": komorka[7],
                "www": komorka[8],
                "przewodniczacy": "",
                "uwagi": komorka[9],
                "zrodla": "drzewo katalogowe",
            }
        for wiersz in z_bazy:
            nazwa_pelna = ("%s %s" % (wiersz[1] or "", wiersz[2] or "")).strip()
            klucz = bez_znakow(nazwa_pelna).replace("wydzial", "").strip()
            istniejaca = wedle_nazwy.get(klucz)
            if istniejaca is None:
                for zapisany_klucz, zapisana in wedle_nazwy.items():
                    if zapisany_klucz and (zapisany_klucz in klucz or klucz in zapisany_klucz):
                        istniejaca = zapisana
                        break
            if istniejaca is None:
                wedle_nazwy[klucz] = {
                    "numer": wiersz[1] or "",
                    "nazwa": nazwa_pelna,
                    "rodzaj_spraw": wiersz[3] or "",
                    "ulica": " ".join(x for x in (wiersz[4], wiersz[5]) if x).strip(),
                    "kod_pocztowy": wiersz[6] or "",
                    "miejscowosc": wiersz[7] or "",
                    "telefon": wiersz[8] or "",
                    "faks": wiersz[9] or "",
                    "email": wiersz[10] or "",
                    "www": "",
                    "przewodniczacy": wiersz[11] or "",
                    "uwagi": "",
                    "zrodla": "baza zastana",
                }
            else:
                istniejaca["numer"] = istniejaca["numer"] or (wiersz[1] or "")
                istniejaca["rodzaj_spraw"] = istniejaca["rodzaj_spraw"] or (wiersz[3] or "")
                istniejaca["przewodniczacy"] = istniejaca["przewodniczacy"] or (wiersz[11] or "")
                istniejaca["telefon"] = istniejaca["telefon"] or (wiersz[8] or "")
                istniejaca["email"] = istniejaca["email"] or (wiersz[10] or "")
                istniejaca["zrodla"] = "drzewo katalogowe; baza zastana"

        for komorka in wedle_nazwy.values():
            numer_komorki += 1
            komorka["rodzaj_spraw"] = popraw_rodzaj_spraw(komorka["rodzaj_spraw"], komorka["nazwa"])
            baza.execute(
                "INSERT INTO komorki VALUES (%s)" % ",".join("?" * 19),
                (
                    numer_komorki,
                    karta["id"],
                    komorka["numer"],
                    komorka["nazwa"],
                    bez_znakow(komorka["nazwa"]),
                    komorka["rodzaj_spraw"],
                    nazwa_spraw(komorka["rodzaj_spraw"]),
                    komorka["ulica"],
                    komorka["kod_pocztowy"],
                    komorka["miejscowosc"],
                    komorka["telefon"],
                    komorka["faks"],
                    komorka["email"],
                    komorka["www"],
                    komorka["przewodniczacy"],
                    komorka["uwagi"],
                    None,
                    None,
                    komorka["zrodla"],
                ),
            )
    return numer_komorki


def wskaz_odwolawcze(baza):
    """Dla wydziału sądu wskazuje wydział odwoławczy jednostki nadrzędnej.

    Wskazanie stawia się tylko wtedy, gdy w sądzie nadrzędnym stoi wydział
    nazwany odwoławczym (albo wydział pracy i ubezpieczeń społecznych, który
    odwołania w sprawach pracowniczych rozpoznaje). Wydział pierwszej instancji
    sądu nadrzędnego nigdy nie jest celem wskazania.
    """
    wskazane = 0
    zapytanie = """
        SELECT k.id, k.rodzaj_spraw, k.nazwa_norm, i.jednostka_nadrzedna_id,
               k.miejscowosc, i.miejscowosc
          FROM komorki AS k JOIN karty AS i ON i.id = k.instytucja_id
         WHERE i.jednostka_nadrzedna_id IS NOT NULL AND i.rodzaj_zastany = 'sad'
    """
    for komorka_id, rodzaj_spraw, nazwa_norm, nadrzedna, miasto_komorki, miasto_sadu in baza.execute(
        zapytanie
    ).fetchall():
        wzorce = ODWOLAWCZE.get(rodzaj_spraw or "")
        if not wzorce:
            for klucz, wartosc in ODWOLAWCZE.items():
                if klucz.replace("_", " ") in (nazwa_norm or ""):
                    wzorce = wartosc
                    break
        baza.execute(
            "UPDATE komorki SET jednostka_odwolawcza_id = ? WHERE id = ?", (nadrzedna, komorka_id)
        )
        if not wzorce or bez_znakow(miasto_komorki or "") != bez_znakow(miasto_sadu or ""):
            continue
        if "odwolaw" in (nazwa_norm or ""):
            continue
        cel = None
        for czlony in wzorce:
            warunek = " AND ".join("nazwa_norm LIKE '%' || ? || '%'" for _ in czlony)
            cel = baza.execute(
                "SELECT id FROM komorki WHERE instytucja_id = ? AND %s ORDER BY LENGTH(nazwa) LIMIT 1"
                % warunek,
                (nadrzedna, *czlony),
            ).fetchone()
            if cel:
                break
        if cel:
            baza.execute(
                "UPDATE komorki SET komorka_odwolawcza_id = ? WHERE id = ?", (cel[0], komorka_id)
            )
            wskazane += 1
    return wskazane


def przenies_osoby(baza, klucze_zastanych):
    numer = 0
    for wiersz in baza.execute(
        """
        SELECT tabela, jednostka_id, funkcja, tytul, imie, nazwisko, od_kiedy, telefon, email, zrodlo_url
          FROM osoby_funkcyjne
        """
    ).fetchall():
        cel = klucze_zastanych.get((wiersz[0], wiersz[1]))
        if cel is None:
            continue
        czy_kieruje, funkcja_norm = kieruje(wiersz[2])
        numer += 1
        baza.execute(
            "INSERT INTO osoby VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                numer,
                cel,
                nazwa_funkcji(wiersz[2]),
                funkcja_norm,
                czy_kieruje,
                wiersz[3] or "",
                wiersz[4] or "",
                wiersz[5] or "",
                wiersz[6] or "",
                wiersz[7] or "",
                wiersz[8] or "",
                wiersz[9] or "",
            ),
        )
    baza.execute(
        """
        DELETE FROM osoby WHERE id IN (
            SELECT id FROM (
                SELECT id, ROW_NUMBER() OVER (
                    PARTITION BY instytucja_id, imie, nazwisko, kieruje
                    ORDER BY (funkcja = LOWER(funkcja)) ASC, LENGTH(funkcja) DESC
                ) AS lp FROM osoby WHERE kieruje = 1
            ) WHERE lp > 1
        )
        """
    )
    return numer


def dolacz_kierownictwo(baza, katalog_zrodel):
    """Dokłada prezesów, wiceprezesów i dyrektorów sądów odczytanych ze stron sądów."""
    if not katalog_zrodel or not os.path.isdir(katalog_zrodel):
        return 0
    wedle_klucza: dict = {}
    for wiersz in baza.execute("SELECT id, nazwa, miejscowosc FROM karty WHERE rodzaj_zastany = 'sad' OR tree LIKE 'ws%' OR tree IN ('sn_4','nsa_6','sadyadmin_5')"):
        wedle_klucza.setdefault(klucz_nazwy(wiersz[1]), wiersz[0])
    numer = baza.execute("SELECT COALESCE(MAX(id),0) FROM osoby").fetchone()[0]
    dolozonych = 0
    for plik in sorted(glob.glob(os.path.join(katalog_zrodel, "*.jsonl"))):
        with open(plik, encoding="utf-8") as strumien:
            wiersze = strumien.readlines()
        for wiersz in wiersze:
            rekord = json.loads(wiersz)
            cel = wedle_klucza.get(klucz_nazwy(rekord["nazwa"], ""))
            if cel is None:
                continue
            for osoba in rekord.get("osoby") or []:
                istnieje = baza.execute(
                    "SELECT 1 FROM osoby WHERE instytucja_id = ? AND funkcja_norm = ?",
                    (cel, bez_znakow(osoba["funkcja"])),
                ).fetchone()
                if istnieje:
                    continue
                numer += 1
                dolozonych += 1
                baza.execute(
                    "INSERT INTO osoby VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        numer,
                        cel,
                        osoba["funkcja"],
                        bez_znakow(osoba["funkcja"]),
                        1 if osoba["funkcja"] == "Prezes Sądu" else 0,
                        "",
                        osoba["imie"],
                        osoba["nazwisko"],
                        "",
                        "",
                        "",
                        osoba.get("zrodlo_url", ""),
                    ),
                )
    return dolozonych


def przenies_wlasciwosc(baza, klucze_zastanych):
    numer = 0
    zakresy = {
        w[0]: (w[1], w[2])
        for w in baza.execute("SELECT jednostka_id, zakres_spraw, rodzaje_spraw FROM zakres_spraw_jednostki")
    }
    for tabela, zapytanie in (
        (
            "jednostki",
            "SELECT jednostka_id, rodzaj_obszaru, nazwa_obszaru, teryt FROM wlasciwosc_miejscowa",
        ),
        (
            "urzedy",
            "SELECT urzad_id, rodzaj_obszaru, nazwa_obszaru, teryt FROM urzedy_wlasciwosc_miejscowa",
        ),
    ):
        for wiersz in baza.execute(zapytanie).fetchall():
            cel = klucze_zastanych.get((tabela, wiersz[0]))
            if cel is None:
                continue
            numer += 1
            # Wstawienie nazwane (nie pozycyjne) — kolumny wskazane wprost (pkt 13).
            baza.execute(
                "INSERT INTO wlasciwosc (instytucja_id, obszar, rodzaj_obszaru, teryt, zakres) "
                "VALUES (?,?,?,?,?)",
                (cel, wiersz[2] or "", nazwa_obszaru(wiersz[1]), wiersz[3] or "", ""),
            )
    for jednostka_id, (zakres, rodzaje) in zakresy.items():
        cel = klucze_zastanych.get(("jednostki", jednostka_id))
        if cel is None:
            continue
        # Właściwość rzeczowa idzie do osobnej tabeli (pkt 14); tablicę JSON rodzajów
        # spraw wydzielamy do pola ustrukturyzowanego `zakres_dane` (pkt 13).
        opis, dane = rozdziel_zakres(("%s %s" % (zakres or "", rodzaje or "")).strip())
        baza.execute(
            "INSERT INTO wlasciwosc_rzeczowa (instytucja_id, obszar, teryt, zakres, zakres_dane) "
            "VALUES (?,?,?,?,?)",
            (cel, "", "", opis, dane),
        )
    return numer


# Kolejność ma znaczenie wyłącznie porządkujące: wedle niej układa się wykaz
# organów przy karcie. Wykaz nie jest zamknięty — `rodzaje_wlasciwe` dokłada do
# niego każdy rodzaj, który ma w `wlasciwosc` obszar gminny. Zamknięty odcinał
# rolę „właściwa dla siedziby" od sądów okręgowych, prokuratur okręgowych,
# regionalnych, apelacyjnych i urzędów dzielnic — czyli od pięciu rodzajów,
# o których baza wiedziała wszystko, a karta gminy milczała.
RODZAJE_WLASCIWE = (
    "Sądy rejonowe",
    "Prokuratury rejonowe",
    "Urzędy skarbowe",
    "Starostwa powiatowe",
    "Urzędy gmin",
    "Urzędy miast na prawach powiatu",
    "Urzędy stanu cywilnego",
    "Powiatowe Centra Pomocy Rodzinie",
    "Ośrodki pomocy społecznej",
    "Powiatowe Urzędy Pracy",
    "Powiatowe zespoły do spraw orzekania o stopniu niepełnosprawności",
    "Powiatowe inspektoraty nadzoru budowlanego",
    "Samorządowe kolegia odwoławcze",
)


# Sufit odesłań na kartę. Po rozszerzeniu wykazu rodzajów o sądy i prokuratury
# wyższych szczebli dawne 12 ucinało wykaz w dużym mieście dokładnie na tych
# rodzajach, które dopiero co doszły — porządek jest wedle wagi rodzaju.
SUFIT_ODESLAN = 24


def rodzaje_wlasciwe(baza):
    """Rodzaje organów, dla których wolno wystawić odesłanie właściwości.

    Podstawą jest obecność obszaru gminnego w `wlasciwosc`: rodzaj, o którego
    właściwości baza nic nie wie, nie ma prawa trafić do wykazu przy karcie
    gminy. Rodzaje spoza wykazu porządkującego idą na koniec, alfabetycznie.
    """
    z_bazy = {
        w[0]
        for w in baza.execute(
            """
            SELECT DISTINCT k.rodzaj FROM wlasciwosc AS w JOIN karty AS k ON k.id = w.instytucja_id
             WHERE w.rodzaj_obszaru IN ('gmina', 'miejscowość', 'dzielnica') AND k.rodzaj <> ''
            """
        )
    }
    kolejnosc = list(RODZAJE_WLASCIWE) + sorted(z_bazy - set(RODZAJE_WLASCIWE))
    return {rodzaj: numer for numer, rodzaj in enumerate(kolejnosc) if rodzaj in z_bazy}


def zwiaz_obszary(baza, prog=0.6, sufit=16):
    """Wiąże jednostki o zbieżnym obszarze właściwości — sąd z prokuraturą, urząd z urzędem.

    Podstawą jest wykaz gmin, nie hierarchia: dwie jednostki różnych rodzajów,
    których obszary pokrywają się w co najmniej `prog` części, dostają wzajemne
    odesłanie. Dzięki temu karta sądu rejonowego prowadzi do prokuratury
    rejonowej tego obszaru, a karta gminy do urzędów dla niej właściwych.
    """
    obszary: dict = {}
    for instytucja_id, teryt, obszar in baza.execute(
        """
        SELECT instytucja_id, teryt, obszar FROM wlasciwosc
         WHERE obszar <> '' AND rodzaj_obszaru IN ('gmina', 'miejscowość', 'dzielnica')
        """
    ):
        klucz = (teryt or "")[:7] or bez_znakow(obszar)
        obszary.setdefault(instytucja_id, set()).add(klucz)

    wedle_terytu: dict = {}
    for instytucja_id, klucze in obszary.items():
        for klucz in klucze:
            wedle_terytu.setdefault(klucz, []).append(instytucja_id)

    rodzaje = dict(baza.execute("SELECT id, rodzaj FROM karty"))
    nazwy = dict(baza.execute("SELECT id, nazwa FROM karty"))
    waga = rodzaje_wlasciwe(baza)
    zwiazanych = 0
    for instytucja_id, klucze in obszary.items():
        wspolne: dict = {}
        for klucz in klucze:
            for sasiad in wedle_terytu.get(klucz, ()):
                if sasiad != instytucja_id:
                    wspolne[sasiad] = wspolne.get(sasiad, 0) + 1
        zbiezne = []
        nadrzedne_obszarem = []
        for sasiad, ile in wspolne.items():
            if rodzaje.get(sasiad) == rodzaje.get(instytucja_id):
                continue
            moje = ile / len(klucze)
            jego = ile / len(obszary[sasiad])
            if min(moje, jego) >= prog:
                zbiezne.append((min(moje, jego), sasiad))
            elif moje >= 0.9 and rodzaje.get(sasiad) in waga:
                nadrzedne_obszarem.append((waga[rodzaje[sasiad]], nazwy.get(sasiad, ""), sasiad))
        zbiezne.sort(reverse=True)
        wpisane = set()
        for _, sasiad in zbiezne[:sufit]:
            wpisane.add(sasiad)
            baza.execute(
                "INSERT INTO powiazania VALUES (?,?,?,?)",
                (instytucja_id, sasiad, "obszar zbieżny", nazwy.get(sasiad, "")),
            )
            zwiazanych += 1
        nadrzedne_obszarem.sort()
        for _, _, sasiad in nadrzedne_obszarem[:SUFIT_ODESLAN]:
            if sasiad in wpisane:
                continue
            baza.execute(
                "INSERT INTO powiazania VALUES (?,?,?,?)",
                (instytucja_id, sasiad, "właściwa dla obszaru", nazwy.get(sasiad, "")),
            )
            zwiazanych += 1

    for instytucja_id, teryt, gmina in baza.execute(
        """
        SELECT id, teryt_siedziby, gmina FROM karty
         WHERE id NOT IN (SELECT DISTINCT instytucja_id FROM wlasciwosc)
           AND (teryt_siedziby <> '' OR gmina <> '')
        """
    ).fetchall():
        klucz = (teryt or "")[:7] or bez_znakow(gmina)
        wlasciwe = sorted(
            (
                x
                for x in wedle_terytu.get(klucz, ())
                if x != instytucja_id and rodzaje.get(x) in waga
            ),
            key=lambda x: (waga[rodzaje[x]], nazwy.get(x, "")),
        )
        for sasiad in wlasciwe[:SUFIT_ODESLAN]:
            baza.execute(
                "INSERT INTO powiazania VALUES (?,?,?,?)",
                (instytucja_id, sasiad, "właściwa dla siedziby", nazwy.get(sasiad, "")),
            )
            zwiazanych += 1
    return zwiazanych


def przenies_rachunki(baza, klucze_zastanych, karty_scalone):
    numer = 0
    for karta in karty_scalone:
        for rachunek in rozbierz_rachunki(karta["rachunki"]):
            numer += 1
            baza.execute(
                "INSERT INTO rachunki VALUES (?,?,?,?)",
                (karta["id"], rachunek["rodzaj"], rachunek["numer"], rachunek["opis"]),
            )
    for wiersz in baza.execute(
        "SELECT urzad_id, rodzaj_rachunku, numer_rachunku, nazwa_urzedu FROM urzedy_rachunki"
    ).fetchall():
        cel = klucze_zastanych.get(("urzedy", wiersz[0]))
        if cel is None:
            continue
        numer += 1
        baza.execute(
            "INSERT INTO rachunki VALUES (?,?,?,?)", (cel, wiersz[1] or "", wiersz[2] or "", wiersz[3] or "")
        )
    return numer


WAGI = {"nazwa": 8, "rodzaj": 5, "grupa": 3, "miejscowosc": 6, "adres": 2, "osoba": 4, "tekst": 1}

SZUM_TEKSTU = {
    "https", "http", "www", "com", "pl", "eu", "org", "net", "gov", "html", "htm", "php",
    "tel", "fax", "faks", "email", "mail", "gmail", "src", "href", "img", "script", "style",
    "new", "var", "function", "document", "window", "async", "await", "return", "true", "false",
    "google", "analytics", "gtag", "copyright", "cookie", "cookies", "javascript", "css",
    "48", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023",
    "katalogowego", "drzewa", "spoza", "instytucje",
}
ADRES_SIECIOWY = re.compile(r"^(?:[0-9a-f]{6,}|[0-9]{4,}|[a-z]{1,2}[0-9]+)$")


def smiec(slowo, pole):
    """Pole `tekst` to zlepek treści stron: krótkie żetony są w nim resztkami
    znaczników i skryptów, nigdy nazwą, po której ktoś szuka."""
    if pole != "tekst":
        return False
    return len(slowo) < 4 or slowo in SZUM_TEKSTU or bool(ADRES_SIECIOWY.match(slowo))


def zindeksuj(baza):
    """Indeks słowny i pełnotekstowy nad scalonymi kartami."""
    from kod.szukaj.normalizacja import klucz, slowa  # noqa: PLC0415

    wagi_slow: dict = {}
    pelne = set()
    komorki: dict = {}
    for wiersz in baza.execute("SELECT instytucja_id, nazwa, rodzaj_spraw FROM komorki"):
        komorki.setdefault(wiersz[0], []).append("%s %s" % (wiersz[1] or "", wiersz[2] or ""))
    osoby: dict = {}
    for wiersz in baza.execute("SELECT instytucja_id, funkcja, imie, nazwisko FROM osoby"):
        osoby.setdefault(wiersz[0], []).append(
            "%s %s %s" % (wiersz[1] or "", wiersz[2] or "", wiersz[3] or "")
        )
    obszary: dict = {}
    for wiersz in baza.execute("SELECT instytucja_id, obszar FROM wlasciwosc WHERE obszar <> ''"):
        obszary.setdefault(wiersz[0], []).append(wiersz[1])

    zapytanie = """
        SELECT id, nazwa, rodzaj, grupa, podgrupa, miejscowosc, wojewodztwo, powiat, gmina,
               ulica, kod_pocztowy, telefon, email, www, nip, regon, teryt_siedziby, tekst
          FROM karty
    """
    for wiersz in baza.execute(zapytanie).fetchall():
        ident = wiersz[0]
        tresc_osob = " ".join(osoby.get(ident, []))
        zrodla = (
            (wiersz[1], "nazwa"),
            (wiersz[2], "rodzaj"),
            ("%s %s" % (wiersz[3], wiersz[4]), "grupa"),
            ("%s %s %s %s" % (wiersz[5], wiersz[6], wiersz[7], wiersz[8]), "miejscowosc"),
            ("%s %s" % (wiersz[9], wiersz[10]), "adres"),
            (tresc_osob, "osoba"),
            (" ".join(komorki.get(ident, [])), "tekst"),
            (" ".join(obszary.get(ident, [])), "tekst"),
            ("%s %s %s %s %s %s" % (wiersz[11], wiersz[12], wiersz[13], wiersz[14], wiersz[15], wiersz[16]), "tekst"),
            (wiersz[17], "tekst"),
        )
        for tresc, pole in zrodla:
            waga = WAGI[pole]
            for slowo in set(slowa(tresc)):
                if len(slowo) < 2 or smiec(slowo, pole):
                    continue
                para = (klucz(slowo), ident)
                wagi_slow[para] = max(wagi_slow.get(para, 0), waga)
                if pole in ("nazwa", "miejscowosc", "rodzaj", "osoba", "adres"):
                    pelne.add((slowo, ident))
        # Treść idzie do indeksu bez znaków diakrytycznych, bo tokenizator
        # `remove_diacritics 2` nie składa polskiego „ł" do „l" — indeks trzymałby
        # „odwoławcze", a silnik pytał o „odwolawcze" i mijał się z większością
        # polskich nazw urzędowych. Obie strony muszą mówić tym samym alfabetem.
        baza.execute(
            "INSERT INTO karty_szukaj(rowid, nazwa, miejscowosc, rodzaj, osoby, tresc) VALUES (?,?,?,?,?,?)",
            (
                ident,
                bez_znakow(wiersz[1]),
                bez_znakow("%s %s %s" % (wiersz[5], wiersz[7], wiersz[8])),
                bez_znakow("%s %s %s" % (wiersz[2], wiersz[3], wiersz[4])),
                bez_znakow(tresc_osob),
                bez_znakow("%s %s" % (" ".join(komorki.get(ident, [])), wiersz[17] or "")),
            ),
        )
    baza.executemany("INSERT INTO slowa VALUES (?,?,?)", [(k, i, w) for (k, i), w in wagi_slow.items()])
    baza.executemany("INSERT INTO slowa_pelne VALUES (?,?)", sorted(pelne))
    return len(wagi_slow)


def wersja_regul():

    odcisk = hashlib.sha256(
        ("%s|%d|%s|%s" % (WERSJA_REGUL, DLUGOSC_KLUCZA,
                          ",".join(sorted(KONCOWKI)), ",".join(sorted(NIETYKALNE))
                          )).encode("utf-8")
    ).hexdigest()[:12]
    return odcisk


WYDAWCA = (
    ("wydawca", "Danaco LEX"),
    ("prawa", "© Danaco Holding Group"),
    ("witryna", "danaco-lex.pl"),
    ("produkt", "Danaco LEX — repozytorium instytucji"),
)


# Wersja schematu scalonej bazy (pkt 36). Rośnie przy każdej zmianie kształtu
# tabel scalonych; usługa przy starcie porównuje ją z bazą (pkt 98). Zapisywana
# w metryce, a pełny DDL w jednym pliku: kod/usluga/schemat.sql.
WERSJA_SCHEMATU = "2026.09.19.1"


# Tabele scalone bez klucza naturalnego, w których zdarzają się dokładne dublety
# wierszy. Scalamy je bez utraty treści i zakładamy UNIQUE (pkt 18). Pisze do
# nich wyłącznie ten moduł, więc UNIQUE nie koliduje z korektami.
UNIKALNE_SCALONE = {
    "powiazania": ("instytucja_id", "cel_id", "rola", "cel_nazwa"),
    "rachunki": ("instytucja_id", "rodzaj_rachunku", "numer", "opis"),
    "komorki": ("instytucja_id", "numer", "nazwa"),
    "wlasciwosc": ("instytucja_id", "obszar", "rodzaj_obszaru", "teryt"),
}


def scal_dublety_i_zaloz_unique(baza):
    """Usuwa dokładne dublety wierszy i zakłada na nich UNIQUE (pkt 18).

    Klucz obejmuje NULL-e przez IFNULL — inaczej dwa wiersze z pustym kluczem
    UNIQUE traktuje jako różne i dublet zostaje. Indeksy noszą te same nazwy co
    w `kod/usluga/schemat.sql` (ux_*_tresc), więc oba tory zakładają je tak samo.
    """
    usuniete = {}
    for tabela, kolumny in UNIKALNE_SCALONE.items():
        grupa = ", ".join("IFNULL(%s,'')" % k for k in kolumny)
        usuniete[tabela] = baza.execute(
            'DELETE FROM "%s" WHERE rowid NOT IN '
            '(SELECT MIN(rowid) FROM "%s" GROUP BY %s)' % (tabela, tabela, grupa)
        ).rowcount
        baza.execute(
            'CREATE UNIQUE INDEX IF NOT EXISTS "ux_%s_tresc" ON "%s" (%s)'
            % (tabela, tabela, grupa)
        )
    return usuniete


def zasil_metryke(baza, dzien=""):
    """Znak wydawcy jako metryka bazy, nie jako treść kart.

    Wolters Kluwer trzymał swoją notę w treści każdej karty i przez to wpadła mu
    do indeksu — zapytanie o nazwę wydawcy zwracało wszystkie instytucje. Nasz
    znak wychodzi w odpowiedziach usługi i w stopce podglądu, a warstwa
    indeksowa pozostaje czysta.
    """
    baza.executemany("INSERT OR REPLACE INTO metryka VALUES (?,?)", WYDAWCA)
    baza.execute(
        "INSERT OR REPLACE INTO metryka VALUES ('indeks_wersja', ?)", (wersja_regul(),))
    baza.execute(
        "INSERT OR REPLACE INTO metryka VALUES ('schemat_wersja', ?)", (WERSJA_SCHEMATU,))
    if dzien:
        baza.execute("INSERT OR REPLACE INTO metryka VALUES ('stan_na', ?)", (dzien,))


# Słowa pomijane przy budowie akronimu — nie niosą znaczenia odróżniającego.
SZUM_AKRONIMU = {
    "i", "w", "we", "do", "dla", "na", "ds", "spraw", "oraz", "z", "ze",
    "przy", "o", "po", "pod", "nad",
}
NAJKROTSZY_AKRONIM = 3


def akronim(rodzaj, bez_znakow_fn):
    """Skrót z pierwszych liter wyrazów znaczących nazwy rodzaju.

    „Wojewódzkie ośrodki ruchu drogowego" → „word". Dzięki temu dopisanie
    rodzaju do katalogu dopisuje też jego skrót — dotąd wykaz skrótów był
    wpisany ręcznie i nowy rodzaj zostawał bez niego.

    Akronimy krótsze niż trzy znaki odrzucamy: dwuliterowe wchodzą w kolizje
    ze słowami nietykalnymi i z prawdziwymi skrótami urzędowymi.
    """
    czlony = [c for c in bez_znakow_fn(rodzaj or "").split() if c not in SZUM_AKRONIMU]
    skrot = "".join(c[0] for c in czlony if c)
    return skrot if len(skrot) >= NAJKROTSZY_AKRONIM else ""


# Podpowiedź liczona na żywo bierze do 4 000 kandydatów z `slowa_pelne`
# i ocenia każdego w Pythonie — 11–20 ms przy każdym naciśnięciu klawisza,
# czyli najdroższa trasa usługi. Tutaj liczymy to raz, przy składaniu bazy.
SCHEMAT_PODPOWIEDZI = """
CREATE TABLE IF NOT EXISTS przedrostki_nazw (
    przedrostek TEXT NOT NULL,
    instytucja_id INTEGER NOT NULL,
    ranga REAL NOT NULL,
    PRIMARY KEY (przedrostek, instytucja_id)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS i_przedrostki_ranga
    ON przedrostki_nazw(przedrostek, ranga);
"""

# Ile pierwszych liter słowa zapamiętujemy. Cztery wystarczają: dłuższy
# przedrostek i tak zawęża zbiór na tyle, że liczenie na żywo jest tanie.
DLUGOSC_PRZEDROSTKA = 4
NAJKROTSZY_PRZEDROSTEK_PODPOWIEDZI = 2
# Ile kart trzymamy na jeden przedrostek. Podpowiedź pokazuje najwyżej
# kilkanaście pozycji, więc głębszy ogon jest tylko objętością.
SUFIT_NA_PRZEDROSTEK = 40


def zbuduj_przedrostki(baza):
    """Materializuje ranking podpowiedzi dla przedrostków nazw i miejscowości.

    Ranga koduje to, co dotąd liczone było przy każdym naciśnięciu klawisza:
    czy słowo zaczyna nazwę, czy zaczyna miejscowość, jak długa jest nazwa.
    Im wyższa, tym wyżej pozycja.
    """
    from kod.szukaj.normalizacja import bez_znakow, slowa  # noqa: PLC0415

    baza.executescript(SCHEMAT_PODPOWIEDZI)
    baza.execute("DELETE FROM przedrostki_nazw")
    najlepsze: dict = {}
    for ident, nazwa, miejscowosc in baza.execute(
        "SELECT id, IFNULL(nazwa_norm, ''), IFNULL(miejscowosc_norm, '') FROM karty"
    ):
        slowa_nazwy = slowa(nazwa)
        dlugosc = max(len(nazwa), 1)
        for pozycja, slowo in enumerate(slowa_nazwy):
            if len(slowo) < NAJKROTSZY_PRZEDROSTEK_PODPOWIEDZI:
                continue
            ranga = 6.0 if pozycja == 0 else 3.0
            ranga += 40.0 / dlugosc
            for dlugosc_przedrostka in range(
                    NAJKROTSZY_PRZEDROSTEK_PODPOWIEDZI,
                    min(len(slowo), DLUGOSC_PRZEDROSTKA) + 1):
                klucz = (slowo[:dlugosc_przedrostka], ident)
                najlepsze[klucz] = max(najlepsze.get(klucz, 0.0), ranga)
        for slowo in slowa(bez_znakow(miejscowosc)):
            if len(slowo) < NAJKROTSZY_PRZEDROSTEK_PODPOWIEDZI:
                continue
            for dlugosc_przedrostka in range(
                    NAJKROTSZY_PRZEDROSTEK_PODPOWIEDZI,
                    min(len(slowo), DLUGOSC_PRZEDROSTKA) + 1):
                klucz = (slowo[:dlugosc_przedrostka], ident)
                najlepsze[klucz] = max(najlepsze.get(klucz, 0.0), 4.0 + 40.0 / dlugosc)

    # Przycinamy ogon: na jeden przedrostek zostaje tylu kandydatów, ilu
    # podpowiedź może pokazać z zapasem na odsiew wcześniejszymi członami.
    wedle_przedrostka: dict = {}
    for (przedrostek, ident), ranga in najlepsze.items():
        wedle_przedrostka.setdefault(przedrostek, []).append((ranga, ident))
    wiersze = []
    for przedrostek, wykaz in wedle_przedrostka.items():
        wykaz.sort(key=lambda x: (-x[0], x[1]))
        wiersze += [(przedrostek, ident, ranga)
                    for ranga, ident in wykaz[:SUFIT_NA_PRZEDROSTEK]]
    baza.executemany(
        "INSERT OR REPLACE INTO przedrostki_nazw VALUES (?,?,?)", wiersze)
    return len(wiersze)


def zasil_skroty_z_katalogu(baza):
    """Dokłada skróty rodzajów katalogowych do tabeli `skroty`.

    Nie nadpisuje skrótów wpisanych ręcznie: te są rozstrzygnięciem
    redakcyjnym i wygrywają z akronimem wyliczonym.
    """
    from kod.szukaj.normalizacja import bez_znakow  # noqa: PLC0415

    istniejace = {w[0] for w in baza.execute("SELECT skrot FROM skroty")}
    dodane = 0
    for (rodzaj,) in baza.execute("SELECT DISTINCT rodzaj FROM katalog WHERE rodzaj <> ''"):
        skrot = akronim(rodzaj, bez_znakow)
        if not skrot or skrot in istniejace:
            continue
        baza.execute(
            "INSERT OR IGNORE INTO skroty(skrot, rozwiniecie, uwaga) VALUES (?,?,?)",
            (skrot, bez_znakow(rodzaj), "akronim rodzaju katalogowego"))
        istniejace.add(skrot)
        dodane += 1
    return dodane


def zasil_skroty(baza):
    """Przenosi wykaz skrótów z silnika do bazy, żeby nie było dwóch prawd."""
    from kod.szukaj.silnik import SKROTY_WBUDOWANE  # noqa: PLC0415

    baza.executemany("INSERT OR IGNORE INTO skroty VALUES (?,?,'')", SKROTY_WBUDOWANE)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--katalogowa", required=True)
    parser.add_argument("--zastana", required=True)
    parser.add_argument("--baza", required=True)
    parser.add_argument("--kierownictwo", default="")
    # Katalog źródeł, z którego bierze się dzień stanu bazy (metryka `stan_na`).
    # Bez niego `main()` wywracał się na `argumenty.zrodla` — trasa nie miała
    # nigdy testu dymnego (pkt 19). Pusty znaczy: nie ustawiaj `stan_na`.
    parser.add_argument("--zrodla", default="")
    argumenty = parser.parse_args()

    for ogon in ("", "-wal", "-shm"):
        if os.path.exists(argumenty.baza + ogon):
            os.remove(argumenty.baza + ogon)
    baza = sqlite3.connect(argumenty.baza)
    baza.executescript(SCHEMAT)
    mapa = wczytaj_mape()
    przenies_zastane(baza, argumenty.zastana)
    karty, komorki_katalogu, powiazania_katalogu = wczytaj_katalogowe(baza, argumenty.katalogowa)
    karty_scalone = zloz_karty(baza, mapa, karty, komorki_katalogu, powiazania_katalogu)
    klucze_zastanych = zapisz_karty(baza, karty_scalone, mapa)
    zwiazane = zwiaz_nadrzedne(baza, karty_scalone, klucze_zastanych)
    komorek = zloz_komorki(baza, karty_scalone, klucze_zastanych)
    odwolawczych = wskaz_odwolawcze(baza)
    osob = przenies_osoby(baza, klucze_zastanych)
    kierownictwa = dolacz_kierownictwo(baza, argumenty.kierownictwo)
    obszarow = przenies_wlasciwosc(baza, klucze_zastanych)
    rachunkow = przenies_rachunki(baza, klucze_zastanych, karty_scalone)
    obszarowych = zwiaz_obszary(baza)
    dublety = scal_dublety_i_zaloz_unique(baza)
    baza.execute(
        # Liczymy z tablicy przynależności: jednostka bywa w dwóch gałęziach
        # naraz, a kolumna `tree` karty zna tylko jedną z nich.
        "UPDATE katalog SET liczba ="
        " (SELECT COUNT(*) FROM karty_katalog WHERE karty_katalog.tree = katalog.tree)"
    )
    wpisow = zindeksuj(baza)
    # Przedrostki podpowiedzi liczone raz przy składaniu bazy. Dotąd stały poza
    # potokiem (pkt 22): produkcja trzymała je nieodświeżone, bo nic ich nie
    # przeliczało przy każdym biegu. Teraz są częścią głównej trasy.
    przedrostkow = zbuduj_przedrostki(baza)
    zasil_skroty(baza)
    # Dzień stanu bazy z przedrostka nazwy katalogu pobrania (RRRR-MM-DD-...).
    # Dawniej dzielone po członie „-lex" z nazwy porzuconego serwisu — nazwa
    # innego źródła dawała wtedy cały basename zamiast daty.
    dopasowanie = re.match(r"(\d{4}-\d{2}-\d{2})",
                           os.path.basename(argumenty.zrodla)) if argumenty.zrodla else None
    dzien = dopasowanie.group(1) if dopasowanie else ""
    zasil_metryke(baza, dzien)
    baza.commit()
    baza.execute("VACUUM")
    baza.close()

    z_obu = sum(1 for k in karty_scalone if k["katalog_id"] and k["zastany"])
    print(
        json.dumps(
            {
                "karty": len(karty_scalone),
                "z_obu_warstw": z_obu,
                "tylko_katalog": sum(1 for k in karty_scalone if k["katalog_id"] and not k["zastany"]),
                "tylko_zastana": sum(1 for k in karty_scalone if not k["katalog_id"]),
                "komorki": komorek,
                "wydzialy_z_odwolawczym": odwolawczych,
                "osoby": osob,
                "kierownictwo_sadow": kierownictwa,
                "obszary_wlasciwosci": obszarow,
                "rachunki": rachunkow,
                "powiazania_obszarowe": obszarowych,
                "jednostki_z_nadrzedna": zwiazane,
                "wpisy_indeksu": wpisow,
                "przedrostki_podpowiedzi": przedrostkow,
                "dublety_scalone": dublety,
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
