"""Uzupełnienie NIP-u i REGON-u z wykazu podmiotów publicznych.

Identyfikator jest jedynym pewnym kluczem: łączy kartę z innymi rejestrami,
pozwala orzec tożsamość dwóch podobnych jednostek i jest tym, czym pełnomocnik
oznacza stronę w piśmie. Bez niego dopasowanie idzie po nazwie, a nazwa bywa
zmieniana i powtarzana.

Stan przed korektą: NIP miało 9 356 kart na 27 158, REGON 10 843. Wykaz
podmiotów publicznych niesie oba dla ponad pięćdziesięciu tysięcy jednostek.

Dopasowanie prowadzimy po nazwie urzędowej **wraz z terytorium**, bo sama
nazwa nie wystarcza: „Urząd Gminy Bolesławiec" jest w powiecie bolesławieckim
i w wieruszowskim, a wpisanie jednemu identyfikatora drugiego byłoby wadą
gorszą od pustego pola — identyfikator fałszywy prowadzi do niewłaściwego
podmiotu i nikt tego nie zauważy.

Wpis dwuznaczny — kilka podmiotów wykazu na jeden klucz — zostaje pominięty.
"""

import csv
import io
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "szukaj"))
from normalizacja import bez_znakow

# Wykaz jest pobierany, nie trzymany w repozytorium — 40 MB materiału
# odtwarzalnego poleceniem z `kod/aktualizacja/zrodla.tsv`.
WYKAZ = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "robocza", "zrodla", "2026-09-17-kpp", "export_gov.csv")


def _cyfry(tekst):
    return "".join(znak for znak in (tekst or "") if znak.isdigit())


# Odwzorowanie rodzaju karty na typ podmiotu w wykazie. Tam, gdzie oba wykazy
# nazywają tę samą klasę jednostek, wolno wiązać po samym terytorium — nazwy
# różnią się formą („Urząd Gminy Gromadka" u nas, „URZĄD GMINY W GROMADCE"
# w wykazie), a gmina i powiat są w obu wykazach ustalone tak samo.
RODZAJ_NA_TYP = {
    "Urzędy gmin": "urzędy miast i gmin",
    "Urzędy miast na prawach powiatu": "urzędy miast i gmin",
    "Urzędy miast": "urzędy miast i gmin",
    "Ośrodki pomocy społecznej": "ośrodki pomocy społecznej",
    "Domy pomocy społecznej": "domy pomocy społecznej",
    "Placówki opiekuńczo-wychowawcze": "placówki opiekuńczo-wychowawcze",
    "Środowiskowe domy samopomocy": "ośrodki wsparcia",
    "Straże gminne i miejskie": "straże gminne i miejskie",
}


def _wykaz_po_terytorium(tekst):
    """Identyfikatory wedle (typ podmiotu, gmina, powiat).

    Klucz terytorialny jest pewny tam, gdzie w gminie działa jedna jednostka
    danego rodzaju — a tak jest z urzędem gminy, ośrodkiem pomocy społecznej
    i strażą miejską. Gdzie wykaz ma ich kilka, pomijamy klucz w całości.
    """
    wykaz: dict[tuple, tuple] = {}
    dwuznaczne: set[tuple] = set()
    for wiersz in csv.DictReader(io.StringIO(tekst), delimiter=";"):
        typ = (wiersz.get("Typ podmiotu") or "").strip()
        if typ not in set(RODZAJ_NA_TYP.values()):
            continue
        nip = _cyfry(wiersz.get("NIP"))
        regon = _cyfry(wiersz.get("REGON"))
        if len(nip) != 10 and len(regon) < 9:
            continue
        klucz = (
            typ,
            bez_znakow(wiersz.get("Gmina siedziby") or "").strip(),
            bez_znakow(wiersz.get("Powiat siedziby") or "").strip(),
        )
        wartosc = (nip if len(nip) == 10 else "", regon)
        if klucz in wykaz and wykaz[klucz] != wartosc:
            dwuznaczne.add(klucz)
        wykaz.setdefault(klucz, wartosc)
    for klucz in dwuznaczne:
        wykaz.pop(klucz, None)
    return wykaz


def _wczytaj_wykaz(sciezka):
    """Zwraca dwa odwzorowania: po nazwie z gminą i po samej nazwie z miastem."""
    if not os.path.exists(sciezka):
        return None
    # Wykaz bywa zapisany z pojedynczymi bajtami spoza UTF-8; jeden zepsuty
    # znak w nazwie nie może przerwać odczytu pięćdziesięciu tysięcy wierszy.
    with open(sciezka, "rb") as plik:
        tekst = plik.read().decode("utf-8", errors="replace")
    po_gminie: dict[tuple, tuple] = {}
    po_miescie: dict[tuple, tuple] = {}
    dwuznaczne_gmina: set[tuple] = set()
    dwuznaczne_miasto: set[tuple] = set()
    for wiersz in csv.DictReader(io.StringIO(tekst), delimiter=";"):
        nip = _cyfry(wiersz.get("NIP"))
        regon = _cyfry(wiersz.get("REGON"))
        if len(nip) != 10 and len(regon) < 9:
            continue
        nazwa = bez_znakow(wiersz.get("Nazwa podmiotu") or "").strip()
        if not nazwa:
            continue
        wartosc = (nip if len(nip) == 10 else "", regon)
        klucz_gminy = (nazwa, bez_znakow(wiersz.get("Gmina siedziby") or "").strip())
        klucz_miasta = (nazwa, bez_znakow(wiersz.get("Miasto siedziby") or "").strip())
        for klucz, wykaz, dwuznaczne in (
            (klucz_gminy, po_gminie, dwuznaczne_gmina),
            (klucz_miasta, po_miescie, dwuznaczne_miasto),
        ):
            if klucz in wykaz and wykaz[klucz] != wartosc:
                dwuznaczne.add(klucz)
            wykaz.setdefault(klucz, wartosc)
    for klucz in dwuznaczne_gmina:
        po_gminie.pop(klucz, None)
    for klucz in dwuznaczne_miasto:
        po_miescie.pop(klucz, None)
    return po_gminie, po_miescie, _wykaz_po_terytorium(tekst)


def zastosuj(baza, sciezka_wykazu=WYKAZ):
    wczytane = _wczytaj_wykaz(sciezka_wykazu)
    if wczytane is None:
        return {"pominiety": 1, "powod": "brak wykazu podmiotów publicznych: %s" % sciezka_wykazu}
    po_gminie, po_miescie, po_terytorium = wczytane
    liczby = {"nip_uzupelniony": 0, "regon_uzupelniony": 0, "bez_odpowiednika": 0}

    # Obie strony muszą być normalizowane tą samą funkcją. `lower()` SQLite
    # nie składa polskich znaków, więc „Piława Górna" po stronie karty nie
    # pasowała do „pilawa gorna" po stronie wykazu i klucz terytorialny milczał.
    wiersze = baza.execute(
        "SELECT id, nazwa_norm, IFNULL(gmina,''), IFNULL(miejscowosc_norm,''),"
        "       IFNULL(TRIM(nip),''), IFNULL(TRIM(regon),''), rodzaj,"
        "       IFNULL(powiat,'')"
        "  FROM karty"
        " WHERE IFNULL(TRIM(nip),'') = '' OR IFNULL(TRIM(regon),'') = ''"
    ).fetchall()
    for (ident, nazwa, gmina_zapis, miejscowosc, nip_karty, regon_karty,
         rodzaj, powiat_zapis) in wiersze:
        gmina = bez_znakow(gmina_zapis).strip()
        powiat = bez_znakow(powiat_zapis).strip()
        typ = RODZAJ_NA_TYP.get(rodzaj or "")
        znalezione = (
            (po_terytorium.get((typ, gmina, powiat)) if typ else None)
            or po_gminie.get((nazwa, gmina))
            or po_miescie.get((nazwa, miejscowosc))
        )
        if not znalezione:
            liczby["bez_odpowiednika"] += 1
            continue
        nip, regon = znalezione
        zmiany, wartosci = [], []
        if nip and not nip_karty:
            zmiany.append("nip = ?")
            wartosci.append(nip)
            liczby["nip_uzupelniony"] += 1
        if regon and not regon_karty:
            zmiany.append("regon = ?")
            wartosci.append(regon)
            liczby["regon_uzupelniony"] += 1
        if zmiany:
            baza.execute(
                "UPDATE karty SET %s WHERE id = ?" % ", ".join(zmiany), (*wartosci, ident))
    return liczby


def sprawdz(baza):
    uwagi = []
    # NIP ma dziesięć cyfr i sumę kontrolną; wpis o innym kształcie nie jest
    # identyfikatorem, tylko śmieciem, który wygląda na identyfikator.
    zle = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE IFNULL(TRIM(nip),'') <> ''"
        " AND LENGTH(REPLACE(REPLACE(nip,'-',''),' ','')) <> 10").fetchone()[0]
    if zle:
        uwagi.append("NIP o niewłaściwej długości: %d" % zle)
    bez = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE IFNULL(TRIM(nip),'') = ''").fetchone()[0]
    uwagi.append("kart bez NIP-u: %d" % bez)
    return uwagi
