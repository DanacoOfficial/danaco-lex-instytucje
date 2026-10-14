"""Jednostki lokalne: karta oddziału wiązana z kartą instytucji macierzystej.

REGON czternastoznakowy oznacza **jednostkę lokalną** — oddział, filię albo
placówkę instytucji, której REGON dziewięcioznakowy stanowi jego pierwsze
dziewięć znaków. W zasobie stoi 1 568 takich kart i dotąd nic ich nie łączyło
z macierzą: audyt odczytał je jako dublety („ten sam Miejski Ośrodek Pomocy
Społecznej w Pile trzy razy"), bo poza adresem nic ich nie odróżniało.

Zwinąć ich nie wolno — to są prawdziwe, różne adresy, pod które człowiek
przychodzi. Wiążemy je powiązaniem, żeby karta macierzysta pokazywała swoje
placówki, a karta placówki mówiła, czyją jest częścią.

Rozstrzyga sam identyfikator, nie nazwa: nazwy bywają identyczne także tam,
gdzie chodzi o dwie różne instytucje (ośrodek pomocy gminy miejskiej i gminy
wiejskiej o tej samej nazwie mają różne NIP-y i różne REGON-y).
"""

ROLA_LOKALNA = "jednostka lokalna"
ROLA_MACIERZ = "jednostka macierzysta"


def _pary(baza):
    return baza.execute(
        "SELECT l.id, l.nazwa, m.id, m.nazwa FROM karty AS l JOIN karty AS m"
        "   ON LENGTH(l.regon) = 14 AND LENGTH(m.regon) = 9"
        "  AND substr(l.regon, 1, 9) = m.regon AND l.id <> m.id"
    ).fetchall()


def zastosuj(baza):
    liczby = {"powiazan_lokalnych": 0, "kart_lokalnych": 0}
    lokalne = set()
    for lokalna, nazwa_lokalnej, macierz, nazwa_macierzy in _pary(baza):
        # Licznik pokazuje wiersze naprawdę dopisane, nie próby: przy powtórzonym
        # biegu ma wyjść zero, inaczej dziennik kłamie o nakładzie pracy.
        for instytucja, cel, rola, nazwa in (
            (macierz, lokalna, ROLA_LOKALNA, nazwa_lokalnej),
            (lokalna, macierz, ROLA_MACIERZ, nazwa_macierzy),
        ):
            if baza.execute(
                "SELECT 1 FROM powiazania WHERE instytucja_id = ? AND cel_id = ?"
                "   AND rola = ?", (instytucja, cel, rola)).fetchone():
                continue
            baza.execute(
                "INSERT INTO powiazania (instytucja_id, cel_id, rola, cel_nazwa)"
                " VALUES (?, ?, ?, ?)", (instytucja, cel, rola, nazwa))
            liczby["powiazan_lokalnych"] += 1
        lokalne.add(lokalna)
    liczby["kart_lokalnych"] = len(lokalne)
    return liczby


def sprawdz(baza):
    bez_wiazania = baza.execute(
        "SELECT COUNT(*) FROM karty AS l WHERE LENGTH(l.regon) = 14"
        "   AND EXISTS (SELECT 1 FROM karty m WHERE LENGTH(m.regon) = 9"
        "                 AND m.regon = substr(l.regon, 1, 9))"
        "   AND NOT EXISTS (SELECT 1 FROM powiazania p WHERE p.instytucja_id = l.id"
        "                     AND p.rola = ?)", (ROLA_MACIERZ,)).fetchone()[0]
    return ["jednostki lokalne bez wiązania z macierzą: %d" % bez_wiazania] \
        if bez_wiazania else []
