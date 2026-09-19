"""Placówki akredytowane w Polsce, ale z siedzibą poza Polską.

Wykaz MSZ prowadzi pod jednym nagłówkiem dwie rzeczy różne: ambasady, które
naprawdę siedzą w Warszawie, i ambasady akredytowane dla Polski z siedzibą
w Berlinie, Wiedniu albo w stolicy własnego państwa. Rodzaj „Ambasady państw
obcych w Polsce" na tych drugich jest nieprawdą — sprawy załatwia się tam,
gdzie placówka stoi, a nie w Polsce.

Rozpoznajemy je po adresie: karta nie ma polskiego kodu pocztowego ani
miejscowości, a w polu `ulica` stoi adres zagraniczny. Zmieniamy rodzaj i
przenosimy kartę do własnej gałęzi katalogu — zostawienie jej w gałęzi
krajowej dawałoby drzewo, które mówi co innego niż karta. Zapisu adresu nie
ruszamy: dane źródłowe zostają w brzmieniu wykazu.
"""

import re

# Polski kod pocztowy: dwie cyfry, łącznik, trzy cyfry.
KOD_POLSKI = re.compile(r"^\d{2}-\d{3}$")

PRZENIESIENIA = {
    "Ambasady państw obcych w Polsce": (
        "Ambasady państw obcych akredytowane dla Polski z siedzibą za granicą",
        "zew_ambasady_akredytowane_z_siedziba_za_granica",
    ),
    "Konsulaty zawodowe państw obcych w Polsce": (
        "Konsulaty państw obcych akredytowane dla Polski z siedzibą za granicą",
        "zew_konsulaty_akredytowane_z_siedziba_za_granica",
    ),
}


def _nierezydujaca(kod, miejscowosc, ulica):
    """Karta stoi poza Polską, gdy nie ma ani polskiego kodu, ani miejscowości."""
    if KOD_POLSKI.match((kod or "").strip()):
        return False
    if (miejscowosc or "").strip():
        return False
    return bool((ulica or "").strip())


def _dotkniete(baza):
    for stary in PRZENIESIENIA:
        for wiersz in baza.execute(
            "SELECT id, kod_pocztowy, miejscowosc, ulica FROM karty WHERE rodzaj = ?",
            (stary,),
        ).fetchall():
            if _nierezydujaca(*wiersz[1:]):
                yield stary, wiersz[0]


def zastosuj(baza):
    liczby: dict = {}
    galezie: set = set()
    for stary, ident in list(_dotkniete(baza)):
        nowy, galaz = PRZENIESIENIA[stary]
        grupa, podgrupa, poprzednia = baza.execute(
            "SELECT grupa, podgrupa, tree FROM karty WHERE id = ?", (ident,)).fetchone()
        baza.execute(
            "INSERT OR IGNORE INTO katalog (tree, grupa, podgrupa, rodzaj, liczba, zrodlo)"
            " VALUES (?,?,?,?,0,'korekta placówek nierezydujących')",
            (galaz, grupa, podgrupa, nowy))
        baza.execute("UPDATE karty SET rodzaj = ?, tree = ? WHERE id = ?",
                     (nowy, galaz, ident))
        baza.execute("UPDATE karty_katalog SET tree = ?"
                     " WHERE karta_id = ? AND tree = ?", (galaz, ident, poprzednia))
        liczby[nowy] = liczby.get(nowy, 0) + 1
        galezie.update((galaz, poprzednia))
    if galezie:
        # Liczniki gałęzi prowadzą drzewo do klikania — po przeniesieniu muszą
        # zgadzać się z zasobem, inaczej drzewo obiecuje karty, których tam nie
        # ma. Liczymy po `karty_katalog`, nie po `karty.tree`: karta bywa
        # w kilku gałęziach naraz (izba komornicza stoi i pod komornikami,
        # i pod korporacjami zawodowymi), a licznik pokazuje zawartość gałęzi.
        baza.execute(
            "UPDATE katalog SET liczba ="
            " (SELECT COUNT(*) FROM karty_katalog kk WHERE kk.tree = katalog.tree)"
            " WHERE tree IN (%s)" % ",".join("?" * len(galezie)),
            sorted(galezie))
    return liczby


def sprawdz(baza):
    rozjazd = baza.execute(
        "SELECT COUNT(*) FROM katalog k WHERE k.liczba <>"
        " (SELECT COUNT(*) FROM karty_katalog kk WHERE kk.tree = k.tree)"
        " AND k.zrodlo = 'korekta placówek nierezydujących'").fetchone()[0]
    zostale = len(list(_dotkniete(baza)))
    uwagi = []
    if zostale:
        uwagi.append("placówki bez siedziby w Polsce wciąż w rodzaju krajowym: %d" % zostale)
    if rozjazd:
        uwagi.append("gałęzie placówek z rozjechanym licznikiem: %d" % rozjazd)
    return uwagi
