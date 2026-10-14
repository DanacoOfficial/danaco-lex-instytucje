"""Korekta pól tekstowych kart: adresy zanieczyszczone telefonem, ulice bez treści,
sufiks terytorialny w nazwie, literówki w nazwach własnych, nagłówek sekcji w rodzaju
rachunku oraz ujednolicenie zapisu telefonów i faksów.

Wada 1: do pól adresowych wpadły fragmenty numeru telefonu (karta 9813 ma w `ulica`
„56 61-17-793”, a w `miejscowosc` „56 61-”). Pole adresowe bez ani jednej litery, za to
o kształcie numeru telefonu, nie jest adresem — czyścimy je, a treść pierwotną
przepisujemy do `uwagi`, bo nikt jej już nie odtworzy ze źródła. Miejscowość odzyskujemy
z kodu pocztowego, gdy pozostałe karty z tym kodem wskazują ją jednomyślnie.

Wada 2: 725 kart ma w `ulica` ciąg bez litery. Przeważnie to poprawny adres wiejski
złożony z samego numeru domu („Domaniów 56”), więc kasowanie hurtem zabrałoby adres
setkom ośrodków pomocy i urzędów stanu cywilnego. Usuwamy wyłącznie ciągi bez ani jednej
cyfry — same myślniki i odstępy. Ciąg „- 81” to numer domu z myślnikiem po pustej nazwie
ulicy; myślnik odcinamy, numer zostaje.

Wada 3: 2 413 nazw niesie sufiks „(województwo, powiat)”. Województwo i powiat mają
własne kolumny, `nazwa_glowna` jest już bez sufiksu, a w indeksie słownym sufiks tworzy
klucze od nazw terytorialnych przy każdym urzędzie gminy. Zrównujemy `nazwa`
z `nazwa_glowna` tylko wtedy, gdy nazwa po odcięciu sufiksu istotnie jest równa
`nazwa_glowna` — nawias z obcojęzyczną nazwą własną zostaje nietknięty.

Wada 4: literówki w nazwach własnych. Poprawiamy wyłącznie zapis; scalaniem dubletów,
które z literówek powstały, zajmuje się osobna korekta.

Wada 5: 87 wierszy `rachunki.rodzaj_rachunku` niesie nagłówek sekcji ze strony wydawcy
(„Wydziały z/s w Krakowie”) zamiast rodzaju rachunku. Wiersze te mają w `opis` nazwę
gminy prowadzącej rachunek opłaty skarbowej, więc rodzaj wpisujemy właściwy, a nagłówek
przenosimy do `opis` — niesie przypisanie do wydziału zamiejscowego i nie wolno go zgubić.
Numerów rachunków nie ruszamy.

Wada 6: telefony w postaci mieszanej. Sprowadzamy je do postaci „+48 XX XXX XX XX”
(stacjonarne) albo „+48 XXX XXX XXX” (komórkowe i infolinie), a postać wydawcy odkładamy
do kolumn `telefon_zrodlowy` i `faks_zrodlowy`. Postać wydawcy bywa jedyną wskazówką, że
chodzi o zakres („do 20”) albo o numer wewnętrzny, więc nie wolno jej nadpisać.
"""

import re

from kod.szukaj.normalizacja import bez_znakow

LITERA = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]")
CYFRA = re.compile(r"[0-9]")

# Telefon poznajemy dopiero wtedy, gdy pole nie ma ani jednej litery — inaczej wpadłyby
# w to adresy z numerem lokalu i kodem pocztowym („Zachodnia 70 90-717 Łódź”).
KSZTALT_TELEFONU = re.compile(
    r"^(?:\+?48[\s-]*)?(?:\(?\d{2,3}\)?[\s-]*)?\d{2,3}[\s-]+\d{2,3}[\s-]+\d{2,3}[\s-]*$"
)
MYSLNIK_PRZED_NUMEREM = re.compile(r"^-\s+(?=\d)")

SUFIKS_TERYTORIALNY = re.compile(r"\s*\(([^()]+),\s*([^()]+)\)\s*$")

# Literówka w nazwie własnej i jej poprawna postać. Poprawiamy zapis, nie tożsamość
# karty — dublety powstałe z literówki zostają do scalenia w osobnej korekcie.
LITEROWKI = (
    ("Urząd Mejski ", "Urząd Miejski "),
    ("Urząd Miiejski ", "Urząd Miejski "),
    ("Urząd Miasta Gdynii", "Urząd Miasta Gdyni"),
    ("Urząd Miasta Opole", "Urząd Miasta Opola"),
    ("Urząd Miasta Warszawa", "Urząd Miasta Warszawy"),
)

NAGLOWEK_WYDZIALOW = "Wydziały"
RODZAJ_OPLATY_SKARBOWEJ = "rachunek właściwy do opłaty skarbowej za pełnomocnictwa"

# Dwucyfrowe numery kierunkowe stref numeracyjnych i dwucyfrowe początki numerów
# komórkowych. Zbiory są rozłączne, więc rozstrzygają długość grup w zapisie.
KIERUNKOWE = {
    "12", "13", "14", "15", "16", "17", "18", "22", "23", "24", "25", "26", "29",
    "32", "33", "34", "41", "42", "43", "44", "46", "47", "48", "52", "54", "55",
    "56", "58", "59", "61", "62", "63", "65", "67", "68", "71", "74", "75",
    "76", "77", "81", "82", "83", "84", "85", "86", "87", "89", "91", "94", "95",
}
KOMORKOWE = {"45", "50", "51", "53", "57", "60", "66", "69", "72", "73", "78", "79", "88"}
DZIEWIECIOCYFROWE_SPECJALNE = {"703", "708", "800", "801", "804"}

# Numer wewnętrzny bywa zapisany na cztery sposoby: „wew. 31", „wewn. 31",
# „w. 31" i „w 31". Wzorzec obejmujący tylko pierwszy odrzucał całe pole —
# numer główny przepadał razem z wewnętrznym.
RE_WEWNETRZNY = re.compile(r"\b(?:wewn?|w)\.?\s*(\d{1,4})\b(?!\d)", re.IGNORECASE)
# Zakres numerów wydawca zapisuje dwojako: „624-62-85 do 20” i „216-88-40 i 45”.
RE_ZAKRES = re.compile(r"\b(?:do|i)\s+\d{1,3}\s*$", re.IGNORECASE)


def _pole_wyglada_na_telefon(wartosc):
    """Pole adresowe jest fragmentem telefonu, gdy nie ma litery, a ma kształt numeru."""
    tekst = (wartosc or "").strip()
    if not tekst or LITERA.search(tekst):
        return False
    if len(CYFRA.findall(tekst)) < 7:
        return False
    return bool(KSZTALT_TELEFONU.match(tekst))


def _miejscowosc_nie_jest_nazwa(wartosc):
    """Nazwa miejscowości bez ani jednej litery nie istnieje — to urwany fragment numeru."""
    tekst = (wartosc or "").strip()
    return bool(tekst) and not LITERA.search(tekst)


def _ulica_bez_tresci(wartosc):
    """Ulica jest śmieciem, gdy nie niesie ani litery, ani cyfry — sam myślnik."""
    tekst = (wartosc or "").strip()
    return bool(tekst) and not LITERA.search(tekst) and not CYFRA.search(tekst)


def _dopisz_uwage(uwagi, wpis):
    biezace = (uwagi or "").strip()
    return f"{biezace} {wpis}".strip() if biezace else wpis


def _miejscowosc_z_kodu(baza, kod_pocztowy, karta_id):
    """Miejscowość odczytana z kodu pocztowego, gdy pozostałe karty wskazują ją jednomyślnie."""
    if not kod_pocztowy:
        return ""
    wiersze = baza.execute(
        "SELECT miejscowosc, count(*) FROM karty "
        "WHERE kod_pocztowy = ? AND id <> ? AND miejscowosc IS NOT NULL AND trim(miejscowosc) <> '' "
        "GROUP BY miejscowosc ORDER BY count(*) DESC",
        (kod_pocztowy, karta_id),
    ).fetchall()
    kandydaci = [w for w in wiersze if not _miejscowosc_nie_jest_nazwa(w[0])]
    if not kandydaci:
        return ""
    if len(kandydaci) > 1 and kandydaci[1][1] >= kandydaci[0][1]:
        return ""
    return kandydaci[0][0]


def _cyfry(tekst):
    return "".join(CYFRA.findall(tekst))


def _sformatuj_numer(cyfry):
    """Zwraca numer w postaci kanonicznej albo pusty ciąg, gdy kształt jest nieznany."""
    if len(cyfry) == 13 and cyfry.startswith("0048"):
        cyfry = cyfry[4:]
    if len(cyfry) == 11 and cyfry.startswith("48"):
        cyfry = cyfry[2:]
    # Zapis sprzed 2005 roku: zero przed kierunkowym („022) 542-12-50”). Zero
    # było wtedy znakiem wyjścia na strefę, dziś nie znaczy nic i psuje długość,
    # więc numer wypadał z rozbioru w całości.
    if len(cyfry) == 10 and cyfry.startswith("0"):
        cyfry = cyfry[1:]
    if len(cyfry) != 9:
        return ""
    if cyfry[:2] in KOMORKOWE or cyfry[:3] in DZIEWIECIOCYFROWE_SPECJALNE:
        return f"+48 {cyfry[:3]} {cyfry[3:6]} {cyfry[6:]}"
    if cyfry[:2] in KIERUNKOWE:
        return f"+48 {cyfry[:2]} {cyfry[2:5]} {cyfry[5:7]} {cyfry[7:]}"
    return ""


def kanoniczny_telefon(wartosc):
    """Sprowadza pole telefonu do jednej postaci; zwraca pusty ciąg, gdy się nie da.

    Pole bywa listą numerów po przecinku albo średniku, a dalsze numery listy często
    nie powtarzają kierunkowego — wtedy dziedziczą go po numerze poprzednim. Zakres
    („do 20”) i numer wewnętrzny nie są osobnym numerem; zakres zostaje wyłącznie
    w postaci źródłowej, wewnętrzny dopisujemy za numerem kanonicznym. Numery wynikowe
    rozdziela „; ” — jeden format pola wielowartościowego (K4, pkt 101).
    """
    tekst = (wartosc or "").strip()
    if not tekst:
        return ""
    wewnetrzny = RE_WEWNETRZNY.search(tekst)
    tekst = RE_WEWNETRZNY.sub(" ", tekst)
    tekst = RE_ZAKRES.sub(" ", tekst)

    wyniki = []
    kierunkowy = ""
    for czlon in tekst.replace(";", ",").split(","):
        cyfry = _cyfry(czlon)
        if not cyfry:
            continue
        if len(cyfry) in (6, 7) and kierunkowy:
            cyfry = kierunkowy + cyfry
        numer = _sformatuj_numer(cyfry)
        if not numer:
            return ""
        kierunkowy = numer.replace("+48 ", "").split(" ")[0]
        if len(kierunkowy) != 2:
            kierunkowy = ""
        if numer not in wyniki:
            wyniki.append(numer)
    if not wyniki:
        return ""
    if wewnetrzny:
        wyniki[0] = f"{wyniki[0]} wew. {wewnetrzny.group(1)}"
    return "; ".join(wyniki)


def _dodaj_kolumne(baza, kolumna):
    """Dokłada kolumnę na postać źródłową; moduł bywa uruchamiany powtórnie."""
    istniejace = {w[1] for w in baza.execute("PRAGMA table_info(karty)")}
    if kolumna not in istniejace:
        baza.execute(f"ALTER TABLE karty ADD COLUMN {kolumna} TEXT")


def _popraw_adresy(baza, liczby):
    wiersze = baza.execute(
        "SELECT id, ulica, kod_pocztowy, miejscowosc, uwagi FROM karty "
        "WHERE (ulica IS NOT NULL AND trim(ulica) <> '') "
        "OR (miejscowosc IS NOT NULL AND trim(miejscowosc) <> '')"
    ).fetchall()
    for karta_id, ulica, kod, miejscowosc, uwagi in wiersze:
        nowa_ulica, nowa_miejscowosc = ulica, miejscowosc
        slady = []

        if _pole_wyglada_na_telefon(ulica):
            slady.append(f"ulica: {ulica.strip()}")
            nowa_ulica = ""
            liczby["telefon_w_adresie"] += 1
        if _miejscowosc_nie_jest_nazwa(miejscowosc):
            slady.append(f"miejscowość: {miejscowosc.strip()}")
            nowa_miejscowosc = _miejscowosc_z_kodu(baza, kod, karta_id)
            liczby["telefon_w_adresie"] += 1
            if nowa_miejscowosc:
                liczby["miejscowosc_z_kodu"] += 1

        if _ulica_bez_tresci(nowa_ulica):
            slady.append(f"ulica: {nowa_ulica.strip()}")
            nowa_ulica = ""
            liczby["ulica_bez_tresci"] += 1
        elif nowa_ulica and MYSLNIK_PRZED_NUMEREM.match(nowa_ulica.strip()):
            nowa_ulica = MYSLNIK_PRZED_NUMEREM.sub("", nowa_ulica.strip())
            liczby["ulica_odmyslnikowana"] += 1

        if nowa_ulica == ulica and nowa_miejscowosc == miejscowosc:
            continue
        uwagi_do_zapisu = uwagi
        if slady:
            uwagi_do_zapisu = _dopisz_uwage(uwagi, "Pola adresowe zajęte przez numer telefonu: " + "; ".join(slady))
        baza.execute(
            "UPDATE karty SET ulica = ?, miejscowosc = ?, miejscowosc_norm = ?, uwagi = ? WHERE id = ?",
            (nowa_ulica or "", nowa_miejscowosc or "", bez_znakow(nowa_miejscowosc or ""), uwagi_do_zapisu or "", karta_id),
        )


def _popraw_nazwy(baza, liczby):
    wiersze = baza.execute("SELECT id, nazwa, nazwa_glowna FROM karty WHERE nazwa IS NOT NULL").fetchall()
    for karta_id, nazwa, nazwa_glowna in wiersze:
        nowa = nazwa
        dopasowanie = SUFIKS_TERYTORIALNY.search(nowa)
        if dopasowanie and nowa[: dopasowanie.start()].strip() == (nazwa_glowna or "").strip():
            nowa = nowa[: dopasowanie.start()].strip()
            liczby["sufiks_terytorialny"] += 1

        poprawiona_glowna = nazwa_glowna or ""
        for bledna, poprawna in LITEROWKI:
            if bledna in nowa or bledna in poprawiona_glowna:
                nowa = nowa.replace(bledna, poprawna)
                poprawiona_glowna = poprawiona_glowna.replace(bledna, poprawna)
                liczby["literowki"] += 1

        if nowa == nazwa and poprawiona_glowna == (nazwa_glowna or ""):
            continue
        baza.execute(
            "UPDATE karty SET nazwa = ?, nazwa_glowna = ?, nazwa_norm = ? WHERE id = ?",
            (nowa, poprawiona_glowna, bez_znakow(nowa), karta_id),
        )


def _popraw_rachunki(baza, liczby):
    wiersze = baza.execute(
        "SELECT rowid, rodzaj_rachunku, opis FROM rachunki WHERE rodzaj_rachunku LIKE 'Wydział%'"
    ).fetchall()
    for wiersz_id, rodzaj, opis in wiersze:
        naglowek = (rodzaj or "").strip()
        biezacy_opis = (opis or "").strip()
        nowy_opis = f"{biezacy_opis} — {naglowek}" if biezacy_opis else naglowek
        baza.execute(
            "UPDATE rachunki SET rodzaj_rachunku = ?, opis = ? WHERE rowid = ?",
            (RODZAJ_OPLATY_SKARBOWEJ, nowy_opis, wiersz_id),
        )
        liczby["rodzaj_rachunku"] += 1


def _popraw_telefony(baza, liczby):
    for kolumna in ("telefon", "faks"):
        zrodlowa = f"{kolumna}_zrodlowy"
        _dodaj_kolumne(baza, zrodlowa)
        wiersze = baza.execute(
            f"SELECT id, {kolumna} FROM karty WHERE {kolumna} IS NOT NULL AND trim({kolumna}) <> ''"
        ).fetchall()
        for karta_id, wartosc in wiersze:
            kanoniczny = kanoniczny_telefon(wartosc)
            if not kanoniczny:
                if wartosc.strip().startswith("+") and not wartosc.strip().startswith("+48"):
                    liczby["telefon_zagraniczny"] += 1
                else:
                    liczby["telefon_nierozpoznany"] += 1
                continue
            if kanoniczny == wartosc.strip():
                continue
            baza.execute(
                f"UPDATE karty SET {kolumna} = ?, {zrodlowa} = ? WHERE id = ?",
                (kanoniczny, wartosc, karta_id),
            )
            liczby[f"{kolumna}_ujednolicony"] += 1


def zastosuj(baza):
    """Nanosi korektę na otwartą bazę. Zwraca słownik liczb do dziennika."""
    liczby = {
        "telefon_w_adresie": 0,
        "miejscowosc_z_kodu": 0,
        "ulica_bez_tresci": 0,
        "ulica_odmyslnikowana": 0,
        "sufiks_terytorialny": 0,
        "literowki": 0,
        "rodzaj_rachunku": 0,
        "telefon_ujednolicony": 0,
        "faks_ujednolicony": 0,
        "telefon_nierozpoznany": 0,
        "telefon_zagraniczny": 0,
    }
    _popraw_adresy(baza, liczby)
    _popraw_nazwy(baza, liczby)
    _popraw_rachunki(baza, liczby)
    _popraw_telefony(baza, liczby)
    return liczby


def sprawdz(baza):
    """Zwraca wykaz zastrzeżeń pozostałych po korekcie; pusty znaczy czysto."""
    zastrzezenia = []

    for karta_id, nazwa, ulica, miejscowosc in baza.execute(
        "SELECT id, nazwa, ulica, miejscowosc FROM karty "
        "WHERE ulica GLOB '*[0-9]*' OR miejscowosc GLOB '*[0-9]*'"
    ):
        for pole, wartosc in (("ulica", ulica), ("miejscowość", miejscowosc)):
            if _pole_wyglada_na_telefon(wartosc):
                zastrzezenia.append(f"karta {karta_id} ({nazwa}) ma telefon w polu {pole}: {wartosc}")
        if _miejscowosc_nie_jest_nazwa(miejscowosc):
            zastrzezenia.append(f"karta {karta_id} ({nazwa}) ma miejscowość bez litery: {miejscowosc}")

    for karta_id, nazwa, ulica in baza.execute(
        "SELECT id, nazwa, ulica FROM karty WHERE ulica IS NOT NULL AND trim(ulica) <> ''"
    ):
        if _ulica_bez_tresci(ulica):
            zastrzezenia.append(f"karta {karta_id} ({nazwa}) ma ulicę bez litery i bez cyfry: {ulica}")

    for karta_id, nazwa, nazwa_glowna in baza.execute(
        "SELECT id, nazwa, nazwa_glowna FROM karty WHERE nazwa LIKE '%(%,%)'"
    ):
        dopasowanie = SUFIKS_TERYTORIALNY.search(nazwa or "")
        if dopasowanie and (nazwa or "")[: dopasowanie.start()].strip() == (nazwa_glowna or "").strip():
            zastrzezenia.append(f"karta {karta_id} ({nazwa}) nadal niesie sufiks terytorialny")

    for karta_id, nazwa in baza.execute("SELECT id, nazwa FROM karty WHERE nazwa IS NOT NULL"):
        for bledna, _ in LITEROWKI:
            if bledna in nazwa:
                zastrzezenia.append(f"karta {karta_id} ({nazwa}) nadal niesie literówkę „{bledna.strip()}”")

    bledne_rodzaje = baza.execute(
        "SELECT count(*) FROM rachunki WHERE rodzaj_rachunku LIKE ?", (NAGLOWEK_WYDZIALOW + "%",)
    ).fetchone()[0]
    if bledne_rodzaje:
        zastrzezenia.append(f"{bledne_rodzaje} rachunków ma w rodzaju nagłówek sekcji „Wydziały…”")

    for karta_id, nazwa, nazwa_norm, miejscowosc, miejscowosc_norm in baza.execute(
        "SELECT id, nazwa, nazwa_norm, miejscowosc, miejscowosc_norm FROM karty"
    ):
        if (nazwa_norm or "") != bez_znakow(nazwa or ""):
            zastrzezenia.append(f"karta {karta_id} ({nazwa}) ma nieaktualne nazwa_norm")
        if (miejscowosc_norm or "") != bez_znakow(miejscowosc or ""):
            zastrzezenia.append(f"karta {karta_id} ({nazwa}) ma nieaktualne miejscowosc_norm")

    return zastrzezenia
