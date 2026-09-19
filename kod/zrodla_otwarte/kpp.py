"""Katalog Podmiotów Publicznych (dane.gov.pl, zbiór 3520, COI, CC0) — pkt 103.

Źródło danych kontaktowych i biegu kwartalnego zamiast drzewa wi.lex.pl
(komercyjnego). Jeden plik CSV na miesiąc, ok. 87 tys. podmiotów z NIP, REGON,
adresem, telefonem, ePUAP i adresem do e-Doręczeń.

Automatyka zależna (WYMAGANIA-STALE 9): przy braku pobrania program sam pobiera
bieżący plik z API dane.gov.pl. Oryginał zapisujemy nietknięty w
`pobrania/_calosc/kpp/<data>/` z sumą kontrolną (pkt 89) — wyciągi według gałęzi
powstają z niego, dowód pozostaje sprawdzalny.
"""

import csv
import hashlib
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

# Ścisły format telefonu K4 (pkt 101): stacjonarny „+48 22 270 70 69" albo
# komórkowy/infolinia „+48 660 558 097". Numer ze źródła musi się w nim zmieścić
# bez dopisków (numer wewnętrzny, objaśnienie) — inaczej idzie do wykazu (R1).
_TELEFON_K4 = re.compile(r"^\+48 (?:\d{2} \d{3} \d{2} \d{2}|\d{3} \d{3} \d{3})$")

_TU = os.path.dirname(os.path.abspath(__file__))
_KOD = os.path.dirname(_TU)
for _p in (_TU, os.path.join(_KOD, "korekty"), os.path.join(_KOD, "zasilanie")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from pola_tekstowe import kanoniczny_telefon  # noqa: E402
from wspolne import ulica_bez_przedrostka  # noqa: E402

ZBIOR = 3520
API_ZASOBY = "https://api.dane.gov.pl/1.4/datasets/%d/resources?per_page=50" % ZBIOR
API_ZASOB = "https://api.dane.gov.pl/1.4/resources/%s"

# Nazwy kolumn CSV → pola karty. Bierzemy dane siedziby (nie adresu do korespondencji).
KOLUMNY = {
    "KPPID": "kpp_id",
    "Nazwa podmiotu": "nazwa",
    "Status": "status",
    "Typ podmiotu": "typ",
    "REGON": "regon",
    "NIP": "nip",
    "Województwo siedziby": "wojewodztwo",
    "Powiat siedziby": "powiat",
    "Gmina siedziby": "gmina",
    "Miasto siedziby": "miejscowosc",
    "Kod pocztowy siedziby": "kod_pocztowy",
    "Ulica siedziby": "ulica",
    "Numer budynku siedziby": "numer_budynku",
    "Numer lokalu siedziby": "numer_lokalu",
    "Strona www": "www",
    "Fax": "faks",
    "Telefon": "telefon",
    "Adresy elektroniczne (ESP)": "epuap",
    "Adres do e-doręczeń (ADE)": "edoreczenia",
}


def _pobierz_json(url):
    with urllib.request.urlopen(url, timeout=60) as odpowiedz:  # noqa: S310 (adres własny, https)
        return json.load(odpowiedz)


def najnowszy_zasob():
    """(data, url_pliku) najświeższego zasobu zbioru; plik zawsze `export_gov.csv`."""
    dane = _pobierz_json(API_ZASOBY)
    najlepszy = None
    for zasob in dane.get("data", []):
        atrybuty = zasob.get("attributes", {})
        data = atrybuty.get("data_date") or atrybuty.get("created", "")[:10]
        url = atrybuty.get("file_url") or ""
        if not url:
            continue
        if najlepszy is None or data > najlepszy[0]:
            najlepszy = (data, url)
    if najlepszy is None:
        raise RuntimeError("zbiór %d nie zwrócił żadnego zasobu z plikiem" % ZBIOR)
    return najlepszy


def _suma(sciezka):
    skrot = hashlib.sha256()
    with open(sciezka, "rb") as plik:
        for kawalek in iter(lambda: plik.read(1 << 20), b""):
            skrot.update(kawalek)
    return skrot.hexdigest()


def pobierz(katalog_calosc, data=None, url=None):
    """Pobiera oryginał KPP do `katalog_calosc/kpp/<data>/export_gov.csv`.

    Po pobraniu liczy sumę SHA-256 i zapisuje ją obok w `export_gov.csv.sha256`
    wraz ze źródłem (dowód, pkt 89). Gdy plik i odcisk już są — nie pobiera
    powtórnie (nie przelicza sumy istniejącego pliku). Zwraca ścieżkę pliku.
    """
    if data is None or url is None:
        data, url = najnowszy_zasob()
    cel = Path(katalog_calosc) / "kpp" / data
    cel.mkdir(parents=True, exist_ok=True)
    plik = cel / "export_gov.csv"
    odcisk = cel / "export_gov.csv.sha256"
    if plik.exists() and odcisk.exists():
        return plik
    tymczasowy = plik.with_suffix(".csv.pobieranie")
    with urllib.request.urlopen(url, timeout=300) as odpowiedz:  # noqa: S310 (https, adres własny)
        with open(tymczasowy, "wb") as wyjscie:
            while True:
                kawalek = odpowiedz.read(1 << 20)
                if not kawalek:
                    break
                wyjscie.write(kawalek)
    tymczasowy.replace(plik)
    suma = _suma(plik)
    odcisk.write_text(
        json.dumps({"plik": "export_gov.csv", "sha256": suma, "zrodlo": url,
                    "data": data, "zbior": ZBIOR}, ensure_ascii=False) + "\n",
        encoding="utf-8")
    return plik


# Numer budynku zniekształcony przez arkusz kalkulacyjny do daty: „6/12" → „6.gru",
# „4-6" → „4.cze", „1/3/5" → „1.03.2005". Pierwotnego numeru nie da się odtworzyć
# (nie wiadomo, czy „6.gru" to „6/12", czy „6/2012"), więc adres nie idzie do
# podmiany, lecz do wykazu do decyzji człowieka — „naprawiać, nie usuwać" (zarzut R2).
_NUMER_DATA = re.compile(
    r"\d\.(?:sty|lut|mar|kwi|maj|cze|lip|sie|wrz|paź|lis|gru)\b"
    r"|\d\.\d\d\.\d{4}", re.IGNORECASE)


def _adres(rekord, pola_odrzucone=None):
    """Ulica bez przedrostka z numerem budynku i lokalu, zapisem jak w bazie.

    Adres bez nazwy ulicy składamy jako „<miejscowość> <numer>" (adres wiejski,
    jak „Domaniów 56" w bazie) — sam numer bez nazwy jest niepełny (zarzut R2).
    Numer bez ani jednej cyfry (sam myślnik, śmieć) nie jest adresem — pomijamy go.
    Numer zniekształcony przez arkusz do daty odkładamy do wykazu (`pola_odrzucone`),
    nie do podmiany — nie zgadujemy pierwotnej wartości (zarzut R2).
    """
    ulica = ulica_bez_przedrostka((rekord.get("ulica") or "").strip())
    numer = (rekord.get("numer_budynku") or "").strip()
    lokal = (rekord.get("numer_lokalu") or "").strip()
    if numer and lokal:
        numer = "%s/%s" % (numer, lokal)
    if numer and _NUMER_DATA.search(numer):
        if pola_odrzucone is not None:
            calosc = (ulica + " " + numer).strip() if ulica else \
                ("%s %s" % ((rekord.get("miejscowosc") or "").strip(), numer)).strip()
            pola_odrzucone.append({"pole": "ulica", "wartosc": calosc})
        return ""
    if ulica:
        return (ulica + " " + numer).strip()
    if numer and any(ch.isdigit() for ch in numer):
        miejscowosc = (rekord.get("miejscowosc") or "").strip()
        return ("%s %s" % (miejscowosc, numer)).strip() if miejscowosc else numer
    return ""


def _telefon_do_k4(rekord, pole, odrzucone):
    """Sprowadza pole telefonu do formatu K4 (pkt 101). Wartości, której nie da

    się sprowadzić (zapis wykładniczy z arkusza, śmieć, adres e-mail), nie
    przepuszczamy w postaci surowej (zarzut R1, WYMAGANIA-STALE 1.2) — odkładamy
    ją do wykazu, żeby weryfikacja ją widziała, a bieg nie proponował śmiecia.
    """
    surowa = (rekord.get(pole) or "").strip()
    if not surowa:
        return ""
    kanoniczny = kanoniczny_telefon(surowa)
    if kanoniczny and all(_TELEFON_K4.match(czlon.strip())
                          for czlon in kanoniczny.split(",")):
        return kanoniczny
    odrzucone.append({"pole": pole, "wartosc": surowa})
    return ""


def _wyczysc(rekord):
    """Porządkuje jeden wiersz CSV do pól karty w zapisie bazy."""
    pola_odrzucone = []
    telefon = _telefon_do_k4(rekord, "telefon", pola_odrzucone)
    faks = _telefon_do_k4(rekord, "faks", pola_odrzucone)
    ulica = _adres(rekord, pola_odrzucone)
    return {
        "pola_odrzucone": pola_odrzucone,
        "kpp_id": (rekord.get("kpp_id") or "").strip(),
        "nazwa": (rekord.get("nazwa") or "").strip(),
        "status": (rekord.get("status") or "").strip(),
        "typ": (rekord.get("typ") or "").strip(),
        "nip": "".join(ch for ch in (rekord.get("nip") or "") if ch.isdigit()),
        "regon": "".join(ch for ch in (rekord.get("regon") or "") if ch.isdigit()),
        "wojewodztwo": (rekord.get("wojewodztwo") or "").strip(),
        "powiat": (rekord.get("powiat") or "").strip(),
        "gmina": (rekord.get("gmina") or "").strip(),
        "miejscowosc": (rekord.get("miejscowosc") or "").strip(),
        "kod_pocztowy": (rekord.get("kod_pocztowy") or "").strip(),
        "ulica": ulica,
        "telefon": telefon,
        "faks": faks,
        "www": (rekord.get("www") or "").strip(),
        "epuap": (rekord.get("epuap") or "").strip(),
        "edoreczenia": (rekord.get("edoreczenia") or "").strip(),
    }


def wczytaj(sciezka, tylko_aktywne=True):
    """Czyta plik KPP wierszami, zwraca uporządkowane słowniki pól karty."""
    # Plik z dane.gov.pl jest w UTF-8, ale bywa w nim pojedynczy uszkodzony bajt
    # (wada źródła, nie naszej strony) — `errors="replace"` psuje wtedy jeden znak
    # w jednym polu zamiast przerwać całe pobranie 87 tys. wierszy.
    with open(sciezka, encoding="utf-8-sig", errors="replace", newline="") as strumien:
        czytnik = csv.DictReader(strumien, delimiter=";")
        for surowy in czytnik:
            rekord = {cel: surowy.get(kol, "") for kol, cel in KOLUMNY.items()}
            oczyszczony = _wyczysc(rekord)
            if tylko_aktywne and oczyszczony["status"] and oczyszczony["status"] != "ACTIVE":
                continue
            # Numer wiersza oryginału — dowód sprawdzalny w wyciągach (pkt 89, Z6).
            oczyszczony["wiersz_zrodla"] = czytnik.line_num
            yield oczyszczony


def indeksuj(rekordy):
    """Buduje indeksy po NIP i po REGON dla szybkiego dopasowania kart (pkt 103).

    Poza indeksem zwraca zbiory identyfikatorów **wieloznacznych** — takich, pod
    którymi kryje się więcej niż jeden odrębny podmiot KPP (różne KPPID). Tak jest
    m.in. dla gmin: „Gmina X" (jednostka samorządu) i „Urząd Gminy X" (urząd) mają
    ten sam NIP, a odrębne REGON-y. Dopasowanie po takim identyfikatorze podstawiłoby
    dane jednego podmiotu pod kartę drugiego (zarzuty Z3, Z4) — dlatego trafia do
    konfliktów, nie do podmian.
    """
    po_nip = {}
    po_regon = {}
    nip_id = {}
    regon_id = {}
    # Pełne listy rekordów pod identyfikatorem — do wykazu konfliktów z KPPID
    # i numerem wiersza oryginału każdego z nich (zarzuty Z4, R8).
    nip_wszystkie = {}
    regon_wszystkie = {}
    for rekord in rekordy:
        kppid = rekord.get("kpp_id") or ""
        if rekord["nip"]:
            po_nip.setdefault(rekord["nip"], rekord)
            nip_id.setdefault(rekord["nip"], set()).add(kppid)
            nip_wszystkie.setdefault(rekord["nip"], []).append(rekord)
        if rekord["regon"]:
            po_regon.setdefault(rekord["regon"], rekord)
            regon_id.setdefault(rekord["regon"], set()).add(kppid)
            regon_wszystkie.setdefault(rekord["regon"], []).append(rekord)
    return {
        "nip": po_nip,
        "regon": po_regon,
        "nip_wszystkie": nip_wszystkie,
        "regon_wszystkie": regon_wszystkie,
        "nip_wiele": {n for n, ident in nip_id.items() if len(ident) > 1},
        "regon_wiele": {r for r, ident in regon_id.items() if len(ident) > 1},
    }
