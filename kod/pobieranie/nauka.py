"""Złożenie zbioru: uczelnie publiczne, instytuty PAN, instytuty badawcze, komisje egzaminacyjne.

Kręgosłupem jest wykaz instytucji systemu szkolnictwa wyższego i nauki (POL-on),
udostępniany otwarcie przez RAD-on. Tylko on rozstrzyga rodzaj podmiotu urzędowo:
uczelnia publiczna czy niepubliczna, instytut Polskiej Akademii Nauk czy instytut
badawczy. Nazwa w POL-on jest zapisana tak, jak brzmi w akcie powołującym, więc nie
wymaga odtwarzania z wersalików.

POL-on nie podaje powiatu ani gminy siedziby i rzadko podaje adres do e-doręczeń.
Te pola dokłada Katalog Podmiotów Publicznych, dowiązywany po numerze REGON — jedynym
identyfikatorze wspólnym obu wykazom. Dowiązania po nazwie nie ma: nazwy w Katalogu
bywają skrócone i zapisane wersalikami, a fałszywe dowiązanie zepsułoby adres.

Okręgowe komisje egzaminacyjne nie należą do systemu szkolnictwa wyższego i w POL-on
ich nie ma. Biorą się wyłącznie z Katalogu Podmiotów Publicznych.

Adresy źródeł nie są wpisane w kod — pliki i punkt sieciowy wskazuje się argumentami.
"""

import argparse
import csv
import json
import re
import sqlite3

from kod.pobieranie.word_drogi_kultura import nazwa_wlasna, strona, telefon

GRUPA = "Nauka i szkolnictwo wyższe"

RODZAJ_UCZELNIE = "Uczelnie publiczne"
RODZAJ_PAN = "Instytuty Polskiej Akademii Nauk"
RODZAJ_BADAWCZE = "Instytuty badawcze"
RODZAJ_KOMISJE = "Okręgowe komisje egzaminacyjne"

# Właściwość opisowa rodzaju. Uczelnia i instytut nie mają właściwości miejscowej —
# działają w całym kraju — więc pole `obszar` mówi, czym jednostka się zajmuje.
# Zasięgu terytorialnego komisji egzaminacyjnych żadne z użytych źródeł nie podaje,
# więc zostaje odesłanie do rozporządzenia zamiast wyliczania go z pamięci.
OBSZAR_RODZAJU = {
    RODZAJ_UCZELNIE: "szkolnictwo wyższe — kształcenie, sprawy studenckie, stopnie naukowe",
    RODZAJ_PAN: "badania naukowe prowadzone w ramach Polskiej Akademii Nauk",
    RODZAJ_BADAWCZE: "badania naukowe i prace rozwojowe na rzecz organu nadzorującego",
    RODZAJ_KOMISJE: "organizacja i przeprowadzanie egzaminów zewnętrznych"
                    " w okręgu wyznaczonym rozporządzeniem",
}

ZRODLO_POLON = "wykaz instytucji POL-on (RAD-on, dane otwarte), pobranie 2026-09-17"
ZRODLO_KPP = "Katalog Podmiotów Publicznych — wydanie sierpniowe 2026, dane.gov.pl"
ZRODLO_OBA = (
    "wykaz instytucji POL-on (RAD-on, dane otwarte), pobranie 2026-09-17; "
    "Katalog Podmiotów Publicznych — wydanie sierpniowe 2026, dane.gov.pl"
)

# Rodzaj karty bierze się z urzędowej kwalifikacji POL-on. Uczelnie niepubliczne
# i kościelne zostają poza zbiorem — repozytorium obejmuje instytucje publiczne.
# Akademie wojskowe i uczelnie służb państwowych POL-on liczy do uczelni publicznych.
RODZAJ_WEDLE_UCZELNI = {"Uczelnia publiczna": RODZAJ_UCZELNIE}
RODZAJ_WEDLE_INSTYTUTU = {
    "instytut naukowy PAN": RODZAJ_PAN,
    "instytut badawczy": RODZAJ_BADAWCZE,
    "instytut Sieci Łukasiewicz": RODZAJ_BADAWCZE,
    "międzynarodowy instytut naukowy": RODZAJ_BADAWCZE,
}
# „Inna instytucja naukowa” to w POL-on worek na muzea, biblioteki i szpitale prowadzące
# badania. Te jednostki mają w bazie własne rodzaje albo są poza zakresem zbioru.
STATUS_CZYNNY = "Działająca"


def rodzaj_karty(wpis):
    rodzaj = RODZAJ_WEDLE_UCZELNI.get((wpis.get("iKindName") or "").strip())
    if rodzaj:
        return rodzaj
    return RODZAJ_WEDLE_INSTYTUTU.get((wpis.get("siTypeName") or "").strip())


NADRZEDNA_PAN = "Polska Akademia Nauk"

# Nazwa karty organu nadzorującego w bazie. POL-on podaje organ, nie urząd, a pole
# `jednostka_nadrzedna` trzyma nazwę karty. Tam, gdzie karty urzędu w bazie nie ma,
# pole zostaje puste — przybliżenie byłoby zgadywaniem.
URZAD_ORGANU = {
    "Minister Nauki i Szkolnictwa Wyższego": "Ministerstwo Nauki i Szkolnictwa Wyższego",
    "Minister Nauki": "Ministerstwo Nauki i Szkolnictwa Wyższego",
    "Minister Edukacji i Nauki": "Ministerstwo Nauki i Szkolnictwa Wyższego",
    "Minister Zdrowia": "Ministerstwo Zdrowia",
    "Minister Obrony Narodowej": "Ministerstwo Obrony Narodowej",
    "Minister Kultury i Dziedzictwa Narodowego": "Ministerstwo Kultury i Dziedzictwa Narodowego",
    "Minister Spraw Wewnętrznych i Administracji": "Ministerstwo Spraw Wewnętrznych i Administracji",
    "Minister Edukacji Narodowej": "Ministerstwo Edukacji Narodowej",
    "Minister Rolnictwa i Rozwoju Wsi": "Ministerstwo Rolnictwa i Rozwoju Wsi",
    "Minister Infrastruktury": "Ministerstwo Infrastruktury",
    "Minister Klimatu i Środowiska": "Ministerstwo Klimatu i Środowiska",
    "Minister Rozwoju i Technologii": "Ministerstwo Rozwoju i Technologii",
    "Minister Sprawiedliwości": "Ministerstwo Sprawiedliwości",
    "Minister Cyfryzacji": "Ministerstwo Cyfryzacji",
    "Minister Finansów": "Ministerstwo Finansów",
    "Minister Rodziny, Pracy i Polityki Społecznej": "Ministerstwo Rodziny, Pracy i Polityki Społecznej",
    "Minister Sportu i Turystyki": "Ministerstwo Sportu i Turystyki",
    "Minister Aktywów Państwowych": "Ministerstwo Aktywów Państwowych",
    "Minister Funduszy i Polityki Regionalnej": "Ministerstwo Funduszy i Polityki Regionalnej",
    # Instytuty Sieci Badawczej Łukasiewicz nadzoruje Centrum Łukasiewicz, nie minister.
    "Centrum Łukasiewicz": "Centrum Łukasiewicz",
    "Polska Akademia Nauk": NADRZEDNA_PAN,
}
ADE = re.compile(r"^AE:PL-\d{5}-\d{5}-[A-Z]{5}-\d{2}$")
PRZEDROSTEK = re.compile(r"^(?:ul\.|ulica|al\.|aleja|pl\.|plac|os\.|osiedle)\s+", re.IGNORECASE)


def bez_przedrostka(ulica):
    """Baza trzyma samą nazwę ulicy. Człon „Plac” i „Aleja” zostaje — to nazwa własna."""
    ulica = re.sub(r"\s+", " ", (ulica or "").strip())
    dopasowanie = PRZEDROSTEK.match(ulica)
    if not dopasowanie:
        return ulica
    czlon = dopasowanie.group(0).strip().lower()
    if czlon in ("pl.", "plac"):
        return "Plac " + ulica[dopasowanie.end():]
    if czlon in ("al.", "aleja"):
        return "Aleja " + ulica[dopasowanie.end():]
    return ulica[dopasowanie.end():]


def adres_polon(wpis):
    czesci = [bez_przedrostka(wpis.get("street")), (wpis.get("bNumber") or "").strip()]
    ulica = " ".join(c for c in czesci if c).strip()
    lokal = (wpis.get("lNumber") or "").strip()
    return f"{ulica}/{lokal}" if ulica and lokal else ulica


def adres_kpp(wiersz):
    czesci = [wiersz["Ulica siedziby"], wiersz["Numer budynku siedziby"]]
    ulica = " ".join(c.strip() for c in czesci if (c or "").strip())
    lokal = (wiersz["Numer lokalu siedziby"] or "").strip()
    if ulica and lokal:
        ulica = f"{ulica}/{lokal}"
    return bez_przedrostka(ulica)


def adres_www(wartosc):
    """Postać pola w bazie: schemat `https`, nazwa hosta małymi literami.

    Oba wykazy zapisują adres różnie — raz wersalikami, raz ze schematem `http`,
    raz bez schematu. Nazwa hosta jest nieczuła na wielkość liter, a wybór schematu
    nie zmienia adresu, tylko sposób połączenia.
    """
    wartosc = strona((wartosc or "").strip())
    dopasowanie = re.match(r"^https?://([^/]+)(.*)$", wartosc)
    if not dopasowanie:
        return wartosc
    return "https://" + dopasowanie.group(1).lower() + dopasowanie.group(2)


def telefony(wartosc):
    """POL-on trzyma w jednym polu bywa kilka numerów, rozdzielonych dowolnie.

    Najpierw próbujemy odczytać całość jako jeden numer — tak zapisana jest większość
    wpisów, również tych z zerem międzymiastowym i ukośnikiem po kierunkowym. Dopiero
    gdy całość nie składa się w numer, rozbijamy ją na części. Fragment, który nie
    tworzy poprawnego numeru, przepada: numeru skróconego nie da się odtworzyć bez
    zgadywania, a zgadnięty numer w bazie jest gorszy niż puste pole.
    """
    wartosc = (wartosc or "").strip()
    if not wartosc:
        return ""
    calosc = telefon(wartosc)
    if calosc.startswith("+48"):
        return calosc
    czesci = []
    for czesc in re.split(r"[;,/]|\bdo\b|\bwew\b", wartosc):
        numer = telefon(czesc)
        if numer.startswith("+48") and numer not in czesci:
            czesci.append(numer)
    return ", ".join(czesci)


def edoreczenia(wartosc):
    wartosc = (wartosc or "").strip().upper()
    return wartosc if ADE.match(wartosc) else ""


def poczta(wartosc):
    """POL-on bywa podaje kilka adresów w jednym polu, rozdzielonych przecinkiem."""
    adresy = [a.strip() for a in re.split(r"[;,\s]+", wartosc or "") if "@" in a]
    return "; ".join(dict.fromkeys(adresy))


def cyfry(wartosc):
    return re.sub(r"\D", "", wartosc or "")


def czynna(wpis):
    """POL-on prowadzi też instytucje zlikwidowane, przekształcone i wykreślone."""
    return (wpis.get("status") or "").strip() == STATUS_CZYNNY


def wczytaj_katalog(sciezka):
    plik = open(sciezka, encoding="utf-8", errors="replace", newline="")
    return [w for w in csv.DictReader(plik, delimiter=";") if w["Status"] == "ACTIVE"]


def wedle_regonu(katalog):
    """Katalog bywa ma kilka wpisów o tym samym REGON-ie — bierzemy pierwszy."""
    indeks = {}
    for wiersz in katalog:
        regon = cyfry(wiersz["REGON"])
        if regon:
            indeks.setdefault(regon, wiersz)
            if len(regon) == 14:
                indeks.setdefault(regon[:9], wiersz)
    return indeks


def nazwy_kart(sciezka_bazy):
    """Nazwy kart już zapisanych w bazie — zbiór nie powtarza tego, co w niej jest."""
    baza = sqlite3.connect(f"file:{sciezka_bazy}?mode=ro", uri=True)
    nazwy = {klucz_nazwy(n) for (n,) in baza.execute("select nazwa from karty")}
    baza.close()
    return nazwy


def klucz_nazwy(nazwa):
    tekst = (nazwa or "").lower().translate(
        str.maketrans("ąćęłńóśźż", "acelnoszz")
    )
    return re.sub(r"[^a-z0-9]+", "", tekst)


def pusty():
    return {
        "nazwa": "", "rodzaj": "", "grupa": GRUPA, "ulica": "", "kod_pocztowy": "",
        "miejscowosc": "", "wojewodztwo": "", "powiat": "", "gmina": "", "telefon": "",
        "email": "", "www": "", "epuap": "", "edoreczenia": "", "nip": "", "regon": "",
        "teryt_siedziby": "", "jednostka_nadrzedna": "", "obszar": "", "zrodlo": "",
    }


def z_polonu(wpis, rodzaj, katalog_wedle_regonu):
    regon = cyfry(wpis.get("regon"))
    wiersz = katalog_wedle_regonu.get(regon) or katalog_wedle_regonu.get(regon[:9])
    adres = (wpis.get("addresses") or [{}])[0]
    rekord = pusty()
    rekord.update(
        nazwa=re.sub(r"\s+", " ", (wpis.get("name") or "").strip()),
        rodzaj=rodzaj,
        obszar=OBSZAR_RODZAJU.get(rodzaj, ""),
        ulica=adres_polon(wpis) or adres_polon(adres),
        kod_pocztowy=(wpis.get("postalCd") or adres.get("postalCd") or "").strip(),
        miejscowosc=(wpis.get("city") or adres.get("city") or "").strip(),
        wojewodztwo=(wpis.get("voivodeship") or adres.get("voivodeship") or "").strip().lower(),
        telefon=telefony(wpis.get("phone")),
        email=poczta(wpis.get("eMail")),
        www=adres_www(wpis.get("www")),
        epuap=(wpis.get("espAddress") or "").strip(),
        edoreczenia=edoreczenia(wpis.get("edaAddress")),
        nip=cyfry(wpis.get("nip")),
        regon=regon,
        zrodlo=ZRODLO_POLON,
    )
    if rodzaj == RODZAJ_PAN:
        rekord["jednostka_nadrzedna"] = NADRZEDNA_PAN
    else:
        rekord["jednostka_nadrzedna"] = URZAD_ORGANU.get(
            oczysc_organ(wpis.get("supervisingInstitutionName")), ""
        )
    if wiersz:
        rekord["powiat"] = (wiersz["Powiat siedziby"] or "").strip()
        rekord["gmina"] = (wiersz["Gmina siedziby"] or "").strip()
        rekord["zrodlo"] = ZRODLO_OBA
        for pole, kolumna in (
            ("telefon", "Telefon"), ("www", "Strona www"), ("nip", "NIP"),
            ("epuap", "Adresy elektroniczne (ESP)"),
        ):
            if not rekord[pole] and (wiersz[kolumna] or "").strip():
                wartosc = (wiersz[kolumna] or "").strip()
                rekord[pole] = {
                    "telefon": telefony, "www": adres_www, "nip": cyfry,
                }.get(pole, lambda x: x)(wartosc)
        if not rekord["edoreczenia"]:
            rekord["edoreczenia"] = edoreczenia(wiersz["Adres do e-doręczeń (ADE)"])
        if not rekord["ulica"]:
            rekord["ulica"] = adres_kpp(wiersz)
        if not rekord["kod_pocztowy"]:
            rekord["kod_pocztowy"] = (wiersz["Kod pocztowy siedziby"] or "").strip()
        if not rekord["miejscowosc"]:
            rekord["miejscowosc"] = (wiersz["Miasto siedziby"] or "").strip()
        if not rekord["wojewodztwo"]:
            rekord["wojewodztwo"] = (wiersz["Województwo siedziby"] or "").strip().lower()
    return rekord


def oczysc_organ(nazwa):
    """POL-on dopisuje do nazwy organu jego dawne brzmienie w nawiasie."""
    return re.sub(r"\s*\(.*?\)\s*$", "", (nazwa or "").strip())


def komisje_egzaminacyjne(katalog):
    rekordy = []
    for wiersz in katalog:
        if wiersz["Typ podmiotu"] != "komisje egzaminacyjne":
            continue
        if "OKRĘGOWA KOMISJA EGZAMINACYJNA" not in wiersz["Nazwa podmiotu"].upper():
            continue
        rekord = pusty()
        rekord.update(
            nazwa=nazwa_wlasna(wiersz["Nazwa podmiotu"]),
            rodzaj=RODZAJ_KOMISJE,
            obszar=OBSZAR_RODZAJU[RODZAJ_KOMISJE],
            ulica=adres_kpp(wiersz),
            kod_pocztowy=(wiersz["Kod pocztowy siedziby"] or "").strip(),
            miejscowosc=(wiersz["Miasto siedziby"] or "").strip(),
            wojewodztwo=(wiersz["Województwo siedziby"] or "").strip().lower(),
            powiat=(wiersz["Powiat siedziby"] or "").strip(),
            gmina=(wiersz["Gmina siedziby"] or "").strip(),
            telefon=telefony(wiersz["Telefon"]),
            www=adres_www(wiersz["Strona www"]),
            epuap=(wiersz["Adresy elektroniczne (ESP)"] or "").strip(),
            edoreczenia=edoreczenia(wiersz["Adres do e-doręczeń (ADE)"]),
            nip=cyfry(wiersz["NIP"]),
            regon=cyfry(wiersz["REGON"]),
            jednostka_nadrzedna="Centralna Komisja Egzaminacyjna w Warszawie",
            zrodlo=ZRODLO_KPP,
        )
        rekordy.append(rekord)
    return rekordy


def zloz(polon, katalog, znane):
    katalog_wedle_regonu = wedle_regonu(katalog)
    rekordy = []
    pominiete = {"niepubliczne": 0, "nieczynne": 0, "powtorzone": 0}
    for wpis in polon:
        rodzaj = rodzaj_karty(wpis)
        if not rodzaj:
            pominiete["niepubliczne"] += 1
            continue
        if not czynna(wpis):
            pominiete["nieczynne"] += 1
            continue
        rekord = z_polonu(wpis, rodzaj, katalog_wedle_regonu)
        if klucz_nazwy(rekord["nazwa"]) in znane:
            pominiete["powtorzone"] += 1
            continue
        rekordy.append(rekord)
    for rekord in komisje_egzaminacyjne(katalog):
        if klucz_nazwy(rekord["nazwa"]) in znane:
            pominiete["powtorzone"] += 1
            continue
        rekordy.append(rekord)
    return rekordy, pominiete


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--polon", required=True, help="wykaz instytucji POL-on w formacie JSON")
    parser.add_argument("--katalog", required=True, help="Katalog Podmiotów Publicznych w CSV")
    parser.add_argument("--baza", required=True, help="baza produkcyjna, otwierana tylko do odczytu")
    parser.add_argument("--wynik", required=True, help="plik zbioru w formacie JSONL")
    args = parser.parse_args()

    polon = json.load(open(args.polon, encoding="utf-8"))
    katalog = wczytaj_katalog(args.katalog)
    rekordy, pominiete = zloz(polon, katalog, nazwy_kart(args.baza))
    rekordy.sort(key=lambda r: (r["rodzaj"], r["nazwa"]))
    with open(args.wynik, "w", encoding="utf-8") as plik:
        plik.writelines(json.dumps(rekord, ensure_ascii=False) + "\n" for rekord in rekordy)
    print(f"zapisano {len(rekordy)} rekordów do {args.wynik}")
    print("pominięto:", pominiete)


if __name__ == "__main__":
    main()
