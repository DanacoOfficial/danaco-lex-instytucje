"""Testy normalizacji telefonów (pkt 101)."""

from telefon import kanoniczny, rozbierz, znormalizowane_pole


def test_stacjonarny_do_postaci_3_2_2():
    assert kanoniczny("22 2707069") == "+48 22 270 70 69"
    assert kanoniczny("+48 (22) 270-70-69") == "+48 22 270 70 69"
    assert kanoniczny("0048222707069") == "+48 22 270 70 69"


def test_komorkowy_do_postaci_3_3_3():
    assert kanoniczny("660558097") == "+48 660 558 097"
    assert kanoniczny("+48 660-558-097") == "+48 660 558 097"


def test_kierunkowy_nieznany_stacjonarny_nie_udaje_komorki():
    # 10 nie jest kierunkowym; ale jako pierwsza cyfra 1 -> nie komórka -> None
    assert kanoniczny("102030405") is None


def test_zla_liczba_cyfr_odrzucona():
    assert kanoniczny("261816131 22") is None  # 11 cyfr
    assert kanoniczny("12345") is None


def test_separator_ujednolicony():
    p, dop = znormalizowane_pole("+48 22 595 06 11, +48 800 380 084")
    assert p == "+48 22 595 06 11; +48 800 380 084"
    assert dop == ""


def test_wewnetrzny_wyjety_do_dopisku():
    numery, dopiski, bledne = rozbierz("+48 56 655 41 60 wew. 18")
    assert numery == ["+48 56 655 41 60"]
    assert dopiski == ["wew. 18"]
    assert bledne == []


def test_pole_z_czescia_bledna_idzie_w_calosci_do_wykazu():
    # Nie wpisujemy części numerów gubiąc resztę — całe pole do weryfikacji.
    nowe, _ = znormalizowane_pole("22) 261-816-131")
    assert nowe is None


def test_bez_powtorzen():
    p, _ = znormalizowane_pole("22 2707069; +48 22 270 70 69")
    assert p == "+48 22 270 70 69"


def test_juz_kanoniczny_bez_zmiany():
    p, _ = znormalizowane_pole("+48 22 270 70 69")
    assert p == "+48 22 270 70 69"
