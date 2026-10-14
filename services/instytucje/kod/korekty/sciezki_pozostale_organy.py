"""Ścieżki: Wody Polskie, prokuratury rejonowe, oddziały ARiMR, zakłady karne.

Cztery rodzaje o drogach różnych od siebie, a w każdym droga wynika wprost
z ustawy:

* **Wody Polskie.** Organami są kierownik nadzoru wodnego, dyrektor zarządu
  zlewni, dyrektor regionalnego zarządu gospodarki wodnej i Prezes Wód
  Polskich (art. 14 ust. 1 Prawa wodnego), a organem wyższego stopnia jest
  następny w tej kolejności (art. 14 ust. 6). Nadzorów wodnych nie wiążemy
  z zarządami zlewni: przypisania nadzór → zlewnia baza nie ma, a zgadywanie
  po województwie dałoby wskazanie nieprawdziwe, bo zlewnie biegną wzdłuż
  rzek, nie granic administracyjnych.
* **Prokuratura rejonowa.** Zażalenie na postanowienie rozpoznaje prokurator
  nadrzędny (art. 302 § 3 k.p.k.), a na odmowę wszczęcia albo umorzenie
  śledztwa — sąd (art. 306 § 1 i art. 329 k.p.k.). To dwie różne drogi,
  więc zapisujemy je jako dwa warianty.
* **Oddział regionalny ARiMR.** Od decyzji dyrektora oddziału odwołanie idzie
  do Prezesa Agencji (art. 11 ust. 1 ustawy o ARiMR), dalej skarga do sądu
  administracyjnego. Biur powiatowych nie obejmujemy: decyzje wydaje kierownik
  biura z upoważnienia dyrektora oddziału i odwołanie i tak trafia do Prezesa,
  ale w bazie brak przypisania biuro → oddział.
* **Biuro powiatowe ARiMR i oddział celny.** Kierownik biura powiatowego wydaje
  decyzje z upoważnienia dyrektora oddziału regionalnego, więc organem wyższego
  stopnia jest Prezes Agencji; oddział celny działa w strukturze izby
  administracji skarbowej, a organem odwoławczym jest dyrektor izby właściwej
  dla województwa (art. 221 Ordynacji podatkowej). W obu wypadkach organ
  wskazujemy po województwie siedziby.
* **Zakład karny.** Decyzję dyrektora zakładu karnego skazany zaskarża do sądu
  penitencjarnego, którym jest sąd okręgowy, w którego okręgu przebywa
  (art. 7 § 1 i 2 k.k.w.).
"""

RODZAJ_WODY = "Jednostki Wód Polskich"
RODZAJ_PROKURATURA = "Prokuratury rejonowe"
RODZAJ_ARIMR = "Placówki ARiMR"
RODZAJ_ZK = "Zakłady karne"
RODZAJ_SO = "Sądy okręgowe"
RODZAJ_SR = "Sądy rejonowe"
RODZAJ_CELNY = "Oddziały celne"
RODZAJ_IAS = "Izby administracji skarbowej"

PODSTAWA_WODY = "art. 14 ust. 6 Prawa wodnego"
PODSTAWA_PROKURATOR = "art. 302 § 3 k.p.k."
PODSTAWA_SAD_KARNY = "art. 306 § 1 k.p.k."
PODSTAWA_ARIMR = "art. 11 ust. 1 ustawy o Agencji Restrukturyzacji i Modernizacji Rolnictwa"
PODSTAWA_ZK = "art. 7 § 1 i 2 k.k.w."
PODSTAWA_CELNY = "art. 221 Ordynacji podatkowej"

PEWNOSC_PRZEPIS = "z przepisu"


def _sady_wedle_teryt(baza, rodzaj):
    wynik = {}
    for teryt, kartoteka, nazwa in baza.execute(
        "SELECT w.teryt, k.id, k.nazwa FROM wlasciwosc AS w"
        " JOIN karty AS k ON k.id = w.instytucja_id"
        " WHERE k.rodzaj = ? AND w.teryt <> ''", (rodzaj,)
    ):
        pelny = (teryt or "").strip()
        for dlugosc in (7, 6, 4):
            klucz = pelny[:dlugosc]
            if len(klucz) == dlugosc and klucz not in wynik:
                wynik[klucz] = (kartoteka, nazwa)
    return wynik


def _karta(baza, wzorzec):
    return baza.execute(
        "SELECT id, nazwa FROM karty WHERE nazwa LIKE ? ORDER BY id LIMIT 1",
        (wzorzec,)).fetchone()


def _dobierz(tablica, teryt, dlugosci=(7, 6, 4)):
    kod = (teryt or "").strip()
    for dlugosc in dlugosci:
        trafienie = tablica.get(kod[:dlugosc])
        if trafienie:
            return trafienie
    return None


def _kroki(baza):
    okregowe = _sady_wedle_teryt(baza, RODZAJ_SO)
    rejonowe = _sady_wedle_teryt(baza, RODZAJ_SR)
    prezes_wod = _karta(baza, "Państwowe Gospodarstwo Wodne Wody Polskie")
    prezes_arimr = _karta(baza, "Agencja Restrukturyzacji i Modernizacji Rolnictwa")

    # Regionalny zarząd gospodarki wodnej wedle województwa siedziby — zlewnia
    # bywa międzywojewódzka, ale zarząd zlewni i jego region leżą w tym samym.
    rzgw = {}
    for kartoteka, nazwa, teryt in baza.execute(
        "SELECT id, nazwa, teryt_siedziby FROM karty"
        " WHERE rodzaj = ? AND nazwa LIKE 'Regionalny Zarząd Gospodarki Wodnej%'",
        (RODZAJ_WODY,)
    ):
        kod = (teryt or "").strip()[:2]
        if len(kod) == 2 and kod not in rzgw:
            rzgw[kod] = (kartoteka, nazwa)

    wiersze: list = []
    bez_organu: dict = {}

    def brak(rodzaj):
        bez_organu[rodzaj] = bez_organu.get(rodzaj, 0) + 1

    for kartoteka, nazwa, teryt in baza.execute(
        "SELECT id, nazwa, teryt_siedziby FROM karty WHERE rodzaj = ?", (RODZAJ_WODY,)
    ).fetchall():
        if nazwa.startswith("Zarząd Zlewni"):
            organ = _dobierz(rzgw, teryt, (2,))
        elif nazwa.startswith("Regionalny Zarząd"):
            organ = prezes_wod
        else:
            continue
        if organ is None:
            brak(RODZAJ_WODY)
            continue
        wiersze.append((kartoteka, 1, 1, None, "odwolanie_kpa", organ[0], organ[1],
                        PODSTAWA_WODY, PEWNOSC_PRZEPIS, None))

    for kartoteka, teryt, nadrzedna, nazwa_nadrzednej in baza.execute(
        "SELECT k.id, k.teryt_siedziby, n.id, n.nazwa FROM karty AS k"
        " LEFT JOIN karty AS n ON n.id = k.jednostka_nadrzedna_id"
        " WHERE k.rodzaj = ?", (RODZAJ_PROKURATURA,)
    ).fetchall():
        if nadrzedna:
            wiersze.append((kartoteka, 1, 1, "postanowienie prokuratora",
                            "zazalenie_prokurator_nadrzedny", nadrzedna,
                            nazwa_nadrzednej, PODSTAWA_PROKURATOR, PEWNOSC_PRZEPIS,
                            None))
        sad = _dobierz(rejonowe, teryt)
        if sad:
            wiersze.append((kartoteka, 2, 1,
                            "odmowa wszczęcia albo umorzenie postępowania",
                            "zazalenie_do_sadu", sad[0], sad[1], PODSTAWA_SAD_KARNY,
                            PEWNOSC_PRZEPIS,
                            "zażalenie wnosi się za pośrednictwem prokuratora"))
        if not nadrzedna and not sad:
            brak(RODZAJ_PROKURATURA)

    if prezes_arimr:
        # Biuro powiatowe wydaje decyzje z upoważnienia dyrektora oddziału,
        # więc odwołanie i tak trafia do Prezesa — wskazujemy go obu szczeblom.
        for kartoteka, in baza.execute(
            "SELECT id FROM karty WHERE rodzaj = ?", (RODZAJ_ARIMR,)
        ).fetchall():
            wiersze.append((kartoteka, 1, 1, None, "odwolanie_kpa", prezes_arimr[0],
                            prezes_arimr[1], PODSTAWA_ARIMR, PEWNOSC_PRZEPIS, None))

    izby = {}
    for kartoteka, nazwa, teryt_j, teryt_s in baza.execute(
        "SELECT id, nazwa, teryt_jednostki, teryt_siedziby FROM karty WHERE rodzaj = ?",
        (RODZAJ_IAS,)
    ):
        kod = ((teryt_j or teryt_s) or "").strip()[:2]
        if len(kod) == 2 and kod not in izby:
            izby[kod] = (kartoteka, nazwa)
    for kartoteka, teryt in baza.execute(
        "SELECT id, teryt_siedziby FROM karty WHERE rodzaj = ?", (RODZAJ_CELNY,)
    ).fetchall():
        izba = _dobierz(izby, teryt, (2,))
        if izba is None:
            brak(RODZAJ_CELNY)
            continue
        wiersze.append((kartoteka, 1, 1, None, "odwolanie_ordynacja", izba[0], izba[1],
                        PODSTAWA_CELNY, PEWNOSC_PRZEPIS,
                        "oddział celny działa w strukturze izby administracji skarbowej"))

    for kartoteka, teryt in baza.execute(
        "SELECT id, teryt_siedziby FROM karty WHERE rodzaj = ?", (RODZAJ_ZK,)
    ).fetchall():
        sad = _dobierz(okregowe, teryt)
        if sad is None:
            brak(RODZAJ_ZK)
            continue
        wiersze.append((kartoteka, 1, 1, "decyzja dyrektora zakładu karnego",
                        "skarga_do_sadu_penitencjarnego", sad[0], sad[1],
                        PODSTAWA_ZK, PEWNOSC_PRZEPIS,
                        "sądem penitencjarnym jest sąd okręgowy"))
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
    for rodzaj, wzorzec in ((RODZAJ_PROKURATURA, "%"), (RODZAJ_ZK, "%"),
                            (RODZAJ_WODY, "Zarząd Zlewni%"),
                            (RODZAJ_CELNY, "%"), (RODZAJ_ARIMR, "%")):
        bez = baza.execute(
            "SELECT COUNT(*) FROM karty k WHERE k.rodzaj = ? AND k.nazwa LIKE ?"
            " AND NOT EXISTS (SELECT 1 FROM sciezki_odwolawcze s"
            "                   WHERE s.instytucja_id = k.id)",
            (rodzaj, wzorzec)).fetchone()[0]
        if bez:
            uwagi.append("%s bez ścieżki: %d" % (rodzaj, bez))
    return uwagi
