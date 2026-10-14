"""Warty bramki — części 1, runda 2 (pozycje 3, 4, 5, 29, 35, 61, 69, 86, 91, 101).

Bazy syntetyczne, żeby warta była sprawdzona co do zachowania, nie stanu produkcji.
Każda warta ma przypadek zgodny (cisza) i przypadek naruszenia (zarzut); dołożono
przypadki z zarzutów weryfikatora Z1–Z9.
"""
import sqlite3
from pathlib import Path
from kod.aktualizacja import bramka_bazy
from kod.aktualizacja.testy import przybory_bazy as pb


def _polacz(sciezka: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{sciezka}?mode=ro", uri=True)


# ── pkt 35: odcisk schematu z pełnej treści sqlite_master ──────────────────

def test_odcisk_schematu_lapie_zmiane_check(tmp_path):
    a = sqlite3.connect(tmp_path / "a.db")
    a.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nip TEXT CHECK(length(nip)=10))")
    b = sqlite3.connect(tmp_path / "b.db")
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nip TEXT CHECK(length(nip)=9))")
    assert bramka_bazy.odcisk_schematu(a) != bramka_bazy.odcisk_schematu(b)


def test_odcisk_schematu_stabilny(tmp_path):
    a = sqlite3.connect(tmp_path / "a.db")
    a.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT)")
    b = sqlite3.connect(tmp_path / "b.db")
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT)")
    assert bramka_bazy.odcisk_schematu(a) == bramka_bazy.odcisk_schematu(b)


# ── pkt 3 / Z1: „bez zmian" ustępuje przy zmianie treści dowolnej tabeli ─────

def test_bez_zmian_gdy_bazy_identyczne(tmp_path):
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    *_, pusty = bramka_bazy.porownanie(_polacz(kand), _polacz(biez))
    assert pusty is True


def test_zmiana_komorki_telefon_nie_jest_bez_zmian(tmp_path):
    """Z1: sama zmiana komorki.telefon musi zdjąć werdykt „bez zmian" (bieg pkt 93)."""
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "UPDATE komorki SET telefon='+48 94 999 99 99' WHERE id=1")
    *_, pusty = bramka_bazy.porownanie(_polacz(kand), _polacz(biez))
    assert pusty is False


def test_zmiana_osoby_nazwisko_nie_jest_bez_zmian(tmp_path):
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "UPDATE osoby SET nazwisko='Zmieniona' WHERE id=1")
    *_, pusty = bramka_bazy.porownanie(_polacz(kand), _polacz(biez))
    assert pusty is False


def test_zmiana_osoby_funkcyjnej_nie_jest_bez_zmian(tmp_path):
    """Z1: warstwa zastana (osoby_funkcyjne) w odcisku."""
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "UPDATE osoby_funkcyjne SET nazwisko='Inny' WHERE id=1")
    *_, pusty = bramka_bazy.porownanie(_polacz(kand), _polacz(biez))
    assert pusty is False


def test_odciski_tabel_obejmuja_warstwe_zastana():
    assert "osoby_funkcyjne" in bramka_bazy.TABELE_ODCISKU
    assert "urzedy_rachunki" in bramka_bazy.TABELE_ODCISKU
    assert "jednostki_identyfikatory" in bramka_bazy.TABELE_ODCISKU


# ── pkt 3 / Z2: zakres biegu jako lista pól dozwolonych ─────────────────────

def test_zakres_biegu_telefon_wolno(tmp_path):
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "UPDATE karty SET telefon='+48 94 999 99 99' WHERE id=1")
    assert bramka_bazy.zarzuty_zakresu_biegu(kand, biez) == []


def test_zakres_biegu_karty_rodzaj_zarzut(tmp_path):
    """Z2: UPDATE karty SET rodzaj='X' → zarzut (kolumna spoza zakresu)."""
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "UPDATE karty SET rodzaj='X' WHERE id=1")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakresu_biegu(kand, biez))
    assert "karty.rodzaj" in zarzuty


def test_zakres_biegu_komorki_nazwa_numer_zarzut(tmp_path):
    """Z2: UPDATE komorki SET nazwa, numer → zarzut (bieg nie rusza nazw i numerów)."""
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "UPDATE komorki SET nazwa='X', numer='XIX' WHERE id=1")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakresu_biegu(kand, biez))
    assert "komorki.nazwa" in zarzuty and "komorki.numer" in zarzuty


def test_zakres_biegu_wydzialy_nazwa_zarzut(tmp_path):
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "UPDATE wydzialy SET nazwa='Inna' WHERE id=1")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakresu_biegu(kand, biez))
    assert "wydzialy.nazwa" in zarzuty


def test_zakres_biegu_struktura_zarzut(tmp_path):
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "INSERT INTO karty (id, nazwa) VALUES (2, 'Nowa karta')")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakresu_biegu(kand, biez))
    assert "strukturę" in zarzuty


# ── pkt 86 / Z3: warta zakazu usuwania ──────────────────────────────────────

def test_zakaz_usuwania_komorki_telefon_w_pustke(tmp_path):
    """Z3a: opróżnienie pola spoza kart (komorki.telefon) też jest zarzutem."""
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "UPDATE komorki SET telefon='' WHERE id=1")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakazu_usuwania(kand, biez))
    assert "opróżnił" in zarzuty


def test_zakaz_usuwania_urzedy_nip_w_pustke(tmp_path):
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "UPDATE urzedy SET nip='' WHERE id=1")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakazu_usuwania(kand, biez))
    assert "opróżnił" in zarzuty


def test_zakaz_usuwania_osoby_nazwisko_w_pustke(tmp_path):
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "UPDATE osoby SET nazwisko='' WHERE id=1")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakazu_usuwania(kand, biez))
    assert "opróżnił" in zarzuty


def test_zakaz_usuwania_drop_tabeli_zarzut(tmp_path):
    """Z3b: tabela obecna w bieżącej, a usunięta w kandydacie → zarzut."""
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "DROP TABLE opisy_rodzajow")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakazu_usuwania(kand, biez))
    assert "usunął całą tabelę opisy_rodzajow" in zarzuty


def test_zakaz_usuwania_ubytek_wierszy(tmp_path):
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "DELETE FROM osoby WHERE id=1")
    zarzuty = " ".join(bramka_bazy.zarzuty_zakazu_usuwania(kand, biez))
    assert "usunął wiersze" in zarzuty


def test_zakaz_usuwania_cisza_przy_podmianie(tmp_path):
    biez = pb.zbuduj_pelna(tmp_path / "biez.db")
    kand = pb.kopiuj(biez, tmp_path / "kand.db")
    pb.wykonaj(kand, "UPDATE komorki SET telefon='+48 94 999 99 99' WHERE id=1")
    assert bramka_bazy.zarzuty_zakazu_usuwania(kand, biez) == []


# ── pkt 91 / Z4: produkcja == zbudowane ze źródła prawdy ────────────────────

def test_zrodlo_prawdy_zgodne(tmp_path):
    kand = pb.zbuduj_pelna(tmp_path / "kand.db")

    def buduj(cel):
        return pb.kopiuj(kand, Path(cel))

    zarzuty, uwaga = bramka_bazy.zarzuty_zrodla_prawdy(kand, buduj=buduj)
    assert zarzuty == [] and uwaga is None


def test_zrodlo_prawdy_rozjazd(tmp_path):
    kand = pb.zbuduj_pelna(tmp_path / "kand.db")

    def buduj(cel):
        pb.kopiuj(kand, Path(cel))
        pb.wykonaj(Path(cel), "UPDATE karty SET telefon='+48 94 000 00 00' WHERE id=1")
        return Path(cel)

    zarzuty, _ = bramka_bazy.zarzuty_zrodla_prawdy(kand, buduj=buduj)
    assert any("źródła prawdy" in z for z in zarzuty)


def test_zrodlo_prawdy_tabela_tylko_po_jednej_stronie(tmp_path):
    """Z4b: atrapa źródła bez tabeli karty → zarzut, nie cisza."""
    kand = pb.zbuduj_pelna(tmp_path / "kand.db")

    def buduj(cel):
        pb.kopiuj(kand, Path(cel))
        pb.wykonaj(Path(cel), "DROP TABLE karty")
        return Path(cel)

    zarzuty, _ = bramka_bazy.zarzuty_zrodla_prawdy(kand, buduj=buduj)
    assert any("karty" in z and "nieobecna" in z for z in zarzuty)


def test_zrodlo_prawdy_blad_budowy_zarzut(tmp_path):
    """Z4c: błąd budowy (nie brak katalogu) jest zarzutem, nie cichą uwagą."""
    kand = pb.zbuduj_pelna(tmp_path / "kand.db")

    def buduj(cel):
        raise RuntimeError("zepsuty moduł")

    zarzuty, uwaga = bramka_bazy.zarzuty_zrodla_prawdy(kand, buduj=buduj)
    assert uwaga is None and any("nie powiodła" in z for z in zarzuty)


def test_zrodlo_prawdy_uwaga_gdy_brak_katalogu(tmp_path, monkeypatch):
    """Z4c: uwaga wyłącznie wtedy, gdy nie ma katalogu kod/zrodlo."""
    kand = pb.zbuduj_pelna(tmp_path / "kand.db")
    monkeypatch.setattr(bramka_bazy, "KATALOG_ZRODLA", tmp_path / "nie-ma-zrodla")
    zarzuty, uwaga = bramka_bazy.zarzuty_zrodla_prawdy(kand)
    assert zarzuty == [] and uwaga and "nie wpięte" in uwaga


def test_zrodlo_prawdy_robocze_w_projekcie(monkeypatch):
    """Z4d: domyślny katalog roboczy leży wewnątrz projektu, nie w /tmp.

    Położenie domyślne liczone bez otoczenia: pod bramką zmienna
    `DANACO_INSTYTUCJE_KANDYDAT` wskazuje piaskownicę testów, a w katalogu pracy
    gałęzi — warstwę roboczą projektu, która nie leży pod korzeniem gałęzi.
    """
    monkeypatch.setattr(bramka_bazy, "_UST", None)
    monkeypatch.delenv("DANACO_INSTYTUCJE_KANDYDAT", raising=False)
    domyslny = bramka_bazy._polozenie("KATALOG_KANDYDATA", "DANACO_INSTYTUCJE_KANDYDAT",
                                      bramka_bazy.KORZEN / "kandydat")
    assert str(domyslny).startswith(str(bramka_bazy.KORZEN))
    assert not str(bramka_bazy.KATALOG_KANDYDATA).startswith("/tmp")


# ── pkt 69: KOLEJNOSC zgodna z plikami w kod/korekty ───────────────────────

def test_kolejnosc_korekt_zgodna_z_repozytorium():
    assert bramka_bazy.zarzuty_kolejnosci_korekt() == []


# ── pkt 29 / Z5: warta TERYT (TERC + SIMC) ─────────────────────────────────

def _rejestry_teryt(tmp_path, gmina="Białogard", powiat="białogardzki",
                    wojewodztwo="ZACHODNIOPOMORSKIE"):
    terc = tmp_path / "terc.csv"
    terc.write_text(
        "WOJ;POW;GMI;RODZ;NAZWA;NAZWA_DOD;STAN_NA\n"
        "32;;;;%s;;2026-01-01\n"
        "32;01;;;%s;;2026-01-01\n"
        "32;01;01;1;%s;;2026-01-01\n" % (wojewodztwo, powiat, gmina),
        encoding="utf-8")
    simc = tmp_path / "simc.csv"
    simc.write_text(
        "WOJ;POW;GMI;RODZ_GMI;RM;MZ;NAZWA;SYM;SYMPOD;STAN_NA\n"
        "32;01;01;1;96;01;Białogard;0949690;0949690;2026-01-01\n",
        encoding="utf-8")
    return simc, terc


def _baza_karty_teryt(sciezka, **nadpisz):
    pola = {"teryt_siedziby": "3201011", "gmina": "Białogard",
            "wojewodztwo": "zachodniopomorskie", "powiat": "białogardzki",
            "teryt_miejscowosci": "0949690"}
    pola.update(nadpisz)
    b = sqlite3.connect(sciezka)
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, teryt_siedziby TEXT,"
              " gmina TEXT, wojewodztwo TEXT, powiat TEXT, teryt_miejscowosci TEXT)")
    b.execute("INSERT INTO karty (id, teryt_siedziby, gmina, wojewodztwo, powiat,"
              " teryt_miejscowosci) VALUES (1,?,?,?,?,?)",
              (pola["teryt_siedziby"], pola["gmina"], pola["wojewodztwo"],
               pola["powiat"], pola["teryt_miejscowosci"]))
    b.commit()
    return b


def test_teryt_bialogard_bez_zarzutu(tmp_path):
    simc, terc = _rejestry_teryt(tmp_path)
    baza = _baza_karty_teryt(tmp_path / "b.db")
    zarzuty, uwaga = bramka_bazy.zarzuty_teryt(baza, simc=simc, terc=terc)
    assert zarzuty == [] and uwaga is None


def test_teryt_zla_gmina_zarzut(tmp_path):
    simc, terc = _rejestry_teryt(tmp_path)
    baza = _baza_karty_teryt(tmp_path / "b.db", gmina="Kołobrzeg")
    zarzuty, _ = bramka_bazy.zarzuty_teryt(baza, simc=simc, terc=terc)
    assert any("gminy" in z for z in zarzuty)


def test_teryt_zly_powiat_zarzut(tmp_path):
    simc, terc = _rejestry_teryt(tmp_path)
    baza = _baza_karty_teryt(tmp_path / "b.db", powiat="kołobrzeski")
    zarzuty, _ = bramka_bazy.zarzuty_teryt(baza, simc=simc, terc=terc)
    assert any("powiat" in z for z in zarzuty)


def test_teryt_kod_spoza_terc_zarzut(tmp_path):
    simc, terc = _rejestry_teryt(tmp_path)
    baza = _baza_karty_teryt(tmp_path / "b.db", teryt_siedziby="9999999")
    zarzuty, _ = bramka_bazy.zarzuty_teryt(baza, simc=simc, terc=terc)
    assert any("TERC" in z and "spoza" in z for z in zarzuty)


def test_teryt_miejscowosc_spoza_simc_zarzut(tmp_path):
    simc, terc = _rejestry_teryt(tmp_path)
    baza = _baza_karty_teryt(tmp_path / "b.db", teryt_miejscowosci="9999999")
    zarzuty, _ = bramka_bazy.zarzuty_teryt(baza, simc=simc, terc=terc)
    assert any("SIMC" in z and "spoza" in z for z in zarzuty)


def test_teryt_brak_rejestru_to_uwaga(tmp_path):
    baza = _baza_karty_teryt(tmp_path / "b.db")
    zarzuty, uwaga = bramka_bazy.zarzuty_teryt(
        baza, simc=tmp_path / "brak-s.csv", terc=tmp_path / "brak-t.csv")
    assert zarzuty == [] and uwaga and "niewpięty" in uwaga


# ── pkt 61 / Z6: warta jednostek systemd (git ls-files) ────────────────────

def test_systemd_obejmuje_jednostke_api():
    """Z6: warta widzi każdą jednostkę repozytorium, nie tylko katalog systemd."""
    pliki = bramka_bazy._jednostki_repo()
    nazwy = {bramka_bazy._nazwa_jednostki(p) for p in pliki}
    assert "danaco-instytucje-api.service" in nazwy
    assert "danaco-instytucje-szukaj.service" in nazwy  # z .wzor


def test_systemd_zgodna(tmp_path):
    plik = tmp_path / "u.service"
    plik.write_text("[Service]\nExecStart=/a\n", encoding="utf-8")
    zarzuty, _ = bramka_bazy.zarzuty_jednostek_systemd(
        cat=lambda n: "[Service]\nExecStart=/a\n", pliki=[plik])
    assert zarzuty == []


def test_systemd_rozjazd(tmp_path):
    plik = tmp_path / "u.service"
    plik.write_text("[Service]\nExecStart=/a\n", encoding="utf-8")
    zarzuty, _ = bramka_bazy.zarzuty_jednostek_systemd(
        cat=lambda n: "[Service]\nExecStart=/co/innego\n", pliki=[plik])
    assert any("rozjechana" in z for z in zarzuty)


def test_systemd_nieobecna_to_uwaga(tmp_path):
    plik = tmp_path / "u.service"
    plik.write_text("[Service]\nExecStart=/a\n", encoding="utf-8")
    zarzuty, uwaga = bramka_bazy.zarzuty_jednostek_systemd(cat=lambda n: None, pliki=[plik])
    assert zarzuty == [] and uwaga and "nieobecne" in uwaga


def test_wzor_odwzorowany_na_nazwe_jednostki(tmp_path):
    plik = tmp_path / "danaco-instytucje-szukaj.service.wzor"
    assert bramka_bazy._nazwa_jednostki(plik) == "danaco-instytucje-szukaj.service"


def test_porownanie_jednostki_pomija_komentarze():
    a = "# /etc/…\n[Service]\nExecStart=/a\n"
    b = "[Service]\n# inny komentarz\nExecStart=/a\n"
    assert bramka_bazy.porownaj_jednostke(a, b)


# ── pkt 101 / Z8: warta jednego formatu pola ────────────────────────────────

def _baza_kontakt(sciezka, tabela="karty", **pola):
    b = sqlite3.connect(sciezka)
    b.execute("CREATE TABLE %s (id INTEGER PRIMARY KEY, nip TEXT, regon TEXT,"
              " teryt_siedziby TEXT, telefon TEXT, faks TEXT, email TEXT)" % tabela)
    kol = ["id"] + list(pola)
    b.execute("INSERT INTO %s (%s) VALUES (%s)"
              % (tabela, ",".join(kol), ",".join("?" * len(kol))),
              [1] + [pola[k] for k in pola])
    b.commit()
    return b


def test_formaty_bledny_telefon_i_nip(tmp_path):
    baza = _baza_kontakt(tmp_path / "b.db", telefon="22 999 99 99", nip="521-319-90-92")
    zarzuty = " ".join(bramka_bazy.zarzuty_formatow(baza))
    assert "telefon" in zarzuty and "nip" in zarzuty


def test_formaty_telefon_wielokrotny_ok(tmp_path):
    baza = _baza_kontakt(tmp_path / "b.db", telefon="+48 22 270 70 69; +48 660 558 097")
    assert bramka_bazy.zarzuty_formatow(baza) == []


def test_formaty_separator_bez_odstepu_zarzut(tmp_path):
    """Z8: „; " bez odstępu (średnik sklejony) → zarzut."""
    baza = _baza_kontakt(tmp_path / "b.db", telefon="+48 22 270 70 69;+48 22 270 70 70")
    assert any("telefon" in z for z in bramka_bazy.zarzuty_formatow(baza))


def test_formaty_odstep_na_brzegu_zarzut(tmp_path):
    """Z8: wartość z odstępem na brzegu → zarzut (bez obcinania)."""
    baza = _baza_kontakt(tmp_path / "b.db", telefon="+48 22 270 70 69 ")
    assert any("telefon" in z for z in bramka_bazy.zarzuty_formatow(baza))


def test_formaty_faks_w_komorki_zarzut(tmp_path):
    """Z8: faks i telefon sprawdzane także w komorki."""
    baza = _baza_kontakt(tmp_path / "b.db", tabela="komorki", faks="12345", telefon="0 0 0")
    zarzuty = " ".join(bramka_bazy.zarzuty_formatow(baza))
    assert "komorki.faks" in zarzuty and "komorki.telefon" in zarzuty


def test_formaty_email_bledny_zarzut(tmp_path):
    baza = _baza_kontakt(tmp_path / "b.db", email="bezmalpy.example.pl")
    assert any("email" in z for z in bramka_bazy.zarzuty_formatow(baza))


def test_formaty_email_wielokrotny_ok(tmp_path):
    baza = _baza_kontakt(tmp_path / "b.db", email="a@sr.gov.pl; b@sr.gov.pl")
    assert bramka_bazy.zarzuty_formatow(baza) == []


# ── pkt 5: cztery ciche warty zgłaszają zarzut ─────────────────────────────

def test_warstwa_prawna_brak_tabeli_zarzut(tmp_path):
    b = sqlite3.connect(tmp_path / "b.db")
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY)")
    zarzuty = bramka_bazy.zarzuty_warstwy_prawnej(b)
    assert any("nieczytelna" in z for z in zarzuty)


def test_dokumentacja_brak_narzedzia_zarzut(tmp_path, monkeypatch):
    monkeypatch.setattr(bramka_bazy, "ODSWIEZ_LICZBY", tmp_path / "nie-ma.py")
    zarzuty = bramka_bazy.zarzuty_dokumentacji(tmp_path / "kand.db")
    assert any("brak narzędzia" in z for z in zarzuty)


def test_rozjazd_licznikow_katalog_nieczytelny(tmp_path):
    b = sqlite3.connect(tmp_path / "b.db")
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, tree TEXT)")
    assert bramka_bazy.rozjazd_licznikow(b) == -1


def test_odcisk_pelnotekstowy_nieczytelny(tmp_path):
    b = sqlite3.connect(tmp_path / "b.db")
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY)")
    assert bramka_bazy.odcisk_pelnotekstowy(b) == -1


# ── pkt 4 / Z7: automatyka zależna, ścieżki z rejestru ─────────────────────

def test_polecenie_testow_obecne():
    polecenie, srodowisko, etykieta = bramka_bazy.polecenie_testow(True)
    assert polecenie == [bramka_bazy.PYTEST] and etykieta == "obecne" and srodowisko == {}


def test_polecenie_testow_odtworzone():
    polecenie, srodowisko, etykieta = bramka_bazy.polecenie_testow(False)
    assert "run" in polecenie and "--frozen" in polecenie and etykieta == "odtworzone"


def test_sciezki_uv_z_rejestru():
    """Z7: uv z PATH albo ze znanej ścieżki, katalogi uv tylko zapisywalne.

    Po przeprowadzce katalogów (10.2026) położenie uv zależy od maszyny: na
    danaco-nexus jest w PATH, na danaco-server nie ma go wcale (testy idą wtedy
    zdalnie). Sprawdzamy więc regułę, nie jedną ścieżkę na sztywno.
    """
    import shutil  # noqa: PLC0415
    assert bramka_bazy.UV == (shutil.which("uv") or bramka_bazy.UV)
    for sciezka in bramka_bazy.SRODOWISKO_UV.values():
        assert bramka_bazy._zapisywalny(sciezka), sciezka


def test_testy_zdalne_przy_braku_narzedzi(tmp_path, monkeypatch):
    """Bez pytest i bez uv bramka woła testy_zdalne.sh na hoście z narzędziami."""
    monkeypatch.setattr(bramka_bazy, "PYTEST", str(tmp_path / "brak-pytest"))
    monkeypatch.setattr(bramka_bazy, "UV", str(tmp_path / "brak-uv"))
    monkeypatch.setattr(bramka_bazy.shutil, "which", lambda _n: None)
    monkeypatch.setattr(bramka_bazy, "TESTY_HOST", "host-narzedzi")
    (tmp_path / "testy_zdalne.sh").write_text("", encoding="utf-8")
    monkeypatch.setattr(bramka_bazy, "TESTY_ZDALNE", tmp_path / "testy_zdalne.sh")
    wywolania = []

    def uruchom(polecenie, srodowisko, katalogi):
        wywolania.append(polecenie)
        return 0, "5 passed in 0.1s", None

    zarzuty, stan = bramka_bazy.wynik_testow(uruchom=uruchom)
    assert zarzuty == [] and stan == {"srodowisko": "zdalne", "przebieglo": 5}
    assert wywolania == [["bash", str(bramka_bazy.TESTY_ZDALNE), "host-narzedzi"]]


def test_testy_zdalne_bez_polaczenia_to_zarzut(tmp_path, monkeypatch):
    monkeypatch.setattr(bramka_bazy, "PYTEST", str(tmp_path / "brak-pytest"))
    monkeypatch.setattr(bramka_bazy, "UV", str(tmp_path / "brak-uv"))
    monkeypatch.setattr(bramka_bazy.shutil, "which", lambda _n: None)
    (tmp_path / "testy_zdalne.sh").write_text("", encoding="utf-8")
    monkeypatch.setattr(bramka_bazy, "TESTY_ZDALNE", tmp_path / "testy_zdalne.sh")
    zarzuty, stan = bramka_bazy.wynik_testow(
        uruchom=lambda *a: (3, "testy zdalne: brak połączenia z danaco-nexus", None))
    assert stan["srodowisko"] == "brak"
    assert any("nie udało się uruchomić testów" in z for z in zarzuty)


def _baza_skrytek(sciezka, **pola):
    b = sqlite3.connect(sciezka)
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, epuap TEXT, edoreczenia TEXT)")
    kol = ["id"] + list(pola)
    b.execute("INSERT INTO karty (%s) VALUES (%s)" % (",".join(kol), ",".join("?" * len(kol))),
              [1] + [pola[k] for k in pola])
    b.commit()
    return b


def test_skrytka_epuap_poprawna_przechodzi(tmp_path):
    """Trzy kształty spotykane w rejestrze i dwie skrytki naraz — wszystkie dobre."""
    for wartosc in ("/WAMBP", "/AgencjaBadMed/SkrytkaESP", "/UMKOLNO/Skrytka/Domy",
                    "/PUPBP/skrytka; /PUPBP/SkrytkaESP"):
        baza = _baza_skrytek(tmp_path / ("e-%s.db" % abs(hash(wartosc))), epuap=wartosc)
        assert bramka_bazy.zarzuty_formatow(baza) == [], wartosc


def test_skrytka_epuap_z_cudzego_pola_to_zarzut(tmp_path):
    """W polu skrytki trafiał się adres pocztowy, e-mail albo ścieżka z ukośnikiem
    odwrotnym — warta kształtu tych pól nie istniała do 21.09.2026."""
    for wartosc in ("30-015 Kraków, ul. Cieszyńska 2", "krakow.niemczuk@komornik.pl",
                    "KS_Robert_Sron\\domyslna", "/pwszns/"):
        baza = _baza_skrytek(tmp_path / ("z-%s.db" % abs(hash(wartosc))), epuap=wartosc)
        assert any("epuap" in z for z in bramka_bazy.zarzuty_formatow(baza)), wartosc


def test_adres_edoreczen_ksztaltem_ade(tmp_path):
    dobra = _baza_skrytek(tmp_path / "ade-ok.db", edoreczenia="AE:PL-78352-10900-VSIFW-32")
    assert bramka_bazy.zarzuty_formatow(dobra) == []
    zla = _baza_skrytek(tmp_path / "ade-zla.db", edoreczenia="PL-78352-10900-VSIFW-32")
    assert any("edoreczenia" in z for z in bramka_bazy.zarzuty_formatow(zla))
