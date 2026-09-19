"""Lista odrzuconych podmian (pkt 97): raz odrzucona wartość nie wraca co kwartał."""

from kod.zrodla_otwarte import odrzucone as _odrzucone


def _import():
    return _odrzucone


def test_wczytanie_pustej_listy(tmp_path):
    odrzucone = _import()
    assert odrzucone.wczytaj(tmp_path / "brak.jsonl") == set()


def test_dopisanie_i_rozpoznanie(tmp_path):
    odrzucone = _import()
    plik = tmp_path / "odrzucone.jsonl"
    odrzucone.dopisz(plik, [
        {"tabela": "karty", "klucz": "1", "pole": "telefon",
         "przed": "94 111 11 11", "po": "94 999 99 99", "powod": "zły numer"},
    ])
    zbior = odrzucone.wczytaj(plik)
    assert odrzucone.czy_odrzucona(zbior, "karty", "1", "telefon", "94 999 99 99")
    assert not odrzucone.czy_odrzucona(zbior, "karty", "1", "telefon", "94 000 00 00")


def test_rozpoznanie_ignoruje_wielkosc_liter(tmp_path):
    odrzucone = _import()
    plik = tmp_path / "o.jsonl"
    odrzucone.dopisz(plik, [{"tabela": "karty", "klucz": "1", "pole": "email",
                             "po": "Biuro@Sad.PL"}])
    zbior = odrzucone.wczytaj(plik)
    assert odrzucone.czy_odrzucona(zbior, "karty", "1", "email", "biuro@sad.pl")
