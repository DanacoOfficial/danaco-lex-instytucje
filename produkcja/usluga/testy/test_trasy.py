"""Trasy usługi wyszukiwania: kody, kształt odpowiedzi, białe listy parametrów.

Warstwa HTTP stała dotąd bez jednej próby. Te sprawdzają to, co widzi klient:
czy trasa odpowiada, czy nieznany parametr jest błędem, czy sufit limitu trzyma,
czy karta wychodzi kompletna i czy odpowiedź nie niesie pól technicznych.
"""


def test_zdrowie_i_stan_odpowiadaja(usluga):
    zdrowie = usluga("/zdrowie")
    assert zdrowie["kod"] == 200
    assert zdrowie["tresc"]["stan"] == "sprawna"
    assert usluga("/stan")["kod"] == 200


def test_katalog_zwraca_drzewo(usluga):
    odpowiedz = usluga("/katalog")
    assert odpowiedz["kod"] == 200
    assert len(odpowiedz["tresc"]["katalog"]) == 3


def test_szukaj_po_nazwie(usluga):
    odpowiedz = usluga("/szukaj?q=boleslawiec")
    assert odpowiedz["kod"] == 200
    assert odpowiedz["tresc"]["liczba"] == 2
    assert {w["nazwa"] for w in odpowiedz["tresc"]["wyniki"]} == {
        "Sąd Rejonowy w Bolesławcu", "Urząd Skarbowy w Bolesławcu"}


def test_szukaj_bez_zapytania_i_bez_filtru_odmawia(usluga):
    """Trasa nie ma prawa wydać całego wykazu na puste pytanie."""
    odpowiedz = usluga("/szukaj")
    assert odpowiedz["kod"] == 400
    assert "podaj q" in odpowiedz["tresc"]["blad"]


def test_nieznany_parametr_jest_bledem_z_nazwa(usluga):
    """Parametr nie ma prawa ginąć po cichu — tak zginęło kiedyś `wojewodztwo`."""
    odpowiedz = usluga("/szukaj?q=sad&wojewodztw=dolnoslaskie")
    assert odpowiedz["kod"] == 400
    assert "wojewodztw" in odpowiedz["tresc"]["blad"]


def test_limit_ponad_sufit_odmawia(usluga):
    assert usluga("/szukaj?q=sad&limit=999999")["kod"] == 400


def test_karta_pelna_i_nieistniejaca(usluga):
    from kod.szukaj import identyfikatory
    karta = usluga("/instytucja?id=" + identyfikatory.publiczny(1))
    assert karta["kod"] == 200
    assert karta["tresc"]["nazwa"] == "Sąd Rejonowy w Bolesławcu"
    for pole in ("komorki", "osoby", "wlasciwosc", "podstawy_prawne",
                 "sciezka_odwolawcza", "wydawca"):
        assert pole in karta["tresc"]
    # Identyfikator publiczny, którego nie ma w bazie, oraz wpis niebędący
    # identyfikatorem — oba dają 404, nie odsłaniając numeru wewnętrznego.
    assert usluga("/instytucja?id=" + identyfikatory.publiczny(999999))["kod"] == 404
    assert usluga("/instytucja?id=U")["kod"] == 404  # znak spoza alfabetu identyfikatora
    assert usluga("/instytucja")["kod"] == 400


def test_karta_wydaje_identyfikator_publiczny(usluga):
    """Karta i wyniki wychodzą z niekolejnym identyfikatorem, nie z numerem wewnętrznym (pkt 58)."""
    from kod.szukaj import identyfikatory
    wynik = usluga("/szukaj?q=boleslawiec")["tresc"]["wyniki"][0]
    assert wynik["id"] != 1 and wynik["id"] != 2
    assert identyfikatory.wewnetrzny(wynik["id"]) in (1, 2)
    karta = usluga("/instytucja?id=" + str(wynik["id"]))
    assert karta["kod"] == 200
    assert karta["tresc"]["id"] == wynik["id"]


def test_odpowiedz_nie_niesie_pol_technicznych(usluga):
    """Pole z podkreśleniem służy usłudze, nie klientowi."""
    tresc = usluga("/szukaj?q=sad")["tresc"]
    assert not [k for k in tresc if k.startswith("_")]


def test_nieznana_trasa_to_404(usluga):
    odpowiedz = usluga("/nie-ma-takiej")
    assert odpowiedz["kod"] == 404
    assert odpowiedz["tresc"]["blad"] == "nieznana trasa"


def test_wlasciwe_po_teryt_i_bez_wskazania(usluga):
    odpowiedz = usluga("/wlasciwe?teryt=0201011")
    assert odpowiedz["kod"] == 200
    assert odpowiedz["tresc"]["zrodlo"] == "teryt"
    assert usluga("/wlasciwe")["kod"] == 400


def test_podpowiedz_zwraca_nazwy(usluga):
    odpowiedz = usluga("/podpowiedz?q=sad")
    assert odpowiedz["kod"] == 200
    assert isinstance(odpowiedz["tresc"]["podpowiedzi"], list)
