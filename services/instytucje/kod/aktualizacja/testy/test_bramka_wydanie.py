"""Bramka pierwszego wydania: stan zastany, wykaz świadomych zmian, warta 91 z zestawem.

Każdy mechanizm ma przypadek zgody i przypadek zarzutu — mechanizm nie może
przepuścić różnicy, której nie opisuje dokładnie (liczba, odcisk, ten sam wiersz).
"""
import json
import sqlite3
import sys
from pathlib import Path

from kod import ustawienia
from kod.aktualizacja import bramka_bazy, swiadome_zmiany
from kod.aktualizacja.testy import przybory_bazy as pb
from kod.aktualizacja.testy.test_bramka_main import _wycisz_warty
from kod.korekty import pola_tekstowe
from kod.poprawki import telefon
from kod.zrodlo.testy.test_zestaw import _zapisz_zestaw, _zrodlo
from kod.zrodlo.zbuduj_kandydata import zbuduj_kandydata


def _baza(sciezka: Path, *polecenia: str) -> sqlite3.Connection:
    b = sqlite3.connect(sciezka)
    for polecenie in polecenia:
        b.execute(polecenie)
    b.commit()
    return b


# ── strefy numeracyjne jednym wykazem ──────────────────────────────────────

def test_strefy_bramki_rowne_wykazowi_korekt_i_czesci_5():
    assert bramka_bazy.STREFY_STACJONARNE == frozenset(pola_tekstowe.KIERUNKOWE)
    assert bramka_bazy.STREFY_STACJONARNE == telefon.KIERUNKOWE_STACJONARNE


def test_numer_policji_i_resortu_obrony_kanoniczny():
    assert bramka_bazy.telefon_ok("+48 47 721 36 57; +48 26 187 08 07")
    assert not bramka_bazy.telefon_ok("+48 477 213 657")
    assert not bramka_bazy.telefon_ok("+48 53 605 53 11")  # komórkowy w układzie strefowym


# ── formaty: stan zastany a regresja ───────────────────────────────────────

def _karty(sciezka, *wiersze):
    return _baza(sciezka, "CREATE TABLE karty (id INTEGER PRIMARY KEY, telefon TEXT,"
                          " tabela_zastana TEXT, id_zastany TEXT)",
                 "CREATE TABLE urzedy (id TEXT PRIMARY KEY, telefon TEXT)",
                 *wiersze)


def test_format_zastany_idzie_do_uwag(tmp_path):
    wiersz = "INSERT INTO karty VALUES (1, '22 111 11 11', '', '')"
    biez, kand = _karty(tmp_path / "b.db", wiersz), _karty(tmp_path / "k.db", wiersz)
    uwagi: list[str] = []
    assert bramka_bazy.zarzuty_formatow(kand, biez, uwagi=uwagi) == []
    assert any("stan zastany" in u and "karty.telefon: 1" in u for u in uwagi)


def test_format_nowy_w_tym_samym_wierszu_to_zarzut(tmp_path):
    biez = _karty(tmp_path / "b.db", "INSERT INTO karty VALUES (1, '+48 22 111 11 11', '', '')")
    kand = _karty(tmp_path / "k.db", "INSERT INTO karty VALUES (1, '22 111 11 11', '', '')")
    zarzuty = bramka_bazy.zarzuty_formatow(kand, biez, uwagi=[])
    assert any("karty.telefon" in z and "nowe wobec bazy bieżącej" in z for z in zarzuty)


def test_format_przeniesiony_z_karty_ujednoliceniem_nie_jest_nowy(tmp_path):
    zla = "22 111 11 11 (sekretariat)"
    biez = _karty(tmp_path / "b.db",
                  "INSERT INTO karty VALUES (1, '%s', 'urzedy', '100')" % zla,
                  "INSERT INTO urzedy VALUES ('100', '+48 22 999 99 99')")
    kand = _karty(tmp_path / "k.db",
                  "INSERT INTO karty VALUES (1, '%s', 'urzedy', '100')" % zla,
                  "INSERT INTO urzedy VALUES ('100', '%s')" % zla)
    uwagi: list[str] = []
    assert bramka_bazy.zarzuty_formatow(kand, biez, uwagi=uwagi) == []
    assert any("ujednoliceniem" in u and "urzedy.telefon: 1" in u for u in uwagi)


def test_format_z_karty_innego_urzedu_to_zarzut(tmp_path):
    zla = "22 111 11 11 (sekretariat)"
    biez = _karty(tmp_path / "b.db",
                  "INSERT INTO karty VALUES (1, '%s', 'urzedy', '200')" % zla,
                  "INSERT INTO urzedy VALUES ('100', '+48 22 999 99 99')")
    kand = _karty(tmp_path / "k.db",
                  "INSERT INTO karty VALUES (1, '%s', 'urzedy', '200')" % zla,
                  "INSERT INTO urzedy VALUES ('100', '%s')" % zla)
    assert any("urzedy.telefon" in z for z in bramka_bazy.zarzuty_formatow(kand, biez, uwagi=[]))


# ── TERYT: stan zastany, brak nazwy, sygnał, regresja ──────────────────────

def _rejestry(tmp_path):
    terc = tmp_path / "terc.csv"
    terc.write_text("WOJ;POW;GMI;RODZ;NAZWA;NAZWA_DOD;STAN_NA\n"
                    "32;;;;ZACHODNIOPOMORSKIE;;2026-01-01\n"
                    "32;01;;;białogardzki;;2026-01-01\n"
                    "32;01;01;1;Białogard;;2026-01-01\n", encoding="utf-8")
    return tmp_path / "brak-simc.csv", terc


def _karta_teryt(sciezka, teryt, gmina, woj="zachodniopomorskie", powiat="białogardzki"):
    return _baza(sciezka, "CREATE TABLE karty (id INTEGER PRIMARY KEY, teryt_siedziby TEXT,"
                          " gmina TEXT, wojewodztwo TEXT, powiat TEXT)",
                 "INSERT INTO karty VALUES (1, '%s', '%s', '%s', '%s')" % (teryt, gmina, woj, powiat))


def test_teryt_niezgodnosc_zastana_to_uwaga(tmp_path):
    simc, terc = _rejestry(tmp_path)
    biez = _karta_teryt(tmp_path / "b.db", "3201011", "Kołobrzeg")
    kand = _karta_teryt(tmp_path / "k.db", "3201011", "Kołobrzeg")
    zarzuty, uwaga = bramka_bazy.zarzuty_teryt(kand, simc=simc, terc=terc, biezaca=biez)
    assert zarzuty == [] and "stan zastany" in uwaga


def test_teryt_kod_nadany_przy_pustej_nazwie_to_brak_nazwy(tmp_path):
    simc, terc = _rejestry(tmp_path)
    biez = _karta_teryt(tmp_path / "b.db", "", "", woj="", powiat="")
    kand = _karta_teryt(tmp_path / "k.db", "3201011", "", woj="", powiat="")
    zarzuty, uwaga = bramka_bazy.zarzuty_teryt(kand, simc=simc, terc=terc, biezaca=biez)
    assert zarzuty == [] and "brak nazwy" in uwaga and "gmina 1" in uwaga


def test_teryt_kod_nadany_przy_niezgodnej_nazwie_to_sygnal(tmp_path):
    simc, terc = _rejestry(tmp_path)
    biez = _karta_teryt(tmp_path / "b.db", "", "Białogard-Miasto")
    kand = _karta_teryt(tmp_path / "k.db", "3201011", "Białogard-Miasto")
    zarzuty, uwaga = bramka_bazy.zarzuty_teryt(kand, simc=simc, terc=terc, biezaca=biez)
    assert zarzuty == [] and "sygnał do weryfikacji" in uwaga


def test_teryt_zmieniona_nazwa_niezgodna_to_zarzut(tmp_path):
    simc, terc = _rejestry(tmp_path)
    biez = _karta_teryt(tmp_path / "b.db", "3201011", "Białogard")
    kand = _karta_teryt(tmp_path / "k.db", "3201011", "Kołobrzeg")
    zarzuty, _ = bramka_bazy.zarzuty_teryt(kand, simc=simc, terc=terc, biezaca=biez)
    assert any("gminy" in z for z in zarzuty)


def test_teryt_oprozniona_nazwa_to_zarzut(tmp_path):
    simc, terc = _rejestry(tmp_path)
    biez = _karta_teryt(tmp_path / "b.db", "3201011", "Białogard")
    kand = _karta_teryt(tmp_path / "k.db", "3201011", "")
    zarzuty, _ = bramka_bazy.zarzuty_teryt(kand, simc=simc, terc=terc, biezaca=biez)
    assert any("gminy" in z for z in zarzuty)


# ── warta 91: kandydat = źródło prawdy + zestaw ────────────────────────────

def _kandydat_ze_zrodla(tmp_path, monkeypatch):
    korzen = _zrodlo(tmp_path)
    monkeypatch.setattr(ustawienia, "ZRODLO_PRAWDY", Path(korzen))
    monkeypatch.setattr(bramka_bazy, "KATALOG_KANDYDATA", tmp_path / "kandydat")
    zestaw = tmp_path / "zestaw.jsonl"
    _zapisz_zestaw(zestaw, [{"id_zmiany": "z1", "tabela": "karty", "klucz": 1, "pole": "nip",
                             "przed": "1112223344", "po": "9998887766", "autor": "próba"}])
    kand = tmp_path / "kandydat.db"
    zbuduj_kandydata(zestaw, kand, korzen=korzen, robocze=tmp_path / "kandydat")
    return kand, zestaw


def test_warta_91_z_zestawem_zgodna(tmp_path, monkeypatch):
    kand, zestaw = _kandydat_ze_zrodla(tmp_path, monkeypatch)
    zarzuty, uwaga = bramka_bazy.zarzuty_zrodla_prawdy(kand, zestaw=zestaw)
    assert zarzuty == [] and "naniesionych 1" in uwaga
    # Bez zestawu ta sama baza różni się od źródła — zestaw nie jest jeszcze w źródle.
    zarzuty_bez, _ = bramka_bazy.zarzuty_zrodla_prawdy(kand)
    assert any("tabela karty" in z for z in zarzuty_bez)


def test_warta_91_z_zestawem_lapie_zmiane_spoza_zestawu(tmp_path, monkeypatch):
    kand, zestaw = _kandydat_ze_zrodla(tmp_path, monkeypatch)
    pb.wykonaj(kand, "UPDATE karty SET telefon='+48 22 000 00 00' WHERE id=2")
    zarzuty, _ = bramka_bazy.zarzuty_zrodla_prawdy(kand, zestaw=zestaw)
    assert any("tabela karty" in z for z in zarzuty)


def test_warta_91_dziennik_biegow_przyjmuje_stempel_nie_ubytek(tmp_path):
    kand = pb.zbuduj_pelna(tmp_path / "kand.db")
    zrodlowa = pb.kopiuj(kand, tmp_path / "zrodlowa.db")

    def buduj(cel):
        pb.kopiuj(zrodlowa, Path(cel))
        return Path(cel)

    pb.wykonaj(kand, "INSERT INTO biegi_aktualizacji (id, wartosc) VALUES (2, 'stempel')")
    zarzuty, uwaga = bramka_bazy.zarzuty_zrodla_prawdy(kand, buduj=buduj)
    assert zarzuty == [] and "stempel" in uwaga
    pb.wykonaj(kand, "DELETE FROM biegi_aktualizacji WHERE id=1")
    zarzuty, _ = bramka_bazy.zarzuty_zrodla_prawdy(kand, buduj=buduj)
    assert any("biegi_aktualizacji" in z for z in zarzuty)


# ── wykaz świadomych zmian ─────────────────────────────────────────────────

ZMIANY = {"powiazania": {"biezaca": 10, "kandydat": 9, "tresc_zmieniona": True},
          "wlasciwosc_rzeczowa": {"biezaca": -1, "kandydat": 3, "tresc_zmieniona": True}}


def _dekl(tabela, biezaca, kandydat):
    return {"tabela": tabela, "biezaca": biezaca, "kandydat": kandydat,
            "klasa": "próba", "powod": "próba"}


def test_tabele_zadeklarowane_rozliczone():
    zarzuty, uwagi, rozliczone = swiadome_zmiany.rozlicz_tabele(
        [_dekl("powiazania", 10, 9), _dekl("wlasciwosc_rzeczowa", None, 3)], ZMIANY)
    assert zarzuty == [] and uwagi == []
    assert {r["tabela"]: r["roznica"] for r in rozliczone} == {"powiazania": -1,
                                                               "wlasciwosc_rzeczowa": 3}


def test_tabela_niezadeklarowana_albo_inna_liczba_to_zarzut():
    zarzuty, _, _ = swiadome_zmiany.rozlicz_tabele([_dekl("powiazania", 10, 8)], ZMIANY)
    assert any("niezgodna z wykazem" in z and "powiazania" in z for z in zarzuty)
    assert any("spoza wykazu" in z and "wlasciwosc_rzeczowa" in z for z in zarzuty)


def test_deklaracja_bez_zmiany_to_uwaga():
    _, uwagi, _ = swiadome_zmiany.rozlicz_tabele(
        [_dekl("powiazania", 10, 9), _dekl("wlasciwosc_rzeczowa", None, 3),
         _dekl("rachunki", 5, 4)], ZMIANY)
    assert uwagi == ["zadeklarowana zmiana tabeli rachunki nie wystąpiła"]


def test_schemat_tylko_przy_zgodnych_odciskach():
    dekl = {"biezaca": "a", "kandydat": "b", "klasa": "schemat", "powod": "pkt 36"}
    assert swiadome_zmiany.rozlicz_schemat(dekl, "a", "b")[0] == []
    assert swiadome_zmiany.rozlicz_schemat(dekl, "a", "c")[0]
    assert swiadome_zmiany.rozlicz_schemat(None, "a", "b")[0]


def test_jednostka_tylko_przy_zgodnych_odciskach_obu_stron(tmp_path):
    zarzut = "jednostka systemd rozjechana z działającą: u.service"
    dekl = {"jednostki": [{"nazwa": "u.service", "odcisk_repo": "r1",
                           "odcisk_dzialajacej": "d1", "klasa": "k", "powod": "p"}]}
    zostaja, _, rozliczone = swiadome_zmiany.rozlicz_zarzuty_uslug(
        [zarzut], dekl, {"u.service": ("r1", "d1")})
    assert zostaja == [] and rozliczone[0]["nazwa"] == "u.service"
    zostaja, uwagi, _ = swiadome_zmiany.rozlicz_zarzuty_uslug(
        [zarzut], dekl, {"u.service": ("r2", "d1")})
    assert zostaja and "niezgodne z wykazem" in zostaja[0] and uwagi == []


def test_pozostalosc_tylko_przy_zgodnej_sumie(tmp_path):
    plik = tmp_path / "u.service.przed-procesami"
    plik.write_text("stare\n", encoding="utf-8")
    zarzut = "pozostałość jednostki w /etc do usunięcia (pkt 61): %s" % plik
    dekl = {"pozostalosci": [{"plik": str(plik), "sha256": swiadome_zmiany.sha256_pliku(str(plik)),
                              "klasa": "stan zastany", "powod": "pakiet przełączenia"}]}
    assert swiadome_zmiany.rozlicz_zarzuty_uslug([zarzut], dekl, {})[0] == []
    plik.write_text("zmienione\n", encoding="utf-8")
    assert swiadome_zmiany.rozlicz_zarzuty_uslug([zarzut], dekl, {})[0]


def test_wpis_bez_powodu_odrzucony(tmp_path):
    plik = tmp_path / "s.json"
    plik.write_text(json.dumps({"tabele": [{"tabela": "t", "biezaca": 1, "kandydat": 2,
                                            "klasa": "k"}]}), encoding="utf-8")
    _, bledy = swiadome_zmiany.wczytaj(plik)
    assert bledy and "powod" in bledy[0]


def test_odciski_jednostek_z_obu_stron(tmp_path):
    plik = tmp_path / "u.service"
    plik.write_text("# komentarz\n[Service]\nExecStart=/a\n", encoding="utf-8")
    odciski = bramka_bazy.odciski_jednostek(cat=lambda n: "[Service]\nExecStart=/a\n",
                                            pliki=[plik], dropiny=lambda p: [])
    repo, dzialajaca = odciski["u.service"]
    assert repo == dzialajaca


def _main(tmp_path, monkeypatch, *dodatki, podmiany=None):
    tmp_path.mkdir(parents=True, exist_ok=True)
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    _wycisz_warty(monkeypatch)
    for nazwa, zastepca in (podmiany or {}).items():
        monkeypatch.setattr(bramka_bazy, nazwa, zastepca)
    wynik = tmp_path / "w.json"
    monkeypatch.setattr(sys, "argv", ["bramka", "--kandydat", str(kand), "--biezaca", str(biez),
                                      "--bez-testow", "--wynik", str(wynik), *dodatki])
    bramka_bazy.main()
    return json.loads(wynik.read_text(encoding="utf-8"))


def test_wykaz_w_trybie_bieg_to_zarzut(tmp_path, monkeypatch):
    plik = tmp_path / "s.json"
    plik.write_text("{}", encoding="utf-8")
    dane = _main(tmp_path, monkeypatch, "--tryb", "bieg", "--swiadome-zmiany", str(plik))
    assert dane["werdykt"] == "czerwony"
    assert any("wyłącznie w trybie wydanie" in z for z in dane["zarzuty"])


def test_wykaz_rozlicza_zmiane_tabeli_w_wydaniu(tmp_path, monkeypatch):
    podmiany = {"porownanie": lambda *a: ([], [], {}, False),
                "raport_zmian_tabel": lambda *a: dict(ZMIANY)}
    plik = tmp_path / "s.json"
    plik.write_text(json.dumps({"tabele": [_dekl("powiazania", 10, 9),
                                           _dekl("wlasciwosc_rzeczowa", None, 3)]}),
                    encoding="utf-8")
    dane = _main(tmp_path / "a", monkeypatch, "--tryb", "wydanie", "--swiadome-zmiany",
                 str(plik), podmiany=podmiany)
    assert dane["werdykt"] == "zielony" and len(dane["swiadome"]) == 2
    plik.write_text(json.dumps({"tabele": [_dekl("powiazania", 10, 9)]}), encoding="utf-8")
    dane = _main(tmp_path / "b", monkeypatch, "--tryb", "wydanie", "--swiadome-zmiany",
                 str(plik), podmiany=podmiany)
    assert dane["werdykt"] == "czerwony"


# ── testy bramki w piaskownicy położeń ─────────────────────────────────────

def test_srodowisko_testow_nie_dziedziczy_polozen(tmp_path):
    otoczenie = {"PATH": "/usr/bin", "DANACO_INSTYTUCJE_DANE": "/prawdziwe/dane",
                 "DANACO_INSTYTUCJE_WYDANIA": "/prawdziwe/wydania",
                 "DANACO_INSTYTUCJE_USLUGA": "/prawdziwe/usluga"}
    wynik = bramka_bazy.srodowisko_testow(otoczenie, tmp_path)
    assert wynik["PATH"] == "/usr/bin"
    assert "DANACO_INSTYTUCJE_USLUGA" not in wynik
    for nazwa in bramka_bazy.ZMIENNE_POLOZEN:
        assert wynik["DANACO_INSTYTUCJE_" + nazwa].startswith(str(tmp_path))
