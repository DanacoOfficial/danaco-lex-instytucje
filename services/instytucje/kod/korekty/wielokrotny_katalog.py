"""Jedna jednostka w kilku gałęziach katalogu — bez powielania karty.

Jedenaście izb komorniczych stoi w katalogu dwa razy: raz pod „Sądy i
komornicy", raz pod „Organy prawniczych korporacji zawodowych". Sąd Najwyższy
stoi pod własnym rodzajem i pod „Urzędami centralnymi". To nie jest błąd
źródła — izba komornicza naprawdę należy do obu gałęzi, tak jak Sąd Najwyższy
naprawdę jest urzędem centralnym.

Błędem jest sposób zapisu: każda przynależność dostała własną kartę, więc ta
sama instytucja występuje w bazie dwa razy, z dwoma identyfikatorami i dwoma
kompletami danych do utrzymania. Odbiorca widzi duble.

Scalenie kart byłoby lekarstwem gorszym od choroby: karta przepadłaby z jednej
gałęzi i drzewo przestałoby ją tam pokazywać. Dlatego karta zostaje jedna,
a przynależności trafiają do tablicy `karty_katalog` — jedna karta, wiele
gałęzi. Liczniki katalogu liczą odtąd z tej tablicy.

Czego ten moduł nie robi: nie zbliża do siebie kart, które tylko wyglądają
podobnie. Powiatowe Centrum Pomocy Rodzinie i Powiatowy Zespół do spraw
Orzekania o Niepełnosprawności w Będzinie siedzą pod jednym adresem i mają
zbliżone nazwy, ale to dwie różne jednostki z osobnymi telefonami — łączy je
budynek, nie tożsamość.
"""

import contextlib
import sqlite3

SCHEMAT = """
CREATE TABLE IF NOT EXISTS karty_katalog (
    karta_id INTEGER NOT NULL,
    tree TEXT NOT NULL,
    glowna INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (karta_id, tree)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS karty_katalog_tree ON karty_katalog(tree);
"""


def _zaloz(baza):
    baza.executescript(SCHEMAT)


def _zasil_podstawowo(baza):
    """Każda karta należy co najmniej do swojej własnej gałęzi."""
    baza.execute(
        "INSERT OR IGNORE INTO karty_katalog(karta_id, tree, glowna)"
        " SELECT id, tree, 1 FROM karty WHERE IFNULL(TRIM(tree), '') <> ''"
    )


def _identyfikator(nip, regon):
    """Para identyfikatorów w postaci porównywalnej.

    REGON jednostki lokalnej ma czternaście cyfr i zaczyna się od
    dziewięciocyfrowego REGON-u podmiotu macierzystego, więc porównujemy
    pierwsze dziewięć — inaczej Nadwiślański Oddział Straży Granicznej
    wygląda na dwie różne jednostki, choć to jeden podmiot.
    """
    nip = "".join(c for c in (nip or "") if c.isdigit())
    regon = "".join(c for c in (regon or "") if c.isdigit())[:9]
    return nip, regon


def _ta_sama_jednostka(wiersze):
    """Rozstrzyga tożsamość: najpierw identyfikatory, dopiero potem kontakt.

    NIP i REGON są rozstrzygające w obie strony — zgodne przesądzają, że to
    jedna jednostka, różne przesądzają, że dwie. Dopiero gdy identyfikatorów
    nie ma, patrzymy na telefon i pocztę: różny telefon przy tej samej nazwie
    i tym samym adresie znaczy dwie jednostki w jednym budynku, jak Powiatowe
    Centrum Pomocy Rodzinie i zespół orzekania o niepełnosprawności w Będzinie.
    """
    identyfikatory = [_identyfikator(w[6], w[7]) for w in wiersze]
    # Identyfikatory rozstrzygają tylko wtedy, gdy niesie je KAŻDA karta grupy.
    # Karta bez NIP-u i bez REGON-u niczego nie potwierdza — brak wpisu nie jest
    # zgodnością. Pierwsza wersja tego modułu uznawała go za zgodność i zwinęła
    # Powiatowe Centrum Pomocy Rodzinie w Będzinie z zespołem orzekania
    # o niepełnosprawności, czyli dwie różne jednostki pod jednym adresem.
    if all(nip or regon for nip, regon in identyfikatory):
        znane_nipy = {n for n, _ in identyfikatory if n}
        znane_regony = {r for _, r in identyfikatory if r}
        if len(znane_nipy) > 1 or len(znane_regony) > 1:
            return False
        return True
    kontakty = {
        (w[2] or "", w[3] or "") for w in wiersze if (w[2] or "") or (w[3] or "")
    }
    return len(kontakty) <= 1


def _uzupelnij_puste(baza, zostaje_id, oddany_id):
    """Przenosi na kartę zostającą te wartości, których jej brakuje."""
    kolumny = [w[1] for w in baza.execute("PRAGMA table_info(karty)")]
    pomijane = {"id", "tree", "nazwa_norm", "miejscowosc_norm"}
    zostaje = dict(zip(kolumny, baza.execute(
        "SELECT * FROM karty WHERE id = ?", (zostaje_id,)).fetchone(), strict=True))
    oddany = dict(zip(kolumny, baza.execute(
        "SELECT * FROM karty WHERE id = ?", (oddany_id,)).fetchone(), strict=True))
    zmiany = {
        k: oddany[k] for k in kolumny
        if k not in pomijane
        and not str(zostaje.get(k) or "").strip()
        and str(oddany.get(k) or "").strip()
    }
    if not zmiany:
        return 0
    baza.execute(
        "UPDATE karty SET %s WHERE id = ?" % ", ".join("%s = ?" % k for k in zmiany),
        (*zmiany.values(), zostaje_id),
    )
    return len(zmiany)


def zastosuj(baza):
    _zaloz(baza)
    _zasil_podstawowo(baza)
    liczby = {"przynaleznosci_dodane": 0, "karty_zwiniete": 0, "pola_uzupelnione": 0}

    # Bliźniaki: ta sama nazwa, ta sama miejscowość, ten sam adres, różne gałęzie.
    # Bliźniaki w jednej gałęzi to zwykły dubel, w dwóch — podwójna
    # przynależność. Jedno i drugie zwija się tak samo, różni je tylko to,
    # czy zostaje ślad w tablicy przynależności.
    grupy = baza.execute(
        "SELECT GROUP_CONCAT(id) FROM karty"
        " WHERE IFNULL(TRIM(nazwa_norm), '') <> ''"
        " GROUP BY nazwa_norm, miejscowosc_norm, IFNULL(ulica, '')"
        " HAVING COUNT(*) > 1"
    ).fetchall()

    for (wykaz,) in grupy:
        identyfikatory = [int(x) for x in wykaz.split(",")]
        wiersze = baza.execute(
            "SELECT id, tree, telefon, email, www, tabela_zastana, nip, regon"
            "  FROM karty WHERE id IN (%s)" % ",".join("?" * len(identyfikatory)),
            identyfikatory,
        ).fetchall()
        if not _ta_sama_jednostka(wiersze):
            continue
        # Zostaje karta z warstwą zastaną, bo ta niesie identyfikatory i rachunki;
        # przy remisie — najniższy numer, żeby wynik był powtarzalny.
        zostaje = min(wiersze, key=lambda w: (0 if w[5] else 1, w[0]))
        for wiersz in wiersze:
            if wiersz[0] == zostaje[0]:
                continue
            if wiersz[1] and wiersz[1] != zostaje[1]:
                baza.execute(
                    "INSERT OR IGNORE INTO karty_katalog(karta_id, tree, glowna)"
                    " VALUES (?, ?, 0)", (zostaje[0], wiersz[1]),
                )
                liczby["przynaleznosci_dodane"] += 1
            liczby["pola_uzupelnione"] += _uzupelnij_puste(baza, zostaje[0], wiersz[0])
            baza.execute("DELETE FROM karty_katalog WHERE karta_id = ?", (wiersz[0],))
            baza.execute("DELETE FROM karty WHERE id = ?", (wiersz[0],))
            baza.execute("DELETE FROM osoby WHERE instytucja_id = ?", (wiersz[0],))
            baza.execute("DELETE FROM komorki WHERE instytucja_id = ?", (wiersz[0],))
            baza.execute("DELETE FROM wlasciwosc WHERE instytucja_id = ?", (wiersz[0],))
            baza.execute("DELETE FROM rachunki WHERE instytucja_id = ?", (wiersz[0],))
            baza.execute(
                "DELETE FROM powiazania WHERE instytucja_id = ? OR cel_id = ?",
                (wiersz[0], wiersz[0]),
            )
            # Warstwy prawne powstają później niż ten moduł, ale zwinięcie
            # karty musi zabrać wszystko, co do niej należało — inaczej
            # zostaje krok odwoławczy wskazujący kartę, której nie ma.
            for tablica in ("sciezki_odwolawcze", "podstawy_prawne"):
                with contextlib.suppress(sqlite3.DatabaseError):
                    baza.execute(
                        "DELETE FROM %s WHERE instytucja_id = ?" % tablica, (wiersz[0],))
            with contextlib.suppress(sqlite3.DatabaseError):
                baza.execute(
                    "UPDATE sciezki_odwolawcze SET organ_id = NULL WHERE organ_id = ?",
                    (wiersz[0],))
            liczby["karty_zwiniete"] += 1

    # Drugi przebieg: ta sama nazwa, ten sam rodzaj i ta sama gmina, a różny
    # zapis ulicy — najczęściej jedna karta ma adres, druga go nie ma. Pierwszy
    # przebieg takich par nie łączy, bo grupuje po ulicy; audyt naliczył
    # szesnaście, wszystkie z identycznym kodem TERYT.
    for (wykaz,) in baza.execute(
        "SELECT GROUP_CONCAT(id) FROM karty"
        " WHERE IFNULL(TRIM(nazwa_norm), '') <> ''"
        "   AND IFNULL(NULLIF(teryt_jednostki, ''), teryt_siedziby) <> ''"
        " GROUP BY nazwa_norm, rodzaj,"
        "          IFNULL(NULLIF(teryt_jednostki, ''), teryt_siedziby)"
        " HAVING COUNT(*) > 1"
    ).fetchall():
        identyfikatory = [int(x) for x in wykaz.split(",")]
        wiersze = baza.execute(
            "SELECT id, tree, telefon, email, www, tabela_zastana, nip, regon,"
            "       IFNULL(TRIM(ulica), '')"
            "  FROM karty WHERE id IN (%s)" % ",".join("?" * len(identyfikatory)),
            identyfikatory,
        ).fetchall()
        # Zwijamy tylko wtedy, gdy adresy się nie kłócą: albo są takie same,
        # albo jedna karta go nie ma. Dwa różne adresy pod tą samą nazwą to
        # dwie placówki, nie dubel.
        adresy = {w[8] for w in wiersze if w[8]}
        if len(adresy) > 1 or not _ta_sama_jednostka([w[:8] for w in wiersze]):
            continue
        zostaje = min(wiersze, key=lambda w: (0 if w[8] else 1, 0 if w[5] else 1, w[0]))
        for wiersz in wiersze:
            if wiersz[0] == zostaje[0]:
                continue
            liczby["pola_uzupelnione"] += _uzupelnij_puste(baza, zostaje[0], wiersz[0])
            if wiersz[1] and wiersz[1] != zostaje[1]:
                baza.execute(
                    "INSERT OR IGNORE INTO karty_katalog(karta_id, tree, glowna)"
                    " VALUES (?, ?, 0)", (zostaje[0], wiersz[1]))
                liczby["przynaleznosci_dodane"] += 1
            baza.execute("DELETE FROM karty_katalog WHERE karta_id = ?", (wiersz[0],))
            baza.execute("DELETE FROM karty WHERE id = ?", (wiersz[0],))
            for tablica in ("osoby", "komorki", "wlasciwosc", "rachunki",
                            "sciezki_odwolawcze", "podstawy_prawne"):
                with contextlib.suppress(sqlite3.DatabaseError):
                    baza.execute(
                        "DELETE FROM %s WHERE instytucja_id = ?" % tablica, (wiersz[0],))
            baza.execute("DELETE FROM powiazania WHERE instytucja_id = ? OR cel_id = ?",
                         (wiersz[0], wiersz[0]))
            with contextlib.suppress(sqlite3.DatabaseError):
                baza.execute(
                    "UPDATE sciezki_odwolawcze SET organ_id = NULL WHERE organ_id = ?",
                    (wiersz[0],))
            liczby["karty_zwiniete"] += 1

    # Liczniki katalogu czytają odtąd tablicę przynależności, nie kolumnę karty.
    baza.execute(
        "UPDATE katalog SET liczba ="
        " (SELECT COUNT(*) FROM karty_katalog WHERE karty_katalog.tree = katalog.tree)"
    )
    return liczby


def sprawdz(baza):
    uwagi = []
    sieroty = baza.execute(
        "SELECT COUNT(*) FROM karty_katalog kk"
        " WHERE NOT EXISTS (SELECT 1 FROM karty k WHERE k.id = kk.karta_id)"
    ).fetchone()[0]
    if sieroty:
        uwagi.append("przynależności wskazujące na nieistniejącą kartę: %d" % sieroty)

    bez_glownej = baza.execute(
        "SELECT COUNT(*) FROM karty k"
        " WHERE IFNULL(TRIM(k.tree), '') <> ''"
        "   AND NOT EXISTS (SELECT 1 FROM karty_katalog kk"
        "                    WHERE kk.karta_id = k.id AND kk.glowna = 1)"
    ).fetchone()[0]
    if bez_glownej:
        uwagi.append("karty bez gałęzi macierzystej: %d" % bez_glownej)

    rozjazd = baza.execute(
        "SELECT COUNT(*) FROM katalog k WHERE k.liczba <>"
        " (SELECT COUNT(*) FROM karty_katalog WHERE karty_katalog.tree = k.tree)"
    ).fetchone()[0]
    if rozjazd:
        uwagi.append("liczniki katalogu rozjechane z przynależnościami: %d" % rozjazd)
    return uwagi
