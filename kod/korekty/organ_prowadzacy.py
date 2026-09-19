"""Dowiązanie jednostek gminnych i powiatowych do ich organu prowadzącego.

Ośrodek pomocy społecznej prowadzi gmina, powiatowe centrum pomocy rodzinie —
powiat, komenda powiatowa straży pożarnej stoi w powiecie. W bazie te karty
wisiały bez zwierzchnika: 12 342 karty bez jednostki nadrzędnej, w tym 2 266
ośrodków pomocy i 345 centrów pomocy rodzinie. Karta gminy była przez to
ślepa — obywatel nie przechodził z gminy do swojego ośrodka pomocy, choć
związek jest oczywisty i wynika z ustawy.

Wiązanie idzie po **terytorium**, nie po nazwie: jednostka gminna trafia do
urzędu swojej gminy, powiatowa do starostwa swojego powiatu. Nazwy bywają
zwodnicze („Miejski Ośrodek Pomocy Społecznej w Nowym Mieście" stoi w gminie
Nowe Miasto nad Pilicą albo Nowe Miasto Lubawskie), a kolumny `gmina`
i `powiat` przy karcie pochodzą z wykazu TERYT.

Czego ten moduł nie robi: nie wiąże jednostek, których szczebel nie wynika
z rodzaju (dom pomocy społecznej bywa prowadzony przez powiat, przez gminę
i przez podmiot niepubliczny — rejestr wojewody tego nie rozstrzyga), i nie
wiąże niczego, gdy w powiecie albo gminie nie ma jednoznacznego urzędu.
"""

SZCZEBEL_GMINNY = (
    "Ośrodki pomocy społecznej",
    "Centra usług społecznych",
    "Urzędy stanu cywilnego",
    "Straże gminne i miejskie",
    "Środowiskowe domy samopomocy",
)
SZCZEBEL_POWIATOWY = (
    "Powiatowe Centra Pomocy Rodzinie",
    "Powiatowe Urzędy Pracy",
    "Powiatowe Urzędy Pracy - filie",
    "Komendy Państwowej Straży Pożarnej",
    "Powiatowe zespoły do spraw orzekania o stopniu niepełnosprawności",
    "Powiatowe inspektoraty nadzoru budowlanego",
    "Zarządy dróg powiatowych",
    "Placówki opiekuńczo-wychowawcze",
)

RODZAJ_STAROSTWA = "Starostwa powiatowe"
RODZAJE_URZEDU_GMINY = ("Urzędy gmin", "Urzędy miast na prawach powiatu", "Urzędy miast")


def _urzedy_gmin(baza):
    """Urząd gminy wedle pary (powiat, gmina) — jeden na parę albo żaden.

    Para, do której pasują dwa urzędy (gmina miejska i wiejska o tej samej
    nazwie w jednym powiecie), zostaje pominięta: wskazanie któregokolwiek
    byłoby zgadywaniem.
    """
    wykaz: dict = {}
    dwuznaczne = set()
    for rodzaj in RODZAJE_URZEDU_GMINY:
        for ident, powiat, gmina in baza.execute(
            "SELECT id, lower(IFNULL(powiat,'')), lower(IFNULL(gmina,'')) FROM karty"
            " WHERE rodzaj = ? AND IFNULL(TRIM(gmina),'') <> ''", (rodzaj,)
        ):
            klucz = (powiat, gmina)
            if klucz in wykaz and wykaz[klucz] != ident:
                dwuznaczne.add(klucz)
            wykaz.setdefault(klucz, ident)
    for klucz in dwuznaczne:
        wykaz.pop(klucz, None)
    return wykaz


def _starostwa(baza):
    wykaz: dict = {}
    dwuznaczne = set()
    for ident, powiat in baza.execute(
        "SELECT id, lower(IFNULL(powiat,'')) FROM karty"
        " WHERE rodzaj = ? AND IFNULL(TRIM(powiat),'') <> ''", (RODZAJ_STAROSTWA,)
    ):
        if powiat in wykaz and wykaz[powiat] != ident:
            dwuznaczne.add(powiat)
        wykaz.setdefault(powiat, ident)
    for powiat in dwuznaczne:
        wykaz.pop(powiat, None)
    return wykaz


def _wedle_teryt(baza, rodzaje, dlugosc):
    """Kod TERYT → karta urzędu, jeden na kod albo żaden.

    Kolumny `gmina` i `powiat` bywają przy karcie puste — w zasobie jest tak
    przy 147 jednostkach gminnych. Kod TERYT siedziby bywa wtedy obecny
    i mówi to samo, tylko liczbami, więc służy za drugie wejście do wykazu.
    """
    wykaz: dict = {}
    dwuznaczne: set = set()
    znaki = ",".join("?" * len(rodzaje))
    for ident, teryt_j, teryt_s in baza.execute(
        "SELECT id, teryt_jednostki, teryt_siedziby FROM karty"
        " WHERE rodzaj IN (%s)" % znaki, rodzaje
    ):
        kod = ((teryt_j or teryt_s) or "").strip()[:dlugosc]
        if len(kod) != dlugosc:
            continue
        if kod in wykaz and wykaz[kod] != ident:
            dwuznaczne.add(kod)
        wykaz.setdefault(kod, ident)
    for kod in dwuznaczne:
        wykaz.pop(kod, None)
    return wykaz


def zastosuj(baza):
    liczby = {"gminne": 0, "powiatowe": 0, "z_teryt": 0, "bez_organu": 0}
    gminy = _urzedy_gmin(baza)
    powiaty = _starostwa(baza)
    gminy_teryt = _wedle_teryt(baza, RODZAJE_URZEDU_GMINY, 7)
    powiaty_teryt = _wedle_teryt(baza, (RODZAJ_STAROSTWA,), 4)

    for rodzaje, wykaz, klucz_karty, nazwa_liczby in (
        (SZCZEBEL_GMINNY, gminy,
         lambda w: (w[1], w[2]), "gminne"),
        (SZCZEBEL_POWIATOWY, powiaty,
         lambda w: w[1], "powiatowe"),
    ):
        znaki = ",".join("?" * len(rodzaje))
        wiersze = baza.execute(
            "SELECT id, lower(IFNULL(powiat,'')), lower(IFNULL(gmina,'')),"
            " COALESCE(NULLIF(teryt_jednostki, ''), teryt_siedziby) FROM karty"
            " WHERE rodzaj IN (%s) AND jednostka_nadrzedna_id IS NULL" % znaki,
            rodzaje,
        ).fetchall()
        wykaz_teryt = gminy_teryt if nazwa_liczby == "gminne" else powiaty_teryt
        dlugosc = 7 if nazwa_liczby == "gminne" else 4
        for wiersz in wiersze:
            organ = wykaz.get(klucz_karty(wiersz))
            if not organ:
                kod = (wiersz[3] or "").strip()[:dlugosc]
                organ = wykaz_teryt.get(kod) if len(kod) == dlugosc else None
                if organ:
                    liczby["z_teryt"] += 1
            if not organ or organ == wiersz[0]:
                liczby["bez_organu"] += 1
                continue
            baza.execute(
                "UPDATE karty SET jednostka_nadrzedna_id = ? WHERE id = ?",
                (organ, wiersz[0]))
            baza.execute(
                "INSERT OR IGNORE INTO powiazania(instytucja_id, cel_id, rola)"
                " VALUES (?,?,'jednostka podległa')", (organ, wiersz[0]))
            liczby[nazwa_liczby] += 1
    return liczby


def sprawdz(baza):
    uwagi = []
    for rodzaje, opis in ((SZCZEBEL_GMINNY, "gminne"), (SZCZEBEL_POWIATOWY, "powiatowe")):
        znaki = ",".join("?" * len(rodzaje))
        bez = baza.execute(
            "SELECT COUNT(*) FROM karty WHERE rodzaj IN (%s)"
            " AND jednostka_nadrzedna_id IS NULL" % znaki, rodzaje).fetchone()[0]
        if bez:
            uwagi.append("jednostki %s bez organu prowadzącego: %d" % (opis, bez))

    # Zapętlenie hierarchii jest gorsze od jej braku: drzewo przestaje się
    # kończyć, a wyliczenie ścieżki wisi.
    petle = baza.execute(
        "SELECT COUNT(*) FROM karty a JOIN karty b ON b.id = a.jednostka_nadrzedna_id"
        " WHERE b.jednostka_nadrzedna_id = a.id").fetchone()[0]
    if petle:
        uwagi.append("zapętlone wskazania jednostki nadrzędnej: %d" % petle)
    return uwagi
