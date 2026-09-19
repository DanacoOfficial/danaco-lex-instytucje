"""Zastosowanie zestawu zmian w źródle prawdy (pkt 96, 97).

Zestaw zmian to plik JSONL, wiersz:
`{"id_zmiany","tabela","klucz","pole","przed","po","zrodlo_domena","dowod",...}`
(interfejs K4). `zastosuj_zestaw` nanosi zmiany na pliki źródła prawdy:

* pola karty (po identyfikatorze karty), pola komórek i osób (po własnym `id`),
  pola warstwy zastanej i jej dzieci mających `id` (po kluczu) — wszystkie widoczne
  po `zbuduj_baze`;
* pole spoza kolumn tabeli trafia do odrzuconych z powodem;
* bramka na wartość „przed" — nie nadpisuje, gdy stan już inny;
* zmiana związku karty z warstwą zastaną (`tabela_zastana`, `id_zastany`) przenosi
  też blok wiersza zastanego (`kod.zrodlo.przepiecie`), inaczej budowa ujednoliciłaby
  cudzy wiersz 8772 z tą kartą;
* zapis pliku gałęzi atomowy (plik tymczasowy + `os.replace`);
* w repozytorium git źródła powstaje zatwierdzenie (co, kto, kiedy, powód),
  a funkcja zwraca jego skrót; poza repozytorium — skrót nadany lokalnie.

Weryfikacja pozycja po pozycji (pkt 97) należy do warstwy wołającej: odrzucone
pozycje wracają z powodem.
"""

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import time

from kod.zrodlo import kodek
from kod.zrodlo.przepiecie import POLA_WIAZANIA, przepnij
from kod.zrodlo.uklad import ZASTANA_BEZ_KARTY, ZASTANA_KORZENIE, ZASTANA_OSOBY
from kod.zrodlo.wczytaj import wczytaj_katalog_json

# Dzieci karty z własnym identyfikatorem wiersza (lokowane po `id`).
DZIECI_Z_ID = ("komorki", "osoby", "sciezki_odwolawcze")
# Tabele warstwy zastanej lokowane po `id` (korzenie i dzieci, które mają `id`).
ZASTANA_Z_ID = tuple(ZASTANA_KORZENIE) + (
    "wydzialy", ZASTANA_OSOBY, "wlasciwosc_miejscowa", "urzedy_wlasciwosc_miejscowa",
)

_KATALOG_KODU = os.path.dirname(os.path.abspath(__file__))
_SCIEZKA_SCHEMATU = os.path.join(
    os.path.dirname(os.path.dirname(_KATALOG_KODU)), "produkcja", "usluga", "schemat.sql"
)


def _rowne(a, b):
    """Porównanie wartości „przed" ze stanem: puste i brak traktujemy jednakowo."""
    return (a if a is not None else "") == (b if b is not None else "")


def _kolumny_tabel():
    """Zbiory kolumn każdej tabeli — z jedynego pliku DDL (schemat.sql)."""
    baza = sqlite3.connect(":memory:")
    with open(_SCIEZKA_SCHEMATU, encoding="utf-8") as plik:
        baza.executescript(plik.read())
    wynik = {}
    for (nazwa,) in baza.execute(
        "SELECT name FROM sqlite_master WHERE type IN ('table') AND name NOT LIKE 'sqlite_%'"
    ):
        wynik[nazwa] = {w[1] for w in baza.execute("PRAGMA table_info('%s')" % nazwa)}
    baza.close()
    return wynik


def _czytaj_plik_galezi(sciezka):
    """Wczytuje wiersze pliku gałęzi jako listę obiektów (obiekty i odesłania)."""
    wiersze: list = []
    if not os.path.exists(sciezka):
        return wiersze
    with open(sciezka, encoding="utf-8") as strumien:
        for linia_surowy in strumien:
            linia = linia_surowy.strip()
            if linia:
                wiersze.append(kodek.wczytaj_wiersz(linia))
    return wiersze


def _zapisz_atomowo(sciezka, obiekty):
    """Zapisuje listę obiektów do pliku JSONL atomowo (plik tymczasowy + replace)."""
    katalog = os.path.dirname(sciezka)
    tymczasowy = os.path.join(katalog, "." + os.path.basename(sciezka) + ".tmp")
    with open(tymczasowy, "w", encoding="utf-8") as strumien:
        for obiekt in obiekty:
            strumien.write(kodek.zapisz(obiekt) + "\n")
        strumien.flush()
        os.fsync(strumien.fileno())
    os.replace(tymczasowy, sciezka)


def _lokuj(obiekt, tabela, klucz):
    """Zwraca słownik wiersza w obiekcie karty dla (tabela, klucz) albo None."""
    if tabela == "karty":
        return obiekt["karta"] if _klucz_rowny(obiekt["karta"].get("id"), klucz) else None
    if tabela in DZIECI_Z_ID:
        for wiersz in obiekt.get(tabela, []):
            if _klucz_rowny(wiersz.get("id"), klucz):
                return wiersz
        return None
    blok = obiekt.get("zastana")
    if not blok:
        return None
    if tabela in ZASTANA_KORZENIE:
        if blok.get("tabela") == tabela and _klucz_rowny(blok["wiersz"].get("id"), klucz):
            return blok["wiersz"]
        return None
    lista = blok.get(ZASTANA_OSOBY if tabela == ZASTANA_OSOBY else tabela, [])
    for wiersz in lista:
        if _klucz_rowny(wiersz.get("id"), klucz):
            return wiersz
    return None


def _lokuj_bez_karty(linie, tabela, klucz):
    """Zwraca słownik wiersza w liniach `zastana_bez_karty` albo None."""
    for linia in linie:
        if linia.get("tabela") == tabela and _klucz_rowny(linia["wiersz"].get("id"), klucz):
            return linia["wiersz"]
    return None


def _klucz_rowny(a, b):
    return a == b or (a is not None and b is not None and str(a) == str(b))


def zastosuj_zestaw(korzen, sciezka_zestawu, zatwierdzajacy, powod, w_git=True):
    """Nanosi zestaw zmian na źródło prawdy. Zwraca (rewizja, raport).

    ``w_git=False`` — kopia robocza kandydata: bez zatwierdzenia, bo kopia leży
    w drzewie cudzego repozytorium, a zapis trafiłby do niego.
    """
    zmiany = []
    with open(sciezka_zestawu, encoding="utf-8") as plik:
        for wiersz_surowy in plik:
            wiersz = wiersz_surowy.strip()
            if wiersz:
                zmiany.append(json.loads(wiersz))

    kolumny = _kolumny_tabel()
    dane = wczytaj_katalog_json(korzen)
    sciezki_galezi = [g["sciezka"] for g in dane["galezie"]]
    plik_bez_karty = os.path.join(korzen, "_tabele", ZASTANA_BEZ_KARTY + ".jsonl")

    # Wczytujemy pliki gałęzi na żądanie; zapisujemy tylko dotknięte.
    zawartosc = {}   # sciezka -> lista obiektów
    dotkniete = set()

    def galaz(sciezka):
        if sciezka not in zawartosc:
            zawartosc[sciezka] = _czytaj_plik_galezi(os.path.join(korzen, sciezka, "instytucje.jsonl"))
        return zawartosc[sciezka]

    linie_bez_karty = None

    def bez_karty():
        nonlocal linie_bez_karty
        if linie_bez_karty is None:
            linie_bez_karty = _czytaj_plik_galezi(plik_bez_karty)
        return linie_bez_karty

    naniesione, odrzucone, przepiecia = [], [], []
    dotkniete_bez_karty = False

    for zmiana in zmiany:
        tabela = zmiana.get("tabela")
        pole = zmiana.get("pole")
        klucz = zmiana.get("klucz")
        if tabela not in kolumny:
            odrzucone.append({**zmiana, "powod": "nieznana tabela"})
            continue
        if pole not in kolumny[tabela]:
            odrzucone.append({**zmiana, "powod": "pole spoza kolumn tabeli"})
            continue
        if tabela == "karty" and pole in POLA_WIAZANIA:
            przepiecia.append(zmiana)
            continue
        obslugiwana = tabela == "karty" or tabela in DZIECI_Z_ID or tabela in ZASTANA_Z_ID
        if not obslugiwana:
            odrzucone.append({**zmiana, "powod": "tabela bez lokatora wiersza (brak id)"})
            continue

        wiersz, gdzie = _znajdz_wiersz(galaz, sciezki_galezi, bez_karty, tabela, klucz)
        if wiersz is None:
            odrzucone.append({**zmiana, "powod": "nie znaleziono wiersza o tym kluczu"})
            continue
        biezace = wiersz.get(pole)
        if not _rowne(biezace, zmiana.get("przed")):
            odrzucone.append({**zmiana, "powod": "stan inny niz wartosc przed", "stan": biezace})
            continue
        wiersz[pole] = zmiana.get("po")
        naniesione.append(zmiana)
        rodzaj, adres = gdzie
        if rodzaj == "bez_karty":
            dotkniete_bez_karty = True
        else:
            dotkniete.add(adres)

    if przepiecia:
        def znajdz_karte(klucz):
            for sciezka in sciezki_galezi:
                for obiekt in galaz(sciezka):
                    if "karta" in obiekt and _klucz_rowny(obiekt["karta"].get("id"), klucz):
                        return obiekt, sciezka
            return None, None

        bez_karty()
        n_przep, o_przep, sciezki_przep, bez_karty_przep = przepnij(
            przepiecia, znajdz_karte, linie_bez_karty)
        naniesione += n_przep
        odrzucone += o_przep
        dotkniete |= sciezki_przep
        dotkniete_bez_karty = dotkniete_bez_karty or bez_karty_przep

    rewizja = _nowa_rewizja(naniesione, zatwierdzajacy)
    if naniesione:
        for sciezka in dotkniete:
            _zapisz_atomowo(os.path.join(korzen, sciezka, "instytucje.jsonl"), zawartosc[sciezka])
        if dotkniete_bez_karty:
            _zapisz_atomowo(plik_bez_karty, linie_bez_karty)
        _zapisz_rewizje(korzen, rewizja, zatwierdzajacy, powod, naniesione)
        skrot = _zatwierdz_w_git(korzen, rewizja, zatwierdzajacy, powod, naniesione) if w_git else None
        if skrot:
            rewizja = skrot
    raport = {"rewizja": rewizja, "naniesione": len(naniesione), "odrzucone": odrzucone}
    return rewizja, raport


def _znajdz_wiersz(galaz, sciezki_galezi, bez_karty, tabela, klucz):
    """Szuka wiersza we wszystkich gałęziach, potem w pliku bez karty.

    Zwraca (wiersz, ("galaz", sciezka)) albo (wiersz, ("bez_karty", None)),
    a gdy nie znaleziono — (None, None).
    """
    for sciezka in sciezki_galezi:
        for obiekt in galaz(sciezka):
            if "karta" not in obiekt:
                continue
            wiersz = _lokuj(obiekt, tabela, klucz)
            if wiersz is not None:
                return wiersz, ("galaz", sciezka)
    if tabela in ZASTANA_Z_ID:
        wiersz = _lokuj_bez_karty(bez_karty(), tabela, klucz)
        if wiersz is not None:
            return wiersz, ("bez_karty", None)
    return None, None


def _nowa_rewizja(zmiany, zatwierdzajacy):
    znacznik = "%s|%s|%s" % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                             zatwierdzajacy, len(zmiany))
    return "r" + hashlib.sha256(znacznik.encode("utf-8")).hexdigest()[:12]


def _zapisz_rewizje(korzen, rewizja, zatwierdzajacy, powod, naniesione):
    wpis = {
        "rewizja": rewizja,
        "kiedy": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "zatwierdzajacy": zatwierdzajacy,
        "powod": powod,
        "zmiany": naniesione,
    }
    sciezka = os.path.join(korzen, "rewizje.jsonl")
    with open(sciezka, "a", encoding="utf-8") as plik:
        plik.write(kodek.zapisz(wpis) + "\n")


def _czy_repozytorium(korzen):
    try:
        wynik = subprocess.run(
            ["git", "-C", korzen, "rev-parse", "--is-inside-work-tree"],
            capture_output=True, text=True, check=False,
        )
        return wynik.returncode == 0 and wynik.stdout.strip() == "true"
    except FileNotFoundError:
        return False


def _zatwierdz_w_git(korzen, rewizja, zatwierdzajacy, powod, naniesione):
    """Zatwierdza zmiany w repozytorium danych i zwraca skrót rewizji (pkt 96)."""
    if not _czy_repozytorium(korzen):
        return None
    opis = "Zestaw zmian %s: %s\n\nKto: %s\nKiedy: %s\nPowód: %s\nZmian: %d\n" % (
        rewizja, powod, zatwierdzajacy,
        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), powod, len(naniesione),
    )
    subprocess.run(["git", "-C", korzen, "add", "-A"], check=True, capture_output=True)
    subprocess.run(["git", "-C", korzen, "commit", "-m", opis], check=True, capture_output=True)
    wynik = subprocess.run(
        ["git", "-C", korzen, "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True, check=True,
    )
    return wynik.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description="Zastosowanie zestawu zmian w źródle prawdy")
    parser.add_argument("--korzen", required=True)
    parser.add_argument("--zestaw", required=True)
    parser.add_argument("--zatwierdzajacy", required=True)
    parser.add_argument("--powod", required=True)
    argumenty = parser.parse_args()
    rewizja, raport = zastosuj_zestaw(
        argumenty.korzen, argumenty.zestaw, argumenty.zatwierdzajacy, argumenty.powod
    )
    print(json.dumps({**raport, "rewizja": rewizja}, ensure_ascii=False))


if __name__ == "__main__":
    main()
