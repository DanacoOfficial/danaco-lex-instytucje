"""Pobieracz rejestrów adwokatów i radców (pkt 38, zarzut R5) — na zapisanych stronach.

Sprawdzamy wyłuskanie adresu miejsca wykonywania zawodu z profili oraz zebranie
odnośników profili z wykazu (adwokaci) i ze strony miasta (radcowie). Dowód stoi na
**zapisanych prawdziwych stronach** obu rejestrów (rejestradwokatow.pl, szukajradcy.pl).
"""

import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "kod" / "pobieranie"))

import pobierz_rejestry as pr  # noqa: E402

STRONY = Path(__file__).parent / "strony" / "rejestry"
ADW_PROFIL = (STRONY / "adwokat-profil.html").read_text(encoding="utf-8")
ADW_LISTA = (STRONY / "adwokat-lista.html").read_text(encoding="utf-8")
RAD_MIASTO = (STRONY / "radca-miasto.html").read_text(encoding="utf-8")
RAD_PROFIL = (STRONY / "radca-profil.html").read_text(encoding="utf-8")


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


# --- Radcowie -----------------------------------------------------------------------

def test_strona_miasta_daje_profile_radcow():
    profile = pr.profile_radcow(RAD_MIASTO)
    assert len(profile) >= 10
    assert all(u.startswith("https://szukajradcy.pl/lawyers/") for u in profile)


def test_profil_radcy_ma_adres_i_dowod_z_url():
    url = "https://szukajradcy.pl/lawyers/rb_f9fca26caeb82731637faf2f835a7fc"
    rekord = pr.parsuj_radce(RAD_PROFIL, url, miejscowosc="bialystok")
    assert rekord["imie_nazwisko"].lower().startswith("patrycja wirkowska")
    assert rekord["ulica"] == "Wrocławska 53/8"
    assert rekord["kod_pocztowy"] == "15-644"
    assert "kancelaria" in rekord["nazwa_kancelarii"].lower()
    assert rekord["email"] == "kancelariawirkowska@gmail.com"
    assert "szukajradcy.pl/lawyers/" in rekord["dowod"]  # dowód z rejestru, nie z bazy


def test_linie_pomija_skrypty():
    html = "<html><script>var x='ADRES UKRYTY';</script><p>Adres:</p><p>Prosta 1, 00-001</p></html>"
    linie = pr._linie(html)
    assert "Adres:" in linie
    assert not any("UKRYTY" in w for w in linie)
