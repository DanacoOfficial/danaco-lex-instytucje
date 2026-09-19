"""Poprawki zakresowe rundy 1 — próby na kopii bazy produkcyjnej.

Zarzuty 1, 2, 5 i 8 dotyczą zachowania na prawdziwych danych (odmiana z
obocznością, komplet miasta, biała lista karty z zagnieżdżeniami, dopasowanie
surowe). Bez kopii bazy — `produkcja/biezaca/instytucje.db`, zakładanej wedle
kontraktu K1 — te próby się pomijają; to nie jest zielony wynik, tylko brak
materiału (`pytest -rs` pokaże pominięcie).
"""

import json
import os
import sys

import pytest

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(KORZEN, "kod", "szukaj"))

import silnik  # noqa: E402
import wydawane  # noqa: E402
from normalizacja import bez_znakow  # noqa: E402

BAZA = os.path.join(KORZEN, "produkcja", "biezaca", "instytucje.db")
ZAPYTANIA = os.path.join(KORZEN, "kod", "szukaj", "zapytania_kontrolne.jsonl")

pytestmark = pytest.mark.skipif(
    not os.path.exists(BAZA),
    reason="brak kopii bazy produkcyjnej (K1) — próba pominięta, nie zaliczona")


@pytest.fixture(scope="module")
def baza():
    return silnik.polacz(BAZA)


# Zarzut 1: okno trafia w odmianę z obocznością; karta właściwa na czele.
CZOLO_OCZEKIWANE = {
    "urzędu miasta krakowa": 5742,
    "urzędu skarbowego w krakowie": None,   # dowolna karta z tymi słowami
    "sąd rejonowy sopot": 9077,
    "sąd rejonowy białystok": 8864,
    "sąd okręgowy zielona góra": 8828,
    "komendy miejskiej policji w sopocie": 16479,
}


@pytest.mark.parametrize("zapytanie,czolo", CZOLO_OCZEKIWANE.items())
def test_okno_trafia_w_odmiane(baza, zapytanie, czolo):
    liczba, wiersze, _ = silnik.szukaj(baza, zapytanie)
    assert wiersze, "zapytanie %r nie zwróciło niczego (regresja odmiany)" % zapytanie
    if czolo is not None:
        assert wiersze[0]["id"] == czolo, \
            "%r → czoło %s, oczekiwano %s" % (zapytanie, wiersze[0]["id"], czolo)


def test_sopot_zwraca_wszystkie_karty_z_sopotem_w_nazwie(baza):
    """Zarzut 1: `Sopot` → komplet kart z Sopotem w nazwie, nie garść."""
    polaczenie = silnik.polacz(BAZA)
    wszystkie = polaczenie.execute("SELECT id, nazwa FROM karty").fetchall()
    z_nazwy = {i for i, n in wszystkie if "sopo" in bez_znakow(n or "")}
    _, wiersze, _ = silnik.szukaj(baza, "Sopot", limit=200)
    zwrocone = {w["id"] for w in wiersze}
    assert z_nazwy, "baza próbna nie ma kart z Sopotem — sprawdź kopię"
    assert z_nazwy <= zwrocone, "brakuje kart: %s" % (z_nazwy - zwrocone)


def _okna_miejscowosci():
    for wiersz in open(ZAPYTANIA, encoding="utf-8"):
        wiersz = wiersz.strip()
        if not wiersz:
            continue
        wpis = json.loads(wiersz)
        if wpis.get("rodzina") == "miejscowosc" and not wpis.get("filtry"):
            yield wpis


@pytest.mark.parametrize("wpis", list(_okna_miejscowosci()),
                         ids=lambda w: w["zapytanie"])
def test_okno_miejscowosci_karty_w_pierwszych_200(baza, wpis):
    """Zarzut 2: każda oczekiwana karta okna pada w pierwszych 200 wynikach.

    Okno szuka wyłącznie po nazwie, więc obecność w jego wyniku znaczy zarazem,
    że karta ma słowo zapytania w nazwie (w dowolnej odmianie).
    """
    _, wiersze, _ = silnik.szukaj(baza, wpis["zapytanie"], limit=200)
    zwrocone = {w["id"] for w in wiersze}
    oczekiwane = set(wpis["oczekiwane"])
    assert oczekiwane, "pusta lista oczekiwanych dla %r" % wpis["zapytanie"]
    assert oczekiwane <= zwrocone, \
        "%r: poza pierwszymi 200 — %s" % (wpis["zapytanie"], oczekiwane - zwrocone)


def test_karta_bialej_listy_bez_pol_pochodzenia_i_wewnetrznych(baza):
    """Zarzut 5: biała lista na strukturach zagnieżdżonych, rekurencyjnie.

    Wolno wyjść tylko polu `zrodlo_domena` (stopka, pkt 102). Żadnego innego
    `zrodl*`, `pobrano`, `*_norm` ani liczbowego `*_id` w dowolnym zagnieżdżeniu.
    """
    polaczenie = silnik.polacz(BAZA)
    # Karta z możliwie bogatą strukturą: najwięcej komórek.
    ident = polaczenie.execute(
        "SELECT instytucja_id FROM komorki GROUP BY instytucja_id"
        " ORDER BY COUNT(*) DESC LIMIT 1").fetchone()[0]
    rekord = silnik.karta(baza, ident)
    wydany = wydawane.karta(rekord)

    def zle_klucze(obiekt, sciezka=""):
        bledy = []
        if isinstance(obiekt, dict):
            for klucz, wartosc in obiekt.items():
                mala = klucz.lower()
                if sciezka + "/" + klucz != "/zrodlo_domena" and (
                        mala.startswith("zrodl") or mala == "pobrano"
                        or mala.endswith("_norm")):
                    bledy.append(sciezka + "/" + klucz)
                if mala.endswith("_id") and isinstance(wartosc, int):
                    bledy.append(sciezka + "/" + klucz + " (liczbowe id)")
                bledy += zle_klucze(wartosc, sciezka + "/" + klucz)
        elif isinstance(obiekt, list):
            for i, element in enumerate(obiekt):
                bledy += zle_klucze(element, "%s[%d]" % (sciezka, i))
        return bledy

    assert wydany.get("komorki"), "karta próbna nie ma komórek — sprawdź dobór"
    assert zle_klucze(wydany) == []


def test_katalog_nie_niesie_opisu_zrodla(baza):
    """Zarzut 5: `/katalog` przez białą listę — bez `zrodlo`."""
    wiersze = wydawane.katalog(silnik.katalog(baza))
    assert wiersze
    for wiersz in wiersze:
        assert not any(k.lower().startswith("zrodl") for k in wiersz)


def test_ratusz_nie_trafia_w_nazwisko(baza):
    """Zarzut 8: forma potoczna „ratusz" → brak, nie komornik Ratuszniak."""
    raport = {}
    liczba, _, _ = silnik.szukaj(baza, "ratusz", raport=raport)
    assert liczba == 0
    assert "ratusz" in raport.get("niepasujace", [])


def test_radom_nie_laczy_z_dluzszym_wyrazem(baza):
    """Zarzut 8: dopasowanie surowe nie łączy „Radom" z Radomskiem/Radomyślem."""
    polaczenie = silnik.polacz(BAZA)
    obce = set()
    for i, n in polaczenie.execute("SELECT id, nazwa FROM karty"):
        norm = bez_znakow(n or "")
        if "radomsk" in norm or "radomysl" in norm.replace("radomski", ""):
            obce.add(i)
    obce_miejscowe = {
        i for i, m in polaczenie.execute("SELECT id, miejscowosc FROM karty")
        if bez_znakow(m or "") in ("radomsko", "radomyslwielki", "radomin")}
    _, wiersze, _ = silnik.szukaj(baza, "Radom", limit=400)
    zwrocone = {w["id"] for w in wiersze}
    assert not (obce_miejscowe & zwrocone), \
        "Radom trafił w inne miasto: %s" % (obce_miejscowe & zwrocone)
