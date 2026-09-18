"""Nałożenie korekt na bazę scaloną — kolejność ma znaczenie.

Korekty idą w kolejności wymuszonej zależnościami: najpierw znika to, czego
w bazie być nie powinno, potem porządkujemy zapis pól, potem scalamy karty
(bo scalanie porównuje nazwy, które dopiero co uporządkowano), a na końcu
wiążemy relacje i ludzi — te moduły wiążą po nazwie, więc muszą widzieć nazwy
ostateczne i karty już scalone.
"""

import argparse
import contextlib
import importlib
import json
import sqlite3
import sys
from pathlib import Path

KOLEJNOSC = (
    ("esad_i_wydzialy", "komórki nieistniejące i sklejone adresy"),
    ("pola_tekstowe", "zapis nazw, adresów, telefonów i rachunków"),
    ("teryt_i_dublety", "tożsamość terytorialna i scalenie dubletów"),
    ("dublety_adresowe", "karty rozdzielone zapisem adresu"),
    ("odwolawczosc", "droga odwoławcza i nadrzędność"),
    ("katalog_i_wlodarze", "etykiety katalogu i organy wykonawcze gmin"),
    ("kierownictwo_sadow", "kierownictwo sądów"),
    ("pochodzenie", "odpad po pobraniu i znaki obcego wydawcy"),
    ("higiena_pol", "zapis adresów, poczty, witryn i telefonów"),
    ("porzadek_osob", "odpad parsera i dublety w wykazie osób"),
    ("wielokrotny_katalog", "przynależność jednostki do kilku gałęzi"),
    ("hierarchia_i_teryt", "zwierzchnictwo sądów i tożsamość terytorialna"),
    # Organ prowadzący wiąże po terytorium, więc musi widzieć gminę i powiat
    # ustalone przez `teryt_i_dublety` i `hierarchia_i_teryt`.
    ("organ_prowadzacy", "organ prowadzący jednostek gminnych i powiatowych"),
    ("identyfikatory", "NIP i REGON z wykazu podmiotów publicznych"),
    # Ścieżki odwoławcze idą na końcu: czytają TERYT, powiązania instancyjne
    # i nazwy organów, czyli wynik wszystkich wcześniejszych modułów.
    ("sciezki_odwolawcze", "droga odwoławcza, organ właściwy i termin"),
    ("sciezki_zawody_prawnicze", "zaskarżenie czynności notariusza i komornika"),
    ("sciezki_ubezpieczenia_i_orzekanie", "ubezpieczenia, orzekanie o niepełnosprawności, drogi"),
    ("sciezki_sluzby_i_inspekcje", "służby, inspekcje i jednostki szczebla wojewódzkiego"),
    ("sciezki_pozostale_organy", "Wody Polskie, prokuratury, ARiMR, zakłady karne"),
    # Obszar kolegiów odtwarzamy z gotowych ścieżek, więc po nich.
    ("wlasciwosc_kolegiow", "obszar właściwości kolegiów odwoławczych"),
    ("wlasciwosc_nadrzednych", "obszar jednostek nadrzędnych z obszarów podległych"),
    # Taksonomia na końcu: przypisuje grupy rodzajom, które wcześniejsze moduły
    # mogły dołożyć albo przemianować.
    ("adres_z_nazwy", "adres wklejony w nazwę i schemat adresu witryny"),
    ("placowki_nierezydujace", "placówki akredytowane z siedzibą poza Polską"),
    ("organ_nie_urzad", "w ścieżce odwoławczej organ, nie urząd obsługujący"),
    ("taksonomia", "rozdzielenie gałęzi zbiorczej na grupy właściwe"),
    # Na końcu, bo czyta gotową taksonomię: słownik spraw dla asystenta
    # musi opisać rodzaje w brzmieniu, w jakim zostały po wszystkich korektach.
    ("slownik_asystenta", "opis spraw i nazw potocznych przy każdym rodzaju"),
    # Na samym końcu: ujednolicenie wartości słownikowych i porządek schematu.
    # Obie korekty czytają stan po wszystkich pozostałych, więc muszą je widzieć
    # domknięte — inaczej sprzątałyby po sobie nawzajem.
    ("ujednolicenie_wartosci", "wartości słownikowe w jednym zapisie, sieroty katalogu"),
    ("jednostki_lokalne", "oddziały wiązane z kartą instytucji macierzystej"),
    ("wlasciwosc_wlasnego_obszaru", "obszar własny jednostek gminnych i powiatowych"),
    ("porzadek_schematu", "indeksy pod trasy i kolumna świeżości karty"),
)


def nanies(sciezka_bazy, tylko=()):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    baza = sqlite3.connect(sciezka_bazy)
    dziennik = {}
    zastrzezenia = {}
    for nazwa, opis in KOLEJNOSC:
        if tylko and nazwa not in tylko:
            continue
        modul = importlib.import_module(nazwa)
        liczby = modul.zastosuj(baza)
        baza.commit()
        uwagi = modul.sprawdz(baza)
        dziennik[nazwa] = {"opis": opis, "liczby": liczby}
        if uwagi:
            zastrzezenia[nazwa] = uwagi
        print("%-22s %s" % (nazwa, json.dumps(liczby, ensure_ascii=False)), flush=True)
        for uwaga in uwagi:
            print("%-22s zastrzeżenie: %s" % ("", uwaga), flush=True)
    # Liczniki katalogu opisują stan sprzed korekt: scalenie dubletów i usunięcie
    # bytów nieistniejących zmienia liczebność rodzajów, a drzewo do klikania
    # czyta właśnie te liczby. Przeliczamy na końcu, po wszystkich modułach.
    # Jednostka bywa w dwóch gałęziach naraz, więc liczby biorą się z tablicy
    # przynależności; baza starszego pokolenia jej nie ma i liczy po kolumnie.
    try:
        baza.execute("SELECT 1 FROM karty_katalog LIMIT 1").fetchone()
        zrodlo = "SELECT COUNT(*) FROM karty_katalog WHERE karty_katalog.tree = %s"
    except sqlite3.DatabaseError:
        zrodlo = "SELECT COUNT(*) FROM karty WHERE karty.tree = %s"
    przed = baza.execute(
        "SELECT COUNT(*) FROM katalog k WHERE k.liczba <> (%s)" % (zrodlo % "k.tree")
    ).fetchone()[0]
    baza.execute(
        "UPDATE katalog SET liczba = (%s)" % (zrodlo % "katalog.tree")
    )
    dziennik["liczniki_katalogu"] = {"opis": "przeliczenie liczebności rodzajów", "liczby": {"poprawionych": przed}}
    print("%-22s %s" % ("liczniki_katalogu", json.dumps({"poprawionych": przed}, ensure_ascii=False)), flush=True)
    # Zastrzeżenia modułów zapisujemy w samej bazie. Dotąd kończyły w wydruku
    # i w pliku dziennika, do którego bramka nie sięga — moduł zgłaszający
    # wątpliwość nie różnił się niczym od modułu czystego.
    with contextlib.suppress(sqlite3.DatabaseError):
        baza.execute(
            "INSERT OR REPLACE INTO metryka(klucz, wartosc) VALUES (?, ?)",
            ("korekty_zastrzezenia", str(sum(len(u) for u in zastrzezenia.values()))),
        )
        baza.execute(
            "INSERT OR REPLACE INTO metryka(klucz, wartosc) VALUES (?, ?)",
            ("korekty_moduly_z_uwagami", ",".join(sorted(zastrzezenia))),
        )
    baza.commit()
    baza.close()
    return dziennik, zastrzezenia


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baza", required=True)
    parser.add_argument("--tylko", default="", help="wykaz modułów po przecinku")
    parser.add_argument("--dziennik", default="")
    argumenty = parser.parse_args()
    tylko = tuple(x for x in argumenty.tylko.split(",") if x)
    dziennik, zastrzezenia = nanies(argumenty.baza, tylko)
    if argumenty.dziennik:
        with open(argumenty.dziennik, "w", encoding="utf-8") as plik:
            json.dump(
                {"korekty": dziennik, "zastrzezenia": zastrzezenia}, plik, ensure_ascii=False, indent=1
            )
    print("korekt nałożonych: %d, modułów z zastrzeżeniami: %d" % (len(dziennik), len(zastrzezenia)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
