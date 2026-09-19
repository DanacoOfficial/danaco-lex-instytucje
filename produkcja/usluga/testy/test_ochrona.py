# -*- coding: utf-8 -*-
"""Warstwy ochrony przed pobieraniem maszynowym (pkt 58).

Próby są w całości na zegarze podstawionym (`Zadanie.czas`), więc nie zależą
od czasu rzeczywistego i mierzą samą logikę okien, budżetu i wzorca.
"""

import os
import sys
import tempfile
from pathlib import Path


KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "produkcja" / "usluga"))

import ochrona as o  # noqa: E402


def zbuduj(**nadpisz):
    nastawy = o.Nastawy(**nadpisz) if nadpisz else o.Nastawy()
    sciezka = os.path.join(tempfile.mkdtemp(), "stan.db")
    zdarzenia = []
    return o.Ochrona(sciezka_stanu=sciezka, nastawy=nastawy,
                     powiadamiacz=lambda k, p: zdarzenia.append((k, p))), zdarzenia


def zad(czas, *, karta=False, user="jan", platforma=False, sciezka="/jednostka"):
    return o.Zadanie(uzytkownik=user, adres="1.2.3.4", sciezka=sciezka,
                     czy_karta=karta, czy_platforma=platforma, czas=czas)


def test_ruch_uslugowy_platformy_bez_ograniczen():
    oc, _ = zbuduj(limit_sekunda=1)
    # Brak identyfikatora człowieka + token platformy = ruch usługowy: bez limitu.
    for _ in range(50):
        z = o.Zadanie(uzytkownik=None, adres="x", sciezka="/stan",
                      czy_karta=False, czy_platforma=True, czas=1000.0)
        assert oc.sprawdz(z) is None


def test_limit_na_sekunde_daje_429_z_retry():
    oc, _ = zbuduj(limit_sekunda=2, limit_godzina=1000, limit_doba=1000)
    assert oc.sprawdz(zad(1000.0)) is None
    assert oc.sprawdz(zad(1000.0)) is None
    wynik = oc.sprawdz(zad(1000.0))
    assert wynik is not None and wynik[0] == 429
    assert wynik[1]["Retry-After"] >= 1
    # Kolejna sekunda — licznik od nowa.
    assert oc.sprawdz(zad(1001.0)) is None


def test_limit_dobowy_blokuje_na_dluzej():
    oc, zdarzenia = zbuduj(limit_sekunda=1000, limit_godzina=1000, limit_doba=3,
                           retry_po_budzecie_s=3600)
    for i in range(3):
        assert oc.sprawdz(zad(1000.0 + i)) is None
    wynik = oc.sprawdz(zad(1004.0))
    assert wynik[0] == 429
    # Po przekroczeniu doby stoi blokada — kolejne żądanie też 429, z retry ~godzina.
    wynik2 = oc.sprawdz(zad(1005.0))
    assert wynik2[0] == 429 and wynik2[1]["Retry-After"] > 100
    assert any("blokada" in p for _, p in zdarzenia)


def test_budzet_kart_dobowy():
    oc, _ = zbuduj(budzet_doba=3, budzet_30dni=1000,
                   limit_sekunda=1000, limit_godzina=100000, limit_doba=100000)
    t = 1000.0
    for i in range(3):
        assert oc.sprawdz(zad(t, karta=True)) is None
        oc.odnotuj_karte("u:jan", 500 + i)
        t += 1
    wynik = oc.sprawdz(zad(t, karta=True))
    assert wynik[0] == 429


def test_budzet_liczy_rozne_karty_nie_powtorzenia():
    oc, _ = zbuduj(budzet_doba=3, budzet_30dni=1000,
                   limit_sekunda=1000, limit_godzina=100000, limit_doba=100000)
    t = 1000.0
    # Ta sama karta oglądana wiele razy zajmuje w budżecie jedno miejsce.
    for _ in range(10):
        assert oc.sprawdz(zad(t, karta=True)) is None
        oc.odnotuj_karte("u:jan", 777)
        t += 1
    doba = oc._db.execute(
        "SELECT COUNT(*) FROM karty_widziane WHERE uzytkownik='u:jan'").fetchone()[0]
    assert doba == 1


def test_powiadomienie_przy_zblizeniu_do_budzetu():
    oc, zdarzenia = zbuduj(budzet_doba=1000, budzet_30dni=10, prog_powiadomienia=0.8,
                           limit_sekunda=1000, limit_godzina=100000, limit_doba=100000)
    t = 1000.0
    for i in range(8):
        oc.odnotuj_karte("u:jan", 900 + i)
    # 8 z 10 = 80 % budżetu 30-dniowego → powiadomienie o zbliżeniu, bez blokady.
    assert oc.sprawdz(zad(t, karta=True)) is None
    assert any("zbliżenie do budżetu" in p for _, p in zdarzenia)


def test_wzorzec_karty_bez_szukania_powiadamia():
    oc, zdarzenia = zbuduj(wzorzec_karty_bez_szukania=5, budzet_doba=100000,
                           budzet_30dni=100000, limit_sekunda=100000,
                           limit_godzina=100000, limit_doba=100000)
    t = 1000.0
    for _ in range(6):
        oc.sprawdz(zad(t, karta=True, sciezka="/jednostka"))
        t += 7.0  # nierówne odstępy, żeby zadziałał sam licznik kart bez szukania
    assert any("wzorzec maszynowy" in p for _, p in zdarzenia)


def test_wyszukiwanie_zeruje_licznik_kart_bez_szukania():
    oc, zdarzenia = zbuduj(wzorzec_karty_bez_szukania=5, budzet_doba=100000,
                           budzet_30dni=100000, limit_sekunda=100000,
                           limit_godzina=100000, limit_doba=100000)
    t = 1000.0
    for _ in range(4):
        oc.sprawdz(zad(t, karta=True, sciezka="/jednostka")); t += 7.0
    oc.sprawdz(zad(t, karta=False, sciezka="/szukaj")); t += 7.0
    for _ in range(4):
        oc.sprawdz(zad(t, karta=True, sciezka="/jednostka")); t += 7.0
    assert not any("wzorzec maszynowy" in p for _, p in zdarzenia)


def test_powiadomienie_raz_na_dobe():
    oc, zdarzenia = zbuduj(limit_sekunda=1, limit_godzina=100000, limit_doba=100000)
    # Wiele przekroczeń sekundowych tego samego dnia — ale to limit, nie
    # powiadomienie; sprawdzamy deduplikację na przykładzie wzorca.
    oc2, zdarzenia2 = zbuduj(wzorzec_karty_bez_szukania=2, budzet_doba=100000,
                             budzet_30dni=100000, limit_sekunda=100000,
                             limit_godzina=100000, limit_doba=100000)
    t = 1000.0
    for _ in range(20):
        oc2.sprawdz(zad(t, karta=True, sciezka="/jednostka")); t += 7.0
    wzorce = [p for _, p in zdarzenia2 if "wzorzec maszynowy" in p]
    assert len(wzorce) == 1  # jedno na dobę mimo dwudziestu wyzwoleń


def test_klucz_anonimowy_po_adresie():
    z = o.Zadanie(uzytkownik=None, adres="9.9.9.9", sciezka="/jednostka",
                  czy_karta=True, czy_platforma=False)
    assert z.klucz == "a:9.9.9.9"
    z2 = o.Zadanie(uzytkownik="ala", adres="9.9.9.9", sciezka="/jednostka",
                   czy_karta=True, czy_platforma=True)
    assert z2.klucz == "u:ala"


def test_zadanie_z_naglowkow_czyta_identyfikator():
    class N:
        def __init__(self, d): self.d = d
        def get(self, k, dom=None): return self.d.get(k, dom)
    z = o.zadanie_z_naglowkow("/jednostka", "1.1.1.1", N({"X-Danaco-Uzytkownik": "  klient-42 "}),
                              czy_karta=True, czy_platforma=True)
    assert z.uzytkownik == "klient-42"
    assert z.klucz == "u:klient-42"
