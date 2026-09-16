#!/usr/bin/env python3
"""Repozytorium instytucji — drzewo zakładek do ręcznego klikania, bez serwera.

Po co to
--------
Baza instytucji nie jest zbiorem do zapytań SQL, tylko materiałem, po którym człowiek chodzi:
szuka sądu, do którego ma wnieść pozew, urzędu skarbowego właściwego dla klienta, komornika
przy danym sądzie rejonowym. Dlatego wyjściem jest drzewo katalogów w HTML — otwierasz
`index.html` z dysku i klikasz. Żadnego serwera, żadnej bazy.

Trzy drzewa prowadzą do tego samego materiału, bo ludzie szukają na trzy sposoby:
  * terytorialnie — województwo → powiat → gmina → instytucje,
  * rzeczowo      — kategoria → rodzaj → województwo → instytucje,
  * zawodowo      — zawód → izba → miejscowość → osoby.

Wyszukiwarka działa z pliku, więc indeks jest wstrzykiwany jako `.js` przypisujący globalną
zmienną, a nie jako `.json` czytany przez `fetch` — przeglądarka blokuje `fetch` spod `file://`.

Wejście (katalog podany w --wykazy): jednostki.tsv, urzedy.tsv, osoby_funkcyjne.tsv, wydzialy.tsv,
izby_komornicze.tsv, komornicy_dodatkowe.tsv; opcjonalnie pliki zawodów w --zawody.
Wyjście (--wyjscie): index.html, teren/, rodzaj/, zawod/, i/<klucz>.html, dane/*.js.
"""
import argparse
import csv
import html
import json
import os
import re
import shutil
import sys
import unicodedata
from collections import defaultdict

csv.field_size_limit(10 ** 7)

# ---------------------------------------------------------------- podział rzeczowy

KATEGORIE = [
    ("wymiar-sprawiedliwosci", "Wymiar sprawiedliwości", [
        "sad", "prokuratura", "kancelaria_komornicza", "kancelaria_notarialna",
        "zaklad_karny", "areszt_sledczy", "zaklad_dla_nieletnich", "inspektorat_sluzby_wieziennej",
        "opiniodawczy_zespol_specjalistow", "zespol_kuratorskiej_sluzby"]),
    ("samorzady-zawodowe", "Samorządy zawodowe", [
        "izba_adwokacka", "izba_radcow_prawnych", "izba_notarialna", "izba_komornicza",
        "izba_doradcow_podatkowych", "izba_bieglych_rewidentow"]),
    ("samorzad-terytorialny", "Samorząd terytorialny", [
        "urzad_gminy", "urzad_miasta_i_gminy", "urzad_miasta", "urzad_miasta_na_prawach_powiatu",
        "urzad_dzielnicy", "starostwo_powiatowe", "urzad_marszalkowski", "urzad_stanu_cywilnego",
        "straz_gminna", "samorzadowe_kolegium_odwolawcze", "regionalna_izba_obrachunkowa"]),
    ("pomoc-spoleczna", "Pomoc społeczna i praca", [
        "osrodek_pomocy_spolecznej", "centrum_pomocy_rodzinie", "centrum_uslug_spolecznych",
        "urzad_pracy", "zespol_orzekania_o_niepelnosprawnosci"]),
    ("skarbowosc", "Skarbowość i ubezpieczenia", [
        "urzad_skarbowy", "wyspecjalizowany_urzad_skarbowy", "izba_administracji_skarbowej",
        "urzad_celno_skarbowy", "oddzial_celny", "krajowa_informacja_skarbowa", "jednostka_kas_inna",
        "zus_oddzial", "zus_inspektorat", "zus_biuro_terenowe", "zus_punkt_obslugi",
        "krus_oddzial", "krus_placowka", "nfz_oddzial"]),
    ("sluzby", "Służby i bezpieczeństwo", [
        "jednostka_policji", "komenda_panstwowej_strazy_pozarnej", "jednostka_strazy_granicznej",
        "jednostka_abw"]),
    ("inspekcje", "Inspekcje i nadzory", [
        "powiatowy_inspektorat_nadzoru_budowlanego", "wojewodzki_inspektorat_nadzoru_budowlanego",
        "inspektorat_weterynarii", "powiatowa_stacja_sanitarno_epidemiologiczna",
        "graniczna_stacja_sanitarno_epidemiologiczna", "wojewodzka_stacja_sanitarno_epidemiologiczna",
        "inspektorat_ochrony_roslin", "inspektorat_transportu_drogowego", "inspektorat_pracy",
        "inspektorat_farmaceutyczny", "inspekcja_handlowa", "inspektorat_ochrony_srodowiska",
        "inspektorat_jakosci_handlowej", "inspekcja_geodezyjna", "urzad_miar", "urzad_gorniczy"]),
    ("administracja-rzadowa", "Administracja rządowa", [
        "ministerstwo", "organ_centralny", "delegatura_organu_centralnego", "urzad_wojewodzki",
        "delegatura_urzedu_wojewodzkiego", "urzad_statystyczny"]),
    ("srodowisko-infrastruktura", "Środowisko, infrastruktura, rolnictwo", [
        "jednostka_wod_polskich", "regionalna_dyrekcja_ochrony_srodowiska", "oddzial_gddkia",
        "urzad_morski", "placowka_arimr", "oddzial_kowr"]),
    ("kultura-oswiata", "Kultura i oświata", [
        "wojewodzki_urzad_ochrony_zabytkow", "kuratorium_oswiaty", "delegatura_kuratorium_oswiaty",
        "archiwum_panstwowe"]),
]
KATEGORIA_RODZAJU = {r: (kod, etykieta) for kod, etykieta, rodzaje in KATEGORIE for r in rodzaje}

ETYKIETY_RODZAJOW = {
    "sad": "Sądy", "prokuratura": "Prokuratury", "kancelaria_komornicza": "Kancelarie komornicze",
    "kancelaria_notarialna": "Kancelarie notarialne", "izba_adwokacka": "Izby adwokackie",
    "izba_radcow_prawnych": "Okręgowe izby radców prawnych", "izba_notarialna": "Izby notarialne",
    "izba_komornicza": "Izby komornicze", "urzad_gminy": "Urzędy gmin",
    "urzad_miasta_i_gminy": "Urzędy miast i gmin", "urzad_miasta": "Urzędy miast",
    "urzad_stanu_cywilnego": "Urzędy stanu cywilnego", "starostwo_powiatowe": "Starostwa powiatowe",
    "osrodek_pomocy_spolecznej": "Ośrodki pomocy społecznej", "urzad_skarbowy": "Urzędy skarbowe",
    "jednostka_policji": "Jednostki Policji",
}


# Wykaz trzyma województwa bez znaków diakrytycznych („malopolskie”) — to postać kluczowa, nie do
# pokazania człowiekowi. Klucza nie zmieniamy, tłumaczymy dopiero przy wypisywaniu.
NAZWY_WOJEWODZTW = {
    "dolnoslaskie": "dolnośląskie", "kujawsko-pomorskie": "kujawsko-pomorskie", "lodzkie": "łódzkie",
    "lubelskie": "lubelskie", "lubuskie": "lubuskie", "malopolskie": "małopolskie",
    "mazowieckie": "mazowieckie", "opolskie": "opolskie", "podkarpackie": "podkarpackie",
    "podlaskie": "podlaskie", "pomorskie": "pomorskie", "slaskie": "śląskie",
    "swietokrzyskie": "świętokrzyskie", "warminsko-mazurskie": "warmińsko-mazurskie",
    "wielkopolskie": "wielkopolskie", "zachodniopomorskie": "zachodniopomorskie",
}


INFOLINIE = {
    "48223300330": "Krajowa Informacja Skarbowa",
    "48225601600": "Centrum Obsługi Telefonicznej ZUS",
}


def nazwa_wojewodztwa(w):
    return NAZWY_WOJEWODZTW.get(w, w)


def etykieta_rodzaju(rodzaj):
    if rodzaj in ETYKIETY_RODZAJOW:
        return ETYKIETY_RODZAJOW[rodzaj]
    return rodzaj.replace("_", " ").capitalize()


# ---------------------------------------------------------------- pomocnicze

def bez_ogonkow(s):
    rozlozone = unicodedata.normalize("NFKD", s or "")
    goly = "".join(z for z in rozlozone if not unicodedata.combining(z))
    return goly.replace("ł", "l").replace("Ł", "L")


def slug(s, maks=70):
    s = bez_ogonkow(s or "").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return (s[:maks] or "x").rstrip("-")


def e(s):
    return html.escape(str(s or ""), quote=True)


def nrb_czytelny(numer):
    """26 cyfr NRB w postaci, w jakiej przepisuje się je do przelewu: 2 + sześć grup po 4."""
    cyfry = re.sub(r"\D", "", numer or "")
    if len(cyfry) != 26:
        return numer or ""
    return cyfry[:2] + " " + " ".join(cyfry[2:][i:i + 4] for i in range(0, 24, 4))


def bezpieczny_adres(v):
    """Adres nadający się do wstawienia w `href`, albo pusty łańcuch.

    Wartości pochodzą z wykazów i z pobrań sieciowych, a repozytorium otwiera się z dysku —
    `javascript:` czy `data:` w polu `www` wykonałoby się w kontekście strony. Przepuszczamy
    wyłącznie http i https; adres bez schematu dostaje `https://`.
    """
    v = (v or "").strip()
    if not v:
        return ""
    if re.match(r"^https?://", v, re.I):
        return v
    if re.match(r"^[a-z][a-z0-9+.-]*:", v, re.I):     # jakikolwiek inny schemat — odrzucamy
        return ""
    return "https://" + v


def niepuste(*wartosci):
    for w in wartosci:
        if w and str(w).strip():
            return str(w).strip()
    return ""


# ---------------------------------------------------------------- wczytanie

def wczytaj_tsv(sciezka):
    if not os.path.exists(sciezka):
        return []
    with open(sciezka, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def zbierz_instytucje(katalog):
    """jednostki.tsv + urzedy.tsv + izby_komornicze.tsv → jedna lista rekordów o wspólnym kształcie."""
    rekordy = []
    zajete = set()

    def dodaj(w, plik, rodzaj):
        nazwa = niepuste(w.get("nazwa"), w.get("nazwa_skrocona"))
        if not nazwa:
            return
        podstawa = slug(f"{rodzaj}-{nazwa}-{w.get('miejscowosc') or ''}")
        klucz, n = podstawa, 2
        while klucz in zajete:            # dwie instytucje o tej samej nazwie w tym samym mieście
            klucz, n = f"{podstawa}-{n}", n + 1
        zajete.add(klucz)
        rekordy.append({
            "klucz": klucz, "id": w.get("id"), "plik": plik, "rodzaj": rodzaj,
            "szczebel": w.get("szczebel", ""), "nazwa": nazwa,
            "ulica": w.get("ulica", ""), "nr_domu": w.get("nr_domu", ""),
            "kod_pocztowy": niepuste(w.get("kod_pocztowy")),
            "miejscowosc": niepuste(w.get("miejscowosc")),
            "wojewodztwo": niepuste(w.get("wojewodztwo")),
            "powiat": niepuste(w.get("powiat")), "gmina": niepuste(w.get("gmina")),
            "teryt": w.get("teryt_siedziby", ""),
            "telefon": w.get("telefon", ""), "faks": w.get("faks", ""),
            "email": w.get("email", ""), "www": w.get("www", ""),
            "nip": w.get("nip", ""), "regon": w.get("regon", ""),
            "epuap": w.get("epuap", ""), "ade": w.get("ade", ""),
            "aktywna": str(w.get("aktywna", "1")).strip(),
            "nadrzedna_id": w.get("jednostka_nadrzedna_id", ""),
            "zrodlo_url": w.get("zrodlo_url", ""), "pobrano": w.get("pobrano", ""),
            "stan_danych": w.get("stan_danych", ""), "uwagi": w.get("uwagi", ""),
        })

    for w in wczytaj_tsv(os.path.join(katalog, "jednostki.tsv")):
        dodaj(w, "jednostki", w.get("rodzaj", "jednostka"))
    for w in wczytaj_tsv(os.path.join(katalog, "urzedy.tsv")):
        dodaj(w, "urzedy", w.get("rodzaj", "urzad"))
    for w in wczytaj_tsv(os.path.join(katalog, "izby_komornicze.tsv")):
        w = dict(w)
        w.setdefault("wojewodztwo", "")
        dodaj(w, "izby_komornicze", "izba_komornicza")
    return rekordy


def zbierz_osoby(katalog, po_id):
    """osoby_funkcyjne.tsv → {klucz instytucji: [osoby]}. Wiąże po (plik, id)."""
    osoby = defaultdict(list)
    for w in wczytaj_tsv(os.path.join(katalog, "osoby_funkcyjne.tsv")):
        if str(w.get("aktywna", "")).strip() in ("0", "false", "nie"):
            continue
        # Kolumna `tabela` rozstrzyga, do której tabeli wskazuje `jednostka_id` — izba komornicza
        # nr 1 i sąd nr 1 to dwie różne instytucje o tym samym numerze. Wiersze zastane, bez tej
        # kolumny, pochodzą wyłącznie z `jednostki.tsv`.
        tabela = (w.get("tabela") or "").strip()
        kolejnosc = [tabela] if tabela else ["jednostki", "urzedy", "izby_komornicze"]
        klucz = next((po_id[(t, str(w.get("jednostka_id")))]
                      for t in kolejnosc if (t, str(w.get("jednostka_id"))) in po_id), None)
        if klucz:
            osoby[klucz].append({
                "funkcja": w.get("funkcja", ""), "imie": w.get("imie", ""),
                "nazwisko": w.get("nazwisko", ""), "tytul": w.get("tytul", ""),
                "telefon": w.get("telefon", ""), "email": w.get("email", ""),
                "zrodlo_url": w.get("zrodlo_url", ""),
            })
    return osoby


def zbierz_wydzialy(katalog, po_id):
    wydzialy = defaultdict(list)
    for w in wczytaj_tsv(os.path.join(katalog, "wydzialy.tsv")):
        klucz = po_id.get(("jednostki", str(w.get("jednostka_id"))))
        if klucz:
            wydzialy[klucz].append(w)
    return wydzialy


def zbierz_wlasciwosc(katalog, po_id):
    """Właściwość miejscowa z rozporządzeń — w obie strony.

    To najcenniejsza warstwa tego materiału: nie „gdzie jest sąd”, tylko „który sąd jest właściwy
    dla tej miejscowości”. Wykaz niesie ją dla jednostek (15 124 obszary, źródło: Dz.U.) i dla
    urzędów (7 809). Budujemy obie mapy naraz, bo repozytorium potrzebuje jednej na stronę
    instytucji, a drugiej na stronę wyszukiwania właściwości.
    """
    dla_instytucji = defaultdict(list)     # klucz instytucji -> [obszary]
    dla_obszaru = defaultdict(list)        # nazwa obszaru   -> [(klucz, teryt)]
    zrodla = (("wlasciwosc_miejscowa.tsv", "jednostka_id", "jednostki"),
              ("urzedy_wlasciwosc_miejscowa.tsv", "urzad_id", "urzedy"))
    for plik, pole_id, tabela in zrodla:
        for w in wczytaj_tsv(os.path.join(katalog, plik)):
            if str(w.get("aktywna", "1")).strip() in ("0", "false", "nie"):
                continue
            klucz = po_id.get((tabela, str(w.get(pole_id))))
            if not klucz:
                continue
            obszar = {"rodzaj": w.get("rodzaj_obszaru", ""), "nazwa": w.get("nazwa_obszaru", ""),
                      "teryt": w.get("teryt", ""), "uwagi": w.get("uwagi", "")}
            dla_instytucji[klucz].append(obszar)
            if obszar["nazwa"]:
                # Kluczem jest para (nazwa, TERYT), nie sama nazwa. Bolesławiec leży i w dolnośląskiem
                # (0201011), i w łódzkiem (1018013) — zlanie ich w jeden wpis pokazałoby pytającemu
                # sądy z dwóch apelacji naraz i jest dokładnie tym błędem, który ta warstwa ma usuwać.
                dla_obszaru[(obszar["nazwa"], obszar["teryt"], obszar["rodzaj"])].append(klucz)
    return dla_instytucji, dla_obszaru


def zbierz_zakres_spraw(katalog, po_id):
    zakres = {}
    for w in wczytaj_tsv(os.path.join(katalog, "zakres_spraw_jednostki.tsv")):
        klucz = po_id.get(("jednostki", str(w.get("jednostka_id"))))
        if klucz:
            try:
                rodzaje = json.loads(w.get("rodzaje_spraw") or "[]")
            except json.JSONDecodeError:
                rodzaje = []
            zakres[klucz] = {"opis": w.get("zakres_spraw", ""), "rodzaje": rodzaje,
                             "zrodlo_url": w.get("zrodlo_url", "")}
    return zakres


def zbierz_rachunki(katalog, po_id):
    """Rachunki bankowe urzędów — po to, żeby opłatę przelać na właściwy, a nie na podobny."""
    rachunki = defaultdict(list)
    for w in wczytaj_tsv(os.path.join(katalog, "urzedy_rachunki.tsv")):
        klucz = po_id.get(("urzedy", str(w.get("urzad_id"))))
        if klucz:
            rachunki[klucz].append(w)
    return rachunki


def zbierz_komornikow(katalog, po_id):
    """Rewir, sąd rejonowy i rachunek kancelarii — dane, po które sięga się przy wniosku egzekucyjnym."""
    dodatkowe = {}
    for w in wczytaj_tsv(os.path.join(katalog, "komornicy_dodatkowe.tsv")):
        klucz = po_id.get(("jednostki", str(w.get("jednostka_id"))))
        if klucz:
            dodatkowe[klucz] = w
    return dodatkowe


# ---------------------------------------------------------------- strony

STYL = """
:root{--tlo:#fbfaf7;--pismo:#1d1b17;--cien:#6b6459;--ramka:#ddd7cc;--akcent:#7a4a1e;--panel:#fff}
*{box-sizing:border-box}
body{margin:0;background:var(--tlo);color:var(--pismo);font:15px/1.55 "Iowan Old Style",Georgia,serif}
a{color:var(--akcent);text-decoration:none}
a:hover{text-decoration:underline}
header{background:var(--panel);border-bottom:1px solid var(--ramka);padding:14px 20px;position:sticky;top:0;z-index:5}
header .tyt{font-size:17px;font-weight:600}
header .okruchy{font-size:13px;color:var(--cien);margin-top:2px}
main{max-width:1060px;margin:0 auto;padding:22px 20px 60px}
h1{font-size:23px;margin:0 0 4px}
h2{font-size:18px;margin:26px 0 8px;border-bottom:1px solid var(--ramka);padding-bottom:4px}
.wstep{color:var(--cien);margin:0 0 20px}
details{margin:2px 0 2px 0}
details>summary{cursor:pointer;padding:3px 6px;border-radius:4px;list-style:none;display:flex;gap:8px;align-items:baseline}
details>summary::-webkit-details-marker{display:none}
details>summary::before{content:"▸";color:var(--cien);font-size:11px;width:10px;flex:none}
details[open]>summary::before{content:"▾"}
details>summary:hover{background:#f0ece3}
details>div,details>ul{margin-left:16px;padding-left:10px;border-left:1px solid var(--ramka)}
summary .licznik{color:var(--cien);font-size:12px}
ul.lista{list-style:none;margin:2px 0;padding:0 0 0 26px}
ul.lista li{padding:1px 0}
ul.lista .msc{color:var(--cien);font-size:12.5px}
.karty{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px;margin:14px 0}
.karta{background:var(--panel);border:1px solid var(--ramka);border-radius:7px;padding:13px 15px}
.karta .n{font-weight:600;display:block;margin-bottom:3px}
.karta .o{color:var(--cien);font-size:13px}
table.dane{border-collapse:collapse;width:100%;background:var(--panel);border:1px solid var(--ramka);border-radius:7px;overflow:hidden}
table.dane td{padding:7px 12px;border-bottom:1px solid #eee7da;vertical-align:top}
table.dane tr:last-child td{border-bottom:none}
table.dane td.p{color:var(--cien);width:190px;white-space:nowrap}
.pusto{color:#a89f90}
.uwaga{background:#fdf1e7;border:1px solid #e3c5a6;border-left:4px solid #b4632a;border-radius:6px;padding:9px 13px;margin:0 0 14px}
li.nieczynna>a,.nieczynna{text-decoration:line-through;color:var(--cien)}
#szukajka,#szukajka-wl{width:100%;padding:9px 12px;font:15px inherit;border:1px solid var(--ramka);border-radius:6px;background:var(--panel);color:var(--pismo)}
#wyniki,#wyniki-wl{margin-top:10px}
#wyniki .w,#wyniki-wl .w{padding:6px 2px;border-bottom:1px solid var(--ramka)}
#wyniki .w .o,#wyniki-wl .w .o{color:var(--cien);font-size:12.5px}
#wyniki-wl .w strong{font-size:16px}
footer{color:var(--cien);font-size:12px;border-top:1px solid var(--ramka);margin-top:36px;padding-top:12px}
@media(max-width:600px){main{padding:16px 14px 40px}table.dane td.p{width:auto;white-space:normal}}
"""


def strona(tytul, okruchy, tresc, glebokosc, ze_szukajka=False):
    """glebokosc = ile poziomów w górę do korzenia repozytorium."""
    w = "../" * glebokosc
    szukaj = ""
    if ze_szukajka:
        szukaj = (f'<input id="szukajka" type="search" placeholder="Szukaj po nazwie, mieście, ulicy, '
                  f'rodzaju…" autocomplete="off"><div id="wyniki"></div>'
                  f'<script src="{w}dane/indeks.js"></script><script src="{w}dane/szukaj.js"></script>')
    # Styl idzie osobnym plikiem, a nie w każdej stronie: przy 22 tys. stron szczegółów wklejony
    # arkusz waży więcej niż same dane.
    return f"""<!doctype html><html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(tytul)} — Repozytorium instytucji</title>
<link rel="stylesheet" href="{w}dane/styl.css"></head><body>
<header><div class="tyt"><a href="{w}index.html">Repozytorium instytucji</a></div>
<div class="okruchy">{okruchy}</div></header>
<main>{szukaj}{tresc}
<footer>Danaco — baza instytucji, stan 15.09.2026. Baza osobna od Danaco LEX.</footer>
</main></body></html>"""


def link_instytucji(r, glebokosc):
    w = "../" * glebokosc
    msc = f' <span class="msc">— {e(r["miejscowosc"])}</span>' if r["miejscowosc"] else ""
    klasa = ' class="nieczynna"' if r.get("aktywna") in ("0", "nie", "false") else ""
    return f'<li{klasa}><a href="{w}i/{r["klucz"]}.html">{e(r["nazwa"])}</a>{msc}</li>'


def galaz(etykieta, pozycje, glebokosc, otwarte=False):
    srodek = "".join(link_instytucji(r, glebokosc) for r in pozycje)
    o = " open" if otwarte else ""
    return (f'<details{o}><summary>{e(etykieta)} <span class="licznik">{len(pozycje)}</span></summary>'
            f'<ul class="lista">{srodek}</ul></details>')


# ---------------------------------------------------------------- budowa

def zbuduj(wykazy, wyjscie, zawody_katalog=None):
    rekordy = zbierz_instytucje(wykazy)
    po_id = {(r["plik"], str(r["id"])): r["klucz"] for r in rekordy}
    po_kluczu = {r["klucz"]: r for r in rekordy}
    osoby = zbierz_osoby(wykazy, po_id)
    wydzialy = zbierz_wydzialy(wykazy, po_id)
    wlasciwosc, wlasciwosc_odwrotna = zbierz_wlasciwosc(wykazy, po_id)
    zakres_spraw = zbierz_zakres_spraw(wykazy, po_id)
    komornicy = zbierz_komornikow(wykazy, po_id)
    rachunki = zbierz_rachunki(wykazy, po_id)
    # Komornik działa „przy sądzie rejonowym", więc droga od miejscowości do komornika prowadzi
    # przez ten sąd: właściwość wskazuje sąd, a sąd — kancelarie, które przy nim urzędują.
    komornicy_przy_sadzie = defaultdict(list)
    for klucz_kancelarii, k in komornicy.items():
        klucz_sadu = po_id.get(("jednostki", str(k.get("sad_rejonowy_id"))))
        if klucz_sadu:
            komornicy_przy_sadzie[klucz_sadu].append((klucz_kancelarii, k))

    # Katalogi są w całości wytwarzane. Gdyby zostały z poprzedniego biegu, po usunięciu
    # dubletu zostałaby po nim strona, do której nic już nie prowadzi — kontrola liczy
    # ją jako sierotę, a czytelnik trafia na kartę instytucji, której w bazie nie ma.
    for k in ("i", "teren", "rodzaj", "zawod", "dane"):
        sciezka = os.path.join(wyjscie, k)
        if os.path.isdir(sciezka):
            shutil.rmtree(sciezka)
        os.makedirs(sciezka, exist_ok=True)

    # --- strony szczegółów
    po_kluczu = {r["klucz"]: r for r in rekordy}
    podlegle = defaultdict(list)
    nadrzedna = {}
    for r in rekordy:
        if r["nadrzedna_id"]:
            klucz = po_id.get((r["plik"], str(r["nadrzedna_id"]))) or po_id.get(("urzedy", str(r["nadrzedna_id"])))
            if klucz:
                podlegle[klucz].append(r)
                nadrzedna[r["klucz"]] = klucz

    for r in rekordy:
        wiersze = []

        def pole(nazwa, wartosc, jako=None):
            if wartosc and str(wartosc).strip():
                v = jako(wartosc) if jako else e(wartosc)
            else:
                v = '<span class="pusto">brak w bazie</span>'
            wiersze.append(f'<tr><td class="p">{nazwa}</td><td>{v}</td></tr>')

        adres = " ".join(x for x in (r["ulica"], r["nr_domu"]) if x)
        miasto = " ".join(x for x in (r["kod_pocztowy"], r["miejscowosc"]) if x)
        kat = KATEGORIA_RODZAJU.get(r["rodzaj"], ("inne", "Inne"))
        pole("Rodzaj", etykieta_rodzaju(r["rodzaj"]))
        pole("Kategoria", f'<a href="../rodzaj/{kat[0]}.html">{e(kat[1])}</a>' if kat[0] != "inne" else "Inne",
             lambda v: v)
        pole("Ulica i numer", adres)
        pole("Kod i miejscowość", miasto)
        teren = " · ".join(x for x in (nazwa_wojewodztwa(r["wojewodztwo"]), r["powiat"], r["gmina"]) if x)
        pole("Teren", f'<a href="../teren/{slug(r["wojewodztwo"])}.html">{e(teren)}</a>' if r["wojewodztwo"] else "",
             lambda v: v)
        pole("TERYT", r["teryt"])
        # Wykaz urzędowy podaje przy setkach jednostek numer infolinii krajowej zamiast numeru
        # jednostki — tak samo robi Katalog Podmiotów Publicznych, więc nie ma czym tego zastąpić.
        # Numer zostaje, ale podpisany, żeby nikt nie wziął go za telefon do swojego urzędu.
        infolinia = INFOLINIE.get(re.sub(r"\D", "", r["telefon"] or ""))
        pole("Telefon", r["telefon"],
             lambda v: (f'<a href="tel:{e(re.sub(r"[^+0-9]", "", v))}">{e(v)}</a>'
                        + (f' <span class="msc">— infolinia krajowa ({e(infolinia)}), '
                           "nie numer tej jednostki</span>" if infolinia else "")))
        pole("Faks", r["faks"])
        pole("E-mail", r["email"], lambda v: f'<a href="mailto:{e(v)}">{e(v)}</a>')
        pole("Strona", r["www"],
             lambda v: (f'<a href="{e(bezpieczny_adres(v))}" target="_blank" rel="noopener">{e(v)}</a>'
                        if bezpieczny_adres(v) else f'{e(v)} <span class="msc">— adres nie jest adresem strony</span>'))
        # Komórka bez własnej podmiotowości — zespół kuratorski, inspektorat ZUS, urząd stanu
        # cywilnego — nie ma własnej skrytki, bo pisma idą do jednostki, w której skład wchodzi.
        # Pokazujemy adres tej jednostki, wyraźnie podpisany jej nazwą, a nie jako adres komórki.
        rodzic = po_kluczu.get(nadrzedna.get(r["klucz"], ""))
        for etykieta, polena in (("ePUAP", "epuap"), ("e-Doręczenia (ADE)", "ade")):
            wlasny = r[polena]
            if wlasny or not (rodzic and rodzic[polena]):
                pole(etykieta, wlasny)
                continue
            wiersze.append(
                f'<tr><td class="p">{etykieta}</td><td>{e(rodzic[polena])} '
                f'<span class="msc">— skrytka jednostki nadrzędnej '
                f'(<a href="{e(rodzic["klucz"])}.html">{e(rodzic["nazwa"])}</a>); '
                f'ta komórka nie ma własnej</span></td></tr>')
        pole("NIP", r["nip"])
        pole("REGON", r["regon"])
        if r["zrodlo_url"]:
            # Pole `zrodlo_url` bywa adresem z doklejonym opisem wydania („…csv (dane.gov.pl zbiór
            # 3520, stan 2026-08-13)”). Do `href` wolno wziąć tylko sam adres, resztę pokazujemy obok.
            adres_zrodla = r["zrodlo_url"].split(" ", 1)
            opis_zrodla = adres_zrodla[1] if len(adres_zrodla) > 1 else ""
            pole("Źródło", r["zrodlo_url"],
                 lambda v: ((f'<a href="{e(bezpieczny_adres(adres_zrodla[0]))}" target="_blank" '
                             f'rel="noopener">{e(adres_zrodla[0][:70])}</a>')
                            if bezpieczny_adres(adres_zrodla[0]) else e(adres_zrodla[0][:70]))
                           + (f' <span class="msc">{e(opis_zrodla)}</span>' if opis_zrodla else ""))
        if r["stan_danych"]:
            pole("Stan danych", r["stan_danych"])

        # Instytucja wykreślona zostaje w repozytorium — ktoś trafi tu ze starego pisma i musi
        # zobaczyć, że jej już nie ma, zamiast nie znaleźć niczego. Ale musi to zobaczyć od razu.
        nieczynna = r["aktywna"] in ("0", "nie", "false")
        czesci = [f'<h1>{e(r["nazwa"])}</h1>']
        if nieczynna:
            czesci.append('<p class="uwaga">Instytucja oznaczona w źródle jako <strong>'
                          'nieczynna</strong> — nie kieruj tu pism bez sprawdzenia.</p>')
        czesci += [f'<p class="wstep">{e(etykieta_rodzaju(r["rodzaj"]))}</p>',
                   f'<table class="dane">{"".join(wiersze)}</table>']

        if osoby.get(r["klucz"]):
            lst = "".join(
                f'<tr><td class="p">{e(o["funkcja"] or "Osoba funkcyjna")}</td><td>'
                f'{e(" ".join(x for x in (o["tytul"], o["imie"], o["nazwisko"]) if x))}'
                + (f' · <a href="mailto:{e(o["email"])}">{e(o["email"])}</a>' if o["email"] else "")
                + (f' · {e(o["telefon"])}' if o["telefon"] else "") + "</td></tr>"
                for o in sorted(osoby[r["klucz"]], key=lambda o: o["funkcja"] or ""))
            czesci.append(f'<h2>Kierownictwo</h2><table class="dane">{lst}</table>')

        if wydzialy.get(r["klucz"]):
            lst = "".join(
                f'<tr><td class="p">{e(w.get("numer") or w.get("oznaczenie") or "Wydział")}</td>'
                f'<td>{e(w.get("nazwa", ""))}'
                + (f' · {e(w.get("telefon"))}' if w.get("telefon") else "")
                + (f' · <a href="mailto:{e(w.get("email"))}">{e(w.get("email"))}</a>' if w.get("email") else "")
                + "</td></tr>"
                for w in wydzialy[r["klucz"]])
            czesci.append(f'<h2>Wydziały</h2><table class="dane">{lst}</table>')

        if zakres_spraw.get(r["klucz"]):
            z = zakres_spraw[r["klucz"]]
            rodzaje = ", ".join(z["rodzaje"]) if z["rodzaje"] else ""
            czesci.append('<h2>Zakres spraw</h2><table class="dane">'
                          + (f'<tr><td class="p">Rodzaje spraw</td><td>{e(rodzaje)}</td></tr>' if rodzaje else "")
                          + f'<tr><td class="p">Brzmienie</td><td>{e(z["opis"])}</td></tr>'
                          + (f'<tr><td class="p">Podstawa</td><td><a href="{e(z["zrodlo_url"])}" '
                             f'target="_blank" rel="noopener">{e(z["zrodlo_url"])}</a></td></tr>'
                             if z["zrodlo_url"] else "")
                          + "</table>")

        if komornicy.get(r["klucz"]):
            k = komornicy[r["klucz"]]
            pary = [("Izba komornicza", k.get("izba_komornicza")), ("Sąd rejonowy", k.get("sad_rejonowy")),
                    ("Sąd okręgowy", k.get("sad_okregowy")), ("Obszar apelacji", k.get("sad_apelacyjny_obszar")),
                    ("Rewir", k.get("rewir")), ("Numer kancelarii", k.get("numer_kancelarii")),
                    ("Rachunek", k.get("rachunek_bankowy")), ("Bank", k.get("bank")),
                    ("Zastępca komornika", "tak" if str(k.get("czy_zastepca")) == "1" else ""),
                    ("Sprawy z wyboru wierzyciela", k.get("wybor_wierzyciela"))]
            lst = "".join(f'<tr><td class="p">{n}</td><td>{e(v)}</td></tr>' for n, v in pary if v and str(v).strip())
            if lst:
                czesci.append(f'<h2>Kancelaria komornicza</h2><table class="dane">{lst}</table>')

        if rachunki.get(r["klucz"]):
            lst = "".join(
                f'<tr><td class="p">{e(k.get("rodzaj_rachunku") or "rachunek")}</td>'
                f'<td><code>{e(nrb_czytelny(k.get("numer_rachunku", "")))}</code></td></tr>'
                for k in sorted(rachunki[r["klucz"]], key=lambda x: x.get("rodzaj_rachunku") or ""))
            zrodlo_r = rachunki[r["klucz"]][0].get("zrodlo_url", "").split(" ", 1)[0]
            czesci.append(f'<h2>Rachunki bankowe <span class="licznik">{len(rachunki[r["klucz"]])}</span></h2>'
                          f'<p class="wstep">Stan wykazu: {e(rachunki[r["klucz"]][0].get("stan_danych", ""))} — '
                          f'przed przelewem potwierdź numer u samego urzędu.</p>'
                          f'<table class="dane">{lst}</table>'
                          + (f'<p class="wstep"><a href="{e(bezpieczny_adres(zrodlo_r))}" '
                             f'target="_blank" rel="noopener">źródło wykazu rachunków</a></p>'
                             if bezpieczny_adres(zrodlo_r) else ""))

        if komornicy_przy_sadzie.get(r["klucz"]):
            lista_k = sorted(komornicy_przy_sadzie[r["klucz"]],
                             key=lambda p: (p[1].get("rewir") or "", po_kluczu[p[0]]["nazwa"]))
            lst = "".join(
                f'<li><a href="{po_kluczu[kl]["klucz"]}.html">{e(po_kluczu[kl]["nazwa"])}</a>'
                # Rewir bywa zapisany nazwą tego samego sądu — na jego własnej stronie to pusty szum.
                + (f' <span class="msc">rewir {e(k.get("rewir"))}</span>'
                   if k.get("rewir") and k["rewir"].strip() != r["nazwa"].strip() else "")
                + (f' <span class="msc">— {e(k.get("siedziba_kancelarii"))}</span>'
                   if k.get("siedziba_kancelarii") else "") + "</li>"
                for kl, k in lista_k)
            czesci.append(f'<h2>Komornicy przy tym sądzie <span class="licznik">{len(lista_k)}</span></h2>'
                          f'<ul class="lista">{lst}</ul>')

        obszary = wlasciwosc.get(r["klucz"]) or []
        if obszary:
            # Sąd rejonowy potrafi obejmować kilkaset miejscowości — lista idzie w zwiniętą zakładkę,
            # żeby nie przykryła danych kontaktowych, po które ktoś tu przyszedł.
            po_rodzaju_obszaru = defaultdict(list)
            for o in obszary:
                po_rodzaju_obszaru[o["rodzaj"] or "obszar"].append(o)
            srodek = []
            for rodz, lista in sorted(po_rodzaju_obszaru.items()):
                pozycje = "".join(
                    f'<li>{e(o["nazwa"])}'
                    + (f' <span class="msc">{e(o["teryt"])}</span>' if o["teryt"] else "")
                    + (f' <span class="msc">— {e(o["uwagi"])}</span>' if o["uwagi"] else "") + "</li>"
                    for o in sorted(lista, key=lambda x: x["nazwa"]))
                srodek.append(f'<details><summary>{e(rodz)} <span class="licznik">{len(lista)}</span></summary>'
                              f'<ul class="lista">{pozycje}</ul></details>')
            czesci.append(f'<h2>Właściwość miejscowa <span class="licznik">{len(obszary)}</span></h2>'
                          f'<p class="wstep">Obszar wyznaczony rozporządzeniem — nie miejsce siedziby.</p>'
                          + "".join(srodek))

        if podlegle.get(r["klucz"]):
            lst = "".join(link_instytucji(x, 1) for x in sorted(podlegle[r["klucz"]], key=lambda x: x["nazwa"]))
            czesci.append(f'<h2>Jednostki podległe <span class="licznik">{len(podlegle[r["klucz"]])}</span></h2>'
                          f'<ul class="lista">{lst}</ul>')

        okruchy = (f'<a href="../rodzaj/{kat[0]}.html">{e(kat[1])}</a> › {e(etykieta_rodzaju(r["rodzaj"]))}'
                   f' › {e(r["miejscowosc"])}')
        with open(os.path.join(wyjscie, "i", f'{r["klucz"]}.html'), "w", encoding="utf-8") as f:
            f.write(strona(r["nazwa"], okruchy, "".join(czesci), 1))

    # --- drzewo terytorialne
    woj = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for r in rekordy:
        w = r["wojewodztwo"] or "(bez województwa)"
        p = r["powiat"] or "(bez powiatu)"
        g = r["gmina"] or r["miejscowosc"] or "(bez gminy)"
        woj[w][p][g].append(r)

    for w, powiaty in sorted(woj.items()):
        czesci = [f'<h1>Województwo {e(nazwa_wojewodztwa(w))}</h1>',
                  f'<p class="wstep">{sum(len(v) for p in powiaty.values() for v in p.values())} instytucji '
                  f'w {len(powiaty)} powiatach. Klikaj, żeby rozwinąć.</p>']
        for p, gminy in sorted(powiaty.items()):
            ile = sum(len(v) for v in gminy.values())
            srodek = []
            for g, lista in sorted(gminy.items()):
                po_rodzaju = defaultdict(list)
                for r in lista:
                    po_rodzaju[r["rodzaj"]].append(r)
                wnetrze = "".join(
                    galaz(etykieta_rodzaju(rodz), sorted(po_rodzaju[rodz], key=lambda x: x["nazwa"]), 1)
                    for rodz in sorted(po_rodzaju, key=lambda x: etykieta_rodzaju(x)))
                srodek.append(f'<details><summary>{e(g)} <span class="licznik">{len(lista)}</span></summary>'
                              f'<div>{wnetrze}</div></details>')
            czesci.append(f'<details><summary>{e(p)} <span class="licznik">{ile}</span></summary>'
                          f'<div>{"".join(srodek)}</div></details>')
        with open(os.path.join(wyjscie, "teren", f"{slug(w)}.html"), "w", encoding="utf-8") as f:
            f.write(strona(f"Województwo {nazwa_wojewodztwa(w)}", f'Teren › {e(nazwa_wojewodztwa(w))}', "".join(czesci), 1, ze_szukajka=True))

    # --- drzewo rzeczowe
    po_kategorii = defaultdict(lambda: defaultdict(list))
    for r in rekordy:
        kod, _ = KATEGORIA_RODZAJU.get(r["rodzaj"], ("inne", "Inne"))
        po_kategorii[kod][r["rodzaj"]].append(r)

    for kod, etykieta, _ in KATEGORIE + [("inne", "Inne", [])]:
        if kod not in po_kategorii:
            continue
        rodzaje = po_kategorii[kod]
        ile = sum(len(v) for v in rodzaje.values())
        czesci = [f'<h1>{e(etykieta)}</h1>',
                  f'<p class="wstep">{ile} instytucji w {len(rodzaje)} rodzajach.</p>']
        for rodz, lista in sorted(rodzaje.items(), key=lambda kv: -len(kv[1])):
            po_woj = defaultdict(list)
            for r in lista:
                po_woj[r["wojewodztwo"] or "(bez województwa)"].append(r)
            wnetrze = "".join(galaz(nazwa_wojewodztwa(w), sorted(po_woj[w], key=lambda x: (x["miejscowosc"], x["nazwa"])), 1)
                              for w in sorted(po_woj))
            czesci.append(f'<details><summary>{e(etykieta_rodzaju(rodz))} '
                          f'<span class="licznik">{len(lista)}</span></summary><div>{wnetrze}</div></details>')
        with open(os.path.join(wyjscie, "rodzaj", f"{kod}.html"), "w", encoding="utf-8") as f:
            f.write(strona(etykieta, f'Rodzaj › {e(etykieta)}', "".join(czesci), 1, ze_szukajka=True))

    # --- drzewo zawodowe
    # Każdy rejestr nazywa izbę inaczej: adwokaci samym miastem („Warszawa”), radcowie skrótem
    # („OIRP WARSZAWA”), notariusze pełną nazwą w miejscowniku („Izba Notarialna w Warszawie”).
    # Dlatego izba wpisuje się pod kilkoma kluczami naraz, a szukamy po każdym z nich.
    izby_po_miescie = defaultdict(dict)
    for r in rekordy:
        if r["rodzaj"] in ("izba_adwokacka", "izba_radcow_prawnych", "izba_notarialna", "izba_komornicza"):
            for k in (slug(r["nazwa"]), slug(r["miejscowosc"])):
                izby_po_miescie[r["rodzaj"]].setdefault(k, r["klucz"])
    liczby_zawodow = zbuduj_zawody(zawody_katalog, wyjscie, izby_po_miescie) if zawody_katalog else {}

    # --- indeks wyszukiwarki
    indeks = [[r["klucz"], r["nazwa"], r["miejscowosc"],
               " ".join(x for x in (r["ulica"], r["nr_domu"]) if x),
               etykieta_rodzaju(r["rodzaj"]) + (" · NIECZYNNA" if r["aktywna"] in ("0", "nie", "false")                                                else ""),
               nazwa_wojewodztwa(r["wojewodztwo"])] for r in rekordy]
    # Osoby funkcyjne szuka się po nazwisku, a trafić trzeba na instytucję — dlatego wpis osoby
    # prowadzi pod ten sam adres co jej urząd, tylko nazywa się nazwiskiem.
    for klucz_instytucji, lista_osob in osoby.items():
        r = po_kluczu[klucz_instytucji]
        for o in lista_osob:
            nazwisko = " ".join(x for x in (o["imie"], o["nazwisko"]) if x).strip()
            if not nazwisko:
                continue
            indeks.append([klucz_instytucji, nazwisko, r["miejscowosc"], "",
                           f'{o["funkcja"] or "osoba funkcyjna"} — {r["nazwa"]}',
                           nazwa_wojewodztwa(r["wojewodztwo"])])
    with open(os.path.join(wyjscie, "dane", "indeks.js"), "w", encoding="utf-8") as f:
        f.write("window.INDEKS=")
        json.dump(indeks, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";")
    with open(os.path.join(wyjscie, "dane", "szukaj.js"), "w", encoding="utf-8") as f:
        f.write(SZUKAJ_JS)
    with open(os.path.join(wyjscie, "dane", "styl.css"), "w", encoding="utf-8") as f:
        f.write(STYL)

    # --- odwrotna właściwość: miejscowość → instytucje właściwe dla niej
    numer_instytucji, wykaz_instytucji = {}, []
    obszary_js = []
    for (nazwa_obszaru, teryt_obszaru, rodzaj_obszaru), klucze in sorted(wlasciwosc_odwrotna.items()):
        numery = []
        for klucz in klucze:
            if klucz not in numer_instytucji:
                r = po_kluczu[klucz]
                numer_instytucji[klucz] = len(wykaz_instytucji)
                wykaz_instytucji.append([klucz, r["nazwa"], etykieta_rodzaju(r["rodzaj"]), r["miejscowosc"]])
            numery.append(numer_instytucji[klucz])
        obszary_js.append([nazwa_obszaru, teryt_obszaru, sorted(set(numery)), rodzaj_obszaru])
    with open(os.path.join(wyjscie, "dane", "wlasciwosc.js"), "w", encoding="utf-8") as f:
        f.write("window.WL_INST=")
        json.dump(wykaz_instytucji, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";window.WL_OBSZARY=")
        json.dump(obszary_js, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";")
    with open(os.path.join(wyjscie, "dane", "wlasciwosc-szukaj.js"), "w", encoding="utf-8") as f:
        f.write(WLASCIWOSC_JS)
    tresc_wl = (
        '<h1>Kto jest właściwy dla miejscowości</h1>'
        f'<p class="wstep">{len(obszary_js)} obszarów właściwości z rozporządzeń, '
        f'{len(wykaz_instytucji)} instytucji. Wpisz nazwę miejscowości, gminy albo powiatu — '
        'zobaczysz sądy i urzędy, których obszar ją obejmuje. To nie to samo co siedziba: '
        'sąd właściwy dla Twojej sprawy zwykle stoi w innym mieście.</p>'
        '<input id="szukajka-wl" type="search" placeholder="np. Kozłowo, Sucha Beskidzka, powiat bolesławiecki…" '
        'autocomplete="off"><div id="wyniki-wl"></div>'
        '<script src="dane/wlasciwosc.js"></script><script src="dane/wlasciwosc-szukaj.js"></script>')
    with open(os.path.join(wyjscie, "wlasciwosc.html"), "w", encoding="utf-8") as f:
        f.write(strona("Właściwość miejscowa", "Właściwość miejscowa", tresc_wl, 0))

    # --- strona główna
    karty_kat = "".join(
        f'<a class="karta" href="rodzaj/{kod}.html"><span class="n">{e(etykieta)}</span>'
        f'<span class="o">{sum(len(v) for v in po_kategorii[kod].values())} instytucji · '
        f'{len(po_kategorii[kod])} rodzajów</span></a>'
        for kod, etykieta, _ in KATEGORIE if kod in po_kategorii)
    karty_woj = "".join(
        f'<a class="karta" href="teren/{slug(w)}.html"><span class="n">{e(nazwa_wojewodztwa(w))}</span>'
        f'<span class="o">{sum(len(v) for p in powiaty.values() for v in p.values())} instytucji</span></a>'
        for w, powiaty in sorted(woj.items()))
    karty_zaw = "".join(
        f'<a class="karta" href="zawod/{kod}.html"><span class="n">{e(etykieta)}</span>'
        f'<span class="o">{ile}</span></a>' for kod, etykieta, ile in liczby_zawodow.get("karty", []))

    glowna = [f'<h1>Repozytorium instytucji</h1>',
              f'<p class="wstep">{len(rekordy)} instytucji, {sum(len(v) for v in osoby.values())} osób '
              f'funkcyjnych. Szukaj powyżej albo klikaj w drzewa poniżej.</p>',
              '<div class="karty"><a class="karta" href="wlasciwosc.html">'
              '<span class="n">Kto jest właściwy dla miejscowości</span>'
              f'<span class="o">{len(obszary_js)} obszarów z rozporządzeń — wpisz miasto, '
              'zobacz właściwy sąd i urząd</span></a></div>',
              '<h2>Według rodzaju spraw</h2>', f'<div class="karty">{karty_kat}</div>',
              '<h2>Według terenu</h2>', f'<div class="karty">{karty_woj}</div>']
    if karty_zaw:
        glowna += ['<h2>Zawody prawnicze</h2>', f'<div class="karty">{karty_zaw}</div>']
    with open(os.path.join(wyjscie, "index.html"), "w", encoding="utf-8") as f:
        f.write(strona("Start", "Start", "".join(glowna), 0, ze_szukajka=True))

    with open(os.path.join(wyjscie, "JAK-UZYWAC.md"), "w", encoding="utf-8") as f:
        f.write(f"""---
name: REPOZYTORIUM-INSTYTUCJI
description: Jak korzystać z repozytorium instytucji — co gdzie leży, czego repozytorium nie obiecuje
product: Danaco — baza instytucji
version: 1.0.0
date: 15.09.2026
mark: instrukcja przy materiale — czytać przed pierwszym otwarciem
---

# Repozytorium instytucji

Otwórz `index.html` w przeglądarce. Serwer nie jest potrzebny — całość działa z dysku.

## Co gdzie leży

| Ścieżka | Zawartość |
|---|---|
| `index.html` | wejście: wyszukiwarka i trzy drzewa |
| `wlasciwosc.html` | **kto jest właściwy dla miejscowości** — {len(obszary_js)} obszarów z rozporządzeń |
| `teren/` | drzewo województwo → powiat → gmina → instytucje |
| `rodzaj/` | drzewo kategoria → rodzaj → województwo → instytucje |
| `zawod/` | adwokaci, radcowie, notariusze — izba → miejscowość → osoby |
| `i/` | {len(rekordy)} stron szczegółów, po jednej na instytucję |
| `dane/` | indeksy wyszukiwarki i arkusz stylów |

## Czego repozytorium nie obiecuje

Puste pole jest opisane jako **„brak w bazie"** i znaczy dokładnie tyle: źródło go nie podało.
Nie znaczy, że instytucja go nie ma.

Właściwość miejscowa pochodzi z rozporządzeń i obejmuje {len(obszary_js)} obszarów — to gminy,
miejscowości i powiaty wymienione w tych aktach, a nie wszystkie miejscowości w Polsce. Brak
miejscowości w wyszukiwarce właściwości nie oznacza, że nie ma dla niej sądu; oznacza, że wykaz
wymienia ją pod nazwą gminy.

Nazwy miejscowości się powtarzają, więc wyszukiwarka właściwości rozróżnia je **po TERYT**:
Bolesławiec dolnośląski i łódzki to dwa osobne wpisy z różnymi sądami. Zawsze sprawdź TERYT
przy pozycji, którą wybierasz.

Baza instytucji jest **osobna od Danaco LEX** i nie jest z nią spięta.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
""")

    return {"instytucji": len(rekordy), "osob": sum(len(v) for v in osoby.values()),
            "wojewodztw": len(woj), "kategorii": len(po_kategorii),
            "stron_szczegolow": len(rekordy), "zawody": liczby_zawodow.get("metryka", {})}


def znajdz_izbe(wpisy_izb, izba):
    """Nazwa izby z rejestru → klucz instytucji z wykazu.

    Najpierw cała nazwa, potem coraz krótsze końcówki, **od najdłuższej**: miasto bywa dwuczłonowe,
    więc „OIRP ZIELONA GÓRA” ma trafić w „zielona-gora”, a nie w samą „gora”.
    """
    trafienie = wpisy_izb.get(slug(izba))
    czlony = (izba or "").split()
    for dlugosc in (3, 2, 1):
        if trafienie or dlugosc > len(czlony):
            continue
        trafienie = wpisy_izb.get(slug(" ".join(czlony[-dlugosc:])))
    return trafienie


def zbuduj_zawody(katalog, wyjscie, izby_po_miescie=None):
    """Adwokaci, radcowie, notariusze — zawód → izba → miejscowość → osoby.

    Izba dostaje własną stronę, nie zakładkę na wspólnej. Zlepek wszystkich izb w jednym pliku
    ważył 3,8 MB dla adwokatów i 4,8 MB dla radców — przeglądarka otwiera to z zauważalnym
    oporem, a repozytorium ma być do klikania, nie do czekania.
    """
    izby_po_miescie = izby_po_miescie or {}
    zrodla = [("adwokaci", "Adwokaci", "adwokaci.jsonl", "izba", "izba_adwokacka"),
              ("radcowie", "Radcowie prawni", "radcowie_prawni.jsonl", "izba", "izba_radcow_prawnych"),
              ("notariusze", "Notariusze", "notariusze-izby.jsonl", "izba", "izba_notarialna")]
    karty, metryka = [], {}
    for kod, etykieta, plik, pole_izby, rodzaj_izby in zrodla:
        sciezka = os.path.join(katalog, plik)
        if not os.path.exists(sciezka):
            continue
        os.makedirs(os.path.join(wyjscie, "zawod", kod), exist_ok=True)
        po_izbie = defaultdict(lambda: defaultdict(list))
        osob_ogolem = 0
        with open(sciezka, encoding="utf-8") as f:
            for ln in f:
                try:
                    o = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                osob_ogolem += 1
                izba = niepuste(o.get(pole_izby), "(bez izby)")
                msc = niepuste(o.get("miejscowosc"), o.get("adres_kancelarii", "")[:40], "(bez miejscowości)")
                po_izbie[izba][msc].append(o)

        wpisy_izb = izby_po_miescie.get(rodzaj_izby, {})
        karty_izb = []
        for izba, miasta in sorted(po_izbie.items()):
            suma = sum(len(v) for v in miasta.values())
            srodek = []
            for msc, osoby_msc in sorted(miasta.items()):
                lst = "".join(
                    "<li>" + e(" ".join(x for x in (o.get("imie") or o.get("imiona", ""),
                                                    o.get("nazwisko", "")) if x))
                    + (f' <span class="msc">{e(o.get("numer_wpisu"))}</span>' if o.get("numer_wpisu") else "")
                    + (f' · <a href="mailto:{e(o["email"])}">{e(o["email"])}</a>' if o.get("email") else "")
                    + (f' · {e(o.get("status"))}' if o.get("status") else "") + "</li>"
                    for o in sorted(osoby_msc, key=lambda x: (x.get("nazwisko") or "", x.get("imie") or "")))
                srodek.append(f'<details><summary>{e(msc)} <span class="licznik">{len(osoby_msc)}</span></summary>'
                              f'<ul class="lista">{lst}</ul></details>')
            klucz_izby = znajdz_izbe(wpisy_izb, izba)
            naglowek = [f'<h1>{e(izba)}</h1>',
                        f'<p class="wstep">{suma} osób w {len(miasta)} miejscowościach.'
                        + (f' <a href="../../i/{klucz_izby}.html">Dane kontaktowe izby</a>.' if klucz_izby else "")
                        + '</p>']
            plik_izby = slug(izba)
            with open(os.path.join(wyjscie, "zawod", kod, f"{plik_izby}.html"), "w", encoding="utf-8") as f:
                f.write(strona(izba, f'Zawody › <a href="../{kod}.html">{e(etykieta)}</a> › {e(izba)}',
                               "".join(naglowek + srodek), 2))
            karty_izb.append((izba, plik_izby, suma, klucz_izby))

        karty_html = "".join(
            f'<a class="karta" href="{kod}/{plik_izby}.html"><span class="n">{e(izba)}</span>'
            f'<span class="o">{suma} osób</span></a>'
            for izba, plik_izby, suma, _ in karty_izb)
        # Notariuszy nie ma tu kompletu: wykazy publikuje pięć izb z jedenastu. Komplet kancelarii
        # stoi w drzewie instytucji, więc mówimy o tym wprost zamiast udawać, że lista jest pełna.
        zastrzezenie = ""
        if kod == "notariusze":
            # S3 wykazała, że ten plik przypisuje części notariuszy cudzy adres i e-mail — przy
            # Izbie Łódzkiej sześciorgu z 251, w tym trojgu z Płocka dane jednej osoby z Łodzi.
            # Wiarygodna jest warstwa instytucji, sprawdzona kancelaria po kancelarii; ta lista
            # zostaje jako droga „po izbie", ale z ostrzeżeniem, a nie jako źródło danych kontaktowych.
            zastrzezenie = ('<p class="uwaga">Wykaz pochodzi ze stron izb notarialnych i obejmuje '
                            f'{len(po_izbie)} izb z jedenastu. <strong>Dane kontaktowe w tej liście '
                            'bywają przypisane niewłaściwej osobie</strong> — źródło miesza adresy '
                            'notariuszy z tej samej izby. Wiążąca jest karta kancelarii w drzewie '
                            'instytucji: <a href="../rodzaj/wymiar-sprawiedliwosci.html">Wymiar '
                            'sprawiedliwości → Kancelarie notarialne</a> (komplet 3 578 kancelarii, '
                            'sprawdzony osobno).</p>')
        tresc = (f'<h1>{e(etykieta)}</h1>'
                 f'<p class="wstep">{osob_ogolem} osób w {len(po_izbie)} izbach. '
                 f'Źródło: rejestr samorządu zawodowego. Kliknij izbę, żeby zobaczyć jej listę.</p>'
                 f'{zastrzezenie}<div class="karty">{karty_html}</div>')
        with open(os.path.join(wyjscie, "zawod", f"{kod}.html"), "w", encoding="utf-8") as f:
            f.write(strona(etykieta, f'Zawody › {e(etykieta)}', tresc, 1))
        karty.append((kod, etykieta, f"{osob_ogolem} osób w {len(po_izbie)} izbach"))
        metryka[kod] = {"osob": osob_ogolem, "izb": len(po_izbie),
                        "izb_spietych_z_wykazem": sum(1 for *_, k in karty_izb if k)}
    return {"karty": karty, "metryka": metryka}


WLASCIWOSC_JS = """
(function(){
  var pole=document.getElementById('szukajka-wl'), wyn=document.getElementById('wyniki-wl');
  if(!pole||!window.WL_OBSZARY) return;
  function goly(s){return (s||'').toLowerCase()
    .replace(/ą/g,'a').replace(/ć/g,'c').replace(/ę/g,'e').replace(/ł/g,'l').replace(/ń/g,'n')
    .replace(/ó/g,'o').replace(/ś/g,'s').replace(/ź/g,'z').replace(/ż/g,'z');}
  var klucze=WL_OBSZARY.map(function(o){return goly(o[0]);});
  var czas=null;
  pole.addEventListener('input',function(){clearTimeout(czas);czas=setTimeout(szukaj,140);});
  function szukaj(){
    var q=goly(pole.value).trim();
    if(q.length<2){wyn.innerHTML='';return;}
    var dokladne=[], czesciowe=[];
    for(var i=0;i<klucze.length;i++){
      if(klucze[i]===q) dokladne.push(i);
      else if(klucze[i].indexOf(q)>=0) czesciowe.push(i);
      if(dokladne.length+czesciowe.length>200) break;
    }
    var trafienia=dokladne.concat(czesciowe);
    if(!trafienia.length){wyn.innerHTML='<div class="w">Żaden obszar właściwości tak się nie nazywa.</div>';return;}
    wyn.innerHTML=trafienia.slice(0,40).map(function(i){
      var o=WL_OBSZARY[i];
      var lista=o[2].map(function(n){
        var x=WL_INST[n];
        return '<li><a href="i/'+x[0]+'.html">'+x[1]+'</a> <span class="msc">'+x[2]
          +(x[3]?' — '+x[3]:'')+'</span></li>';
      }).join('');
      var opis=[o[3]||'', o[1]?'TERYT '+o[1]:''].filter(Boolean).join(' · ');
      return '<div class="w"><strong>'+o[0]+'</strong>'+(opis?' <span class="o">'+opis+'</span>':'')
        +'<ul class="lista">'+lista+'</ul></div>';
    }).join('');
  }
})();
"""

SZUKAJ_JS = """
(function(){
  var pole=document.getElementById('szukajka'), wyn=document.getElementById('wyniki');
  if(!pole||!window.INDEKS) return;
  var w = (location.pathname.split('/').length>2 && /\\/(teren|rodzaj|zawod|i)\\//.test(location.pathname))?'../':'';
  function goly(s){return (s||'').toLowerCase()
    .replace(/ą/g,'a').replace(/ć/g,'c').replace(/ę/g,'e').replace(/ł/g,'l').replace(/ń/g,'n')
    .replace(/ó/g,'o').replace(/ś/g,'s').replace(/ź/g,'z').replace(/ż/g,'z');}
  var przygotowane=null;
  function przygotuj(){
    if(przygotowane) return przygotowane;
    przygotowane=INDEKS.map(function(r){return [goly(r[1]+' '+r[2]+' '+r[3]+' '+r[4]+' '+r[5]),r];});
    return przygotowane;
  }
  var czas=null;
  pole.addEventListener('input',function(){
    clearTimeout(czas); czas=setTimeout(szukaj,140);
  });
  function szukaj(){
    var q=goly(pole.value).trim();
    if(q.length<2){wyn.innerHTML='';return;}
    var slowa=q.split(/\\s+/), dane=przygotuj(), trafienia=[];
    for(var i=0;i<dane.length && trafienia.length<400;i++){
      var t=dane[i][0], ok=true;
      for(var j=0;j<slowa.length;j++){ if(t.indexOf(slowa[j])<0){ok=false;break;} }
      if(ok) trafienia.push(dane[i][1]);
    }
    if(!trafienia.length){wyn.innerHTML='<div class="w">Nic nie pasuje.</div>';return;}
    wyn.innerHTML='<div class="w" style="border:none;color:#6b6459;font-size:12.5px">'
      +trafienia.length+(trafienia.length>=400?'+ trafień — doprecyzuj':' trafień')+'</div>'
      +trafienia.slice(0,200).map(function(r){
        return '<div class="w"><a href="'+w+'i/'+r[0]+'.html">'+r[1]+'</a>'
          +'<div class="o">'+[r[4],r[3],r[2],r[5]].filter(Boolean).join(' · ')+'</div></div>';
      }).join('');
  }
})();
"""


def main():
    p = argparse.ArgumentParser(description="Buduje repozytorium instytucji do ręcznego klikania.")
    p.add_argument("--wykazy", required=True, help="katalog z jednostki.tsv / urzedy.tsv / …")
    p.add_argument("--zawody", default=None, help="katalog z adwokaci.jsonl / radcowie_prawni.jsonl / …")
    p.add_argument("--wyjscie", required=True, help="katalog repozytorium (zostanie utworzony)")
    a = p.parse_args()
    os.makedirs(a.wyjscie, exist_ok=True)
    metryka = zbuduj(a.wykazy, a.wyjscie, a.zawody)
    with open(os.path.join(a.wyjscie, "METRYKA.json"), "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=2)
    print(json.dumps(metryka, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
