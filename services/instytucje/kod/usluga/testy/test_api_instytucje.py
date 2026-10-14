# -*- coding: utf-8 -*-
"""Warstwa HTTP API repozytorium (8772): token, kody, ochrona (pkt 51, 57, 58).

Usługa 8772 była dotąd bez pokrycia prób. Oprawa stawia ją na porcie
efemerycznym nad kopią bazy produkcyjnej (tylko do odczytu w intencji; kopia
przez sqlite backup wedle K1). Bez tej kopii próby się pomijają — to jawny
skip, nie zielony wynik.
"""

import http.client
import importlib
import json
import os
import sqlite3
import threading
from urllib.parse import quote
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest
from kod.usluga import ochrona

KORZEN = Path(__file__).resolve().parents[3]

KOPIA_BAZY = KORZEN / "produkcja" / "biezaca" / "instytucje.db"
TOKEN = "probny-token-8772-ascii"
# Identyfikatory z kopii bazy produkcyjnej (sprawdzone przy pisaniu prób).
SAD_REJONOWY = "2484"
URZAD = "100001"

pytestmark = pytest.mark.skipif(
    not KOPIA_BAZY.exists(),
    reason="brak kopii bazy produkcyjnej (produkcja/biezaca/instytucje.db) — wykonaj kopię wg K1")


def _reset_ochrony(katalog_stanu, **nastawy):
    """Świeża instancja ochrony z podanymi sufitami, wspólna dla usługi w próbie."""
    for klucz in list(os.environ):
        if klucz.startswith("DANACO_OCHRONA_"):
            del os.environ[klucz]
    ochrona._domyslna = ochrona.Ochrona(
        sciezka_stanu=str(katalog_stanu / "stan.db"),
        nastawy=ochrona.Nastawy(**nastawy) if nastawy else ochrona.Nastawy())
    return ochrona._domyslna


@pytest.fixture(scope="module")
def usluga(tmp_path_factory):
    os.environ["DANACO_INSTYTUCJE_DB"] = str(KOPIA_BAZY)
    os.environ["DANACO_INSTYTUCJE_TOKEN"] = TOKEN
    os.environ["DANACO_INSTYTUCJE_OCHRONA_DB"] = str(
        tmp_path_factory.mktemp("ochrona") / "stan.db")
    api = importlib.import_module("kod.usluga.api_instytucje")
    importlib.reload(api)
    serwer = ThreadingHTTPServer(("127.0.0.1", 0), api.Obsluga)
    watek = threading.Thread(target=serwer.serve_forever, daemon=True)
    watek.start()
    port = serwer.server_address[1]

    def pytaj(sciezka, naglowki=None, metoda="GET"):
        naglowki = dict(naglowki or {})
        naglowki.setdefault("X-Danaco-Instytucje-Token", TOKEN)
        polaczenie = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
        polaczenie.request(metoda, sciezka, headers=naglowki)
        odpowiedz = polaczenie.getresponse()
        surowe = odpowiedz.read()
        polaczenie.close()
        try:
            tresc = json.loads(surowe)
        except ValueError:
            tresc = None
        return {"kod": odpowiedz.status,
                "naglowki": {k.lower(): v for k, v in odpowiedz.getheaders()},
                "tresc": tresc}

    pytaj._tmp = tmp_path_factory
    pytaj._api = api
    yield pytaj
    serwer.shutdown()
    serwer.server_close()


# ── token i kody ───────────────────────────────────────────────────────────
def test_bez_tokenu_401(usluga):
    assert usluga("/stan", {"X-Danaco-Instytucje-Token": ""})["kod"] == 401


def test_zly_token_401(usluga):
    assert usluga("/stan", {"X-Danaco-Instytucje-Token": "nie ten"})["kod"] == 401


def test_zdrowie_bez_bazy_i_z_tokenem(usluga):
    odp = usluga("/zdrowie")
    assert odp["kod"] == 200 and odp["tresc"]["ok"] is True


def test_nieznana_sciezka_404(usluga):
    assert usluga("/nie-ma-takiej")["kod"] == 404


def test_nieznany_rekord_404(usluga):
    assert usluga("/jednostka?id=999999999")["kod"] == 404


def test_karta_jednostki_wychodzi(usluga):
    odp = usluga("/jednostka?id=" + SAD_REJONOWY)
    assert odp["kod"] == 200
    assert odp["tresc"]["id"] in (SAD_REJONOWY, int(SAD_REJONOWY))


def test_naglowki_ochronne(usluga):
    naglowki = usluga("/stan")["naglowki"]
    assert naglowki.get("x-content-type-options") == "nosniff"
    assert naglowki.get("x-frame-options") == "DENY"


def test_blad_nie_wypuszcza_sladu(usluga):
    tresc = usluga("/jednostka?id=abc")["tresc"]
    assert "Traceback" not in str(tresc)


# ── ochrona: limit zapytań (429) i budżet kart ──────────────────────────────
def test_limit_zapytan_daje_429(usluga):
    # Ruch usługowy (bez identyfikatora człowieka) nie jest ograniczany, więc
    # limit sprawdzamy dla klienta z nagłówkiem tożsamości.
    _reset_ochrony(usluga._tmp.mktemp("lim"),
                   limit_sekunda=3, limit_godzina=100000, limit_doba=100000,
                   budzet_doba=100000, budzet_30dni=100000)
    naglowki = {"X-Danaco-Uzytkownik": "czlowiek-1"}
    kody = [usluga("/stan", naglowki)["kod"] for _ in range(6)]
    assert 429 in kody
    assert usluga("/stan", naglowki)["naglowki"] is not None


def test_ruch_uslugowy_bez_naglowka_nieograniczany(usluga):
    _reset_ochrony(usluga._tmp.mktemp("srv"),
                   limit_sekunda=1, limit_godzina=100000, limit_doba=100000,
                   budzet_doba=100000, budzet_30dni=100000)
    # Bez nagłówka tożsamości — to ruch usługowy platformy, limit go nie dotyka.
    kody = [usluga("/stan")["kod"] for _ in range(10)]
    assert all(k == 200 for k in kody)


def test_budzet_kart_blokuje_pobieranie(usluga):
    _reset_ochrony(usluga._tmp.mktemp("bud"),
                   limit_sekunda=100000, limit_godzina=100000, limit_doba=100000,
                   budzet_doba=2, budzet_30dni=100000)
    naglowki = {"X-Danaco-Uzytkownik": "zbieracz"}
    k1 = usluga("/jednostka?id=1", naglowki)["kod"]
    k2 = usluga("/jednostka?id=2", naglowki)["kod"]
    k3 = usluga("/jednostka?id=3", naglowki)["kod"]
    assert k1 == 200 and k2 == 200
    # Trzecia różna karta ponad budżet dobowy = 2 → 429.
    assert k3 == 429


def test_429_zliczane_w_stanie(usluga):
    _reset_ochrony(usluga._tmp.mktemp("licz"),
                   limit_sekunda=1, limit_godzina=100000, limit_doba=100000,
                   budzet_doba=100000, budzet_30dni=100000)
    naglowki = {"X-Danaco-Uzytkownik": "czlowiek-2"}
    for _ in range(4):
        usluga("/stan", naglowki)
    # Licznik 429 rośnie — kod jest wdrożony i widoczny w /zdrowie.
    zdrowie = usluga("/zdrowie")["tresc"]
    assert zdrowie["liczniki"].get("429", 0) >= 1


# ── zarzut 5/58: wykazy bez kontaktów, liczone do budżetu, płytkie stronicowanie ──
def _rekordy(tresc):
    for klucz in ("wyniki", "urzedy", "kancelarie"):
        if klucz in (tresc or {}):
            return tresc[klucz]
    return []


def test_wykaz_bez_kontaktow(usluga):
    for sciezka in ("/przegladaj?limit=5", "/urzedy?limit=5"):
        rekordy = _rekordy(usluga(sciezka)["tresc"])
        assert rekordy, f"pusty wykaz dla {sciezka}"
        for r in rekordy:
            assert "telefon" not in r and "email" not in r and "www" not in r, \
                f"kontakt w wykazie {sciezka}: {r}"
            assert "adres" not in r and "ulica" not in r


def test_karta_nadal_ma_kontakty(usluga):
    tresc = usluga("/jednostka?id=" + SAD_REJONOWY)["tresc"]
    # Pełna karta pojedynczej instytucji wydaje kontakt (i liczy się do budżetu).
    assert any(k in tresc for k in ("telefon", "email", "www"))


def test_wlasciwosc_wydaje_teleadres_sadu(usluga):
    # Regresja po zarzucie 5: /wlasciwosc to trasa karty sądu właściwego dla
    # miejsca — musi nieść adres, telefon i e-mail, nie sam skrót nawigacyjny.
    tresc = usluga("/wlasciwosc?miejsce=" + quote("Kraków"))["tresc"]
    karta = tresc["sady"]["rejonowy"][0]
    assert karta.get("adres"), "brak adresu sądu właściwego"
    assert karta.get("telefon"), "brak telefonu sądu właściwego"
    assert karta.get("email"), "brak e-maila sądu właściwego"


def test_wlasciwosc_liczy_sie_do_budzetu(usluga):
    _reset_ochrony(usluga._tmp.mktemp("wlasc-bud"),
                   limit_sekunda=100000, limit_godzina=100000, limit_doba=100000,
                   budzet_doba=1, budzet_30dni=100000)
    naglowki = {"X-Danaco-Uzytkownik": "zbieracz-wlasc"}
    # Karty sądów i prokuratur z /wlasciwosc wchodzą do budżetu — przekroczenie
    # dobowego sufitu 1 blokuje następne żądanie karty (pkt 58).
    k1 = usluga("/wlasciwosc?miejsce=" + quote("Kraków"), naglowki)["kod"]
    assert k1 == 200
    k2 = usluga("/jednostka?id=" + SAD_REJONOWY, naglowki)["kod"]
    assert k2 == 429


def test_wykaz_liczy_sie_do_budzetu(usluga):
    _reset_ochrony(usluga._tmp.mktemp("lista-bud"),
                   limit_sekunda=100000, limit_godzina=100000, limit_doba=100000,
                   budzet_doba=10, budzet_30dni=100000)
    naglowki = {"X-Danaco-Uzytkownik": "zbieracz-list"}
    # Jeden wykaz na 25 kart przekracza budżet dobowy 10 → następne żądanie 429.
    k1 = usluga("/przegladaj?limit=25", naglowki)["kod"]
    assert k1 == 200
    k2 = usluga("/przegladaj?limit=25&offset=25", naglowki)["kod"]
    assert k2 == 429


def test_plytkie_stronicowanie(usluga):
    tresc = usluga("/przegladaj?offset=100000&limit=5")["tresc"]
    # Offset przycięty do sufitu płytkiego stronicowania (pkt 58).
    assert tresc["offset"] <= 200


def test_odpowiedz_nie_niesie_pochodzenia_ani_pol_wewnetrznych():
    """Pkt 54: `zrodl*`, `pobrano` i `*_norm` nie wychodzą do klienta.

    Warstwa zastana niesie te kolumny w prawie każdej tabeli, a odpowiedzi
    powstają z `SELECT *` — odsiew stoi w `wiersz()`, przez które idzie każdy
    wiersz, więc sprawdzamy właśnie je.
    """
    api = importlib.import_module("kod.usluga.api_instytucje")
    pol = sqlite3.connect(":memory:")
    pol.row_factory = sqlite3.Row
    pol.execute("CREATE TABLE t (id TEXT, nazwa TEXT, zrodlo_url TEXT, zrodla TEXT,"
                " pobrano TEXT, nazwa_norm TEXT, zrodlo_domena TEXT)")
    pol.execute("INSERT INTO t VALUES ('1','Sąd','http://x','wykaz','2026-09-17','sad','x.gov.pl')")
    r = pol.execute("SELECT * FROM t").fetchone()
    pol.close()

    wynik = api.wiersz(r)
    assert set(wynik) == {"id", "nazwa", "zrodlo_domena"}
    assert wynik["zrodlo_domena"] == "x.gov.pl"   # jedyny dozwolony wyjątek (pkt 102)
    # Jawny wykaz kolumn też nie otwiera drogi polom zakazanym.
    assert set(api.wiersz(r, ("id", "pobrano", "zrodlo_url"))) == {"id"}
    assert api.wiersz(None) is None


def _klucze(obiekt, zebrane=None):
    """Wszystkie klucze w odpowiedzi, na każdym poziomie zagnieżdżenia."""
    zebrane = set() if zebrane is None else zebrane
    if isinstance(obiekt, dict):
        for k, w in obiekt.items():
            zebrane.add(k)
            _klucze(w, zebrane)
    elif isinstance(obiekt, list):
        for w in obiekt:
            _klucze(w, zebrane)
    return zebrane


def _zakazane(klucze):
    return sorted(k for k in klucze
                  if (k.startswith("zrodl") and k != "zrodlo_domena")
                  or k == "pobrano" or k.endswith("_norm"))


def test_zadna_trasa_nie_wydaje_pochodzenia(usluga):
    """Pkt 54 na całej odpowiedzi, nie tylko na pierwszym poziomie.

    `/jednostka` i `/wlasciwosc` składają odpowiedź z kilku zapytań i zagnieżdżają
    listy (wydziały, osoby, dopasowane obszary) — pochodzenia nie może być nigdzie.
    """
    for sciezka in ("/jednostka?id=" + SAD_REJONOWY,
                    "/wydzialy?jednostka_id=" + SAD_REJONOWY,
                    "/szukaj?q=sad&limit=3",
                    "/wlasciwosc?miejsce=Choroszcz&rodzaj_obszaru=gmina"):
        odp = usluga(sciezka)
        assert odp["kod"] in (200, 404), (sciezka, odp["kod"])
        zle = _zakazane(_klucze(odp["tresc"]))
        assert not zle, f"{sciezka} wydaje pola zakazane: {zle}"
        # Próba ma coś obejrzeć, a nie przejść na pustej odpowiedzi.
        assert len(_klucze(odp["tresc"])) > 3, (sciezka, odp["tresc"])
