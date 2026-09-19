"""Pobieracz rejestrów adwokatów i radców (pkt 38, zarzut R5) — na zapisanych stronach.

Adwokaci: wyłuskanie adresu miejsca wykonywania zawodu z profilu (z numerem wpisu bez
względu na wielkość liter — R5a) i cytatu (R5e), zebranie odnośników profili z wykazu.
Radcowie: wiersze wykazu zbiorczego rejestrradcow.pl (R5c, R5f) i liczba stron (R5b).
Dowód stoi na **zapisanych prawdziwych stronach** obu rejestrów.
"""

import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "pobieranie"))

import pobierz_rejestry as pr  # noqa: E402

STRONY = Path(__file__).parent / "strony" / "rejestry"
ADW_PROFIL = (STRONY / "adwokat-profil.html").read_text(encoding="utf-8")
ADW_LISTA = (STRONY / "adwokat-lista.html").read_text(encoding="utf-8")
RAD_WYKAZ = (STRONY / "rejestrradcow-wykaz.html").read_text(encoding="utf-8")


# --- Adwokaci -----------------------------------------------------------------------

def test_lista_adwokatow_daje_slugi_profili():
    slugi = pr.slugi_adwokatow(ADW_LISTA)
    assert len(slugi) >= 50            # wykaz niesie co najmniej 50 profili na stronę
    assert "wyszukaj" not in slugi and "list" not in slugi
    assert "abram-grzegorz-43883" in slugi


def test_profil_adwokata_ma_adres_z_miejsca_wykonywania():
    rekord = pr.parsuj_adwokata(ADW_PROFIL, "https://rejestradwokatow.pl/adwokat/abram-grzegorz-43883")
    assert rekord["numer_wpisu"] == "WAW/Adw/3608"
    assert rekord["imie_nazwisko"].startswith("Abram Grzegorz")
    assert rekord["status"] == "Wykonujący zawód"
    assert rekord["miejsca_wykonywania"], "brak miejsca wykonywania"
    miejsce = rekord["miejsca_wykonywania"][0]
    assert miejsce["forma"] == "Kancelaria"
    assert miejsce["ulica"] == "Al. Jana Pawła II 27"
    assert miejsce["kod_miejscowosc"] == "00-867 Warszawa"
    assert "600356933" in miejsce["telefony"]
    # Dowód niesie URL profilu (zarzut R5): dane z rejestru, nie z bazy.
    assert "rejestradwokatow.pl/adwokat/" in rekord["dowod"]


def test_profil_adwokata_nie_bierze_adresu_izby_ani_korespondencji():
    """Adres wykonywania to Al. Jana Pawła II 27, nie adres korespondencji
    (Al. Jana Pawła II 22/39) ani adres izby (Al. Ujazdowskie 49)."""
    rekord = pr.parsuj_adwokata(ADW_PROFIL, "u")
    ulice = {m["ulica"] for m in rekord["miejsca_wykonywania"]}
    assert "Al. Ujazdowskie 49" not in ulice
    assert all("Ujazdowskie" not in u for u in ulice)


def test_numer_wpisu_bez_wzgledu_na_wielkosc_liter():
    """R5a: „(WAW/ADW/12106)" wersalikami też daje numer i nazwisko, nie pusto."""
    html = ("<html><h2>Kowalski Jan (WAW/ADW/12106)</h2>"
            "<h3>MIEJSCE WYKONYWANIA ZAWODU</h3>"
            '<div class="line_list_K"><div><strong>Kancelaria</strong><br>'
            "Kancelaria Adwokacka<br>Prosta 1<br>00-001 Warszawa<br></div></div>"
            "<h3>Izba adwokacka</h3></html>")
    rekord = pr.parsuj_adwokata(html, "https://rejestradwokatow.pl/adwokat/kowalski-jan-1")
    assert rekord["numer_wpisu"] == "WAW/ADW/12106"
    assert rekord["miejsca_wykonywania"]
    assert rekord["miejsca_wykonywania"][0]["ulica"] == "Prosta 1"


def test_rekord_adwokata_ma_cytat_z_adresem():
    """R5e: rekord z adresem niesie dosłowny cytat, a w cytacie jest adres."""
    rekord = pr.parsuj_adwokata(ADW_PROFIL, "u")
    assert rekord["cytat"], "brak cytatu"
    assert "00-867 Warszawa" in rekord["cytat"]
    assert "Jana Pawła II" in rekord["cytat"]


def test_profil_niepobrany_nie_trafia_do_postepu(tmp_path, monkeypatch):
    """R5a: profil, którego nie udało się pobrać, nie jest oznaczany jako zrobiony."""
    strona = '<a href="https://rejestradwokatow.pl/adwokat/nowak-anna-9">x</a>'

    def falszywe(url, dane=None, prob=5, odstep_bledu=5.0):
        if url.endswith("/adwokat/list/strona/1"):
            return strona
        return ""            # profil się nie pobiera

    monkeypatch.setattr(pr, "pobierz", falszywe)
    monkeypatch.setattr(pr.time, "sleep", lambda *a: None)
    pr.bieg_adwokaci(tmp_path, odstep=0)
    postep = tmp_path / "adwokaci-postep.txt"
    tresc = postep.read_text(encoding="utf-8") if postep.exists() else ""
    assert "nowak-anna-9" not in tresc
    assert not (tmp_path / "adwokaci.jsonl").exists() or \
        (tmp_path / "adwokaci.jsonl").read_text(encoding="utf-8").strip() == ""


# --- Radcowie: wykaz zbiorczy rejestrradcow.pl --------------------------------------

def test_wykaz_radcow_daje_wiersze_z_nazwa_miejscowosci():
    """R5c/R5f: wykaz podaje numer wpisu, izbę i miejscowość jako nazwę (nie slug)."""
    wiersze = pr.wiersze_radcow(RAD_WYKAZ)
    assert len(wiersze) >= 10
    pierwszy = wiersze[0]
    assert pierwszy["nazwisko"] and pierwszy["numer_wpisu"]
    assert pierwszy["izba"].startswith("OIRP")
    # Miejscowość to nazwa własna, nie slug „a-z-”.
    import re
    assert not re.fullmatch(r"[a-z-]*", pierwszy["miejscowosc"])


def test_wykaz_radcow_liczy_wszystkie_strony():
    """R5b: liczba stron wykazu z odnośnika „Ostatnia" (nie tylko pierwsza strona)."""
    assert pr.liczba_stron_radcow(RAD_WYKAZ) == 3836


def test_rekord_radcy_ma_url_cytat_i_bez_zmyslonego_adresu():
    """R5e/R5f: rekord radcy niesie URL wykazu i cytat; adresu ulicy wykaz nie ma."""
    wiersze = pr.wiersze_radcow(RAD_WYKAZ)
    rekord = pr._rekord_radcy(wiersze[0], 1)
    assert rekord["url"].startswith("https://rejestrradcow.pl/")
    assert rekord["numer_wpisu"] in rekord["cytat"]
    assert "ulica" not in rekord and "kod_pocztowy" not in rekord
    assert "rejestrradcow.pl" in rekord["dowod"]


def test_linie_pomija_skrypty():
    html = "<html><script>var x='ADRES UKRYTY';</script><p>Adres:</p><p>Prosta 1, 00-001</p></html>"
    linie = pr._linie(html)
    assert "Adres:" in linie
    assert not any("UKRYTY" in w for w in linie)
