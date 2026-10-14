# -*- coding: utf-8 -*-
"""Podgląd Operatora na żywo — warstwa HTTP (pkt 49, 62).

Buduje małą bazę w schemacie warstwy scalonej (jak oprawa usługi 8773), stawia
podgląd na porcie efemerycznym na 127.0.0.1 i sprawdza: żeton sesji, stan na
żywo, kartę, widok różnic wobec produkcji, brak wydania kompletu jednym plikiem.
"""

import http.client
import importlib
import json
import os
import sqlite3
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest
from kod.scalanie import scal_bazy
from kod.szukaj import wydawane
from kod.szukaj.normalizacja import bez_znakow
from kod.zasilanie.wspolne import zaindeksuj
from urllib.parse import quote

KORZEN = Path(__file__).resolve().parents[3]

KARTY = (
    (1, "sr_1", "Sąd Rejonowy w Bolesławcu", "Sądy rejonowe", "Sądy i komornicy",
     "Bolesławiec", "Sądowa 1", "0201011"),
    (2, "us_1", "Urząd Skarbowy w Bolesławcu", "Urzędy skarbowe",
     "Krajowa administracja skarbowa", "Bolesławiec", "Garncarska 10", "0201011"),
    (3, "ug_1", "Urząd Gminy Ruja", "Urzędy gmin", "Administracja", "Ruja",
     "Ruja 23", "0210052"),
)


def _zbuduj_baze(sciezka, telefon_karty1="+48 75 111 11 11", pomin_karte=None):

    polaczenie = sqlite3.connect(sciezka)
    polaczenie.executescript(scal_bazy.SCHEMAT)
    for ident, tree, nazwa, rodzaj, grupa, miejscowosc, ulica, teryt in KARTY:
        if pomin_karte is not None and ident == pomin_karte:
            continue
        telefon = telefon_karty1 if ident == 1 else None
        polaczenie.execute(
            "INSERT INTO karty(id, tree, nazwa, nazwa_norm, rodzaj, grupa, podgrupa,"
            " miejscowosc, miejscowosc_norm, ulica, teryt_siedziby, telefon, tekst)"
            " VALUES (?,?,?,?,?,?,'',?,?,?,?,?,'')",
            (ident, tree, nazwa, bez_znakow(nazwa), rodzaj, grupa, miejscowosc,
             bez_znakow(miejscowosc), ulica, teryt, telefon))
        polaczenie.execute(
            "INSERT INTO karty_katalog(karta_id, tree, glowna) VALUES (?,?,1)", (ident, tree))
        polaczenie.execute(
            "INSERT INTO katalog(tree, grupa, podgrupa, rodzaj, kolejnosc, liczba, zrodlo)"
            " VALUES (?,?,'',?,?,1,'próba')", (tree, grupa, rodzaj, ident))
    polaczenie.executemany(
        "INSERT INTO metryka(klucz, wartosc) VALUES (?,?)",
        [("wydawca", "Danaco LEX"), ("witryna", "danaco-lex.pl"), ("stan_na", "2026-09-18")])
    zaindeksuj(polaczenie)
    polaczenie.commit()
    polaczenie.close()


@pytest.fixture()
def podglad(tmp_path):
    robocza = tmp_path / "robocza.db"
    produkcja = tmp_path / "produkcja.db"
    # Robocza: karta 1 z nowym telefonem; produkcja: stary telefon i bez karty 3.
    _zbuduj_baze(robocza, telefon_karty1="+48 75 999 99 99")
    _zbuduj_baze(produkcja, telefon_karty1="+48 75 111 11 11", pomin_karte=3)

    os.environ["DANACO_PODGLAD_DB"] = str(robocza)
    os.environ["DANACO_PODGLAD_PRODUKCJA_DB"] = str(produkcja)
    os.environ["DANACO_PREVIEW_TOKEN"] = "zeton-proby"
    os.environ["DANACO_PODGLAD_KATALOG"] = str(KORZEN / "kod" / "podglad" / "statyczne")

    serwer_podglad = importlib.import_module("kod.podglad.serwer_podglad")
    importlib.reload(serwer_podglad)
    serwer = ThreadingHTTPServer(("127.0.0.1", 0), serwer_podglad.Obsluga)
    watek = threading.Thread(target=serwer.serve_forever, daemon=True)
    watek.start()
    port = serwer.server_address[1]

    def pytaj(sciezka, zeton="zeton-proby"):
        naglowki = {"X-Podglad-Zeton": zeton} if zeton else {}
        polaczenie = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        polaczenie.request("GET", sciezka, headers=naglowki)
        odp = polaczenie.getresponse()
        surowe = odp.read()
        polaczenie.close()
        try:
            tresc = json.loads(surowe)
        except ValueError:
            tresc = None
        return {"kod": odp.status, "surowe": surowe, "tresc": tresc,
                "naglowki": {k.lower(): v for k, v in odp.getheaders()}}

    yield pytaj
    serwer.shutdown()
    serwer.server_close()
    serwer_podglad._roznice_pamiec.clear()


def test_zeton_wymagany(podglad):
    assert podglad("/api/stan", zeton="")["kod"] == 401
    assert podglad("/api/stan", zeton="zly")["kod"] == 401
    assert podglad("/api/stan")["kod"] == 200


def test_zdrowie_bez_zetonu(podglad):
    odp = podglad("/api/zdrowie", zeton="")
    assert odp["kod"] == 200 and odp["tresc"]["stan"] == "sprawna"


def test_stan_ma_czas_i_rewizje(podglad):
    s = podglad("/api/stan")["tresc"]
    # Baza podstawiona jawną zmienną, poza katalogiem wydania — podgląd mówi wtedy
    # „warstwa robocza biegu”, a numeru wydania nie ma czego wziąć.
    assert s["warstwa"].startswith("warstwa robocza")
    assert s["wydanie"] is None
    assert "zbudowano" in s and "rewizja" in s
    assert s["roznice"]["bez_produkcji"] is False


def test_stan_nazywa_przedsionek_po_imieniu(tmp_path, monkeypatch):
    """Baza z katalogu wydania w przedsionku — podgląd ma to powiedzieć wprost."""
    wydanie = tmp_path / "przedsionek" / "2026-09-21-03"
    (wydanie / "baza").mkdir(parents=True)
    (wydanie / "MANIFEST.json").write_text('{"numer": "2026-09-21-03"}', encoding="utf-8")
    baza = wydanie / "baza" / "instytucje.db"
    _zbuduj_baze(baza)
    monkeypatch.setenv("DANACO_PODGLAD_DB", str(baza))
    monkeypatch.delenv("DANACO_PODGLAD_PRODUKCJA_DB", raising=False)
    sp = importlib.reload(importlib.import_module("kod.podglad.serwer_podglad"))
    stan = sp.stan_bazy()
    assert stan["warstwa"].startswith("przedsionek")
    assert stan["wydanie"] == "2026-09-21-03"


def test_widok_zmian_wobec_produkcji(podglad):
    z = podglad("/api/zmiany")["tresc"]
    assert z["bez_produkcji"] is False
    # Karta 3 jest w roboczej, nie ma jej w produkcji → dodana; karta 1 zmieniony telefon.
    assert z["liczby"]["dodane"] == 1
    assert z["liczby"]["zmienione"] == 1
    zm = z["zmienione"][0]
    assert zm["pola"]["telefon"]["po"] == "+48 75 999 99 99"


def test_karta_jak_zobaczy_uzytkownik(podglad):
    k = podglad("/api/instytucja?id=" + wydawane.publiczny_id(1))["tresc"]
    assert k["nazwa"] == "Sąd Rejonowy w Bolesławcu"
    assert k["telefon"] == "+48 75 999 99 99"
    # Biała lista usługi (pkt 54, 58): identyfikator publiczny, bez pól pochodzenia.
    assert k["id"] == wydawane.publiczny_id(1)
    assert not any(klucz.startswith("zrodl") and klucz != "zrodlo_domena" for klucz in k)


def test_wykaz_i_karta_na_identyfikatorze_publicznym(podglad):
    odp = podglad("/api/szukaj?q=" + quote("Bolesławiec"))["tresc"]
    ident = odp["wyniki"][0]["id"]
    assert isinstance(ident, str)
    assert wydawane.wewnetrzny_id(ident) in (1, 2, 3)
    assert podglad("/api/instytucja?id=" + ident)["kod"] == 200
    zmiany = podglad("/api/zmiany")["tresc"]
    assert all(isinstance(w["id"], str) for w in zmiany["dodane"] + zmiany["zmienione"])


def test_filtr_zaawansowany_z_wzorem(podglad):
    """Pkt 39: jawne pole w podglądzie; wpis spoza wzoru — komunikat, nie pustka."""
    zly = podglad("/api/szukaj?pole=nip&q=123")
    assert zly["kod"] == 400 and "NIP" in zly["tresc"]["blad"]
    nieznane = podglad("/api/szukaj?pole=adres&q=x")
    assert nieznane["kod"] == 400


def test_szukanie_na_silniku_uslugi(podglad):
    odp = podglad("/api/szukaj?q=" + quote("Bolesławiec"))["tresc"]
    assert odp["liczba"] >= 1


def test_naglowki_ochronne_i_bez_pamieci(podglad):
    n = podglad("/api/stan")["naglowki"]
    assert n.get("x-content-type-options") == "nosniff"
    assert n.get("cache-control") == "no-store"


def test_nie_ma_trasy_wydajacej_calosc(podglad):
    # Podgląd nie wystawia zrzutu całości — brak takiej trasy (pkt 58/62).
    assert podglad("/api/wszystko")["kod"] == 404
    assert podglad("/dane/skroty.json")["kod"] == 404


def test_pasek_stanu_rowny_widokowi_zmian(podglad):
    """Zarzut 8: /api/stan.roznice ma te same liczby, co /api/zmiany.liczby."""
    stan = podglad("/api/stan")["tresc"]["roznice"]
    zmiany = podglad("/api/zmiany")["tresc"]["liczby"]
    assert stan == zmiany
    assert stan["dodane"] == 1 and stan["zmienione"] == 1
    # Pasek nie pokazuje już zawsze zera:
    assert (stan["dodane"] or stan["zmienione"] or stan["zniknione"]) != 0


def test_szukanie_wykaz_bez_kontaktow(podglad):
    """Zarzut 10: wykaz podglądu daje tylko id, nazwę i miejscowość."""
    odp = podglad("/api/szukaj?q=" + quote("Bolesławiec"))["tresc"]
    assert odp["wyniki"], "pusty wykaz"
    for w in odp["wyniki"]:
        assert set(w.keys()) <= {"id", "nazwa", "miejscowosc"}
        assert "telefon" not in w and "email" not in w and "www" not in w


def test_plytkie_stronicowanie_podgladu(podglad):
    odp = podglad("/api/szukaj?q=" + quote("Sąd") + "&offset=100000")["tresc"]
    assert odp["offset"] <= 200


def test_mapa_bez_klucza_tylko_trasa(podglad, tmp_path, monkeypatch):
    # Klucz wyłącznie atrapą — prawdziwego pliku z kluczem próby nie czytają (pkt 110).
    monkeypatch.delenv("GOOGLE_MAPS_EMBED_KEY", raising=False)
    monkeypatch.setenv("DANACO_MAPY_GOOGLE_ENV", str(tmp_path / "brak.env"))
    ident = wydawane.publiczny_id(1)
    k = podglad("/api/instytucja?id=" + ident)["tresc"]
    assert k["mapa"]["zapytanie"].startswith("Sąd Rejonowy w Bolesławcu")
    assert k["mapa_osadzenie"] is False
    m = podglad("/api/mapa?id=" + ident)["tresc"]
    assert m["osadzenie"] is None
    assert m["trasa"].startswith("https://www.google.com/maps/dir/?api=1&destination=")


def test_mapa_z_kluczem_osadzenie_w_trybie_miejsca(podglad, monkeypatch):
    monkeypatch.setenv("GOOGLE_MAPS_EMBED_KEY", "ATRAPA-KLUCZA")
    ident = wydawane.publiczny_id(1)
    assert podglad("/api/instytucja?id=" + ident)["tresc"]["mapa_osadzenie"] is True
    m = podglad("/api/mapa?id=" + ident)["tresc"]
    assert m["osadzenie"].startswith("https://www.google.com/maps/embed/v1/place?key=ATRAPA-KLUCZA")
    assert podglad("/api/mapa")["kod"] == 400


def test_podglad_rodzaj_spoza_slownika(podglad):
    odp = podglad("/api/szukaj?rodzaj=" + quote("SĄDY REJONOWE"))["tresc"]
    assert odp["liczba"] == 0
    assert "Nieznany rodzaj" in odp["komunikat"]
