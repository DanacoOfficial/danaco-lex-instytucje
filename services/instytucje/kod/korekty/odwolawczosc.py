"""Korekta wskazań odwoławczych: kierunek relacji i szczebel sądu.

Relacja odwoławcza biegnie wyłącznie w górę — od jednostki do organu, który
rozpoznaje środki odwoławcze od jej orzeczeń. Zapis symetryczny, w którym sąd
wyższego rzędu ma za organ odwoławczy sąd niższego rzędu, jest usuwany.
Wydziałom sądów apelacyjnych wskazanie odwoławcze się zdejmuje: od orzeczenia
sądu apelacyjnego apelacja nie służy (art. 367 § 2 k.p.c.), a skarga kasacyjna
do Sądu Najwyższego jest innym środkiem i innej roli wymaga.
"""

# Szczeble w obrębie jednej drabiny ustrojowej. Porównywać wolno tylko
# pozycje z tej samej drabiny — sąd powszechny i administracyjny stoją obok
# siebie, nie jeden nad drugim.
SZCZEBLE = {
    "Sądy rejonowe": ("powszechne", 1),
    "Sądy okręgowe": ("powszechne", 2),
    "Sądy apelacyjne": ("powszechne", 3),
    "Sąd Najwyższy": ("powszechne", 4),
    "Sądy Administracyjne": ("administracyjne", 1),
    "Naczelny Sąd Administracyjny": ("administracyjne", 2),
    "Wojskowe sądy garnizonowe": ("wojskowe", 1),
    "Wojskowe sądy okręgowe": ("wojskowe", 2),
    "Prokuratury rejonowe": ("prokuratura", 1),
    "Prokuratury okręgowe": ("prokuratura", 2),
    "Prokuratury regionalne": ("prokuratura", 3),
    "Prokuratura Krajowa": ("prokuratura", 4),
}

ROLA_ODWOLAWCZA = "jednostka odwoławcza"
ROLA_PODLEGLA = "jednostka podległa"


def _szczeble(baza):
    """Zwraca odwzorowanie id karty na parę (drabina, stopień)."""
    wynik = {}
    for kartoteka, rodzaj in baza.execute("SELECT id, rodzaj FROM karty"):
        pozycja = SZCZEBLE.get(rodzaj or "")
        if pozycja:
            wynik[kartoteka] = pozycja
    return wynik


def _w_gore(szczeble, nizsza, wyzsza):
    """Czy druga jednostka stoi nad pierwszą w tej samej drabinie."""
    a = szczeble.get(nizsza)
    b = szczeble.get(wyzsza)
    if a is None or b is None:
        return None
    if a[0] != b[0]:
        return False
    return a[1] < b[1]


def zastosuj(baza):
    """Nanosi korektę na otwartą bazę. Zwraca słownik liczb do dziennika."""
    szczeble = _szczeble(baza)
    liczby = {
        "karty_nadrzedna_zdjeta": 0,
        "powiazania_odwolawcze_usuniete": 0,
        "powiazania_podlegle_usuniete": 0,
        "komorki_jednostka_zdjeta": 0,
        "komorki_komorka_zdjeta": 0,
    }

    # Wada u źródła: sąd apelacyjny ma za jednostkę nadrzędną sąd okręgowy.
    do_zdjecia = [
        kartoteka
        for kartoteka, nadrzedna in baza.execute(
            "SELECT id, jednostka_nadrzedna_id FROM karty WHERE jednostka_nadrzedna_id IS NOT NULL"
        )
        if _w_gore(szczeble, kartoteka, nadrzedna) is False
    ]
    for kartoteka in do_zdjecia:
        baza.execute("UPDATE karty SET jednostka_nadrzedna_id = NULL WHERE id = ?", (kartoteka,))
    liczby["karty_nadrzedna_zdjeta"] = len(do_zdjecia)

    # Kierunek odwrotny roli odwoławczej i podległości — usuwany w całości.
    odwrotne = [
        (instytucja, cel)
        for instytucja, cel in baza.execute(
            "SELECT instytucja_id, cel_id FROM powiazania WHERE rola = ?", (ROLA_ODWOLAWCZA,)
        )
        if _w_gore(szczeble, instytucja, cel) is False
    ]
    for instytucja, cel in odwrotne:
        baza.execute(
            "DELETE FROM powiazania WHERE instytucja_id = ? AND cel_id = ? AND rola = ?",
            (instytucja, cel, ROLA_ODWOLAWCZA),
        )
    liczby["powiazania_odwolawcze_usuniete"] = len(odwrotne)

    podlegle = [
        (instytucja, cel)
        for instytucja, cel in baza.execute(
            "SELECT instytucja_id, cel_id FROM powiazania WHERE rola = ?", (ROLA_PODLEGLA,)
        )
        if _w_gore(szczeble, cel, instytucja) is False
    ]
    for instytucja, cel in podlegle:
        baza.execute(
            "DELETE FROM powiazania WHERE instytucja_id = ? AND cel_id = ? AND rola = ?",
            (instytucja, cel, ROLA_PODLEGLA),
        )
    liczby["powiazania_podlegle_usuniete"] = len(podlegle)

    # Wskazania komórek prowadzące w dół albo w bok.
    komorki = baza.execute(
        """
        SELECT k.id, k.instytucja_id, k.jednostka_odwolawcza_id, c.instytucja_id
          FROM komorki AS k
          LEFT JOIN komorki AS c ON c.id = k.komorka_odwolawcza_id
         WHERE k.jednostka_odwolawcza_id IS NOT NULL OR k.komorka_odwolawcza_id IS NOT NULL
        """
    ).fetchall()
    for komorka, wlasna, jednostka, jednostka_celu in komorki:
        if jednostka is not None and _w_gore(szczeble, wlasna, jednostka) is False:
            baza.execute(
                "UPDATE komorki SET jednostka_odwolawcza_id = NULL WHERE id = ?", (komorka,)
            )
            liczby["komorki_jednostka_zdjeta"] += 1
        if jednostka_celu is not None and _w_gore(szczeble, wlasna, jednostka_celu) is False:
            baza.execute(
                "UPDATE komorki SET komorka_odwolawcza_id = NULL WHERE id = ?", (komorka,)
            )
            liczby["komorki_komorka_zdjeta"] += 1

    return liczby


def _czy_odwolawczy(nazwa_norm, rodzaj_spraw):
    """Czy wydział rozpoznaje środki odwoławcze — wedle nazwy i rodzaju spraw."""
    nazwa = nazwa_norm or ""
    rodzaj = (rodzaj_spraw or "").strip()
    if "odwolaw" in nazwa or rodzaj.startswith("odwolawczy_"):
        return True
    # Wydział pracy i ubezpieczeń społecznych sądu okręgowego rozpoznaje
    # odwołania w sprawach pracowniczych mimo braku słowa „odwoławczy”.
    if "pracy" in nazwa and "ubezpiecz" in nazwa:
        return True
    return rodzaj in {"pracy_ubezpieczen", "ubezpieczen"}


def sprawdz(baza):
    """Zwraca wykaz zastrzeżeń pozostałych po korekcie; pusty znaczy czysto."""
    szczeble = _szczeble(baza)
    zastrzezenia = []

    for kartoteka, nazwa, nadrzedna in baza.execute(
        """
        SELECT id, nazwa, jednostka_nadrzedna_id FROM karty
         WHERE jednostka_nadrzedna_id IS NOT NULL
        """
    ):
        if _w_gore(szczeble, kartoteka, nadrzedna) is False:
            zastrzezenia.append(f"karta {kartoteka} ({nazwa}): jednostka nadrzędna nie stoi wyżej")

    pary = set()
    for instytucja, cel, nazwa in baza.execute(
        "SELECT instytucja_id, cel_id, cel_nazwa FROM powiazania WHERE rola = ?",
        (ROLA_ODWOLAWCZA,),
    ):
        pary.add((instytucja, cel))
        if _w_gore(szczeble, instytucja, cel) is False:
            zastrzezenia.append(
                f"powiązanie {instytucja} → {cel} ({nazwa}): organ odwoławczy nie stoi wyżej"
            )
    for instytucja, cel in sorted(pary):
        if (cel, instytucja) in pary:
            zastrzezenia.append(
                f"powiązanie {instytucja} ↔ {cel}: rola odwoławcza zapisana symetrycznie"
            )

    for komorka, wlasna, jednostka in baza.execute(
        """
        SELECT id, instytucja_id, jednostka_odwolawcza_id FROM komorki
         WHERE jednostka_odwolawcza_id IS NOT NULL
        """
    ):
        if _w_gore(szczeble, wlasna, jednostka) is False:
            zastrzezenia.append(
                f"komórka {komorka}: wskazanie odwoławcze prowadzi do jednostki nie wyższego rzędu"
            )

    for komorka, wlasna, cel, jednostka_celu, nazwa_norm, rodzaj_spraw in baza.execute(
        """
        SELECT k.id, k.instytucja_id, c.id, c.instytucja_id, c.nazwa_norm, c.rodzaj_spraw
          FROM komorki AS k JOIN komorki AS c ON c.id = k.komorka_odwolawcza_id
        """
    ):
        if _w_gore(szczeble, wlasna, jednostka_celu) is False:
            zastrzezenia.append(
                f"komórka {komorka}: wydział odwoławczy {cel} nie stoi w sądzie wyższego rzędu"
            )
        elif not _czy_odwolawczy(nazwa_norm, rodzaj_spraw):
            zastrzezenia.append(f"komórka {komorka}: wydział {cel} nie jest wydziałem odwoławczym")

    return zastrzezenia
