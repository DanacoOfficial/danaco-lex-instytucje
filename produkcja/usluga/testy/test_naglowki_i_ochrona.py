"""Nagłówki, pamięć podręczna, kompresja i odporność warstwy HTTP.

Audyt wykazał, że nagłówki ochronne były sprawdzane wyłącznie na trasach
oddających JSON, a pomijały odpowiedź 304 i wydanie pliku. Te próby pilnują
każdej ścieżki, którą odpowiedź wychodzi z usługi.
"""

OCHRONNE = ("x-content-type-options", "x-frame-options", "referrer-policy")


def test_naglowki_ochronne_na_odpowiedzi_zwyklej(usluga):
    naglowki = usluga("/szukaj?q=sad")["naglowki"]
    assert all(n in naglowki for n in OCHRONNE)
    assert naglowki["x-content-type-options"] == "nosniff"
    assert naglowki["x-frame-options"] == "DENY"


def test_naglowki_ochronne_przy_bledzie_i_404(usluga):
    for trasa in ("/szukaj", "/nie-ma-takiej", "/instytucja?id=abc"):
        naglowki = usluga(trasa)["naglowki"]
        assert all(n in naglowki for n in OCHRONNE), trasa


def test_naglowki_ochronne_przy_304(usluga):
    """Odpowiedź bez treści też jest odpowiedzią — dotąd szła z samym ETagiem."""
    pierwsza = usluga("/katalog")
    znacznik = pierwsza["naglowki"]["etag"]
    druga = usluga("/katalog", {"If-None-Match": znacznik})
    assert druga["kod"] == 304
    assert all(n in druga["naglowki"] for n in OCHRONNE)


def test_naglowki_ochronne_przy_wydaniu_pliku(usluga):
    """`/eksport` to jedyna trasa oddająca plik do pobrania."""
    from kod.szukaj import identyfikatory
    odpowiedz = usluga("/eksport?postac=blok&id=" + identyfikatory.publiczny(1))
    assert odpowiedz["kod"] == 200
    assert all(n in odpowiedz["naglowki"] for n in OCHRONNE)
    assert "attachment" in odpowiedz["naglowki"]["content-disposition"]


def test_etag_i_pamiec_podreczna_na_trasie_trwalej(usluga):
    odpowiedz = usluga("/katalog")
    assert odpowiedz["naglowki"]["etag"]
    assert "max-age" in odpowiedz["naglowki"]["cache-control"]


def test_head_nie_wysyla_tresci(usluga):
    """Pośrednik buforujący zapamiętałby treść pod pozycją bez treści."""
    odpowiedz = usluga("/katalog", metoda="HEAD")
    assert odpowiedz["kod"] == 200
    assert odpowiedz["surowe"] == b""


def test_wstrzykniecie_nie_przechodzi(usluga):
    for zapytanie in ("%27%3B%20DROP%20TABLE%20karty%3B--", "%22%20OR%201%3D1--",
                      "NEAR(x", "%2A", "sad%20AND%20(", "%00"):
        odpowiedz = usluga("/szukaj?q=" + zapytanie)
        assert odpowiedz["kod"] in (200, 400), zapytanie
        assert odpowiedz["tresc"] is not None
    # Zasób nietknięty po wszystkich próbach.
    assert usluga("/stan")["tresc"]["karty"] == 3


def test_blad_nie_wypuszcza_sladu_stosu(usluga):
    tresc = usluga("/instytucja?id=abc")["tresc"]
    surowe = str(tresc)
    assert "Traceback" not in surowe
    assert "/danaco/" not in surowe


def test_kompresja_dopiero_powyzej_progu(usluga):
    mala = usluga("/zdrowie", {"Accept-Encoding": "gzip"})
    assert mala["naglowki"].get("content-encoding") is None


def test_uzytkownik_przyjmuje_naglowek_tozsamosci_tylko_z_tokenem(monkeypatch):
    """Zarzut 6: `X-Danaco-Uzytkownik` liczy się tylko przy ustawionym tokenie.

    Bez tokenu platformy dowolny klient mógłby podmieniać tożsamość i zerować
    budżet kart, więc wtedy tożsamością jest adres klienta.
    """
    from produkcja.usluga import api_szukaj as api

    class Fake:
        headers = {"X-Danaco-Uzytkownik": "kancelaria-7"}

        def address_string(self):
            return "203.0.113.9"

    monkeypatch.setattr(api, "TOKEN", "")
    assert api.Obsluga._uzytkownik(Fake()) == "203.0.113.9"
    monkeypatch.setattr(api, "TOKEN", "sekret-platformy")
    assert api.Obsluga._uzytkownik(Fake()) == "kancelaria-7"


def test_budzet_liczy_kanoniczny_id_a_nie_surowy_parametr(usluga, monkeypatch):
    """Zarzut 6: `/instytucja` i `/eksport` liczą kartę po kanonicznym id.

    Warianty tego samego wpisu (małe litery, wiodące zero alfabetu base32)
    prowadzą do jednego numeru wewnętrznego, więc do budżetu ma trafić to, co
    wyszło w odpowiedzi — `identyfikatory.publiczny(wewnetrzny)` — a nie surowy
    parametr `id`. Inaczej ten sam zasób da się pobrać wielokrotnie w wariantach
    zapisu bez dotknięcia limitu (pkt 58).
    """
    from produkcja.usluga import api_szukaj as api
    from kod.szukaj import identyfikatory

    zapisane = []

    class OchronaProba:
        @staticmethod
        def sprawdz(_zadanie):
            return None

        @staticmethod
        def odnotuj_karte(_uzytkownik, ident):
            zapisane.append(ident)

    monkeypatch.setattr(api, "ochrona", OchronaProba)

    kanon = identyfikatory.publiczny(1)
    warianty = [kanon, kanon.lower(), "0" + kanon]
    for wariant in warianty:
        zapisane.clear()
        assert usluga("/instytucja?id=" + wariant)["kod"] == 200, wariant
        assert zapisane == [kanon], ("/instytucja", wariant, zapisane)

    zapisane.clear()
    assert usluga("/eksport?postac=blok&id=" + kanon.lower())["kod"] == 200
    assert zapisane == [kanon], ("/eksport blok", zapisane)


def test_odpowiedz_ochrony_przekazuje_naglowki_przy_tresci_dict():
    """Zarzut 6: nagłówki ochrony (Retry-After) idą też przy treści dict/list."""
    from produkcja.usluga import api_szukaj as api

    zapamietane = {}

    class Fake:
        def odpowiedz(self, kod, tresc, naglowki_dodatkowe=None):
            zapamietane.update(kod=kod, tresc=tresc, naglowki=naglowki_dodatkowe)

    api.Obsluga._odpowiedz_ochrony(
        Fake(), 429, {"Retry-After": "5"}, {"blad": "za dużo żądań"})
    assert zapamietane["kod"] == 429
    assert zapamietane["naglowki"] == {"Retry-After": "5"}
    assert zapamietane["tresc"] == {"blad": "za dużo żądań"}
