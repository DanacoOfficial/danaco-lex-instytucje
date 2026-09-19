# -*- coding: utf-8 -*-
"""Uwierzytelnienie wyszukiwarki 8773 (pkt 57 — token).

Usługę stawiamy w OSOBNYM procesie, żeby token w środowisku nie mieszał się ze
stanem modułu współdzielonym z próbami warstwy HTTP części 6. Sprawdzamy, że przy
ustawionym tokenie trasa danych wymaga nagłówka, a kontrola zdrowia go nie wymaga.
"""

import http.client
import os
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

KORZEN = Path(__file__).resolve().parents[3]

# Usługa startuje jako moduł pakietu z katalogu projektu — tak jak w jednostce systemd.
API = [sys.executable, "-m", "produkcja.usluga.api_szukaj"]


def _wolny_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _zbuduj_baze(sciezka):
    from kod.scalanie import scal_bazy
    from kod.szukaj.normalizacja import bez_znakow
    from kod.zasilanie.wspolne import zaindeksuj
    c = sqlite3.connect(sciezka)
    c.executescript(scal_bazy.SCHEMAT)
    c.execute(
        "INSERT INTO karty(id, tree, nazwa, nazwa_norm, rodzaj, grupa, podgrupa,"
        " miejscowosc, miejscowosc_norm, ulica, teryt_siedziby, tekst)"
        " VALUES (1,'sr_1','Sąd Rejonowy w Bolesławcu',?, 'Sądy rejonowe',"
        " 'Sądy i komornicy','','Bolesławiec',?, 'Sądowa 1','0201011','')",
        (bez_znakow("Sąd Rejonowy w Bolesławcu"), bez_znakow("Bolesławiec")))
    c.execute("INSERT INTO karty_katalog(karta_id, tree, glowna) VALUES (1,'sr_1',1)")
    c.execute("INSERT INTO katalog(tree, grupa, podgrupa, rodzaj, kolejnosc, liczba, zrodlo)"
              " VALUES ('sr_1','Sądy i komornicy','','Sądy rejonowe',1,1,'próba')")
    c.executemany("INSERT INTO metryka(klucz, wartosc) VALUES (?,?)",
                  [("wydawca", "Danaco LEX"), ("stan_na", "2026-09-18")])
    zaindeksuj(c)
    c.commit()
    c.close()


@pytest.fixture()
def usluga_z_tokenem(tmp_path):
    baza = tmp_path / "proba.db"
    _zbuduj_baze(baza)
    port = _wolny_port()
    srodowisko = dict(os.environ)
    srodowisko.update({
        "DANACO_SZUKAJ_DB": str(baza),
        "DANACO_SZUKAJ_TOKEN": "token-8773-proba",
        "DANACO_SZUKAJ_ADRES": "127.0.0.1",
        "DANACO_SZUKAJ_PORT": str(port),
        "DANACO_SZUKAJ_PROCESOW": "1",
    })
    dziennik = tmp_path / "usluga-8773.log"
    with dziennik.open("wb") as wyjscie_bledow:
        proces = subprocess.Popen(API, env=srodowisko, cwd=KORZEN,
                                  stdout=subprocess.DEVNULL, stderr=wyjscie_bledow)
    # Czekamy, aż wstanie (kontrola zdrowia bez tokenu).
    zywa = False
    for _ in range(50):
        try:
            p = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
            p.request("GET", "/zdrowie")
            if p.getresponse().status in (200, 503):
                zywa = True
                p.close()
                break
            p.close()
        except OSError:
            time.sleep(0.1)
    if not zywa:
        proces.terminate()
        proces.wait(timeout=5)
        pytest.fail("usługa 8773 nie wstała w próbie: %s"
                    % dziennik.read_text(encoding="utf-8", errors="replace")[-500:])

    def pytaj(sciezka, token=None):
        naglowki = {"X-Danaco-Szukaj-Token": token} if token else {}
        p = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        p.request("GET", sciezka, headers=naglowki)
        odp = p.getresponse()
        odp.read()
        p.close()
        return odp.status

    yield pytaj
    proces.terminate()
    try:
        proces.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proces.kill()


def test_zdrowie_bez_tokenu(usluga_z_tokenem):
    assert usluga_z_tokenem("/zdrowie") == 200


def test_dane_bez_tokenu_odmawiaja(usluga_z_tokenem):
    assert usluga_z_tokenem("/stan") == 401
    assert usluga_z_tokenem("/stan", token="zly") == 401


def test_dane_z_tokenem_przechodza(usluga_z_tokenem):
    assert usluga_z_tokenem("/stan", token="token-8773-proba") == 200
