"""Dopasowanie adresów e-Doręczeń do kart bez ADE.

Dwa źródła. Wykaz podmiotów publicznych z bazy adresów elektronicznych jest
odświeżany codziennie i rozstrzyga; Katalog Podmiotów Publicznych jest
miesięczny, ale jako jedyny niesie NIP, więc domyka karty bez REGON.
"""
import csv
import json
import re
import sqlite3
import sys
from collections import defaultdict

csv.field_size_limit(10 ** 9)

WZORZEC_ADE = re.compile(r"^AE:PL-\d{5}-\d{5}-[A-Z]{5}-\d{2}$")
DIAKRYTYKI = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")
ZRODLO_BAE = ("wykaz podmiotów publicznych z bazy adresów elektronicznych, "
              "stan na 16 września 2026 r.")
ZRODLO_KPP = ("Katalog Podmiotów Publicznych, zestawienie miesięczne "
              "z 13 sierpnia 2026 r., portal otwartych danych")


def norm(tekst):
    """Reguła `nazwa_norm` z bazy, dodatkowo bez interpunkcji.

    Interpunkcja w nazwach urzędowych bywa niestała (`S.A.` wobec `SA`),
    a klucz nazwowy działa i tak dopiero łącznie z miejscowością.
    """
    tekst = (tekst or "").translate(DIAKRYTYKI).lower()
    return " ".join(re.findall(r"[a-z0-9]+", tekst))


def dodaj(indeksy, nazwa, miasto, nip, regon, ade, zrodlo):
    """Wkłada jeden odczytany adres do indeksów po NIP, REGON i nazwie."""
    if not WZORZEC_ADE.match(ade or ""):
        return False
    wpis = (ade, zrodlo)
    nip = re.sub(r"\D", "", nip or "")
    regon = re.sub(r"\D", "", regon or "")
    if len(nip) == 10:
        indeksy[0][nip].add(wpis)
    if len(regon) in (9, 14):
        indeksy[1][regon].add(wpis)
        # REGON jednostki lokalnej niesie w pierwszych dziewięciu cyfrach
        # numer macierzysty; osobny indeks rdzeni pozwala dosięgnąć karty
        # zapisanej krótkim numerem, ale tylko gdy rdzeń jest jednoznaczny.
        indeksy[2][regon[:9]].add(wpis)
    nazwa, miasto = norm(nazwa), norm(miasto)
    if nazwa and miasto:
        indeksy[3][(nazwa, miasto)].add(wpis)
    return True


def wczytaj_zrodla(sciezka_bae, sciezka_kpp):
    """Buduje indeksy; klucz o dwóch różnych adresach jest odrzucany.

    Jeden NIP potrafi obsługiwać gminę i jej urząd naraz — zgadywanie,
    który z adresów należy do karty, byłoby domysłem.
    """
    indeksy = [defaultdict(set) for _ in range(4)]
    licznik = defaultdict(int)
    with open(sciezka_bae, encoding="utf-8", newline="") as plik:
        for wiersz in csv.DictReader(plik, delimiter=";"):
            licznik["BAE wierszy"] += 1
            if dodaj(indeksy, wiersz["NAZWA_PODMIOTU"], wiersz["MIEJSCOWOSC"],
                     None, wiersz["REGON"], (wiersz["ADE"] or "").strip(),
                     ZRODLO_BAE):
                licznik["BAE adresów przyjętych"] += 1
    with open(sciezka_kpp, encoding="utf-8", errors="replace",
              newline="") as plik:
        for wiersz in csv.DictReader(plik, delimiter=";"):
            if wiersz.get("Status") != "ACTIVE":
                continue
            licznik["KPP wierszy czynnych"] += 1
            if dodaj(indeksy, wiersz["Nazwa podmiotu"],
                     wiersz["Miasto siedziby"], wiersz["NIP"], wiersz["REGON"],
                     (wiersz["Adres do e-doręczeń (ADE)"] or "").strip(),
                     ZRODLO_KPP):
                licznik["KPP adresów przyjętych"] += 1
    gotowe = []
    for indeks in indeksy:
        jednoznaczne = {}
        for klucz, wpisy in indeks.items():
            adresy = {ade for ade, _ in wpisy}
            if len(adresy) == 1:
                # Przy zgodnych adresach woli się świeższy wykaz BAE.
                jednoznaczne[klucz] = sorted(wpisy)[0]
        gotowe.append(jednoznaczne)
    return gotowe, licznik


def main(sciezka_bazy, sciezka_bae, sciezka_kpp, sciezka_wyjscia):
    (po_nip, po_regon, po_rdzeniu, po_nazwie), licznik = wczytaj_zrodla(
        sciezka_bae, sciezka_kpp)
    baza = sqlite3.connect("file:%s?mode=ro" % sciezka_bazy, uri=True)
    baza.row_factory = sqlite3.Row
    karty = baza.execute(
        "SELECT id, nazwa, miejscowosc, nip, regon FROM karty "
        "WHERE edoreczenia IS NULL OR edoreczenia = ''").fetchall()

    wynik = defaultdict(int)
    with open(sciezka_wyjscia, "w", encoding="utf-8") as wyjscie:
        for karta in karty:
            nip = re.sub(r"\D", "", karta["nip"] or "")
            regon = re.sub(r"\D", "", karta["regon"] or "")
            klucz = (norm(karta["nazwa"]), norm(karta["miejscowosc"]))
            proby = (
                (po_nip.get(nip) if len(nip) == 10 else None, "NIP"),
                (po_regon.get(regon) if regon else None, "REGON"),
                (po_rdzeniu.get(regon[:9]) if len(regon) == 9 else None,
                 "REGON"),
                (po_nazwie.get(klucz) if all(klucz) else None,
                 "nazwa+miejscowość"),
            )
            for trafienie, podstawa in proby:
                if not trafienie:
                    continue
                ade, zrodlo = trafienie
                wynik[podstawa] += 1
                wyjscie.write(json.dumps({
                    "karta_id": karta["id"],
                    "nazwa": karta["nazwa"],
                    "edoreczenia": ade,
                    "podstawa_dopasowania": podstawa,
                    "zrodlo": zrodlo,
                }, ensure_ascii=False) + "\n")
                break

    for opis, ile in licznik.items():
        print("%s: %d" % (opis, ile))
    print("indeksy: NIP %d, REGON %d, rdzeń REGON %d, nazwa+miejscowość %d"
          % (len(po_nip), len(po_regon), len(po_rdzeniu), len(po_nazwie)))
    print("kart bez ADE:", len(karty))
    for podstawa, ile in wynik.items():
        print("dopasowano po %s: %d" % (podstawa, ile))
    print("razem:", sum(wynik.values()))


if __name__ == "__main__":
    main(*sys.argv[1:5])
