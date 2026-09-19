"""Warty dołożone przy scaleniu: części 4, 5 i 7 w bramce części 1 (zmiany wymagane między częściami)."""

import sqlite3

from kod.aktualizacja import bramka_bazy
from kod.aktualizacja.systemd.sprawdz_jednostki import Rozjazd


def _baza(sciezka, nip, ade_oddzialu):
    b = sqlite3.connect(sciezka)
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, nip TEXT, regon TEXT,"
              " edoreczenia TEXT)")
    b.execute("INSERT INTO karty VALUES (1, 'Wojewódzki Inspektorat Testowy', '5213199092', '',"
              " 'AE:PL-11111-11111-AAAAA-11')")
    b.execute("INSERT INTO karty VALUES (2, 'Wojewódzki Inspektorat Testowy Oddział w Miastku',"
              " ?, '', ?)", (nip, ade_oddzialu))
    b.commit()
    return b


def test_nowa_bledna_suma_nip_to_zarzut_a_zastana_uwaga(tmp_path):
    zly = "5213199093"  # poprawny kształt, błędna cyfra kontrolna
    biez = _baza(tmp_path / "b.db", "5213199092", "AE:PL-11111-11111-AAAAA-11")
    kand = _baza(tmp_path / "k.db", zly, "AE:PL-11111-11111-AAAAA-11")
    zarzuty, uwagi = bramka_bazy.zarzuty_sum_i_skrzynek(kand, biez)
    assert any("karty.nip" in z and zly in z for z in zarzuty)
    zarzuty, uwagi = bramka_bazy.zarzuty_sum_i_skrzynek(kand, kand)
    assert zarzuty == [] and any("zastana" in u for u in uwagi)


def test_skrzynka_oddzialu_inna_niz_inspektoratu_to_zarzut(tmp_path):
    biez = _baza(tmp_path / "b.db", "5213199092", "AE:PL-11111-11111-AAAAA-11")
    kand = _baza(tmp_path / "k.db", "5213199092", "AE:PL-22222-22222-BBBBB-22")
    zarzuty, _ = bramka_bazy.zarzuty_sum_i_skrzynek(kand, biez)
    assert any("skrzynka e-Doręczeń oddziału" in z for z in zarzuty)


def test_pozostalosc_jednostki_to_zarzut_a_niewdrozona_uwaga():
    rozjazdy = [Rozjazd("a.service", "/etc/systemd/system/a.service.przed-procesami", "pozostalosc"),
                Rozjazd("b.service", "/etc/systemd/system/b.service", "brak_w_etc"),
                Rozjazd("c.service", "/etc/systemd/system/c.service", "rozna_tresc")]
    zarzuty, uwagi = bramka_bazy.zarzuty_pozostalosci_jednostek(rozjazdy)
    assert zarzuty == ["pozostałość jednostki w /etc do usunięcia (pkt 61): "
                       "/etc/systemd/system/a.service.przed-procesami"]
    assert uwagi and "b.service" in uwagi[0]


def test_warta_formatow_czesci_4_bez_podwojnych_zarzutow(tmp_path):
    b = sqlite3.connect(tmp_path / "f.db")
    b.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, telefon TEXT, telefon_dopisek TEXT)")
    b.execute("CREATE TABLE rejestr (id INTEGER PRIMARY KEY, telefony TEXT)")
    b.execute("INSERT INTO karty VALUES (1, '22 111 11 11', 'wew. 31')")
    b.execute("INSERT INTO rejestr VALUES (1, '22 111 11 11')")
    b.commit()
    zarzuty = bramka_bazy.zarzuty_formatow(b)
    assert sum("karty.telefon " in z for z in zarzuty) == 1       # raz, nie dwa razy
    assert any(z.startswith("rejestr.telefony") for z in zarzuty)  # kolumna spoza FORMATY_POL
    assert not any("telefon_dopisek" in z for z in zarzuty)       # dopisek nie jest numerem
