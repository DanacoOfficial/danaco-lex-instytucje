"""Korekta katalogu jednostek wojskowych i uzupełnienie organów wykonawczych gmin.

Dwie sprawy, obie dotyczące samorządu i katalogu, w jednym module.

Katalog. Gałąź „Wojskowe Komendy Uzupełnień” nosi nazwę organu zniesionego
ustawą z 11 marca 2022 r. o obronie Ojczyzny; karty pod nią są aktualne i noszą
nazwy wojskowych centrów rekrutacji, nieaktualna jest sama etykieta rodzaju.
Gałąź „Wojewódzkie Sztaby Wojskowe” jest pusta — organ nie istnieje i nie ma pod
nią ani jednej karty, więc gałąź znika. Tabela `katalog` nie ma pola na stan
prawny rodzaju, a pusta gałąź w drzewie do klikania jest ślepym zaułkiem;
oznaczenie „zniesiona” wymagałoby zmiany schematu, na którą ta korekta nie jest
miejscem.

Włodarze. Organ wykonawczy gminy pochodzi z urzędowego zestawienia Państwowej
Komisji Wyborczej — osób wybranych na wójtów, burmistrzów i prezydentów miast
w wyborach samorządowych 2024 r. Zestawienie pobrał jednorazowy pobieracz (usunięty w pkt 106,
zachowany w historii gita); wynik leży w `robocza/zrodla/2026-09-17-wlodarze/wlodarze.json`. Osobę wiąże
się z gminą po nazwie gminy w obrębie powiatu, a kodu TERYT używa się wyłącznie
do rozstrzygania sporów — numeracja kart i kody TERYT są w bazie poprawiane
równolegle, więc korekta nie może się na nich opierać.
"""

import collections
import json
import os
import re

ETYKIETA_STARA = "Wojskowe Komendy Uzupełnień"
ETYKIETA_NOWA = "Wojskowe centra rekrutacji"
GALAZ_MARTWA = "Wojewódzkie Sztaby Wojskowe"

RODZAJE_GMIN = ("Urzędy gmin", "Urzędy miast na prawach powiatu")
FUNKCJE_WYKONAWCZE = ("Wójt", "Burmistrz", "Prezydent Miasta")

ZRODLO = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "robocza", "zrodla", "2026-09-17-wlodarze", "wlodarze.json",
)

DIAKRYTYKI = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")

# Przedrostki nazw urzędów gmin, zdejmowane przed porównaniem nazw. Kolejność
# ma znaczenie — dłuższy przedrostek musi trafić przed krótszym.
PRZEDROSTKI = (
    "urzad miasta i gminy w ", "urzad miasta i gminy ",
    "urzad gminy i miasta w ", "urzad gminy i miasta ",
    "urzad miejski w ", "urzad miejski ",
    "urzad miasta w ", "urzad miasta ",
    "urzad gminy w ", "urzad gminy ",
    "urzad gminny w ", "urzad gminny ",
    "urzad mejski w ", "urzad miiejski w ",
    "gmina ", "miasto ", "urzad ",
)

# Wyrazy pospolite i urzędowe, które w odczytach ze stron potrafią zająć miejsce
# nazwiska. Nazwisko złożone choćby z jednego z nich jest odczytem fałszywym.
POSPOLITE = {
    "aktualnosci", "administracja", "biuletyn", "biuro", "burmistrz", "dane", "dokumenty",
    "dostepnosc", "elektroniczna", "gmina", "gminy", "informacja", "informacje", "inspektor",
    "jednostka", "kierownictwo", "kierownik", "kontakt", "mapa", "miasta", "miasto", "menu",
    "obslugi", "ochrona", "ogloszenia", "opublikowal", "osobowych", "partycypacyjna",
    "petycje", "platforma", "podawcza", "portal", "prezydent", "publiczna", "publiczne",
    "rada", "rady", "referat", "samorzad", "sekretariat", "sekretarz", "serwis", "serwisu",
    "skarbnik", "skargi", "skrzynka", "sprawy", "strona", "urzad", "urzedu", "wnioski",
    "wojt", "wydzial", "wytworzyl", "zamowienia", "zastepca", "zespol",
}


def _norm(tekst):
    """Sprowadza napis do postaci porównywalnej — bez znaków diakrytycznych."""
    return re.sub(r"[^a-z0-9]+", " ", (tekst or "").translate(DIAKRYTYKI).lower()).strip()


def _rdzen(nazwa):
    """Zdejmuje z nazwy urzędu przedrostek i wskazanie siedziby."""
    nazwa = _norm(nazwa)
    for przedrostek in PRZEDROSTKI:
        if nazwa.startswith(przedrostek):
            nazwa = nazwa[len(przedrostek):]
            break
    # „Urząd Gminy Liw z siedzibą w Węgrowie” — gminą jest Liw, nie Węgrów.
    return re.sub(r"\s+z(?:\s+s|\s+siedziba)\b.*$", "", nazwa).strip()


def _wspolny(pierwszy, drugi):
    """Długość wspólnego początku dwóch napisów."""
    dlugosc = 0
    while dlugosc < len(pierwszy) and dlugosc < len(drugi) and pierwszy[dlugosc] == drugi[dlugosc]:
        dlugosc += 1
    return dlugosc


def _wyraz_bliski(pierwszy, drugi):
    """Czy dwa wyrazy to ta sama nazwa w różnych przypadkach."""
    if pierwszy == drugi:
        return True
    wspolny = _wspolny(pierwszy, drugi)
    krotszy = min(len(pierwszy), len(drugi))
    return wspolny >= 4 and wspolny >= krotszy - 2 and abs(len(pierwszy) - len(drugi)) <= 3


def _bliskie(pierwsza, druga):
    """2 — nazwy równe, 1 — zgodne co do przypadka, 0 — różne."""
    if pierwsza == druga:
        return 2
    wyrazy_a, wyrazy_b = pierwsza.split(), druga.split()
    if not wyrazy_a or len(wyrazy_a) != len(wyrazy_b):
        return 0
    return 1 if all(_wyraz_bliski(a, b) for a, b in zip(wyrazy_a, wyrazy_b, strict=True)) else 0


def _miejska(nazwa):
    """Czy nazwa urzędu wskazuje gminę miejską, a nie wiejską."""
    return not _norm(nazwa).startswith(("urzad gminy", "urzad gminny"))


def wczytaj_zrodlo(sciezka=ZRODLO):
    """Wczytuje pobrany wykaz organów wykonawczych gmin."""
    with open(sciezka, encoding="utf-8") as plik:
        wczytane = json.load(plik)
    # Wykaz bywa zapisany dwojako: jako wykaz gmin albo jako słownik z kluczem
    # „gminy". Moduł czytał tylko drugą postać i przy pierwszej wywracał cały
    # łańcuch korekt błędem typu — a to plik pobierany z zewnątrz, więc jego
    # kształt nie jest niczym, na co mamy wpływ.
    if isinstance(wczytane, dict):
        return wczytane.get("gminy", [])
    # Bywa i tak, że wykaz jest jednoelementowym wykazem, w którym siedzi
    # słownik z kluczem „gminy" — rozpakowujemy, zamiast wywracać łańcuch.
    if len(wczytane) == 1 and isinstance(wczytane[0], dict) and "gminy" in wczytane[0]:
        return wczytane[0]["gminy"]
    return wczytane


def _karty_gmin(baza):
    return baza.execute(
        """
        SELECT id, nazwa_glowna, gmina, powiat, wojewodztwo, teryt_siedziby
          FROM karty WHERE rodzaj IN (?, ?)
        """,
        RODZAJE_GMIN,
    ).fetchall()


def dopasuj(karty, gminy):
    """Wiąże karty urzędów z gminami wykazu. Zwraca odwzorowanie id karty na gminę."""
    po_powiecie = collections.defaultdict(list)
    for gmina in gminy:
        klucz = (_norm(gmina["wojewodztwo"]), re.sub(r"^m ", "", _norm(gmina["powiat"])))
        po_powiecie[klucz].append(gmina)
    po_terycie = {gmina["teryt"]: gmina for gmina in gminy}

    wynik = {}
    for kartoteka, nazwa, gmina_karty, powiat, wojewodztwo, teryt in karty:
        rdzenie = [r for r in (_rdzen(nazwa), _norm(gmina_karty)) if r]
        pula = po_powiecie.get((_norm(wojewodztwo), re.sub(r"^m ", "", _norm(powiat))), [])
        trafienie = None
        for stopien in (2, 1):
            kandydaci = [
                g for g in pula
                if any(_bliskie(r, _norm(g["gmina"])) >= stopien for r in rdzenie)
            ]
            if len(kandydaci) > 1:
                miejska = _miejska(nazwa)
                zwezone = [g for g in kandydaci if (g["typ_gminy"] == "miejska") == miejska]
                if len(zwezone) == 1:
                    kandydaci = zwezone
                elif teryt and teryt[:6] in {g["teryt"] for g in kandydaci}:
                    kandydaci = [g for g in kandydaci if g["teryt"] == teryt[:6]]
            if len(kandydaci) == 1:
                trafienie = kandydaci[0]
                break
        if trafienie is None and teryt and teryt[:6] in po_terycie:
            trafienie = po_terycie[teryt[:6]]
        if trafienie is None and not _norm(wojewodztwo):
            # Karta bez województwa i powiatu — zostaje porównanie w całym kraju.
            kandydaci = [g for g in gminy if any(_norm(g["gmina"]) == r for r in rdzenie)]
            if len(kandydaci) == 1:
                trafienie = kandydaci[0]
        if trafienie is not None:
            wynik[kartoteka] = trafienie
    return wynik


def _popraw_katalog(baza, liczby):
    """Poprawia etykietę rodzaju i usuwa martwą gałąź katalogu."""
    kursor = baza.execute(
        "UPDATE katalog SET rodzaj = ? WHERE rodzaj = ?", (ETYKIETA_NOWA, ETYKIETA_STARA)
    )
    liczby["katalog_etykieta_poprawiona"] = kursor.rowcount
    kursor = baza.execute(
        "UPDATE karty SET rodzaj = ? WHERE rodzaj = ?", (ETYKIETA_NOWA, ETYKIETA_STARA)
    )
    liczby["karty_rodzaj_poprawiony"] = kursor.rowcount

    # Gałąź znika tylko wtedy, gdy naprawdę nie ma pod nią ani jednej karty.
    for (galaz,) in baza.execute(
        "SELECT tree FROM katalog WHERE rodzaj = ?", (GALAZ_MARTWA,)
    ).fetchall():
        (zajete,) = baza.execute(
            "SELECT COUNT(*) FROM karty WHERE tree = ? OR rodzaj = ?", (galaz, GALAZ_MARTWA)
        ).fetchone()
        if zajete == 0:
            baza.execute("DELETE FROM katalog WHERE tree = ?", (galaz,))
            liczby["katalog_galezie_usuniete"] += 1


def zastosuj(baza):
    """Nanosi korektę na otwartą bazę. Zwraca słownik liczb do dziennika."""
    liczby = {
        "katalog_etykieta_poprawiona": 0,
        "karty_rodzaj_poprawiony": 0,
        "katalog_galezie_usuniete": 0,
        "gminy_w_zrodle": 0,
        "gminy_z_organem": 0,
        "gminy_bez_karty": 0,
        "karty_bez_dopasowania": 0,
        "osoby_wstawione": 0,
        "osoby_zastapione": 0,
    }
    _popraw_katalog(baza, liczby)

    gminy = wczytaj_zrodlo()
    liczby["gminy_w_zrodle"] = len(gminy)
    karty = _karty_gmin(baza)
    dopasowanie = dopasuj(karty, gminy)
    liczby["karty_bez_dopasowania"] = len(karty) - len(dopasowanie)
    liczby["gminy_z_organem"] = len({g["teryt"] for g in dopasowanie.values()})
    liczby["gminy_bez_karty"] = len(gminy) - liczby["gminy_z_organem"]

    zastane = collections.defaultdict(list)
    for osoba, kartoteka in baza.execute(
        "SELECT id, instytucja_id FROM osoby WHERE funkcja IN (?, ?, ?)", FUNKCJE_WYKONAWCZE
    ):
        zastane[kartoteka].append(osoba)

    (najwyzszy,) = baza.execute("SELECT COALESCE(MAX(id), 0) FROM osoby").fetchone()
    for kartoteka, gmina in sorted(dopasowanie.items()):
        # Zestawienie PKW jest rejestrem urzędowym — odczyty ze stron ustępują mu
        # miejsca, razem z tym, co odczyt wziął za nazwisko omyłkowo.
        poprzednie = zastane.get(kartoteka, [])
        if poprzednie:
            baza.executemany(
                "DELETE FROM osoby WHERE id = ?", [(o,) for o in poprzednie]
            )
            liczby["osoby_zastapione"] += len(poprzednie)
        najwyzszy += 1
        baza.execute(
            """
            INSERT INTO osoby (id, instytucja_id, funkcja, funkcja_norm, kieruje,
                               tytul, imie, nazwisko, od_kiedy, telefon, email, zrodlo_url)
            VALUES (?, ?, ?, ?, 1, NULL, ?, ?, ?, NULL, NULL, ?)
            """,
            (
                najwyzszy, kartoteka, gmina["funkcja"], gmina["funkcja_norm"],
                gmina["imie"], gmina["nazwisko"], gmina["od_kiedy"], gmina["zrodlo_url"],
            ),
        )
        liczby["osoby_wstawione"] += 1

    return liczby


def _rodzaj_z_terytu(teryt):
    """Rodzaj gminy wedle siódmej cyfry kodu TERYT albo None, gdy kod niepewny."""
    if not teryt or len(teryt) != 7 or not teryt.isdigit():
        return None
    return {
        "1": "miejska", "2": "wiejska", "3": "miejsko-wiejska",
        "4": "miejsko-wiejska", "5": "miejsko-wiejska",
        "8": "miejska", "9": "miejska",
    }.get(teryt[6])


def _pospolite(nazwisko):
    """Czy nazwisko jest w istocie wyrazem pospolitym albo etykietą ze strony."""
    wyrazy = _norm(nazwisko).split()
    return bool(wyrazy) and any(w in POSPOLITE for w in wyrazy)


def sprawdz(baza):
    """Zwraca wykaz zastrzeżeń pozostałych po korekcie; pusty znaczy czysto."""
    zastrzezenia = []

    if baza.execute(
        "SELECT COUNT(*) FROM katalog WHERE rodzaj IN (?, ?)", (ETYKIETA_STARA, GALAZ_MARTWA)
    ).fetchone()[0]:
        zastrzezenia.append("katalog: gałąź nadal nosi nazwę organu zniesionego w 2022 r.")
    for tree, rodzaj in baza.execute("SELECT tree, rodzaj FROM katalog WHERE liczba = 0"):
        zastrzezenia.append(f"katalog {tree} ({rodzaj}): gałąź bez kart")

    karty = {
        k[0]: k for k in baza.execute(
            """
            SELECT id, nazwa_glowna, gmina, powiat, wojewodztwo, teryt_siedziby
              FROM karty WHERE rodzaj IN (?, ?)
            """,
            RODZAJE_GMIN,
        ).fetchall()
    }
    gminy = wczytaj_zrodlo()
    dopasowanie = dopasuj(list(karty.values()), gminy)

    organy = collections.defaultdict(list)
    for osoba, kartoteka, funkcja, imie, nazwisko, zrodlo_url in baza.execute(
        """
        SELECT id, instytucja_id, funkcja, imie, nazwisko, zrodlo_url
          FROM osoby WHERE funkcja IN (?, ?, ?)
        """,
        FUNKCJE_WYKONAWCZE,
    ):
        organy[kartoteka].append((osoba, funkcja, imie, nazwisko, zrodlo_url))

    for kartoteka, wpisy in sorted(organy.items()):
        nazwa = karty[kartoteka][1] if kartoteka in karty else f"karta {kartoteka}"
        if len(wpisy) > 1:
            funkcje = ", ".join(sorted(w[1] for w in wpisy))
            zastrzezenia.append(f"{nazwa}: dwa organy wykonawcze naraz ({funkcje})")
        for _osoba, funkcja, imie, nazwisko, zrodlo_url in wpisy:
            if not (zrodlo_url or "").strip():
                zastrzezenia.append(f"{nazwa}: {funkcja} {imie} {nazwisko} bez adresu źródła")
            if _pospolite(nazwisko):
                zastrzezenia.append(f"{nazwa}: „{nazwisko}” nie jest nazwiskiem")
            gmina = dopasowanie.get(kartoteka)
            if gmina is not None and gmina["typ_gminy"] == "miejska" and funkcja == "Wójt":
                zastrzezenia.append(f"{nazwa}: wójt w gminie miejskiej")
            rodzaj = _rodzaj_z_terytu(karty[kartoteka][5] if kartoteka in karty else None)
            if gmina is not None and rodzaj is not None and karty[kartoteka][5][:6] == gmina["teryt"]:
                if rodzaj == "wiejska" and funkcja != "Wójt":
                    zastrzezenia.append(f"{nazwa}: {funkcja.lower()} w gminie wiejskiej")
                if rodzaj != "wiejska" and funkcja == "Wójt":
                    zastrzezenia.append(f"{nazwa}: wójt w gminie {rodzaj}")

    z_organem = {g["teryt"] for kartoteka, g in dopasowanie.items() if organy.get(kartoteka)}
    for gmina in gminy:
        if gmina["teryt"] not in z_organem:
            zastrzezenia.append(
                f"gmina {gmina['gmina']} ({gmina['powiat']}, TERYT {gmina['teryt']}):"
                " brak organu wykonawczego"
            )
    for kartoteka, karta in sorted(karty.items()):
        if not organy.get(kartoteka):
            powod = "karta niedopasowana do gminy wykazu" if kartoteka not in dopasowanie \
                else "gmina bez organu w wykazie"
            zastrzezenia.append(f"{karta[1]}: bez organu wykonawczego — {powod}")
    return zastrzezenia
