#!/usr/bin/env python3
"""Kontrola bazy po scaleniu — ile przybyło, co nadal puste, co wygląda na błędne.

Raport ze scalenia mówi, ile wierszy naniesiono. To za mało, żeby ocenić bazę: liczba poprawek
nie mówi nic o tym, czy nadal brakuje e-maili w połowie inspektoratów. Ten skrypt porównuje stan
przed i po pole po polu, w podziale na rodzaje instytucji, i osobno liczy wartości, które mają
złą postać — niepoprawną sumę kontrolną NIP-u czy REGON-u, kod pocztowy nie w postaci NN-NNN,
adres bez małpy, domenę z polskim znakiem.

Wyjście: JSON na standardowe wyjście + `KONTROLA-BAZY.md` obok bazy, jeśli podano --raport.
"""
import argparse
import csv
import json
import os
import re
from collections import Counter, defaultdict

csv.field_size_limit(10 ** 7)

POLA = ["ulica", "nr_domu", "kod_pocztowy", "miejscowosc", "wojewodztwo", "powiat", "gmina",
        "teryt_siedziby", "telefon", "faks", "email", "www", "nip", "regon", "epuap", "ade"]

WAGI_NIP = (6, 5, 7, 2, 3, 4, 5, 6, 7)
WAGI_REGON9 = (8, 9, 2, 3, 4, 5, 6, 7)
WAGI_REGON14 = (2, 4, 8, 5, 0, 9, 7, 3, 6, 1, 2, 4, 8)
RE_KOD = re.compile(r"^\d{2}-\d{3}$")
RE_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def suma_kontrolna(cyfry, wagi, reszta_10_to_zero):
    """NIP i REGON liczą sumę tak samo, ale **inaczej traktują resztę 10**.

    W NIP-ie reszta 10 oznacza numer, który nigdy nie został nadany — taki numer jest błędny.
    W REGON-ie reszta 10 daje cyfrę kontrolną **0** i numer jest poprawny; stosowanie tu reguły
    NIP-u odrzuca co jedenasty prawidłowy REGON (u nas 881 sztuk, m.in. Sądu Okręgowego w Gdańsku).
    """
    if len(cyfry) != len(wagi) + 1 or not cyfry.isdigit():
        return False
    reszta = sum(int(c) * w for c, w in zip(cyfry, wagi)) % 11
    if reszta == 10:
        return reszta_10_to_zero and int(cyfry[-1]) == 0
    return reszta == int(cyfry[-1])


def nip_poprawny(v):
    return suma_kontrolna(re.sub(r"\D", "", v or ""), WAGI_NIP, reszta_10_to_zero=False)


def regon_poprawny(v):
    cyfry = re.sub(r"\D", "", v or "")
    if len(cyfry) == 9:
        return suma_kontrolna(cyfry, WAGI_REGON9, reszta_10_to_zero=True)
    if len(cyfry) == 14:
        return (suma_kontrolna(cyfry[:9], WAGI_REGON9, reszta_10_to_zero=True)
                and suma_kontrolna(cyfry, WAGI_REGON14, reszta_10_to_zero=True))
    return False


def www_wada(v):
    """Zwraca nazwę wady adresu albo None.

    Rozróżniamy wadę adresu od wady ścieżki: polski znak **w domenie** to adres, którego DNS nie
    rozwiąże, ale polski znak **w ścieżce** (jak w `…kas.gov.pl/pierwszy-wielkopolski-urząd-…`)
    przeglądarka zakoduje sama i strona się otworzy. Mieszanie jednego z drugim zawyżałoby liczbę
    błędów o kilkanaście adresów KAS, które działają.
    """
    if not v or not v.strip():
        return None
    v = v.strip()
    reszta = re.sub(r"^https?://", "", v, count=1)
    # Drugi protokół doklejony do pierwszego bywa przekręcony na wszystkie strony: „ttps://",
    # „htpps://", „htps//:", „http:/", „www://". Łapiemy każdy początek złożony z liter h/t/p/s
    # (albo „www") zakończony dwukropkiem lub ukośnikiem.
    if re.match(r"^\s*(?:[htps]{2,6}|www)\s*[:/]", reszta, re.I) or reszta.startswith("/"):
        return "sklejony-protokol"
    gospodarz = reszta.split("/")[0].split("?")[0].rstrip(".")
    if not gospodarz or " " in gospodarz:
        return "to-nie-jest-adres"
    if any(z in gospodarz for z in "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ"):
        return "polski-znak-w-domenie"
    if "." not in gospodarz:
        return "domena-bez-kropki"
    koncowka = gospodarz.rsplit(".", 1)[-1].lower()
    if len(koncowka) < 2 or koncowka in ("gov", "ue", "p", "pl2", "com2"):
        return "ucieta-lub-bledna-koncowka"
    if v.rstrip().endswith("."):
        return "kropka-na-koncu"
    return None


def www_podejrzany(v):
    return www_wada(v) is not None


BLEDNE = {"nip": lambda v: bool(v) and not nip_poprawny(v),
          "regon": lambda v: bool(v) and not regon_poprawny(v),
          "kod_pocztowy": lambda v: bool(v) and not RE_KOD.match(v.strip()),
          "email": lambda v: bool(v) and not RE_EMAIL.match(v.strip()),
          "www": www_podejrzany}


def wczytaj(katalog):
    rekordy = []
    for plik in ("jednostki.tsv", "urzedy.tsv"):
        sciezka = os.path.join(katalog, plik)
        if not os.path.exists(sciezka):
            continue
        with open(sciezka, encoding="utf-8", newline="") as f:
            for w in csv.DictReader(f, delimiter="\t"):
                w["_plik"] = plik.replace(".tsv", "")
                rekordy.append(w)
    return rekordy


def bez_kanalu(rekordy):
    """Liczy wg rodzaju instytucje, do których nie ma jak napisać.

    Kanałem jest e-mail, skrytka ePUAP albo adres do e-Doręczeń — własny albo jednostki
    nadrzędnej, bo komórka organizacyjna własnego mieć nie może. Sam brak e-maila nie jest
    luką: ośrodek pomocy społecznej bez e-maila, ale z adresem ADE, jest osiągalny drogą,
    która dla podmiotu publicznego wiąże mocniej niż poczta zwykła.
    """
    po_id = {(w["_plik"], str(w.get("id"))): w for w in rekordy}
    wlasny = {k: bool((w.get("email") or "").strip() or (w.get("epuap") or "").strip()
                      or (w.get("ade") or "").strip()) for k, w in po_id.items()}
    skrytka = {k: bool((w.get("epuap") or "").strip() or (w.get("ade") or "").strip())
               for k, w in po_id.items()}
    brak = Counter()
    for w in rekordy:
        klucz = (w["_plik"], str(w.get("id")))
        if wlasny[klucz]:
            continue
        nadrzedna = (w.get("jednostka_nadrzedna_id") or "").strip()
        przez_rodzica = any(skrytka.get((plik, nadrzedna), False)
                            for plik in ("urzedy", "jednostki")) if nadrzedna else False
        if not przez_rodzica:
            brak[w.get("rodzaj") or "(bez rodzaju)"] += 1
    return brak


def policz(rekordy):
    wypelnione = defaultdict(Counter)
    bledne = defaultdict(Counter)
    ile = Counter()
    for w in rekordy:
        rodzaj = w.get("rodzaj") or "(bez rodzaju)"
        ile[rodzaj] += 1
        for pole in POLA:
            wartosc = (w.get(pole) or "").strip()
            if wartosc:
                wypelnione[rodzaj][pole] += 1
            if pole in BLEDNE and BLEDNE[pole](wartosc):
                bledne[rodzaj][pole] += 1
    return ile, wypelnione, bledne


def main():
    p = argparse.ArgumentParser(description="Porównuje bazę przed i po scaleniu, pole po polu.")
    p.add_argument("--przed", required=True)
    p.add_argument("--po", required=True)
    p.add_argument("--raport", default=None, help="ścieżka pliku KONTROLA-BAZY.md")
    a = p.parse_args()

    ile_p, wyp_p, bl_p = policz(wczytaj(a.przed))
    po = wczytaj(a.po)
    ile_o, wyp_o, bl_o = policz(po)
    brak_kanalu = bez_kanalu(po)

    razem_p = Counter()
    razem_o = Counter()
    bledy_p = Counter()
    bledy_o = Counter()
    for rodzaj in set(ile_p) | set(ile_o):
        for pole in POLA:
            razem_p[pole] += wyp_p[rodzaj][pole]
            razem_o[pole] += wyp_o[rodzaj][pole]
            bledy_p[pole] += bl_p[rodzaj][pole]
            bledy_o[pole] += bl_o[rodzaj][pole]

    wynik = {
        "rekordow_przed": sum(ile_p.values()), "rekordow_po": sum(ile_o.values()),
        "rodzajow_przed": len(ile_p), "rodzajow_po": len(ile_o),
        "pola": {pole: {"przed": razem_p[pole], "po": razem_o[pole],
                        "przyrost": razem_o[pole] - razem_p[pole],
                        "blednych_przed": bledy_p[pole], "blednych_po": bledy_o[pole]}
                 for pole in POLA},
        "rodzaje_o_najgorszym_pokryciu_po": sorted(
            ({"rodzaj": r, "rekordow": ile_o[r],
              "bez_emaila": ile_o[r] - wyp_o[r]["email"],
              "bez_telefonu": ile_o[r] - wyp_o[r]["telefon"],
              "bez_teryt": ile_o[r] - wyp_o[r]["teryt_siedziby"],
              "bez_kanalu": brak_kanalu[r]}
             for r in ile_o if ile_o[r] >= 10),
            key=lambda x: -(x["bez_kanalu"] * 10 + x["bez_telefonu"]))[:15],
        "bez_kanalu_razem": sum(brak_kanalu.values()),
    }
    print(json.dumps(wynik, ensure_ascii=False, indent=2))

    def l(n):
        """Liczba z odstępem nierozdzielającym co trzy cyfry — tak się je u nas zapisuje."""
        return f"{n:,}".replace(",", " ")

    if a.raport:
        with open(a.raport, "w", encoding="utf-8") as f:
            f.write("---\nname: KONTROLA-BAZY-INSTYTUCJI\n"
                    "description: Pokrycie pól bazy instytucji przed i po weryfikacji dziewięciu sekcji\n"
                    "product: Danaco — baza instytucji\nversion: 1.0.0\ndate: 15.09.2026\n"
                    "mark: kontrola wyliczona skryptem — nie przepisywać ręcznie\n---\n\n")
            f.write(f"# Kontrola bazy instytucji\n\nRekordów: **{l(wynik['rekordow_przed'])} → "
                    f"{l(wynik['rekordow_po'])}** w {wynik['rodzajow_po']} rodzajach.\n\n")
            f.write("## Pokrycie pól\n\n| pole | przed | po | przyrost | błędnych po |\n|---|---:|---:|---:|---:|\n")
            for pole, d in wynik["pola"].items():
                f.write(f"| {pole} | {l(d['przed'])} | {l(d['po'])} | "
                        f"{'+' if d['przyrost'] >= 0 else '−'}{l(abs(d['przyrost']))} | "
                        f"{l(d['blednych_po'])} |\n")
            f.write("\n## Rodzaje o najgorszym pokryciu po weryfikacji\n\n"
                    "| rodzaj | rekordów | bez kanału | bez e-maila | bez telefonu | bez TERYT |\n"
                    "|---|---:|---:|---:|---:|---:|\n")
            for r in wynik["rodzaje_o_najgorszym_pokryciu_po"]:
                f.write(f"| {r['rodzaj']} | {l(r['rekordow'])} | {l(r['bez_kanalu'])} | "
                        f"{l(r['bez_emaila'])} | {l(r['bez_telefonu'])} | {l(r['bez_teryt'])} |\n")
            f.write("\nDanaco Core CRS v1.1.0 / © Danaco Holding Group\n")


if __name__ == "__main__":
    main()
