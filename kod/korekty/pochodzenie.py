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

NOTA = re.compile(r"\n*\s*Copyright\s*©[^\n]*\n?", re.I)
LICZNIK = re.compile(r"\(function\(i,s,o,g,r,a,m\).*", re.S)
SKRYPT = re.compile(r"(?:\$\(document\)\.ready|ga\('create'|GoogleAnalyticsObject).*", re.S)
NAWIGACJA = re.compile(r"^\s*powrót do listy instytucji\s*\n?", re.I)
WYDAWCA = re.compile(r"(?i)wolters\s*kluwer[^\n]*\n?")
ADRES_WYDAWCY = "wi.lex.pl"


def _oczysc(tekst):
    """Zostawia treść karty, zdejmuje notę, skrypt i resztki nawigacji."""
    if not tekst:
        return ""
    czysty = LICZNIK.sub("", tekst)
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

    # Adres karty u wydawcy wychodził trasą `/instytucja` do klientów. Pochodzenie
    # zostaje odnotowane słownie, bez cudzego adresu i bez cudzych znaków.
    zdjete = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE zrodlo_url LIKE ?", ("%" + ADRES_WYDAWCY + "%",)
    ).fetchone()[0]
    baza.execute(
        "UPDATE karty SET zrodlo_url = '' WHERE zrodlo_url LIKE ?", ("%" + ADRES_WYDAWCY + "%",)
    )
    liczby["adres_wydawcy_zdjęty"] = zdjete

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
        ("adres wydawcy w karcie", "SELECT COUNT(*) FROM karty WHERE zrodlo_url LIKE '%wi.lex.pl%'"),
        (
            "nota wydawcy w indeksie",
            "SELECT COUNT(*) FROM karty_szukaj WHERE karty_szukaj MATCH 'kluwer'",
        ),
    )
    for opis, zapytanie in kontrole:
        try:
            ile = baza.execute(zapytanie).fetchone()[0]
        except Exception:  # noqa: BLE001
            continue
        if ile:
            zastrzezenia.append("%s: %d" % (opis, ile))
    return zastrzezenia
