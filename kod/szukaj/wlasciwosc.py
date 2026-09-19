# -*- coding: utf-8 -*-
"""Komplet organów właściwych dla wskazanego miejsca.

Jedno zapytanie — kod TERYT gminy — zamiast kilkunastu osobnych. Odpowiedź
zestawia rodzaj organu z wykazem kart i z podstawą, na której karta została
przypisana. Podstawa jest częścią wyniku, nie przypisem: właściwość miejscowa
wynika z rozporządzeń, a nie z odległości, więc czytelnik musi widzieć, czy
dane ustalenie stoi na wpisie o właściwości, na powiązaniu, czy tylko na
zgodności kodu TERYT siedziby.

Trzy tory doboru, o malejącej pewności:

    właściwość miejscowa  wpis w `wlasciwosc` obejmujący ten obszar   wysoka
    powiązanie            rola z `powiazania` od karty gminy          średnia
    zgodność TERYT        siedziba organu w tym samym powiecie        niska

Tor trzeci obejmuje wyłącznie organy powiatowe, dla których obszarem
właściwości jest z ustawy powiat ich siedziby. Dla rodzajów, o których baza
nie wie nic — samorządowe kolegia odwoławcze nie mają w niej ani jednego wpisu
o właściwości — zwracamy pustkę wraz z przyczyną. Zgadnięcie po najbliższej
siedzibie kosztowałoby użytkownika termin.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from normalizacja import bez_znakow  # noqa: E402

KOLUMNY_ORGANU = (
    "id",
    "nazwa",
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

DLUGOSC_TERYT_GMINY = 7
DLUGOSC_TERYT_POWIATU = 4
DLUGOSC_TERYT_WOJEWODZTWA = 2

# Obszary zapisane w `wlasciwosc` mają kod TERYT o długości zależnej od
# szczebla. Zapytanie o gminę musi trafić także we wpisy powiatowe
# i wojewódzkie — starostwo i wojewódzki sąd administracyjny są właściwe dla
# gminy, choć żaden z nich nie ma jej kodu przy sobie.
OBSZARY_GMINNE = ("gmina", "miejscowość", "dzielnica")

PEWNOSC_WYSOKA = "wysoka"
PEWNOSC_SREDNIA = "średnia"
PEWNOSC_NISKA = "niska"

PODSTAWA_WLASCIWOSC = "właściwość miejscowa"
PODSTAWA_POWIAZANIE = "powiązanie"
PODSTAWA_TERYT = "zgodność TERYT"

# Kolejność torów przy tej samej karcie: raz przypisana z wpisu o właściwości
# nie schodzi później do zgodności kodu.
WAGA_PODSTAWY = {PODSTAWA_WLASCIWOSC: 3, PODSTAWA_POWIAZANIE: 2, PODSTAWA_TERYT: 1}

ROLE_WLASCIWE = ("właściwa dla obszaru", "właściwa dla siedziby")
RODZAJE_GMINNE = ("Urzędy gmin", "Urzędy miast na prawach powiatu", "Urzędy dzielnic")

# Organy, których obszarem właściwości jest powiat, a siedzibą — miasto
# powiatowe. Baza nie ma dla nich wpisów w `wlasciwosc`, więc jedynym
# dostępnym torem jest zgodność członu powiatowego kodu TERYT siedziby.
# Wykaz jest zamknięty celowo: rozszerzenie go o rodzaj, którego obszar nie
# pokrywa się z powiatem, zamieniłoby ten tor w zgadywanie po odległości.
RODZAJE_POWIATOWE = (
    "Powiatowe inspektoraty nadzoru budowlanego",
    "Powiatowe stacje sanitarno-epidemiologiczne",
    "Powiatowe Urzędy Pracy",
    "Zakład Ubezpieczeń Społecznych – jednostki terytorialne",
    "Kasa Rolniczego Ubezpieczenia Społecznego",
)

RODZAJ_SADU_REJONOWEGO = "Sądy rejonowe"
RODZAJ_KOMORNIKA = "Komornicy sądowi"

UWAGA_PODZIAL = (
    "gmina jest podzielona między kilka organów tego rodzaju wedle dzielnic"
    " albo ulic; baza nie zna granicy wewnątrz gminy"
)
UWAGA_POWIAT = (
    "przypisanie z członu powiatowego kodu TERYT siedziby, nie z wpisu"
    " o właściwości miejscowej"
)
UWAGA_ZUS = (
    "wykaz obejmuje jednostki ZUS z tego powiatu; oddział właściwy dla sprawy"
    " bywa położony w innym powiecie"
)
UWAGA_KOMORNIK = (
    "rewir komornika to obszar właściwości sądu rejonowego, przy którym działa;"
    " wierzyciel ma prawo wyboru komornika poza rewirem"
)
UWAGA_WOJEWODZTWO = (
    "siedziba organu leży w innym województwie niż wskazany obszar — sprawdź"
    " właściwość, przypisanie może być niepełne"
)

# Rodzaje składające się na „komplet organów dla adresu". Rodzaj z tego wykazu,
# dla którego nie znaleziono nic, trafia do `brak_danych` wraz z przyczyną —
# milcząca nieobecność byłaby dla czytelnika nie do odróżnienia od „nie ma
# takiego organu".
RODZAJE_KOMPLETU = (
    "Sądy rejonowe",
    "Sądy okręgowe",
    "Sądy apelacyjne",
    "Sądy Administracyjne",
    "Prokuratury rejonowe",
    "Prokuratury okręgowe",
    "Prokuratury regionalne",
    "Urzędy skarbowe",
    "Urzędy stanu cywilnego",
    "Urzędy gmin",
    "Urzędy miast na prawach powiatu",
    "Urzędy dzielnic",
    "Starostwa powiatowe",
    "Samorządowe kolegia odwoławcze",
    "Powiatowe inspektoraty nadzoru budowlanego",
    "Powiatowe stacje sanitarno-epidemiologiczne",
    "Powiatowe Urzędy Pracy",
    "Zakład Ubezpieczeń Społecznych – jednostki terytorialne",
    "Kasa Rolniczego Ubezpieczenia Społecznego",
    "Regionalne dyrekcje ochrony środowiska",
    "Komornicy sądowi",
)

PRZYCZYNA_BRAKU = "brak w bazie danych o właściwości miejscowej dla tego rodzaju"


def _gmin(ile):
    """Odmiana rzeczownika „gmina" przy liczebniku — komunikat czyta człowiek."""
    if ile % 10 in (2, 3, 4) and ile % 100 not in (12, 13, 14):
        return "%d gminy" % ile
    return "%d gmin" % ile


class BladWlasciwosci(ValueError):
    """Zapytanie, którego nie da się rozstrzygnąć — zły kod albo brak danych."""


def normalizuj_teryt(teryt):
    """Kod TERYT gminy: siedem cyfr. Krótszy albo dłuższy odrzucamy.

    Kod obcięty do sześciu cyfr (bez znaku rodzaju gminy) bywa w obiegu, ale
    wskazuje wtedy dwie różne gminy — miejską i wiejską o tej samej nazwie.
    Dopowiedzenie brakującej cyfry byłoby wyborem za użytkownika.
    """
    czysty = "".join(z for z in str(teryt or "") if z.isdigit())
    if len(czysty) != DLUGOSC_TERYT_GMINY:
        raise BladWlasciwosci(
            "kod TERYT gminy ma %d cyfr, otrzymano %r" % (DLUGOSC_TERYT_GMINY, teryt)
        )
    return czysty


RODZAJE_CZESCI_GMINY = "45"
RODZAJE_DZIELNICY = "89"


def sprowadz_do_gminy(baza, teryt):
    """Kod części gminy sprowadzony do kodu gminy — odwzorowanie, nie domysł.

    Siódma cyfra kodu TERYT nazywa rodzaj jednostki. Cyfry 4 i 5 to miasto
    i obszar wiejski gminy miejsko-wiejskiej, a ta ma zawsze cyfrę 3; cyfry 8
    i 9 to dzielnica i delegatura miasta na prawach powiatu. Adresy instytucji
    bywają zapisane kodem części, a wpisy o właściwości — kodem gminy, więc bez
    tego kroku warszawski kod pocztowy wskazywałby dziewięć „różnych gmin".
    """
    if len(teryt) != DLUGOSC_TERYT_GMINY:
        return teryt
    if teryt[6] in RODZAJE_CZESCI_GMINY:
        return teryt[:6] + "3"
    if teryt[6] in RODZAJE_DZIELNICY:
        # Miasto na prawach powiatu jest jedyną gminą swojego powiatu, więc
        # sprowadzenie dzielnicy do gminy nie wymaga wyboru między kandydatami.
        wiersze = baza.execute(
            "SELECT DISTINCT teryt FROM wlasciwosc"
            " WHERE rodzaj_obszaru = 'gmina' AND teryt LIKE ? AND length(teryt) = ?",
            (teryt[:DLUGOSC_TERYT_POWIATU] + "%", DLUGOSC_TERYT_GMINY),
        ).fetchall()
        if len(wiersze) == 1:
            return wiersze[0][0]
    return teryt


def _wiersze(baza, zapytanie, parametry=()):
    return [dict(w) for w in baza.execute(zapytanie, parametry)]


def opis_gminy(baza, teryt):
    """Nazwa gminy, powiatu i województwa dla kodu — z wpisów o właściwości.

    Tablica `wlasciwosc` jest tu jedynym pełnym wykazem nazw obszarów: kolumna
    `karty.gmina` opisuje siedzibę instytucji, a nie każdą gminę kraju.
    """
    opis = {"teryt": teryt, "gmina": "", "powiat": "", "wojewodztwo": ""}
    for rodzaj_obszaru, dlugosc, pole in (
        ("gmina", DLUGOSC_TERYT_GMINY, "gmina"),
        ("powiat", DLUGOSC_TERYT_POWIATU, "powiat"),
        ("województwo", DLUGOSC_TERYT_WOJEWODZTWA, "wojewodztwo"),
    ):
        wiersz = baza.execute(
            "SELECT obszar FROM wlasciwosc WHERE rodzaj_obszaru = ? AND teryt = ?"
            " AND obszar <> '' LIMIT 1",
            (rodzaj_obszaru, teryt[:dlugosc]),
        ).fetchone()
        if wiersz:
            opis[pole] = wiersz[0]
    return opis


def gminy_wedle_nazwy(baza, nazwa):
    """Gminy o wskazanej nazwie — zawsze wykazem, nigdy pojedynczo.

    Nazwa gminy nie jest w Polsce jednoznaczna: samych gmin „Brzeg" jest kilka,
    a nazwa miejska i wiejska tego samego miasta różnią się wyłącznie ostatnią
    cyfrą kodu. Wybór należy do użytkownika.
    """
    szukana = bez_znakow(nazwa or "").strip()
    if not szukana:
        raise BladWlasciwosci("pusta nazwa gminy")
    znalezione = {}
    for wiersz in baza.execute(
        "SELECT DISTINCT obszar, teryt FROM wlasciwosc"
        " WHERE rodzaj_obszaru IN ('gmina', 'miejscowość') AND obszar <> '' AND teryt <> ''"
    ):
        if bez_znakow(wiersz[0]) == szukana:
            znalezione.setdefault(wiersz[1], wiersz[0])
    wykaz = []
    for teryt in sorted(znalezione):
        opis = opis_gminy(baza, teryt)
        # Nazwa spod wpisu gminnego jest urzędową nazwą gminy; nazwa spod wpisu
        # miejscowości bywa nazwą miasta w gminie o innej nazwie — bierzemy ją
        # dopiero wtedy, gdy wpisu gminnego dla tego kodu nie ma.
        opis["gmina"] = opis["gmina"] or znalezione[teryt]
        wykaz.append(opis)
    return wykaz


def gminy_wedle_kodu(baza, kod):
    """Gminy, w których leży wskazany kod pocztowy — wedle adresów kart.

    Baza nie ma wykazu kodów pocztowych; mapowanie powstaje z adresów samych
    instytucji, więc jest niepełne i zna wyłącznie kody, pod którymi jakaś
    instytucja ma siedzibę. Kod pocztowy bywa rozpięty na kilka gmin, dlatego
    wynikiem jest wykaz — funkcja nigdy nie wybiera gminy za użytkownika.
    """
    czysty = "".join(z for z in str(kod or "") if z.isdigit())
    if len(czysty) != 5:
        raise BladWlasciwosci("kod pocztowy ma pięć cyfr, otrzymano %r" % kod)
    wzor = "%s-%s" % (czysty[:2], czysty[2:])

    def _gminy(warunek, wartosc):
        teryty = set()
        for wiersz in baza.execute(
            "SELECT COALESCE(NULLIF(teryt_jednostki, ''), teryt_siedziby) FROM karty"
            " WHERE kod_pocztowy " + warunek,
            (wartosc,),
        ):
            kandydat = (wiersz[0] or "")[:DLUGOSC_TERYT_GMINY]
            if len(kandydat) == DLUGOSC_TERYT_GMINY:
                teryty.add(sprowadz_do_gminy(baza, kandydat))
        return sorted(teryty)

    teryty = _gminy("= ?", wzor)
    if teryty:
        return [opis_gminy(baza, teryt) for teryt in teryty]

    # Żadna instytucja nie siedzi dokładnie pod tym kodem. Sektor pocztowy —
    # cztery pierwsze cyfry — nie wykracza poza jedną miejscowość, więc gminy
    # znalezione po nim są wskazaniem prawdziwym, choć wywiedzionym pośrednio.
    # Gdy sektor wskazuje więcej niż jedną gminę, wynik i tak wraca jako
    # niejednoznaczny i użytkownik rozstrzyga sam.
    sasiednie = _gminy("LIKE ?", "%s-%s%%" % (czysty[:2], czysty[2:3]))
    return [dict(opis_gminy(baza, teryt), z_sektora_kodu=True) for teryt in sasiednie]


def _dolacz(zebrane, karta, podstawa, pewnosc, uwaga=""):
    """Jedna karta w wyniku raz — z najmocniejszą podstawą, jaką ją osiągnięto."""
    poprzednia = zebrane.get(karta["id"])
    if poprzednia and WAGA_PODSTAWY[poprzednia["podstawa"]] >= WAGA_PODSTAWY[podstawa]:
        if uwaga and uwaga not in poprzednia["uwagi"]:
            poprzednia["uwagi"].append(uwaga)
        return
    wpis = dict(karta)
    wpis["podstawa"] = podstawa
    wpis["pewnosc"] = pewnosc
    wpis["uwagi"] = (poprzednia or {}).get("uwagi", [])
    if uwaga and uwaga not in wpis["uwagi"]:
        wpis["uwagi"].append(uwaga)
    zebrane[karta["id"]] = wpis


def _z_wlasciwosci(baza, teryt, zebrane):
    """Tor pierwszy: wpisy o właściwości miejscowej obejmujące ten obszar."""
    znaki = ",".join("?" * len(OBSZARY_GMINNE))
    # Miasto na prawach powiatu podzielone na dzielnice ma wpisy o właściwości
    # zapisane kodem dzielnicy (siódma cyfra 8 albo 9), nie kodem gminy.
    # Zapytanie o Warszawę kodem gminy 1465011 mijało się przez to z dziewiętnastoma
    # urzędami skarbowymi i osiemnastoma urzędami dzielnic, choć wszystkie tam są.
    wzorzec_dzielnic = (
        teryt[:DLUGOSC_TERYT_POWIATU] + "___" if teryt[6] not in RODZAJE_DZIELNICY else ""
    )
    wiersze = _wiersze(
        baza,
        """
        SELECT %s, w.rodzaj_obszaru AS rodzaj_obszaru
          FROM wlasciwosc AS w JOIN karty AS k ON k.id = w.instytucja_id
         WHERE (w.rodzaj_obszaru IN (%s) AND w.teryt = ?)
            OR (w.rodzaj_obszaru IN (%s) AND ? <> '' AND w.teryt LIKE ?)
            OR (w.rodzaj_obszaru = 'powiat' AND w.teryt = ?)
            OR (w.rodzaj_obszaru = 'województwo' AND w.teryt = ?)
        """
        % (", ".join("k." + nazwa for nazwa in KOLUMNY_ORGANU), znaki, znaki),
        list(OBSZARY_GMINNE)
        + [teryt]
        + list(OBSZARY_GMINNE)
        + [wzorzec_dzielnic, wzorzec_dzielnic or "brak",
           teryt[:DLUGOSC_TERYT_POWIATU], teryt[:DLUGOSC_TERYT_WOJEWODZTWA]],
    )
    # Duże miasto bywa podzielone między kilka sądów rejonowych albo urzędów
    # skarbowych wedle dzielnic i ulic. Baza zna wtedy sam wykaz organów, nie
    # zna granicy między nimi, więc wskazanie jednego byłoby zgadnięciem.
    gminne = {}
    for wiersz in wiersze:
        if wiersz["rodzaj_obszaru"] in OBSZARY_GMINNE:
            gminne[wiersz["rodzaj"]] = gminne.get(wiersz["rodzaj"], set()) | {wiersz["id"]}
    dzielone = {rodzaj for rodzaj, karty in gminne.items() if len(karty) > 1}
    for wiersz in wiersze:
        wiersz.pop("rodzaj_obszaru")
        uwaga = UWAGA_PODZIAL if wiersz["rodzaj"] in dzielone else ""
        _dolacz(zebrane, wiersz, PODSTAWA_WLASCIWOSC, PEWNOSC_WYSOKA, uwaga)


def _z_powiazan(baza, zebrane):
    """Tor drugi: role właściwości zapisane przy karcie urzędu gminy."""
    kotwice = [w["id"] for w in zebrane.values() if w["rodzaj"] in RODZAJE_GMINNE]
    if not kotwice:
        return
    znaki_kotwic = ",".join("?" * len(kotwice))
    znaki_rol = ",".join("?" * len(ROLE_WLASCIWE))
    wiersze = _wiersze(
        baza,
        """
        SELECT DISTINCT %s
          FROM powiazania AS p JOIN karty AS k ON k.id = p.cel_id
         WHERE p.instytucja_id IN (%s) AND p.rola IN (%s)
        """
        % (", ".join("k." + nazwa for nazwa in KOLUMNY_ORGANU), znaki_kotwic, znaki_rol),
        kotwice + list(ROLE_WLASCIWE),
    )
    for wiersz in wiersze:
        _dolacz(zebrane, wiersz, PODSTAWA_POWIAZANIE, PEWNOSC_SREDNIA)


def _komornicy(baza, zebrane):
    """Komornicy rewiru: przy sądzie rejonowym ustalonym w torze pierwszym."""
    sady = [w["id"] for w in zebrane.values() if w["rodzaj"] == RODZAJ_SADU_REJONOWEGO]
    if not sady:
        return
    znaki = ",".join("?" * len(sady))
    wiersze = _wiersze(
        baza,
        "SELECT %s FROM karty AS k WHERE k.rodzaj = ? AND k.jednostka_nadrzedna_id IN (%s)"
        % (", ".join("k." + nazwa for nazwa in KOLUMNY_ORGANU), znaki),
        [RODZAJ_KOMORNIKA] + sady,
    )
    for wiersz in wiersze:
        _dolacz(zebrane, wiersz, PODSTAWA_POWIAZANIE, PEWNOSC_SREDNIA, UWAGA_KOMORNIK)


def _organy_powiatowe(baza, teryt, zebrane):
    """Tor trzeci: organy powiatowe wskazane zgodnością członu powiatowego kodu."""
    znaki = ",".join("?" * len(RODZAJE_POWIATOWE))
    wiersze = _wiersze(
        baza,
        """
        SELECT %s FROM karty AS k
         WHERE k.rodzaj IN (%s)
           AND substr(COALESCE(NULLIF(k.teryt_jednostki, ''), k.teryt_siedziby), 1, ?) = ?
        """
        % (", ".join("k." + nazwa for nazwa in KOLUMNY_ORGANU), znaki),
        list(RODZAJE_POWIATOWE) + [DLUGOSC_TERYT_POWIATU, teryt[:DLUGOSC_TERYT_POWIATU]],
    )
    for wiersz in wiersze:
        uwaga = UWAGA_ZUS if wiersz["rodzaj"].startswith("Zakład Ubezpieczeń") else UWAGA_POWIAT
        _dolacz(zebrane, wiersz, PODSTAWA_TERYT, PEWNOSC_NISKA, uwaga)


def wlasciwe(baza, teryt):
    """Komplet organów właściwych dla gminy o wskazanym kodzie TERYT.

    Zwraca słownik: opis gminy, `organy` (rodzaj → wykaz kart z podstawą
    i pewnością) oraz `brak_danych` — rodzaje z kompletu, dla których baza nie
    ma podstawy przypisania. Pustka jest tu odpowiedzią, nie przemilczeniem.
    """
    kod = sprowadz_do_gminy(baza, normalizuj_teryt(teryt))
    zebrane = {}
    _z_wlasciwosci(baza, kod, zebrane)
    _z_powiazan(baza, zebrane)
    _komornicy(baza, zebrane)
    _organy_powiatowe(baza, kod, zebrane)

    # Pewność zgodna ze stanem (pkt 41): „wysoka" nie może stać przy organie,
    # którego siedziba leży w innym województwie niż wskazany obszar — to znak,
    # że przypisanie z wpisu o właściwości jest niepełne albo omyłkowe.
    opis_obszaru = opis_gminy(baza, kod)
    wojewodztwo_obszaru = bez_znakow(opis_obszaru.get("wojewodztwo") or "")
    if wojewodztwo_obszaru:
        for wpis in zebrane.values():
            wojewodztwo_organu = bez_znakow(wpis.get("wojewodztwo") or "")
            if (wpis["pewnosc"] == PEWNOSC_WYSOKA and wojewodztwo_organu
                    and wojewodztwo_organu != wojewodztwo_obszaru):
                wpis["pewnosc"] = PEWNOSC_SREDNIA
                if UWAGA_WOJEWODZTWO not in wpis["uwagi"]:
                    wpis["uwagi"].append(UWAGA_WOJEWODZTWO)

    organy = {}
    for wpis in zebrane.values():
        organy.setdefault(wpis["rodzaj"], []).append(wpis)
    for wykaz in organy.values():
        wykaz.sort(key=lambda w: (-WAGA_PODSTAWY[w["podstawa"]], w["nazwa"]))

    # „Nie ma danych" i „nie dotyczy tego obszaru" to dwie różne odpowiedzi.
    # W mieście na prawach powiatu nie ma urzędu gminy ani starostwa, bo ich
    # zadania wykonuje urząd miasta — czytelnik, któremu powiemy „brak danych",
    # zacznie szukać nieistniejącego organu.
    opis = opis_obszaru
    miasto_na_prawach = kod[2:4] >= "61"
    warszawa = kod.startswith("1465")
    nie_dotyczy = {}
    if miasto_na_prawach:
        nie_dotyczy["Urzędy gmin"] = (
            "miasto na prawach powiatu — zadania gminy wykonuje urząd miasta")
        nie_dotyczy["Starostwa powiatowe"] = (
            "miasto na prawach powiatu — zadania powiatu wykonuje urząd miasta")
    else:
        nie_dotyczy["Urzędy miast na prawach powiatu"] = (
            "gmina spoza miast na prawach powiatu")
    if not warszawa:
        nie_dotyczy["Urzędy dzielnic"] = "urzędy dzielnic działają wyłącznie w Warszawie"

    brak = [
        {"rodzaj": rodzaj,
         "przyczyna": nie_dotyczy.get(rodzaj, PRZYCZYNA_BRAKU),
         "rodzaj_braku": "nie dotyczy" if rodzaj in nie_dotyczy else "brak danych"}
        for rodzaj in RODZAJE_KOMPLETU
        if rodzaj not in organy
    ]
    return {
        "obszar": opis,
        "organy": organy,
        "brak_danych": brak,
        "liczba_organow": len(zebrane),
    }


def wlasciwe_dla_zapytania(baza, teryt=None, gmina=None, kod=None):
    """Rozstrzygnięcie zapytania po kodzie TERYT, nazwie gminy albo kodzie pocztowym.

    Nazwa gminy i kod pocztowy bywają rozpięte na kilka gmin. Wtedy zwracamy
    sam wykaz kandydatów z `niejednoznaczne = true` i nie liczymy organów:
    wybranie jednej gminy za użytkownika byłoby wskazaniem mu organu, który
    może nie być właściwy.
    """
    if teryt:
        kandydaci = [opis_gminy(baza, sprowadz_do_gminy(baza, normalizuj_teryt(teryt)))]
        zrodlo = "teryt"
    elif gmina:
        kandydaci = gminy_wedle_nazwy(baza, gmina)
        zrodlo = "gmina"
    elif kod:
        kandydaci = gminy_wedle_kodu(baza, kod)
        zrodlo = "kod pocztowy"
    else:
        raise BladWlasciwosci("podaj teryt, gmina albo kod")

    if not kandydaci:
        return {"zrodlo": zrodlo, "gminy": [], "niejednoznaczne": False, "organy": {},
                "brak_danych": [], "przyczyna": "nie odnaleziono gminy dla podanego wskazania"}
    if len(kandydaci) > 1:
        return {
            "zrodlo": zrodlo,
            "gminy": kandydaci,
            "niejednoznaczne": True,
            "organy": {},
            "brak_danych": [],
            "przyczyna": "wskazanie obejmuje %s — wybierz jedną i powtórz"
            " zapytanie z parametrem teryt" % _gmin(len(kandydaci)),
        }
    wynik = wlasciwe(baza, kandydaci[0]["teryt"])
    wynik["zrodlo"] = zrodlo
    wynik["gminy"] = kandydaci
    wynik["niejednoznaczne"] = False
    return wynik
