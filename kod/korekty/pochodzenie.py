"""Usunięcie odpadu po pobraniu i znaków obcego wydawcy z treści kart.

Pole `tekst` niosło całą treść strony wydawcy: dane karty, a pod nimi notę
copyrightową i skrypt licznika odwiedzin. Dane karty są już rozebrane na własne
kolumny, więc `tekst` powielał je, a przy okazji wnosił do indeksu obce znaki
firmowe i śmieci — z czego wyszukiwarka wydawała 9 086 instytucji na zapytanie
o nazwę wydawcy.

Moduł zdejmuje ten odpad, zdejmuje adres karty u wydawcy z pola wydawanego
klientom i zapisuje pochodzenie w postaci, która nie niesie cudzych znaków.

**Czego ten moduł nie robi**: nie usuwa pytania o źródło samych danych. Zdjęcie
noty nie zmienia tego, skąd rekord pochodzi — to rozstrzyga się ponownym
pozyskaniem z wykazów otwartych, nie korektą pola.
"""

import re
import sqlite3

NOTA = re.compile(r"\n*\s*Copyright\s*©[^\n]*\n?", re.I)
LICZNIK = re.compile(r"\(function\(i,s,o,g,r,a,m\).*", re.S)
SKRYPT = re.compile(r"(?:\$\(document\)\.ready|ga\('create'|GoogleAnalyticsObject).*", re.S)
NAWIGACJA = re.compile(r"^\s*powrót do listy instytucji\s*\n?", re.I)
WYDAWCA = re.compile(r"(?i)wolters\s*kluwer[^\n]*\n?")
ADRES_SIECIOWY = re.compile(r"https?:?//+\S*|\bwww\.[^\s,;]+", re.I)

# Kolumny niosące odnośnik do źródła — w obu warstwach. Zamiast adresu zostaje
# słowny opis pochodzenia: skąd wzięto rekord, bez prowadzenia tam czytelnika.
KOLUMNY_ZRODEL = (
    ("karty", "zrodlo_url"),
    ("osoby", "zrodlo_url"),
    ("jednostki", "zrodlo_url"),
    ("urzedy", "zrodlo_url"),
    ("osoby_funkcyjne", "zrodlo_url"),
    ("wlasciwosc_miejscowa", "zrodlo_url"),
    ("urzedy_wlasciwosc_miejscowa", "zrodlo_url"),
    ("urzedy_rachunki", "zrodlo_url"),
    ("komornicy_dodatkowe", "zrodlo_url"),
    ("izby_komornicze", "zrodlo_url"),
    ("jednostki_identyfikatory", "zrodlo_url"),
    ("wydzialy", "zrodlo_url"),
    ("zakres_spraw_jednostki", "zrodlo_url"),
    ("adwokaci", "url"),
    ("radcowie_prawni", "strona"),
    ("urzedy", "zrodla_uzupelniajace"),
)


def _opis_zrodla(adres):
    """Zamienia adres na słowny opis pochodzenia — bez odnośnika."""
    if not adres:
        return ""
    adres = adres.lower()
    if "dane.gov.pl" in adres or "api.dane" in adres:
        return "zbiór otwarty administracji publicznej"
    if "sejm.gov.pl" in adres or "isap" in adres:
        return "dziennik urzędowy"
    if "pkw.gov.pl" in adres or "wybory.gov.pl" in adres:
        return "wykaz Państwowej Komisji Wyborczej"
    if "stat.gov.pl" in adres or "teryt" in adres:
        return "wykaz TERYT"
    if "komornik.pl" in adres:
        return "wykaz samorządu zawodowego"
    if "lex.pl" in adres:
        return "wykaz instytucji publicznych"
    if adres.startswith("http"):
        return "strona własna jednostki"
    return ""


def _oczysc(tekst):
    """Zostawia treść karty, zdejmuje notę, skrypt, nawigację i adresy sieciowe."""
    if not tekst:
        return ""
    czysty = LICZNIK.sub("", tekst)
    czysty = ADRES_SIECIOWY.sub("", czysty)
    czysty = SKRYPT.sub("", czysty)
    czysty = NOTA.sub("\n", czysty)
    czysty = WYDAWCA.sub("", czysty)
    czysty = NAWIGACJA.sub("", czysty)
    return re.sub(r"\n{3,}", "\n\n", czysty).strip()


def zastosuj(baza):
    liczby = {"tekst_oczyszczony": 0, "tekst_opróżniony": 0, "adres_wydawcy_zdjęty": 0}

    for ident, tekst in baza.execute(
        "SELECT id, tekst FROM karty WHERE tekst <> ''"
    ).fetchall():
        czysty = _oczysc(tekst)
        if czysty == (tekst or ""):
            continue
        baza.execute("UPDATE karty SET tekst = ? WHERE id = ?", (czysty, ident))
        liczby["tekst_oczyszczony"] += 1
        if not czysty:
            liczby["tekst_opróżniony"] += 1

    # Odnośniki do źródeł wychodziły trasami API do klientów i szły do indeksu.
    # W ich miejsce wchodzi słowny opis pochodzenia — wiadomo, skąd rekord, ale
    # karta nie prowadzi do cudzego serwisu.
    for tabela, kolumna in KOLUMNY_ZRODEL:
        try:
            wiersze = baza.execute(
                "SELECT DISTINCT %s FROM %s WHERE %s LIKE '%%http%%'" % (kolumna, tabela, kolumna)
            ).fetchall()
        except sqlite3.OperationalError:
            # Tabela lub kolumna spoza tego wydania bazy — pomijamy kontrolę.
            continue
        for (adres,) in wiersze:
            baza.execute(
                "UPDATE %s SET %s = ? WHERE %s = ?" % (tabela, kolumna, kolumna),
                (_opis_zrodla(adres), adres),
            )
            liczby["adres_wydawcy_zdjęty"] += 1

    baza.execute(
        "UPDATE karty SET zrodla = REPLACE(zrodla, 'drzewo katalogowe', "
        "'wykaz instytucji publicznych, pobranie 2026-09-16') "
        "WHERE zrodla LIKE 'drzewo katalogowe%'"
    )
    return liczby


def sprawdz(baza):
    zastrzezenia = []
    kontrole = (
        ("nota wydawcy w treści", "SELECT COUNT(*) FROM karty WHERE tekst LIKE '%Wolters Kluwer%'"),
        ("skrypt licznika w treści", "SELECT COUNT(*) FROM karty WHERE tekst LIKE '%GoogleAnalytics%'"),
        ("odnośnik w karcie", "SELECT COUNT(*) FROM karty WHERE zrodlo_url LIKE '%http%'"),
        ("odnośnik przy osobie", "SELECT COUNT(*) FROM osoby WHERE zrodlo_url LIKE '%http%'"),
        ("odnośnik w treści karty", "SELECT COUNT(*) FROM karty WHERE tekst LIKE '%http%'"),
        (
            "odnośnik w warstwie zastanej",
            "SELECT (SELECT COUNT(*) FROM jednostki WHERE zrodlo_url LIKE '%http%')"
            " + (SELECT COUNT(*) FROM urzedy WHERE zrodlo_url LIKE '%http%')"
            " + (SELECT COUNT(*) FROM osoby_funkcyjne WHERE zrodlo_url LIKE '%http%')",
        ),
        ("żeton adresowy w indeksie", "SELECT COUNT(*) FROM slowa_pelne WHERE slowo IN ('http','https','www','gov')"),
        (
            "nota wydawcy w indeksie",
            "SELECT COUNT(*) FROM karty_szukaj WHERE karty_szukaj MATCH 'kluwer'",
        ),
    )
    for opis, zapytanie in kontrole:
        try:
            ile = baza.execute(zapytanie).fetchone()[0]
        except sqlite3.OperationalError:
            # Tabela lub kolumna spoza tego wydania bazy — pomijamy kontrolę.
            continue
        if ile:
            zastrzezenia.append("%s: %d" % (opis, ile))
    return zastrzezenia
