"""Złożenie zbioru: ośrodki ruchu drogowego, zarządy dróg, muzea i instytucje kultury.

Podstawą jest Katalog Podmiotów Publicznych — jedyne otwarte źródło, które dla tych
czterech rodzajów jednostek podaje własny REGON, NIP, adres siedziby z podziałem
terytorialnym, stronę, skrytkę ESP i adres do e-doręczeń. Muzea rejestrowe biorą się
z Państwowego Rejestru Muzeów, a ich adresy i przynależność terytorialną uzupełnia
Wykaz muzeów ministra właściwego do spraw kultury.

Rozstrzygnięcie karta czy komórka opiera się na stanie faktycznym, nie na domyśle:
jednostka z własnym REGON-em w Katalogu Podmiotów Publicznych to karta, a komórka
starostwa — rozpoznana z treści strony powiatu przez sondę — dostaje pole `komorka_w`
z nazwą starostwa i nie zakłada karty. Powiaty, dla których żadnego z dwóch dowodów
nie udało się zdobyć, nie trafiają do zbioru wcale; ich wykaz idzie do raportu.

Adresy źródeł nie są wpisane w kod — pliki wskazuje się argumentami, a ich pochodzenie
opisuje `word_drogi_kultura-zrodla.tsv` w katalogu zbioru.
"""

import argparse
import csv
import difflib
import json
import re
import sqlite3
import sys

GRUPA = "Instytucje spoza drzewa katalogowego"
RODZAJ_WORD = "Wojewódzkie ośrodki ruchu drogowego"
RODZAJ_ZDW = "Zarządy dróg wojewódzkich"
RODZAJ_ZDP = "Zarządy dróg powiatowych"
RODZAJ_MUZEA = "Muzea wpisane do Państwowego Rejestru Muzeów"
RODZAJ_KULTURA = "Państwowe instytucje kultury"

ZRODLO_KPP = "Katalog Podmiotów Publicznych — wydanie sierpniowe 2026, dane.gov.pl"
ZRODLO_PRM = "Państwowy Rejestr Muzeów — wykaz ministra właściwego do spraw kultury"
ZRODLO_WYKAZ = "Wykaz muzeów ministra właściwego do spraw kultury"
ZRODLO_SONDA = "strona podmiotowa powiatu — nazwa komórki drogowej starostwa"

# Katalog Podmiotów Publicznych zapisuje nazwy wersalikami. Wykaz wyjątków jest krótki
# i dotyczy wyłącznie zapisu: spójników, przyimków i skrótów, które w nazwie własnej
# zostają małą literą. Liczebniki rzymskie wracają do wersalików osobną regułą.
MALA_LITERA = {
    "w", "we", "i", "oraz", "z", "ze", "na", "do", "dla", "o", "od", "po", "przy",
    "pod", "nad", "przed", "za", "im", "im.", "ks.", "pw.", "m.", "st.", "siedzibą",
    "siedziba", "a", "u", "ku",
}
# Numery kierunkowe stref numeracyjnych. Bez tego wykazu numer stacjonarny zaczynający
# się cyfrą 6 albo 7 zostałby rozbity jak komórkowy, po trójkach.
KIERUNKOWE = {
    "12", "13", "14", "15", "16", "17", "18", "22", "23", "24", "25", "29", "32", "33",
    "34", "41", "42", "43", "44", "46", "48", "52", "54", "55", "56", "58", "59", "61",
    "62", "63", "65", "67", "68", "71", "74", "75", "76", "77", "81", "82", "83", "84",
    "85", "86", "87", "89", "91", "94", "95",
}
RZYMSKIE = re.compile(r"^[IVXLCDM]+$")
SKROT_Z_KROPKA = re.compile(r"^(?:[a-ząćęłńóśźż]{1,3}\.)+$")
DIAKRYTYKI = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
NIEISTOTNE = re.compile(r"\b(?:im|imienia|w|we|z|ze|i|oraz|the)\b")


def wielka_pierwsza(czlon):
    """Pierwsza litera członu bywa poprzedzona cudzysłowem albo nawiasem."""
    for pozycja, znak in enumerate(czlon):
        if znak.isalpha():
            return czlon[:pozycja] + znak.upper() + czlon[pozycja + 1:]
    return czlon


def nazwa_wlasna(tekst):
    """Sprowadza nazwę zapisaną wersalikami do postaci, jaką nosi karta w bazie."""
    tekst = re.sub(r"\s+", " ", (tekst or "").strip())
    if not tekst or tekst != tekst.upper():
        return tekst
    czlony = []
    for pozycja, czlon in enumerate(tekst.split(" ")):
        maly = czlon.lower()
        if RZYMSKIE.match(czlon) and len(czlon) > 1:
            czlony.append(czlon)
        elif pozycja and (maly in MALA_LITERA or SKROT_Z_KROPKA.match(maly)):
            czlony.append(maly)
        else:
            czlony.append("-".join(wielka_pierwsza(c) for c in maly.split("-")))
    return " ".join(czlony)


def bez_ogonkow(tekst):
    return re.sub(r"[^a-z0-9]+", "", (tekst or "").lower().translate(DIAKRYTYKI))


def klucz(nazwa):
    """Klucz porównawczy nazw z dwóch wykazów: bez diakrytyków, znaków i spójników."""
    tekst = (nazwa or "").lower().translate(DIAKRYTYKI)
    tekst = NIEISTOTNE.sub(" ", tekst)
    return re.sub(r"[^a-z0-9]+", "", tekst)


def telefon(wartosc):
    """Katalog podaje sam ciąg cyfr, bywa z zerem międzymiastowym albo z prefiksem 48.

    Postać karty jest ta sama, co w bazie: numer stacjonarny rozbity po kierunkowym,
    komórkowy po trójkach. Ciągu innej długości nie przerabiamy — trafia bez zmiany,
    bo bywa numerem skróconym albo zapisem zakresu.
    """
    cyfry = re.sub(r"\D", "", wartosc or "")
    if len(cyfry) == 11 and cyfry.startswith("48"):
        cyfry = cyfry[2:]
    if len(cyfry) == 10 and cyfry.startswith("0"):
        cyfry = cyfry[1:]
    if len(cyfry) != 9:
        return (wartosc or "").strip()
    if cyfry[:2] in KIERUNKOWE:
        return f"+48 {cyfry[:2]} {cyfry[2:5]} {cyfry[5:7]} {cyfry[7:]}"
    if cyfry[0] in "45678":
        return f"+48 {cyfry[:3]} {cyfry[3:6]} {cyfry[6:]}"
    return f"+48 {cyfry[:2]} {cyfry[2:5]} {cyfry[5:7]} {cyfry[7:]}"


def strona(wartosc):
    wartosc = (wartosc or "").strip()
    if wartosc and not wartosc.startswith("http"):
        wartosc = "https://" + wartosc
    return wartosc


def dopelnij_ulice(ulica, miejscowosc):
    """Adres wiejski bywa samym numerem domu — bez nazwy miejscowości jest nieczytelny."""
    if ulica and not re.search(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]", ulica) and miejscowosc:
        return f"{miejscowosc} {ulica}".strip()
    return ulica


def adres(wiersz):
    ulica = " ".join(
        czesc for czesc in (wiersz["Ulica siedziby"], wiersz["Numer budynku siedziby"]) if czesc
    ).strip()
    lokal = (wiersz["Numer lokalu siedziby"] or "").strip()
    if ulica and lokal:
        ulica = f"{ulica}/{lokal}"
    return re.sub(r"^(?:ul\.|al\.|pl\.|os\.)\s*", "", ulica).strip()


def pusty_rekord():
    return {
        "nazwa": "", "rodzaj": "", "grupa": GRUPA, "ulica": "", "kod_pocztowy": "",
        "miejscowosc": "", "wojewodztwo": "", "powiat": "", "gmina": "", "telefon": "",
        "email": "", "www": "", "epuap": "", "edoreczenia": "", "nip": "", "regon": "",
        "teryt_siedziby": "", "jednostka_nadrzedna": "", "obszar": "", "zrodlo": "",
    }


def z_katalogu(wiersz, rodzaj):
    rekord = pusty_rekord()
    rekord.update(
        nazwa=nazwa_wlasna(wiersz["Nazwa podmiotu"]),
        rodzaj=rodzaj,
        ulica=dopelnij_ulice(adres(wiersz), (wiersz["Miasto siedziby"] or "").strip()),
        kod_pocztowy=(wiersz["Kod pocztowy siedziby"] or "").strip(),
        miejscowosc=(wiersz["Miasto siedziby"] or "").strip(),
        wojewodztwo=(wiersz["Województwo siedziby"] or "").strip().lower(),
        powiat=(wiersz["Powiat siedziby"] or "").strip(),
        gmina=(wiersz["Gmina siedziby"] or "").strip(),
        telefon=telefon(wiersz["Telefon"]),
        www=strona(wiersz["Strona www"]),
        epuap=(wiersz["Adresy elektroniczne (ESP)"] or "").strip(),
        edoreczenia=(wiersz["Adres do e-doręczeń (ADE)"] or "").strip(),
        nip=re.sub(r"\D", "", wiersz["NIP"] or ""),
        regon=re.sub(r"\D", "", wiersz["REGON"] or ""),
        zrodlo=ZRODLO_KPP,
    )
    return rekord


def wczytaj_katalog(sciezka):
    """Plik Katalogu bywa w jednej porcji zapisany bajtami spoza UTF-8 — nie przerywamy."""
    plik = open(sciezka, encoding="utf-8", errors="replace", newline="")
    return [w for w in csv.DictReader(plik, delimiter=";") if w["Status"] == "ACTIVE"]


def przymiotnik_dopelniacz(wojewodztwo):
    """„mazowieckie” → „Mazowieckiego”; człony złożone odmieniamy tylko w ostatnim."""
    czlony = wojewodztwo.lower().split("-")
    odmienione = [c[:1].upper() + c[1:] for c in czlony]
    odmienione[-1] = re.sub(r"ie$", "iego", odmienione[-1])
    return "-".join(odmienione)


def starostwa(sciezka_bazy):
    """Nazwy starostw bierzemy z bazy produkcyjnej — wyłącznie do odczytu.

    Drugi wykaz, po miejscowości siedziby, jest potrzebny dla zarządów dróg powiatu
    ziemskiego z siedzibą w mieście na prawach powiatu: Katalog wpisuje im wtedy
    w pole powiatu nazwę miasta, a starostwa o takim powiecie nie ma.
    """
    baza = sqlite3.connect(f"file:{sciezka_bazy}?mode=ro", uri=True)
    zapytanie = (
        "select k.nazwa, k.wojewodztwo, k.powiat, k.miejscowosc from karty k "
        "join karty_katalog kk on kk.karta_id = k.id where kk.tree = 'sp_32'"
    )
    wedle_powiatu = {}
    wedle_miasta = {}
    for nazwa, wojewodztwo, powiat, miejscowosc in baza.execute(zapytanie):
        wedle_powiatu[((wojewodztwo or "").lower(), (powiat or "").lower())] = nazwa
        wedle_miasta.setdefault(((wojewodztwo or "").lower(), bez_ogonkow(miejscowosc)), nazwa)
    baza.close()
    return wedle_powiatu, wedle_miasta


def osrodki_ruchu_drogowego(katalog):
    # Nazwa oddziału nie zawsze powtarza nazwę ośrodka dosłownie — ośrodek olsztyński
    # występuje w niej z członem „Regionalne Centrum Bezpieczeństwa Ruchu Drogowego”.
    # Dlatego oddział przypisujemy do ośrodka z tego samego województwa, po podobieństwie.
    osrodki = {}
    for wiersz in katalog:
        if (wiersz["Typ podmiotu"], wiersz["Podtyp podmiotu"]) == ("ośrodki ruchu drogowego", "wojewódzkie"):
            wojewodztwo = (wiersz["Województwo siedziby"] or "").strip().lower()
            osrodki.setdefault(wojewodztwo, {})[klucz(wiersz["Nazwa podmiotu"])] = nazwa_wlasna(
                wiersz["Nazwa podmiotu"]
            )
    rekordy = []
    for wiersz in katalog:
        if wiersz["Typ podmiotu"] != "ośrodki ruchu drogowego":
            continue
        rekord = z_katalogu(wiersz, RODZAJ_WORD)
        wojewodztwo = rekord["wojewodztwo"]
        rekord["jednostka_nadrzedna"] = "Urząd Marszałkowski Województwa " + przymiotnik_dopelniacz(wojewodztwo)
        if wiersz["Podtyp podmiotu"] == "wojewódzkie":
            rekord["obszar"] = (
                "sprawy uprawnień do kierowania pojazdami — obszar wyznaczony przez "
                f"sejmik województwa; siedziba w województwie {wojewodztwo}"
            )
        else:
            # Oddział bez własnego REGON-u nie jest jednostką, tylko komórką ośrodka.
            macierzysty = nazwa_wlasna(
                re.split(r"[,]?\s+ODDZIA[ŁL]\s|[,]?\s+Oddzia[łl]\s", wiersz["Nazwa podmiotu"])[0].strip()
            )
            wojewodzkie = osrodki.get(wojewodztwo, {})
            trafienie = difflib.get_close_matches(klucz(macierzysty), list(wojewodzkie), n=1, cutoff=0.6)
            if trafienie:
                macierzysty = wojewodzkie[trafienie[0]]
            rekord["komorka_w"] = macierzysty
            rekord["obszar"] = f"oddział terenowy ośrodka: {macierzysty}"
        rekordy.append(rekord)
    return rekordy


def zarzady_drog_wojewodzkich(katalog):
    rekordy = []
    for wiersz in katalog:
        if (wiersz["Typ podmiotu"], wiersz["Podtyp podmiotu"]) != ("zarządy dróg", "wojewódzkie"):
            continue
        nazwa = wiersz["Nazwa podmiotu"].upper()
        if "DR" not in nazwa:
            # W tym podtypie Katalog trzyma też jednostkę obsługi przejść granicznych.
            continue
        rekord = z_katalogu(wiersz, RODZAJ_ZDW)
        wojewodztwo = rekord["wojewodztwo"]
        rekord["jednostka_nadrzedna"] = "Urząd Marszałkowski Województwa " + przymiotnik_dopelniacz(wojewodztwo)
        rekord["obszar"] = f"drogi wojewódzkie — województwo {wojewodztwo}"
        rekordy.append(rekord)
    return rekordy


NAZWA_KOMORKI = re.compile(r"^(?:Wydzia[łl]|Referat|Biuro|Oddzia[łl])\s+\S")


def nazwa_komorki_wiarygodna(nazwa):
    """Sonda czyta tekst strony, więc bywa, że złapie zdanie, a nie nazwę komórki."""
    nazwa = re.sub(r"\s+", " ", nazwa).strip()
    # Wykazy komórek niosą przy nazwie symbol kancelaryjny — do karty nie należy.
    nazwa = re.sub(r"\s*[:(]\s*[A-ZŁŚŻ0-9-]{2,8}\)?\s*$", "", nazwa).strip()
    if not NAZWA_KOMORKI.match(nazwa) or len(nazwa.split(" ")) > 7:
        return ""
    if re.search(r"\b(wykonuje|zajmuje|realizuje|prowadzi|odpowiada)\b", nazwa, re.IGNORECASE):
        return ""
    return nazwa


def siedziby_powiatow(katalog):
    """Powiat ziemski o siedzibie w mieście na prawach powiatu: nazwa przymiotnikowa
    powiatu z Katalogu wskazuje miasto, w którym stoi jego starostwo."""
    mapa = {}
    for wiersz in katalog:
        if (wiersz["Typ podmiotu"], wiersz["Podtyp podmiotu"]) != (
            "jednostki samorządu terytorialnego", "powiaty"
        ):
            continue
        nazwa = re.sub(r"^POWIAT\s+", "", (wiersz["Nazwa podmiotu"] or "").upper()).strip()
        wojewodztwo = (wiersz["Województwo siedziby"] or "").strip().lower()
        mapa[(wojewodztwo, bez_ogonkow(nazwa))] = bez_ogonkow(wiersz["Miasto siedziby"] or "")
    return mapa


def zarzady_drog_powiatowych(katalog, mapa_starostw, sonda):
    """Karty z Katalogu, komórki z sondy po stronach powiatów bez własnej jednostki."""
    siedziby = siedziby_powiatow(katalog)
    rekordy = []
    obsluzone = set()
    nazwy_jednostek = set()
    for wiersz in katalog:
        if wiersz["Typ podmiotu"] != "zarządy dróg":
            continue
        nazwa = wiersz["Nazwa podmiotu"].upper()
        powiatowa = wiersz["Podtyp podmiotu"] == "powiatowe" or "POWIATOW" in nazwa
        if not powiatowa or wiersz["Podtyp podmiotu"] in ("wojewódzkie", "wojewódzkie - rejony drogowe"):
            continue
        rekord = z_katalogu(wiersz, RODZAJ_ZDP)
        klucz_powiatu = (rekord["wojewodztwo"], rekord["powiat"].lower())
        przez_miasto = siedziby.get((rekord["wojewodztwo"], bez_ogonkow(rekord["powiat"])), "")
        rekord["jednostka_nadrzedna"] = (
            mapa_starostw[0].get(klucz_powiatu)
            or mapa_starostw[1].get((rekord["wojewodztwo"], bez_ogonkow(rekord["powiat"])))
            or mapa_starostw[1].get((rekord["wojewodztwo"], przez_miasto))
            or ""
        )
        rekord["obszar"] = f"drogi powiatowe — powiat {rekord['powiat']}"
        obsluzone.add(klucz_powiatu)
        nazwy_jednostek.add(klucz(rekord["nazwa"]))
        rekordy.append(rekord)

    for wynik in sonda:
        klucz_powiatu = (wynik["woj"].lower(), wynik["powiat"].lower())
        if klucz_powiatu in obsluzone:
            continue
        starostwo = mapa_starostw[0].get(klucz_powiatu, "")
        if wynik["jednostka"] and klucz(wynik["jednostka"][0]) not in nazwy_jednostek:
            rekord = pusty_rekord()
            rekord.update(
                nazwa=wynik["jednostka"][0].strip(),
                rodzaj=RODZAJ_ZDP,
                wojewodztwo=wynik["woj"].lower(),
                powiat=wynik["powiat"],
                jednostka_nadrzedna=starostwo,
                obszar=f"drogi powiatowe — powiat {wynik['powiat']}",
                zrodlo="strona podmiotowa powiatu — wykaz jednostek organizacyjnych",
            )
            rekordy.append(rekord)
            nazwy_jednostek.add(klucz(rekord["nazwa"]))
            obsluzone.add(klucz_powiatu)
            continue
        nazwa_komorki = next(
            (n for n in (nazwa_komorki_wiarygodna(k) for k in wynik["komorka"]) if n), ""
        )
        if nazwa_komorki and starostwo:
            rekord = pusty_rekord()
            rekord.update(
                nazwa=nazwa_komorki,
                rodzaj=RODZAJ_ZDP,
                wojewodztwo=wynik["woj"].lower(),
                powiat=wynik["powiat"],
                jednostka_nadrzedna=starostwo,
                obszar=f"drogi powiatowe — powiat {wynik['powiat']}",
                zrodlo=ZRODLO_SONDA,
            )
            rekord["komorka_w"] = starostwo
            rekordy.append(rekord)
            obsluzone.add(klucz_powiatu)
    return rekordy


def wczytaj_muzea_rejestrowe(sciezka_prm):
    plik = open(sciezka_prm, encoding="utf-8", newline="")
    wpisy = []
    for wiersz in csv.DictReader(plik, delimiter=";"):
        nazwa = re.sub(r"\s+", " ", (wiersz.get("Nazwa Muzeum") or "").strip())
        if not nazwa:
            continue
        wykreslenie = next(
            (v for k, v in wiersz.items() if k and k.startswith("Data wykreślenia")), ""
        )
        if (wykreslenie or "").strip():
            continue
        wpisy.append(
            {
                "nazwa": nazwa,
                "kod_pocztowy": (wiersz.get("Kod pocztowy ") or "").strip(),
                "miejscowosc": re.sub(r"\s+", " ", (wiersz.get("Miejscowość ") or "").strip()),
                "ulica": " ".join(
                    czesc.strip()
                    for czesc in (wiersz.get("Ulica ") or "", wiersz.get("nr budynku ") or "")
                    if czesc.strip()
                ),
                "organizator": re.sub(r"\s+", " ", (wiersz.get("Nazwa Organizatora ") or "").strip()),
            }
        )
    return wpisy


def wczytaj_wykaz_muzeow(sciezka):
    plik = open(sciezka, encoding="utf-8", newline="")
    mapa = {}
    for wiersz in csv.DictReader(plik, delimiter=";"):
        nazwa = re.sub(r"\s+", " ", (wiersz.get("Nazwa Muzeum") or "").strip())
        if nazwa:
            mapa.setdefault(klucz(nazwa), wiersz)
    return mapa


def dopasuj_przyblizone(kluczyk, miejscowosc, wedle_miasta):
    """Wykazy zapisują tę samą nazwę różnie: raz z miastem, raz bez, bywa z literówką.

    Przybliżenia szukamy wyłącznie wśród instytucji z tej samej miejscowości i przy
    wysokim progu podobieństwa — inaczej dwa muzea okręgowe z sąsiednich miast zlałyby
    się w jedno.
    """
    kandydaci = wedle_miasta.get(bez_ogonkow(miejscowosc), {})
    trafienie = difflib.get_close_matches(kluczyk, list(kandydaci), n=1, cutoff=0.86)
    return kandydaci[trafienie[0]] if trafienie else None


def muzea(katalog, wpisy_prm, wykaz, mapa_starostw):
    z_kpp = {}
    wedle_miasta = {}
    for wiersz in katalog:
        if wiersz["Typ podmiotu"] != "instytucje kultury":
            continue
        kluczyk = klucz(wiersz["Nazwa podmiotu"])
        z_kpp.setdefault(kluczyk, wiersz)
        miasto = bez_ogonkow((wiersz["Miasto siedziby"] or "").strip())
        wedle_miasta.setdefault(miasto, {}).setdefault(kluczyk, wiersz)
    rekordy = []
    braki = []
    przyblizone = 0
    for wpis in wpisy_prm:
        kluczyk = klucz(wpis["nazwa"])
        wiersz = z_kpp.get(kluczyk)
        if wiersz is None:
            wiersz = dopasuj_przyblizone(kluczyk, wpis["miejscowosc"], wedle_miasta)
            przyblizone += 1 if wiersz else 0
        rekord = z_katalogu(wiersz, RODZAJ_MUZEA) if wiersz else pusty_rekord()
        rekord["rodzaj"] = RODZAJ_MUZEA
        rekord["nazwa"] = wpis["nazwa"]
        rekord["zrodlo"] = ZRODLO_PRM + ("; " + ZRODLO_KPP if wiersz else "")
        if not rekord["ulica"]:
            rekord["ulica"] = wpis["ulica"]
        if not rekord["kod_pocztowy"]:
            rekord["kod_pocztowy"] = wpis["kod_pocztowy"]
        if not rekord["miejscowosc"]:
            rekord["miejscowosc"] = wpis["miejscowosc"]
        opis = wykaz.get(kluczyk)
        if opis:
            rekord["wojewodztwo"] = rekord["wojewodztwo"] or (opis["Województwo"] or "").strip().lower()
            rekord["powiat"] = rekord["powiat"] or (opis["Powiat"] or "").strip()
            rekord["gmina"] = rekord["gmina"] or (opis["Gmina"] or "").strip()
            rekord["zrodlo"] += "; " + ZRODLO_WYKAZ
        rekord["obszar"] = "muzeum wpisane do Państwowego Rejestru Muzeów"
        rekord["organizator"] = wpis["organizator"]
        if wpis["organizator"].lower().startswith("minister kultury"):
            rekord["jednostka_nadrzedna"] = "Ministerstwo Kultury i Dziedzictwa Narodowego"
        rekordy.append(rekord)
        if not wiersz:
            braki.append(wpis["nazwa"])
    return rekordy, braki, przyblizone


def panstwowe_instytucje_kultury(katalog, nazwy_muzeow, regony_muzeow):
    """Państwowa instytucja kultury to ta, którą Katalog opisuje własnością publiczną
    Skarbu Państwa albo państwowej osoby prawnej — muzea rejestrowe idą osobno."""
    rekordy = []
    for wiersz in katalog:
        if wiersz["Typ podmiotu"] != "instytucje kultury":
            continue
        wlasnosc = wiersz["Forma własności"] or ""
        if not (wlasnosc.startswith("111") or wlasnosc.startswith("112")):
            continue
        # Muzeum rejestrowe bywa w Katalogu pod nazwą inną niż w rejestrze; wtedy zdradza
        # je dopiero REGON wpisu, który przy muzeum już wykorzystaliśmy.
        if klucz(wiersz["Nazwa podmiotu"]) in nazwy_muzeow:
            continue
        if re.sub(r"\D", "", wiersz["REGON"] or "") in regony_muzeow:
            continue
        rekord = z_katalogu(wiersz, RODZAJ_KULTURA)
        rekord["obszar"] = "państwowa instytucja kultury"
        rekordy.append(rekord)
    return rekordy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--katalog-podmiotow", required=True)
    parser.add_argument("--rejestr-muzeow", required=True)
    parser.add_argument("--wykaz-muzeow", required=True)
    parser.add_argument("--sonda-powiatow", required=True)
    parser.add_argument("--baza", required=True, help="baza produkcyjna, tylko do odczytu")
    parser.add_argument("--wyjscie", required=True)
    args = parser.parse_args()

    katalog = wczytaj_katalog(args.katalog_podmiotow)
    mapa_starostw = starostwa(args.baza)
    sonda = json.load(open(args.sonda_powiatow, encoding="utf-8"))
    wpisy_prm = wczytaj_muzea_rejestrowe(args.rejestr_muzeow)
    wykaz = wczytaj_wykaz_muzeow(args.wykaz_muzeow)

    rekordy = []
    rekordy += osrodki_ruchu_drogowego(katalog)
    rekordy += zarzady_drog_wojewodzkich(katalog)
    rekordy += zarzady_drog_powiatowych(katalog, mapa_starostw, sonda)
    rekordy_muzea, braki, przyblizone = muzea(katalog, wpisy_prm, wykaz, mapa_starostw)
    rekordy += rekordy_muzea
    rekordy += panstwowe_instytucje_kultury(
        katalog,
        {klucz(r["nazwa"]) for r in rekordy_muzea},
        {r["regon"] for r in rekordy_muzea if r["regon"]},
    )

    # Ten sam podmiot bywa w Katalogu dwa razy, pod dwoma numerami KPPID. Zbiór oddajemy
    # bez powtórzeń: rozstrzyga nazwa w obrębie rodzaju, tak jak w module wczytującym.
    widziane = set()
    powtorzenia = 0
    with open(args.wyjscie, "w", encoding="utf-8") as plik:
        for rekord in rekordy:
            znamie = (rekord["rodzaj"], klucz(rekord["nazwa"]), rekord.get("komorka_w", ""))
            if znamie in widziane:
                powtorzenia += 1
                continue
            widziane.add(znamie)
            plik.write(json.dumps(rekord, ensure_ascii=False) + "\n")
    print("rekordów:", len(widziane), file=sys.stderr)
    print("powtórzenia odsiane:", powtorzenia, file=sys.stderr)
    print("muzea rejestrowe bez dopasowania w Katalogu:", len(braki), file=sys.stderr)
    print("muzea dopasowane przybliżeniem nazwy:", przyblizone, file=sys.stderr)
    for nazwa in braki:
        print("  brak w Katalogu:", nazwa, file=sys.stderr)


if __name__ == "__main__":
    main()
