"""Rejestr TERYT: wczytanie TERC/SIMC i kontrola karty (pkt 29)."""

import io
import zipfile

import pytest

from kod.zrodla_otwarte import teryt

TERC = "\n".join([
    "WOJ;POW;GMI;RODZ;NAZWA;NAZWA_DOD;STAN_NA",
    "06;;;;LUBELSKIE;województwo;2026-01-01",
    "06;03;;;bialski;powiat;2026-01-01",
    "06;03;02;2;Biała;gmina wiejska;2026-01-01",
    "14;;;;MAZOWIECKIE;województwo;2026-01-01",
    "14;65;;;Warszawa;powiat;2026-01-01",
    "14;65;01;1;Warszawa;gmina miejska;2026-01-01",
])

SIMC = "\n".join([
    "WOJ;POW;GMI;RODZ_GMI;RM;MZ;NAZWA;SYM;SYMPOD;STAN_NA",
    "06;03;02;2;01;1;Biała;0912345;0912345;2026-01-01",
])


def pliki(tmp_path):
    (tmp_path / "TERC.csv").write_text(TERC, encoding="utf-8")
    (tmp_path / "SIMC.csv").write_text(SIMC, encoding="utf-8")
    return tmp_path / "TERC.csv", tmp_path / "SIMC.csv"


def test_wczytuje_trzy_poziomy(tmp_path):
    terc = teryt.wczytaj_terc(pliki(tmp_path)[0])
    assert terc["wojewodztwa"]["06"] == "LUBELSKIE"
    assert terc["powiaty"]["0603"] == "bialski"
    assert terc["gminy"]["0603022"] == "Biała"
    assert terc["stan_na"] == "2026-01-01"


def test_simc_daje_symbol_miejscowosci(tmp_path):
    simc = teryt.wczytaj_simc(pliki(tmp_path)[1])
    assert simc["0912345"]["nazwa"] == "Biała"


def test_karta_zgodna_nie_daje_zarzutu(tmp_path):
    terc = teryt.wczytaj_terc(pliki(tmp_path)[0])
    karta = {"id": 1, "teryt_siedziby": "0603022", "gmina": "Biała",
             "wojewodztwo": "lubelskie", "powiat": "bialski"}
    assert teryt.sprawdz_karte(karta, terc) == []


def test_kod_nieistniejacy_daje_zarzut(tmp_path):
    terc = teryt.wczytaj_terc(pliki(tmp_path)[0])
    karta = {"id": 2, "teryt_siedziby": "9999999", "gmina": "X"}
    zarzuty = teryt.sprawdz_karte(karta, terc)
    assert zarzuty and "nie istnieje" in zarzuty[0]


def test_zla_gmina_daje_zarzut(tmp_path):
    terc = teryt.wczytaj_terc(pliki(tmp_path)[0])
    karta = {"id": 3, "teryt_siedziby": "0603022", "gmina": "Czarna",
             "wojewodztwo": "LUBELSKIE", "powiat": "bialski"}
    zarzuty = teryt.sprawdz_karte(karta, terc)
    assert any("gmina" in z for z in zarzuty)


def test_zle_wojewodztwo_daje_zarzut(tmp_path):
    terc = teryt.wczytaj_terc(pliki(tmp_path)[0])
    karta = {"id": 4, "teryt_siedziby": "0603022", "gmina": "Biała",
             "wojewodztwo": "mazowieckie", "powiat": "bialski"}
    assert any("województwo" in z for z in teryt.sprawdz_karte(karta, terc))


def test_karta_bez_kodu_nie_daje_zarzutu(tmp_path):
    terc = teryt.wczytaj_terc(pliki(tmp_path)[0])
    assert teryt.sprawdz_karte({"id": 5, "teryt_siedziby": ""}, terc) == []


def test_sprawdz_baze_zlicza_karty_i_zarzuty(tmp_path):
    terc = teryt.wczytaj_terc(pliki(tmp_path)[0])
    karty = [
        {"id": 1, "teryt_siedziby": "0603022", "gmina": "Biała"},
        {"id": 2, "teryt_siedziby": "9999999", "gmina": "X"},
    ]
    zbadanych, zarzuty = teryt.sprawdz_baze(karty, terc)
    assert zbadanych == 2
    assert len(zarzuty) == 1


# --- Pobranie postbackiem eTeryt (zarzut Z13) ---

FORMULARZ = (
    '<form method="post">'
    '<input type="hidden" name="__VIEWSTATE" value="VS123" />'
    '<input type="hidden" name="__VIEWSTATEGENERATOR" value="G1" />'
    '<input type="hidden" name="__EVENTVALIDATION" value="EV9" />'
    '<input type="hidden" name="ctl00$body$TBData" value="2026-01-01" />'
    '</form>'
)


def _zip_z_csv(nazwa, tresc):
    bufor = io.BytesIO()
    with zipfile.ZipFile(bufor, "w") as z:
        z.writestr(nazwa.replace(".csv", ".xml"), "<xml/>")
        z.writestr(nazwa, tresc)
    return bufor.getvalue()


class _Odpowiedz:
    def __init__(self, dane):
        self._dane = dane

    def read(self):
        return self._dane

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class _Otwieracz:
    """Udaje eTeryt: GET zwraca formularz, POST zwraca zip zależny od przycisku."""

    def __init__(self):
        self.zadania = []

    def open(self, zadanie, timeout=None):
        self.zadania.append(zadanie)
        if zadanie.data is None:
            return _Odpowiedz(FORMULARZ.encode("utf-8"))
        tresc = zadanie.data.decode("ascii")
        assert "__VIEWSTATE=VS123" in tresc
        if "BTERCUrzedowyPobierz" in tresc:
            return _Odpowiedz(_zip_z_csv("TERC_Urzedowy.csv", TERC))
        return _Odpowiedz(_zip_z_csv("SIMC_Urzedowy.csv", SIMC))


def test_pobierz_postbackiem_zapisuje_csv_i_sume(tmp_path):
    terc, simc = teryt.pobierz(tmp_path, "2026-01-01", otwieracz=_Otwieracz())
    assert terc.read_text(encoding="utf-8").startswith("WOJ;POW")
    assert (tmp_path / "teryt" / "2026-01-01" / "TERC.csv.sha256").exists()
    assert (tmp_path / "teryt" / "2026-01-01" / "SIMC.csv.sha256").exists()
    # Wczytanie pobranego pliku daje poprawny rejestr.
    assert teryt.wczytaj_terc(terc)["gminy"]["0603022"] == "Biała"
    assert teryt.wczytaj_simc(simc)["0912345"]["nazwa"] == "Biała"


def test_zapewnij_rejestr_pobiera_gdy_brak_i_nie_pobiera_gdy_jest(tmp_path):
    otw = _Otwieracz()
    teryt.zapewnij_rejestr(tmp_path, "2026-01-01", otwieracz=otw)
    liczba_po_pierwszym = len(otw.zadania)
    assert liczba_po_pierwszym > 0
    # Drugie wywołanie nie sięga już do sieci — pliki są.
    teryt.zapewnij_rejestr(tmp_path, "2026-01-01", otwieracz=otw)
    assert len(otw.zadania) == liczba_po_pierwszym


def test_zapewnij_z_wiersza_polecen_bez_pobierania_gdy_rejestr_jest(tmp_path, capsys):
    """`python3 -m kod.zrodla_otwarte.teryt --zapewnij` nie sięga do sieci, gdy rejestr jest."""
    cel = tmp_path / "teryt" / "2026-01-01"
    cel.mkdir(parents=True)
    (cel / "TERC.csv").write_text("WOJ;POW;GMI;RODZ;NAZWA\n", encoding="utf-8")
    (cel / "SIMC.csv").write_text("SYM;NAZWA\n", encoding="utf-8")
    assert teryt.main(["--zapewnij", "--katalog", str(tmp_path), "--data", "2026-01-01"]) == 0
    assert str(cel / "TERC.csv") in capsys.readouterr().out


class _OtwieraczZepsuty(_Otwieracz):
    """eTeryt zwraca na POST stronę błędu albo CSV bez właściwego nagłówka."""

    def __init__(self, odpowiedz_post, formularz=FORMULARZ):
        super().__init__()
        self.odpowiedz_post = odpowiedz_post
        self.formularz = formularz

    def open(self, zadanie, timeout=None):
        self.zadania.append(zadanie)
        if zadanie.data is None:
            return _Odpowiedz(self.formularz.encode("utf-8"))
        return _Odpowiedz(self.odpowiedz_post)


@pytest.mark.parametrize("odpowiedz, formularz, fragment", [
    (b"<html>blad serwera</html>", FORMULARZ, "zamiast archiwum"),
    (_zip_z_csv("TERC_Urzedowy.csv", "A;B\n1;2\n"), FORMULARZ, "bez kolumny GMI"),
    (b"", "<form></form>", "__VIEWSTATE"),
])
def test_pobierz_odrzuca_zla_odpowiedz_i_nie_zostawia_pliku(tmp_path, odpowiedz, formularz, fragment):
    with pytest.raises(RuntimeError, match=fragment):
        teryt.pobierz(tmp_path, "2026-01-01", otwieracz=_OtwieraczZepsuty(odpowiedz, formularz))
    assert not (tmp_path / "teryt" / "2026-01-01" / "TERC.csv").exists()
