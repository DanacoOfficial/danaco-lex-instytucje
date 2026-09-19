"""Budowa bazy wyłącznie ze źródła prawdy (pkt 90).

`zbuduj_baze` odtwarza z plików źródła prawdy bazę o tym samym schemacie co
produkcja: tworzy tabele z jedynego pliku DDL `produkcja/usluga/schemat.sql`
(pkt 36), wczytuje dane merytoryczne (karty i ich dzieci) oraz warstwę zastaną
(urzedy/jednostki/… budowane z wierszy instytucji, z polami kontaktowymi wziętymi
z karty — pkt 90), a tabele indeksu i wyszukiwarki odtwarza regułami potoku
(słowa, oba indeksy FTS, przedrostki). Baza zbudowana tą drogą jest treściowo
równa produkcji poza świadomymi zmianami (dowód: test_rownosc_produkcji, pkt 91).
"""

import argparse
import json
import os
import sqlite3
from pathlib import Path
from kod.scalanie import scal_bazy
from kod.zrodlo.uklad import (
    DZIECI_KARTY, KATALOG, KATALOG_KARTY, POLA_UJEDNOLICONE, WLASCIWOSC_RZECZOWA,
    ZASTANA_DZIECI, ZASTANA_KORZENIE, ZASTANA_OSOBY, postac_indeksu,
)
from kod.zrodlo.wczytaj import (
    czytaj_karty, czytaj_zastane_bez_karty, wczytaj, wczytaj_katalog_json,
)

KATALOG_KODU = os.path.dirname(os.path.abspath(__file__))


# Jedyny plik DDL (pkt 36): produkcja/usluga/schemat.sql.
SCIEZKA_SCHEMATU = os.path.join(
    os.path.dirname(os.path.dirname(KATALOG_KODU)), "produkcja", "usluga", "schemat.sql"
)

# Tabele scalone bez klucza naturalnego, w których zdarzają się dokładne dublety —
# scalane bez utraty treści przed zasileniem, by nie łamać UNIQUE ux_*_tresc (pkt 18).
DEDUP = {
    "powiazania": ("instytucja_id", "cel_id", "rola", "cel_nazwa"),
    "rachunki": ("instytucja_id", "rodzaj_rachunku", "numer", "opis"),
    "komorki": ("instytucja_id", "numer", "nazwa"),
    "wlasciwosc": ("instytucja_id", "obszar", "rodzaj_obszaru", "teryt"),
}


def _kolumny(baza, tabela):
    return [w[1] for w in baza.execute("PRAGMA table_info('%s')" % tabela)]


def _wstaw(baza, tabela, wiersze):
    """Wstawia wiersze (słowniki) do tabeli wedle jej rzeczywistych kolumn."""
    kolumny = _kolumny(baza, tabela)
    if not kolumny or not wiersze:
        return 0
    sql = "INSERT INTO \"%s\" (%s) VALUES (%s)" % (
        tabela, ", ".join('"%s"' % k for k in kolumny), ",".join("?" * len(kolumny)),
    )
    dane = [[w.get(k) for k in kolumny] for w in wiersze]
    baza.executemany(sql, dane)
    return len(dane)


def _odduble(wiersze, kolumny):
    """Usuwa dokładne dublety wierszy po kluczu (NULL i brak traktujemy jednakowo)."""
    widziane = set()
    wynik = []
    usuniete = 0
    for wiersz in wiersze:
        klucz = tuple(wiersz.get(k) if wiersz.get(k) is not None else "" for k in kolumny)
        if klucz in widziane:
            usuniete += 1
            continue
        widziane.add(klucz)
        wynik.append(wiersz)
    return wynik, usuniete


def _ujednolic(wiersz_zastany, karta, kolumny_tabeli):
    """Pola kontaktowe wiersza zastanego bierze z karty — jedna prawda (2.2).

    Pusta wartość karty nie zastępuje wartości wiersza zastanego: budowa nie może
    zostawić pustej komórki w miejscu wartości (WYMAGANIA-STALE 1.1, pkt 86).
    Wartość zostaje do ustalenia ze źródła publicznego, nie przepada.
    """
    if karta is None:
        return wiersz_zastany
    for pole in POLA_UJEDNOLICONE:
        if pole in kolumny_tabeli and pole in karta:
            wartosc = karta.get(pole)
            if wartosc is None or str(wartosc).strip() == "":
                continue
            wiersz_zastany[pole] = wartosc
    return wiersz_zastany


def _zbierz(korzen):
    """Jeden przebieg po kartach: dane merytoryczne i warstwa zastana instytucji."""
    karty = []
    dzieci: dict[str, list] = {t: [] for t, _ in DZIECI_KARTY}
    rzeczowa = []
    przynaleznosc = []
    zastana: dict = {}  # płaska tabela -> [(wiersz, karta_lub_None)]
    for obiekt in czytaj_karty(korzen):
        karta = obiekt["karta"]
        karty.append(karta)
        for tabela, _ in DZIECI_KARTY:
            dzieci[tabela].extend(obiekt.get(tabela, []))
        rzeczowa.extend(obiekt.get(WLASCIWOSC_RZECZOWA, []))
        przynaleznosc.extend(obiekt.get("galezie", []))
        blok = obiekt.get("zastana")
        if not blok:
            continue
        korzen_tabela = blok["tabela"]
        zastana.setdefault(korzen_tabela, []).append((blok["wiersz"], karta))
        for child, _ in ZASTANA_DZIECI.get(korzen_tabela, ()):
            for wiersz in blok.get(child, []):
                zastana.setdefault(child, []).append((wiersz, None))
        for wiersz in blok.get(ZASTANA_OSOBY, []):
            zastana.setdefault(ZASTANA_OSOBY, []).append((wiersz, None))
    # Wiersze warstwy zastanej bez karty — przechowywane, nie kasowane (1.1).
    for tabela, wiersze in czytaj_zastane_bez_karty(korzen).items():
        for wiersz in wiersze:
            zastana.setdefault(tabela, []).append((wiersz, None))
    return karty, dzieci, rzeczowa, przynaleznosc, zastana


def _zbuduj_szukaj(baza):
    """Odtwarza indeks FTS `szukaj` regułą z warstwy zastanej (pkt 89).

    Wiersz indeksu powstaje z pól `urzedy`/`jednostki`: nazwa, miejscowość, ulica
    (z numerem domu), rodzaj i województwo sprowadzone do postaci indeksu. Ta sama
    reguła zbudowała indeks w produkcji — odtworzenie jest zgodne co do treści.
    """
    for tabela in ("urzedy", "jednostki"):
        kolumny = set(_kolumny(baza, tabela))
        if not kolumny:
            continue
        for wiersz in baza.execute(
            'SELECT id, nazwa, miejscowosc, ulica, %s, rodzaj, wojewodztwo FROM "%s"'
            % ("nr_domu" if "nr_domu" in kolumny else "''", tabela)
        ):
            ident, nazwa, miejscowosc, ulica, nr_domu, rodzaj, woj = wiersz
            adres = ((ulica or "") + " " + (nr_domu or "")).strip()
            baza.execute(
                "INSERT INTO szukaj(tabela, id, nazwa_oryginal, miejscowosc_oryginal, "
                "nazwa, miejscowosc, ulica, rodzaj, wojewodztwo) VALUES (?,?,?,?,?,?,?,?,?)",
                (tabela, ident, nazwa or "", miejscowosc or "",
                 postac_indeksu(nazwa), postac_indeksu(miejscowosc),
                 postac_indeksu(adres), rodzaj, postac_indeksu(woj)),
            )


def _odtworz_indeksy(baza):
    """Odtwarza tabele indeksu i wyszukiwarki regułami potoku (pkt 89)."""
    for tabela in ("slowa", "slowa_pelne"):
        baza.execute('DELETE FROM "%s"' % tabela)
    baza.execute("INSERT INTO karty_szukaj(karty_szukaj) VALUES ('delete-all')")
    baza.execute("DELETE FROM szukaj")  # `szukaj` przechowuje treść — czyścimy zwykłym DELETE
    scal_bazy.zindeksuj(baza)
    _zbuduj_szukaj(baza)
    przedrostkow = scal_bazy.zbuduj_przedrostki(baza)
    baza.execute("ANALYZE")
    return przedrostkow


def zbuduj_baze(korzen, cel, rewizja=None):
    """Buduje bazę SQLite ze źródła prawdy w `korzen`. Zwraca ścieżkę bazy."""
    cel = str(cel)
    for ogon in ("", "-wal", "-shm"):
        if os.path.exists(cel + ogon):
            os.remove(cel + ogon)
    with open(SCIEZKA_SCHEMATU, encoding="utf-8") as plik:
        ddl = plik.read()
    baza = sqlite3.connect(cel)
    baza.execute("PRAGMA foreign_keys=OFF")
    baza.executescript(ddl)

    _wstaw(baza, KATALOG, wczytaj(korzen, KATALOG))
    karty, dzieci, rzeczowa, przynaleznosc, zastana = _zbierz(korzen)
    _wstaw(baza, "karty", karty)
    dublety = {}
    for tabela, _ in DZIECI_KARTY:
        wiersze = dzieci[tabela]
        if tabela in DEDUP:
            wiersze, ilu = _odduble(wiersze, DEDUP[tabela])
            if ilu:
                dublety[tabela] = ilu
        _wstaw(baza, tabela, wiersze)
    _wstaw(baza, WLASCIWOSC_RZECZOWA, rzeczowa)
    _wstaw(baza, KATALOG_KARTY[0], przynaleznosc)

    # Warstwa zastana: płaskie tabele 8772 z wierszy instytucji, z polami
    # kontaktowymi ujednoliconymi wobec karty (pkt 90).
    for tabela, pary in zastana.items():
        kolumny = set(_kolumny(baza, tabela))
        wiersze = []
        for wiersz_surowy, karta in pary:
            wiersz = wiersz_surowy
            if tabela in ZASTANA_KORZENIE:
                wiersz = _ujednolic(dict(wiersz_surowy), karta, kolumny)
            wiersze.append(wiersz)
        if tabela in DEDUP:
            wiersze, ilu = _odduble(wiersze, DEDUP[tabela])
            if ilu:
                dublety[tabela] = dublety.get(tabela, 0) + ilu
        _wstaw(baza, tabela, wiersze)

    # Pozostałe tabele pomocnicze (rejestry zawodów, słowniki, biegi).
    dane = wczytaj_katalog_json(korzen)
    for tabela in dane.get("tabele_pomocnicze", []):
        _wstaw(baza, tabela, wczytaj(korzen, tabela))

    przedrostkow = _odtworz_indeksy(baza)
    baza.execute(
        "INSERT OR REPLACE INTO metryka VALUES ('schemat_wersja', ?)",
        (scal_bazy.WERSJA_SCHEMATU,),
    )
    # Liczby budowy do manifestu wydania (część 2): zdjęte dokładne dublety tabela po
    # tabeli (pkt 18) i liczba przedrostków podpowiedzi (pkt 22).
    baza.execute(
        "INSERT OR REPLACE INTO metryka VALUES ('dublety_scalone', ?)",
        (json.dumps(dublety, ensure_ascii=False, sort_keys=True),),
    )
    baza.execute(
        "INSERT OR REPLACE INTO metryka VALUES ('przedrostki_podpowiedzi', ?)",
        (str(przedrostkow),),
    )
    if rewizja:
        baza.execute(
            "INSERT OR REPLACE INTO metryka VALUES ('rewizja_zrodla', ?)", (str(rewizja),)
        )
    baza.commit()
    baza.execute("VACUUM")
    baza.close()
    return Path(cel)


def main():
    parser = argparse.ArgumentParser(description="Budowa bazy ze źródła prawdy")
    parser.add_argument("--korzen", required=True)
    parser.add_argument("--baza", required=True)
    parser.add_argument("--rewizja", default=None)
    argumenty = parser.parse_args()
    sciezka = zbuduj_baze(argumenty.korzen, argumenty.baza, argumenty.rewizja)
    print(json.dumps({"baza": str(sciezka)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
