"""Wypis bazy do źródła prawdy: jedna instytucja jeden wiersz, układ drzewa.

Jednorazowy wypis aktualnych danych z produkcji (pkt 89). Karta i jej dzieci
(wydziały, osoby, właściwość, rachunki, droga odwoławcza, podstawy prawne) idą
w jednym wierszu pliku gałęzi. W tym samym wierszu leży warstwa zastana tej
instytucji — wiersz `urzedy`/`jednostki`/`izby_komornicze` z jego wydziałami,
osobami funkcyjnymi i właściwością (pkt 90). Karta obecna w kilku gałęziach
zapisana jest raz, w gałęzi głównej; w pozostałych zostaje odesłanie. Wiersze
warstwy zastanej bez karty (np. 19 urzędów bez odpowiednika w katalogu) idą do
`_tabele/zastana_bez_karty.jsonl` — przechowywane, nie kasowane (1.1). Tabele
niebędące kartą ani warstwą zastaną (rejestry zawodów, słowniki, biegi) idą do
`_tabele/`. Tabele indeksu i wyszukiwarki nie są wypisywane — potok odtwarza je
regułami (uklad.ODTWARZANE).
"""

import argparse
import contextlib
import json
import os
import shutil
import sqlite3

from kod.zrodlo import kodek
from kod.zrodlo.schemat_bazy import kolumny_cienia, tabele_do_zapisania, zapisz_schemat
from kod.zrodlo.uklad import (
    DZIECI_KARTY, KATALOG, KATALOG_KARTY, RODZAJ_RZECZOWA, WLASCIWOSC_RZECZOWA,
    ZASTANA_BEZ_KARTY, ZASTANA_DZIECI, ZASTANA_KLUCZ, ZASTANA_KORZENIE,
    ZASTANA_OSOBY, ZASTANA_OSOBY_KLUCZ, ZASTANA_OSOBY_TABELA, ZASTANA_TABELE,
    czy_odtwarzana, rozdziel_zakres, sciezka_galezi,
)

WERSJA_WYPISU = "2"


def _istnieje(baza, tabela):
    return baza.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (tabela,)
    ).fetchone() is not None


def _kolumny(baza, tabela):
    return [w[1] for w in baza.execute("PRAGMA table_info('%s')" % tabela)]


def _wiersze(baza, tabela, kolumny=None):
    if kolumny is None:
        kolumny = _kolumny(baza, tabela)
    sql = "SELECT %s FROM \"%s\"" % (", ".join('"%s"' % k for k in kolumny), tabela)
    for wiersz in baza.execute(sql):
        yield dict(zip(kolumny, wiersz, strict=True))


def _zbierz_dzieci(baza):
    """Dzieci kart pogrupowane po karcie: {tabela: {karta_id: [wiersze]}}."""
    zbior = {}
    for tabela, klucz in DZIECI_KARTY + (KATALOG_KARTY,):
        wedle: dict = {}
        if _istnieje(baza, tabela):
            for rekord in _wiersze(baza, tabela):
                wedle.setdefault(rekord[klucz], []).append(rekord)
        zbior[tabela] = wedle
    return zbior


def _zbierz_zastana(baza):
    """Wiersze warstwy zastanej pogrupowane pod korzeń (urzedy/jednostki/izby).

    Zwraca krotkę (korzenie, dzieci, osoby):
    * korzenie[T] = {id: wiersz}
    * dzieci[tabela] = {id_korzenia: [wiersze]}
    * osoby[(tabela, id_korzenia)] = [wiersze]
    """
    korzenie: dict = {}
    for tabela in ZASTANA_KORZENIE:
        korzenie[tabela] = {}
        if _istnieje(baza, tabela):
            for rekord in _wiersze(baza, tabela):
                korzenie[tabela][rekord.get(ZASTANA_KLUCZ)] = rekord
    dzieci = {}
    for wykaz in ZASTANA_DZIECI.values():
        for tabela, fk in wykaz:
            if tabela in dzieci or not _istnieje(baza, tabela):
                continue
            wedle: dict = {}
            for rekord in _wiersze(baza, tabela):
                wedle.setdefault(rekord.get(fk), []).append(rekord)
            dzieci[tabela] = wedle
    osoby: dict = {}
    if _istnieje(baza, ZASTANA_OSOBY):
        for rekord in _wiersze(baza, ZASTANA_OSOBY):
            osoby.setdefault(
                (rekord.get(ZASTANA_OSOBY_TABELA), rekord.get(ZASTANA_OSOBY_KLUCZ)), []
            ).append(rekord)
    return korzenie, dzieci, osoby


def _rozdziel_wlasciwosc(wiersze):
    """Rozdziela właściwość na miejscową i rzeczową (pkt 14) i wydziela pole (pkt 13).

    Zwraca (miejscowa, rzeczowa). Wiersz rzeczowy (`rodzaj_obszaru == 'zakres spraw'`)
    trafia do `wlasciwosc_rzeczowa` z polem opisowym `zakres` i ustrukturyzowanym
    `zakres_dane` (lista rodzajów spraw). Miejscowe zostają w `wlasciwosc`.
    """
    miejscowa, rzeczowa = [], []
    for wiersz in wiersze:
        if (wiersz.get("rodzaj_obszaru") or "") == RODZAJ_RZECZOWA:
            opis, dane = rozdziel_zakres(wiersz.get("zakres"))
            rzeczowa.append({
                "instytucja_id": wiersz.get("instytucja_id"),
                "obszar": wiersz.get("obszar"),
                "teryt": wiersz.get("teryt"),
                "zakres": opis,
                "zakres_dane": dane,
            })
        else:
            miejscowa.append(wiersz)
    return miejscowa, rzeczowa


def _blok_zastany(tabela, wiersz, dzieci, osoby):
    """Buduje blok warstwy zastanej instytucji (korzeń + dzieci + osoby)."""
    ident = wiersz.get(ZASTANA_KLUCZ)
    blok = {"tabela": tabela, "wiersz": wiersz}
    for child, _ in ZASTANA_DZIECI.get(tabela, ()):
        blok[child] = dzieci.get(child, {}).get(ident, [])
    blok[ZASTANA_OSOBY] = osoby.get((tabela, ident), [])
    return blok


def wypisz(sciezka_bazy, korzen):
    """Wypisuje bazę do katalogu `korzen` w układzie drzewa. Zwraca statystyki."""
    baza = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(sciezka_bazy), uri=True)
    baza.row_factory = None
    # Wypis jest pełnym odbiciem bazy — czyścimy katalog docelowy, żeby po zmianie
    # układu nie zostały pliki starego wypisu (np. dawne szukaj_*/sciezki w _tabele).
    if os.path.isdir(korzen):
        shutil.rmtree(korzen)
    os.makedirs(korzen, exist_ok=True)
    zapisz_schemat(baza, os.path.join(korzen, "schemat.json"))

    galezie = {}
    zajete: dict = {}
    for rekord in _wiersze(baza, KATALOG):
        rekord["sciezka"] = sciezka_galezi(
            rekord["tree"], rekord.get("grupa"), rekord.get("podgrupa"),
            rekord.get("rodzaj"), zajete,
        )
        galezie[rekord["tree"]] = rekord

    dzieci = _zbierz_dzieci(baza)
    korzenie, zastana_dzieci, zastana_osoby = _zbierz_zastana(baza)
    kolumny_kart = _kolumny(baza, "karty")

    # Uchwyty do plików gałęzi otwierane na żądanie. Gałąź spoza katalogu (karta
    # bez gałęzi głównej) dostaje wpis zastępczy w `katalog.json`, żeby odczyt jej
    # nie pominął (pkt 89, uwaga drobna weryfikatora).
    uchwyty = {}
    syntetyczne = {}

    def uchwyt(tree):
        if tree not in uchwyty:
            galaz = galezie.get(tree)
            if galaz:
                sciezka = galaz["sciezka"]
            else:
                sciezka = os.path.join("_bez_galezi", tree or "puste")
                syntetyczne[tree] = sciezka
            katalog = os.path.join(korzen, sciezka)
            os.makedirs(katalog, exist_ok=True)
            # Uchwyt zamyka ExitStack otwarty niżej, wokół pętli kart (ruff nie widzi
            # go przez domknięcie).
            uchwyty[tree] = stos.enter_context(
                open(os.path.join(katalog, "instytucje.jsonl"), "w", encoding="utf-8"))  # noqa: SIM115
        return uchwyty[tree]

    # Korzenie warstwy zastanej związane z kartą — reszta pójdzie do „bez karty".
    zuzyte_korzenie: dict[str, set] = {t: set() for t in ZASTANA_KORZENIE}

    liczba_kart = 0
    with contextlib.ExitStack() as stos:
        for karta in _wiersze(baza, "karty", kolumny_kart):
            karta_id = karta["id"]
            przynaleznosc = dzieci[KATALOG_KARTY[0]].get(karta_id, [])
            glowna = next((p["tree"] for p in przynaleznosc if p.get("glowna")), karta.get("tree"))
            obiekt = {"karta": karta}
            for tabela, _ in DZIECI_KARTY:
                obiekt[tabela] = dzieci[tabela].get(karta_id, [])
            obiekt["wlasciwosc"], obiekt[WLASCIWOSC_RZECZOWA] = _rozdziel_wlasciwosc(
                obiekt.get("wlasciwosc", [])
            )
            obiekt["galezie"] = przynaleznosc
            # Warstwa zastana tej instytucji (pkt 90).
            tabela_z = karta.get("tabela_zastana")
            id_z = karta.get("id_zastany")
            if tabela_z in korzenie and id_z is not None and id_z in korzenie[tabela_z] \
                    and id_z not in zuzyte_korzenie[tabela_z]:
                obiekt["zastana"] = _blok_zastany(
                    tabela_z, korzenie[tabela_z][id_z], zastana_dzieci, zastana_osoby
                )
                zuzyte_korzenie[tabela_z].add(id_z)
            uchwyt(glowna).write(kodek.zapisz(obiekt) + "\n")
            for wpis in przynaleznosc:
                if wpis["tree"] != glowna:
                    uchwyt(wpis["tree"]).write(
                        kodek.zapisz({"odeslanie": karta_id, "z_galezi": glowna}) + "\n"
                    )
            liczba_kart += 1

    liczba_bez_karty = _wypisz_zastane_bez_karty(
        korzen, korzenie, zastana_dzieci, zastana_osoby, zuzyte_korzenie
    )

    # Pozostałe tabele pomocnicze (rejestry zawodów, słowniki, biegi) do `_tabele/`.
    katalog_tabel = os.path.join(korzen, "_tabele")
    os.makedirs(katalog_tabel, exist_ok=True)
    w_karcie = {"karty", KATALOG, KATALOG_KARTY[0], WLASCIWOSC_RZECZOWA} \
        | {t for t, _ in DZIECI_KARTY}
    pomocnicze = set()
    for tabela in tabele_do_zapisania(baza):
        if tabela in w_karcie or tabela in ZASTANA_TABELE or czy_odtwarzana(tabela):
            continue
        typ = baza.execute(
            "SELECT sql FROM sqlite_master WHERE name=?", (tabela,)
        ).fetchone()[0]
        if (typ or "").upper().startswith("CREATE VIRTUAL TABLE"):
            for cien in kolumny_cienia(baza, tabela):
                if czy_odtwarzana(cien):
                    continue
                _wypisz_tabele(baza, cien, katalog_tabel)
                pomocnicze.add(cien)
            continue
        _wypisz_tabele(baza, tabela, katalog_tabel)
        pomocnicze.add(tabela)

    wykaz_galezi = [galezie[t] for t in sorted(galezie, key=lambda t: galezie[t].get("kolejnosc") or 0)]
    for tree, sciezka in sorted(syntetyczne.items(), key=lambda p: p[1]):
        wykaz_galezi.append({"tree": tree or "", "sciezka": sciezka, "kolejnosc": None,
                             "grupa": "", "podgrupa": "", "rodzaj": "", "bez_galezi_glownej": True})
    katalog_json = {
        "wersja_wypisu": WERSJA_WYPISU,
        "galezie": wykaz_galezi,
        "tabele_pomocnicze": sorted(pomocnicze),
        "zastana_bez_karty": ZASTANA_BEZ_KARTY if liczba_bez_karty else "",
    }
    with open(os.path.join(korzen, "katalog.json"), "w", encoding="utf-8") as plik:
        json.dump(katalog_json, plik, ensure_ascii=False, indent=1)

    baza.close()
    return {
        "karty": liczba_kart,
        "galezie": len(galezie),
        "tabele_pomocnicze": len(pomocnicze),
        "zastana_bez_karty": liczba_bez_karty,
        "galezie_zastepcze": len(syntetyczne),
    }


def _wypisz_zastane_bez_karty(korzen, korzenie, dzieci, osoby, zuzyte):
    """Zapisuje wiersze warstwy zastanej niezwiązane z żadną kartą (pkt 90).

    Obejmuje korzenie bez karty wraz z ich dziećmi oraz sieroty kluczy obcych —
    dzieci wskazujące korzeń nieistniejący albo bez karty. Każdy wiersz zapisany
    dokładnie raz, w postaci `{"tabela": <płaska tabela>, "wiersz": {...}}`.
    """
    zwiazane = {t: set(korzenie[t]) & zuzyte[t] for t in ZASTANA_KORZENIE}
    linie = []
    for tabela in ZASTANA_KORZENIE:
        for ident, wiersz in korzenie[tabela].items():
            if ident in zwiazane[tabela]:
                continue
            linie.append({"tabela": tabela, "wiersz": wiersz})
    for tabela_korzenia, wykaz in ZASTANA_DZIECI.items():
        for tabela, _fk in wykaz:
            for ident, wiersze in dzieci.get(tabela, {}).items():
                if ident in zwiazane.get(tabela_korzenia, set()):
                    continue
                for wiersz in wiersze:
                    linie.append({"tabela": tabela, "wiersz": wiersz})
    for (tabela_of, ident), wiersze in osoby.items():
        if tabela_of in zwiazane and ident in zwiazane[tabela_of]:
            continue
        for wiersz in wiersze:
            linie.append({"tabela": ZASTANA_OSOBY, "wiersz": wiersz})
    if not linie:
        return 0
    katalog_tabel = os.path.join(korzen, "_tabele")
    os.makedirs(katalog_tabel, exist_ok=True)
    with open(os.path.join(katalog_tabel, ZASTANA_BEZ_KARTY + ".jsonl"), "w", encoding="utf-8") as plik:
        for linia in linie:
            plik.write(kodek.zapisz(linia) + "\n")
    return len(linie)


def _wypisz_tabele(baza, tabela, katalog_tabel):
    with open(os.path.join(katalog_tabel, tabela + ".jsonl"), "w", encoding="utf-8") as plik:
        for rekord in _wiersze(baza, tabela):
            plik.write(kodek.zapisz(rekord) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Wypis bazy do źródła prawdy")
    parser.add_argument("--baza", required=True, help="baza źródłowa (odczyt)")
    parser.add_argument("--korzen", required=True, help="katalog źródła prawdy")
    argumenty = parser.parse_args()
    statystyki = wypisz(argumenty.baza, argumenty.korzen)
    print(json.dumps(statystyki, ensure_ascii=False))


if __name__ == "__main__":
    main()
