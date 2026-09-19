"""Ścieżki zaskarżenia: ubezpieczenia społeczne, orzekanie o niepełnosprawności, drogi.

Trzy rodzaje, w których droga zaskarżenia wynika wprost z ustawy, a warstwa
zbudowana w `sciezki_odwolawcze` ich nie objęła, bo żaden z nich nie kończy
się organem administracji wyższego stopnia:

* **ZUS i KRUS.** Od decyzji służy odwołanie do sądu okręgowego — sądu pracy
  i ubezpieczeń społecznych, wnoszone za pośrednictwem jednostki, która
  decyzję wydała (art. 83 ust. 2 ustawy o systemie ubezpieczeń społecznych,
  art. 36 ust. 3 ustawy o ubezpieczeniu społecznym rolników w związku
  z art. 477(9) k.p.c.). Dalej apelacja do sądu apelacyjnego.
* **Powiatowy zespół do spraw orzekania o niepełnosprawności.** Odwołanie do
  zespołu wojewódzkiego, a od jego orzeczenia — odwołanie do sądu pracy
  i ubezpieczeń społecznych (art. 6a ust. 1 i art. 6b ust. 3 ustawy
  o rehabilitacji zawodowej i społecznej oraz zatrudnianiu osób
  niepełnosprawnych).
* **Zarząd drogi.** Decyzje zarządcy drogi (zajęcie pasa, zjazd, kara za
  zajęcie bez zezwolenia) idą zwykłą drogą administracyjną, a organem wyższego
  stopnia wobec zarządu powiatowego i gminnego jest samorządowe kolegium
  odwoławcze (art. 17 k.p.a. w związku z ustawą o drogach publicznych).

Zespoły wojewódzkie leżą w bazie pod tym samym rodzajem co powiatowe —
rozpoznajemy je po brzmieniu nazwy, a zespołowi wojewódzkiemu własnej ścieżki
nie dopisujemy w tym module: jego orzeczenie zaskarża się do sądu, co wpisuje
się kartom powiatowym jako krok drugi.
"""

RODZAJ_ZUS = "Zakład Ubezpieczeń Społecznych – jednostki terytorialne"
RODZAJ_KRUS = "Kasa Rolniczego Ubezpieczenia Społecznego"
RODZAJ_ZESPOL = "Powiatowe zespoły do spraw orzekania o stopniu niepełnosprawności"
RODZAJE_DROGI = ("Zarządy dróg powiatowych",)
RODZAJ_SO = "Sądy okręgowe"
RODZAJ_SA = "Sądy apelacyjne"
RODZAJ_SKO = "Samorządowe kolegia odwoławcze"

WOJEWODZKI = "Wojewódzki Zespół do Spraw Orzekania"

PODSTAWA_ZUS = "art. 83 ust. 2 ustawy o systemie ubezpieczeń społecznych"
PODSTAWA_KRUS = "art. 36 ust. 3 ustawy o ubezpieczeniu społecznym rolników"
PODSTAWA_APELACJA = "art. 367 § 2 k.p.c."
PODSTAWA_ZESPOL = "art. 6a ust. 1 ustawy o rehabilitacji zawodowej i społecznej"
PODSTAWA_ZESPOL_SAD = "art. 6b(3) ust. 1 ustawy o rehabilitacji zawodowej i społecznej"
PODSTAWA_DROGI = "art. 17 § 1 pkt 1 k.p.a. w związku z ustawą o drogach publicznych"


def _wedle_teryt(baza, rodzaj, dlugosci=(7, 6, 4)):
    """TERYT obszaru właściwości → karta organu, pod kluczem pełnym i skróconym."""
    wynik = {}
    for teryt, kartoteka, nazwa in baza.execute(
        "SELECT w.teryt, k.id, k.nazwa FROM wlasciwosc AS w"
        " JOIN karty AS k ON k.id = w.instytucja_id"
        " WHERE k.rodzaj = ? AND w.teryt <> ''", (rodzaj,)
    ):
        pelny = (teryt or "").strip()
        for dlugosc in dlugosci:
            klucz = pelny[:dlugosc]
            if len(klucz) == dlugosc and klucz not in wynik:
                wynik[klucz] = (kartoteka, nazwa)
    return wynik


def _wedle_wojewodztwa(baza, warunek_nazwy):
    """Dwie pierwsze cyfry TERYT → karta organu wojewódzkiego."""
    wynik = {}
    for kartoteka, nazwa, teryt_j, teryt_s in baza.execute(
        "SELECT id, nazwa, teryt_jednostki, teryt_siedziby FROM karty"
        " WHERE nazwa LIKE ?", ("%" + warunek_nazwy + "%",)
    ):
        kod = ((teryt_j or teryt_s) or "").strip()[:2]
        if len(kod) == 2 and kod not in wynik:
            wynik[kod] = (kartoteka, nazwa)
    return wynik


def _teryt_z_miejscowosci(baza):
    """Nazwa miejscowości → najczęstszy kod TERYT kart z tej miejscowości.

    Zarządy dróg powiatowych nie mają w bazie ani jednego kodu TERYT, a zarząd
    stoi w mieście powiatowym razem ze starostwem i dziesiątkami innych kart.
    Kod odczytany z przewagi wystąpień jest wskazaniem pewnym na poziomie
    powiatu, a tylko ten poziom jest tu potrzebny — organem wyższego stopnia
    jest kolegium właściwe dla powiatu.
    """
    licznik: dict = {}
    for miejscowosc, teryt, ile in baza.execute(
        "SELECT miejscowosc, substr(COALESCE(NULLIF(teryt_jednostki, ''),"
        " teryt_siedziby), 1, 4), COUNT(*) FROM karty"
        " WHERE miejscowosc <> '' AND COALESCE(NULLIF(teryt_jednostki, ''),"
        " teryt_siedziby) <> '' GROUP BY 1, 2"
    ):
        if not teryt or not teryt.isdigit():
            continue
        klucz = miejscowosc.strip().casefold()
        poprzednie = licznik.get(klucz)
        if poprzednie is None or ile > poprzednie[1]:
            licznik[klucz] = (teryt, ile)
    return {klucz: teryt for klucz, (teryt, _) in licznik.items()}


def _dobierz(tablica, teryt, dlugosci=(7, 6, 4, 2)):
    kod = (teryt or "").strip()
    for dlugosc in dlugosci:
        trafienie = tablica.get(kod[:dlugosc])
        if trafienie:
            return trafienie
    return None


def _kroki(baza):
    okregowe = _wedle_teryt(baza, RODZAJ_SO)
    apelacyjne = _wedle_teryt(baza, RODZAJ_SA)
    kolegia = _wedle_teryt(baza, RODZAJ_SKO)
    zespoly = _wedle_wojewodztwa(baza, WOJEWODZKI)
    z_miejscowosci = _teryt_z_miejscowosci(baza)

    wiersze: list = []
    bez_organu: dict = {}

    def karty(rodzaj):
        """Karty rodzaju wraz z kodem TERYT; gdy karta go nie ma — z miejscowości."""
        wynik = []
        for kartoteka, nazwa, teryt_j, teryt_s, miejscowosc in baza.execute(
            "SELECT id, nazwa, teryt_jednostki, teryt_siedziby, miejscowosc"
            " FROM karty WHERE rodzaj = ?", (rodzaj,)
        ):
            kod = (teryt_j or teryt_s or "").strip()
            if not kod:
                kod = z_miejscowosci.get((miejscowosc or "").strip().casefold(), "")
            wynik.append((kartoteka, nazwa, kod, kod))
        return wynik

    for rodzaj, podstawa in ((RODZAJ_ZUS, PODSTAWA_ZUS), (RODZAJ_KRUS, PODSTAWA_KRUS)):
        for kartoteka, _nazwa, teryt_j, teryt_s in karty(rodzaj):
            sad = _dobierz(okregowe, teryt_j or teryt_s)
            if sad is None:
                bez_organu[rodzaj] = bez_organu.get(rodzaj, 0) + 1
                continue
            wiersze.append((kartoteka, 1, 1, None, "odwolanie_do_sadu_ubezpieczen",
                            sad[0], sad[1], podstawa, "z przepisu",
                            "odwołanie wnosi się za pośrednictwem jednostki,"
                            " która wydała decyzję"))
            apelacja = _dobierz(apelacyjne, teryt_j or teryt_s)
            if apelacja:
                wiersze.append((kartoteka, 1, 2, None, "apelacja", apelacja[0],
                                apelacja[1], PODSTAWA_APELACJA, "z przepisu", None))

    for kartoteka, nazwa, teryt_j, teryt_s in karty(RODZAJ_ZESPOL):
        if WOJEWODZKI in (nazwa or ""):
            continue
        zespol = _dobierz(zespoly, teryt_j or teryt_s, dlugosci=(2,))
        if zespol is None:
            bez_organu[RODZAJ_ZESPOL] = bez_organu.get(RODZAJ_ZESPOL, 0) + 1
            continue
        wiersze.append((kartoteka, 1, 1, None, "odwolanie_zespol_wojewodzki",
                        zespol[0], zespol[1], PODSTAWA_ZESPOL, "z przepisu",
                        "odwołanie wnosi się za pośrednictwem zespołu powiatowego"))
        sad = _dobierz(okregowe, teryt_j or teryt_s)
        if sad:
            wiersze.append((kartoteka, 1, 2, None, "odwolanie_do_sadu_ubezpieczen",
                            sad[0], sad[1], PODSTAWA_ZESPOL_SAD, "z przepisu",
                            "od orzeczenia zespołu wojewódzkiego"))

    for rodzaj in RODZAJE_DROGI:
        for kartoteka, _nazwa, teryt_j, teryt_s in karty(rodzaj):
            kolegium = _dobierz(kolegia, teryt_j or teryt_s)
            if kolegium is None:
                bez_organu[rodzaj] = bez_organu.get(rodzaj, 0) + 1
                continue
            wiersze.append((kartoteka, 1, 1, "decyzja zarządcy drogi", "odwolanie_kpa",
                            kolegium[0], kolegium[1], PODSTAWA_DROGI, "z przepisu",
                            "zarząd drogi obsługuje zarządcę — decyzje wydaje starosta"))
    return wiersze, bez_organu


def zastosuj(baza):
    wiersze, bez_organu = _kroki(baza)
    baza.executemany(
        "INSERT OR REPLACE INTO sciezki_odwolawcze"
        " (instytucja_id, wariant, krok, warunek, tryb, organ_id, organ_nazwa,"
        "  podstawa_prawna, pewnosc, uwaga)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", wiersze)
    liczby = {"krokow": len(wiersze), "kart": len({w[0] for w in wiersze})}
    liczby.update({"bez_organu_" + r.split()[0].lower(): n for r, n in bez_organu.items()})
    return liczby


def sprawdz(baza):
    uwagi = []
    for rodzaj in (RODZAJ_ZUS, RODZAJ_KRUS, RODZAJ_ZESPOL, *RODZAJE_DROGI):
        bez = baza.execute(
            "SELECT COUNT(*) FROM karty k WHERE k.rodzaj = ? AND k.nazwa NOT LIKE ?"
            " AND NOT EXISTS (SELECT 1 FROM sciezki_odwolawcze s"
            "                   WHERE s.instytucja_id = k.id)",
            (rodzaj, "%" + WOJEWODZKI + "%")).fetchone()[0]
        if bez:
            uwagi.append("%s bez ścieżki zaskarżenia: %d" % (rodzaj, bez))
    return uwagi
