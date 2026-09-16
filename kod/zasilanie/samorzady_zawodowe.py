"""Wczytanie kart samorządów zawodowych medycznych i technicznych do bazy scalonej.

Zbiór obejmuje izby okręgowe sześciu samorządów zawodowych o własnym
sądownictwie dyscyplinarnym i własnym rejestrze: lekarskiego, pielęgniarek
i położnych, aptekarskiego, lekarsko-weterynaryjnego, architektów oraz
inżynierów budownictwa. Izby naczelne i krajowe są już w bazie jako urzędy
centralne — moduł ich nie dopisuje, tylko wiąże z nimi izby okręgowe polem
`jednostka_nadrzedna_id`.

Tożsamością karty jest REGON, a gdy go brak — znormalizowana nazwa. Powtórne
uruchomienie odświeża pola karty zamiast dopisywać drugą.

    python3 samorzady_zawodowe.py --baza wytwor/scalona/instytucje.db \
        --zbior robocza/zrodla/2026-09-17-rozbudowa/samorzady_zawodowe.jsonl
"""

import argparse
import json
import os
import sqlite3
import sys

KATALOG = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KATALOG)
sys.path.insert(0, os.path.join(os.path.dirname(KATALOG), "szukaj"))

import wspolne  # noqa: E402
from normalizacja import bez_znakow  # noqa: E402

TABELA_ZASTANA = "samorzady_zawodowe"
KATEGORIA = "samorzady_zawodowe"
SZCZEBEL = "terenowy"

# Gałęzie katalogu zakładane przez moduł. Kolejność idzie dalej od ostatniej
# gałęzi spoza drzewa katalogowego, żeby nie przestawiać istniejącego wykazu.
GALEZIE = {
    "Okręgowe izby lekarskie": ("poza_izby_lekarskie", 155),
    "Okręgowe izby pielęgniarek i położnych": ("poza_izby_pielegniarek_i_poloznych", 156),
    "Okręgowe izby aptekarskie": ("poza_izby_aptekarskie", 157),
    "Okręgowe izby lekarsko-weterynaryjne": ("poza_izby_lekarsko_weterynaryjne", 158),
    "Okręgowe izby architektów": ("poza_izby_architektow", 159),
    "Okręgowe izby inżynierów budownictwa": ("poza_izby_inzynierow_budownictwa", 160),
}

POLA_KARTY = (
    "nazwa", "ulica", "kod_pocztowy", "miejscowosc", "wojewodztwo", "powiat",
    "gmina", "teryt_siedziby", "telefon", "email", "www", "epuap",
    "edoreczenia", "nip", "regon", "grupa", "rodzaj",
)


def _tekst_karty(karta):
    """Treść do indeksu pełnotekstowego — to, co karta pokazuje czytelnikowi."""
    czlony = [karta["nazwa"], karta["ulica"],
              " ".join(x for x in (karta["kod_pocztowy"], karta["miejscowosc"]) if x)]
    for etykieta, pole in (("tel:", "telefon"), ("email:", "email"),
                           ("www:", "www")):
        if karta.get(pole):
            czlony.append("%s %s" % (etykieta, karta[pole]))
    if karta.get("obszar"):
        czlony.append("obszar właściwości: %s" % karta["obszar"])
    return " ".join(c for c in czlony if c)


def _nadrzedne(baza):
    """Numery kart izb naczelnych i krajowych, po znormalizowanej nazwie."""
    wiersze = baza.execute(
        "SELECT id, nazwa FROM karty WHERE nazwa LIKE '%Izba%'").fetchall()
    return {bez_znakow(nazwa): numer for numer, nazwa in wiersze}


def _istniejaca(baza, karta):
    """Numer karty wczytanej wcześniej — po identyfikatorze zastanym albo nazwie.

    Nie korzystamy tu ze wspólnej reguły tożsamości `wspolne.juz_jest`: REGON
    okręgowej izby architektów ma czternaście cyfr i zaczyna się od
    dziewięciocyfrowego REGON-u Izby Architektów RP, więc porównanie po dziewięciu
    pierwszych cyfrach uznałoby każdą z szesnastu izb okręgowych za izbę krajową,
    która jest już w bazie.
    """
    klucz = karta.get("regon") or bez_znakow(karta["nazwa"])
    wiersz = baza.execute(
        "SELECT id FROM karty WHERE tabela_zastana = ? AND id_zastany = ?",
        (TABELA_ZASTANA, klucz)).fetchone()
    if wiersz:
        return wiersz[0], klucz
    wiersz = baza.execute(
        "SELECT id FROM karty WHERE nazwa_norm = ? AND miejscowosc_norm = ?",
        (bez_znakow(karta["nazwa"]), bez_znakow(karta["miejscowosc"]))).fetchone()
    return (wiersz[0] if wiersz else None), klucz


def _zaloz_galezie(baza, rodzaje):
    """Dopisuje gałęzie katalogu, o ile ich jeszcze nie ma."""
    nowe = 0
    for rodzaj in sorted(rodzaje):
        tree, kolejnosc = GALEZIE[rodzaj]
        if baza.execute("SELECT 1 FROM katalog WHERE tree = ?", (tree,)).fetchone():
            continue
        baza.execute(
            "INSERT INTO katalog (tree, grupa, podgrupa, rodzaj, kolejnosc, liczba, zrodlo)"
            " VALUES (?, 'Instytucje spoza drzewa katalogowego', '', ?, ?, 0,"
            " 'wykazy izb naczelnych i krajowych')",
            (tree, rodzaj, kolejnosc))
        nowe += 1
    return nowe


def wczytaj(baza, sciezka_jsonl):
    """Dopisuje albo odświeża karty izb okręgowych; zwraca liczby do raportu."""
    karty = [wspolne.uporzadkuj(k) for k in wspolne.wczytaj_jsonl(sciezka_jsonl)]
    nieznane = {k["rodzaj"] for k in karty} - set(GALEZIE)
    if nieznane:
        raise ValueError("rodzaj spoza wykazu gałęzi: %s" % ", ".join(sorted(nieznane)))

    rodzaje = {k["rodzaj"] for k in karty}
    liczby = {"wczytanych": len(karty), "dopisanych": 0, "odswiezonych": 0,
              "galezi": _zaloz_galezie(baza, rodzaje), "bez_nadrzednej": 0}
    nadrzedne = _nadrzedne(baza)

    for karta in karty:
        tree = GALEZIE[karta["rodzaj"]][0]
        numer, klucz = _istniejaca(baza, karta)
        rodzic = nadrzedne.get(bez_znakow(karta.get("jednostka_nadrzedna", "")))
        if not rodzic:
            liczby["bez_nadrzednej"] += 1
        wartosci = {p: karta.get(p, "") for p in POLA_KARTY}
        wartosci.update({
            "tree": tree,
            "nazwa_glowna": karta["nazwa"],
            "nazwa_norm": bez_znakow(karta["nazwa"]),
            "miejscowosc_norm": bez_znakow(karta["miejscowosc"]),
            "rodzaj_zastany": tree,
            "kind": tree,
            "szczebel": SZCZEBEL,
            "kategoria": KATEGORIA,
            "uwagi": karta.get("obszar", ""),
            "jednostka_nadrzedna_id": rodzic,
            "tabela_zastana": TABELA_ZASTANA,
            "id_zastany": klucz,
            "zrodla": karta.get("zrodlo", ""),
            "tekst": _tekst_karty(karta),
        })
        if numer:
            baza.execute(
                "UPDATE karty SET %s WHERE id = ?"
                % ", ".join("%s = ?" % p for p in wartosci),
                list(wartosci.values()) + [numer])
            liczby["odswiezonych"] += 1
        else:
            baza.execute(
                "INSERT INTO karty (%s) VALUES (%s)"
                % (", ".join(wartosci), ", ".join("?" * len(wartosci))),
                list(wartosci.values()))
            numer = baza.execute("SELECT last_insert_rowid()").fetchone()[0]
            liczby["dopisanych"] += 1
        baza.execute(
            "INSERT OR REPLACE INTO karty_katalog (karta_id, tree, glowna)"
            " VALUES (?, ?, 1)", (numer, tree))

    wspolne.przelicz_liczniki(baza)
    baza.commit()
    return liczby


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baza", required=True)
    parser.add_argument("--zbior", required=True)
    args = parser.parse_args()
    baza = sqlite3.connect(args.baza)
    print(json.dumps(wczytaj(baza, args.zbior), ensure_ascii=False))
    baza.close()


if __name__ == "__main__":
    main()
