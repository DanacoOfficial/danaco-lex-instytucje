"""Testy normalizacji telefonów (pkt 101)."""

from kod.poprawki.telefon import kanoniczny, litery, rozbierz, znormalizowane_pole


def test_stacjonarny_do_postaci_3_2_2():
    assert kanoniczny("22 2707069") == "+48 22 270 70 69"
    assert kanoniczny("+48 (22) 270-70-69") == "+48 22 270 70 69"
    assert kanoniczny("0048222707069") == "+48 22 270 70 69"


def test_komorkowy_do_postaci_3_3_3():
    assert kanoniczny("660558097") == "+48 660 558 097"
    assert kanoniczny("+48 660-558-097") == "+48 660 558 097"


def test_strefa_47_i_26_nie_udaja_komorki():
    # 47 (Policja) i 26 (MON) to kierunkowe stacjonarne — nie 3-3-3
    assert kanoniczny("477515010") == "+48 47 751 50 10"
    assert kanoniczny("261183553") == "+48 26 118 35 53"


def test_juz_kanoniczny_zachowuje_grupowanie():
    # numer już w postaci stacjonarnej nie jest przeliczany na komórkowy
    assert kanoniczny("+48 47 751 50 10") == "+48 47 751 50 10"
    assert znormalizowane_pole("+48 47 751 50 10")[0] == "+48 47 751 50 10"


def test_komorkowy_w_ukladzie_3_2_2_nie_uchodzi_za_stacjonarny():
    # strefa spoza tabeli kierunkowych: skrót „już kanoniczne" nie działa,
    # numer jest przeliczany na postać komórkową 3-3-3
    assert kanoniczny("+48 53 605 53 11") == "+48 536 055 311"


def test_strefa_zero_odrzucona_mimo_ukladu_stacjonarnego():
    # zapis wygląda jak stacjonarny, ale strefa „03" nie istnieje → do wykazu
    assert kanoniczny("+48 03 262 32 40") is None


def test_zla_liczba_cyfr_odrzucona():
    assert kanoniczny("261816131 22") is None  # 11 cyfr
    assert kanoniczny("12345") is None


def test_separator_ujednolicony():
    p, dop = znormalizowane_pole("+48 22 595 06 11, +48 800 380 084")
    assert p == "+48 22 595 06 11; +48 800 380 084"
    assert dop == ""


def test_dopisek_slowny_nie_ginie():
    # kluczowy test pkt 101: żadna litera z pola nie może zniknąć
    surowe = "+48 500 781 508 (komornik); +48 798 780 619 (sekretariat)"
    val, dop = znormalizowane_pole(surowe)
    assert val == "+48 500 781 508; +48 798 780 619"
    assert "komornik" in dop and "sekretariat" in dop
    assert litery(surowe) - litery(val) - litery(dop) == set()


def test_wewnetrzny_wyjety_do_dopisku():
    numery, dopiski, bledne = rozbierz("+48 56 655 41 60 wew. 18")
    assert numery == ["+48 56 655 41 60"]
    assert dopiski == ["+48 56 655 41 60 (wew. 18)"]
    assert bledne == []


def test_wielokrotny_z_opisami_zachowuje_wszystkie_litery():
    surowe = ("+48 22 330 03 30 (z telefonów komórkowych); "
              "+48 801 055 055 (z telefonów stacjonarnych); "
              "+48 22 330 03 30 (z telefonów z zagranicy)")
    val, dop = znormalizowane_pole(surowe)
    assert litery(surowe) - litery(val) - litery(dop) == set()
    # numer powtórzony deduplikowany w polu, ale oba opisy zachowane w dopisku
    assert "komórkowych" in dop and "zagranicy" in dop


def test_pole_z_czescia_bledna_idzie_w_calosci_do_wykazu():
    nowe, _ = znormalizowane_pole("22) 261-816-131")
    assert nowe is None


def test_bez_powtorzen():
    p, _ = znormalizowane_pole("22 2707069; +48 22 270 70 69")
    assert p == "+48 22 270 70 69"
