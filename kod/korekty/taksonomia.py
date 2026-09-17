"""Rozdzielenie worka „Instytucje spoza drzewa katalogowego" na grupy właściwe.

Drzewo katalogowe powstało z wykazu, który obejmował wycinek instytucji.
Wszystko, czego w nim nie było — a więc połowa zasobu, 13 695 kart w 46
rodzajach — trafiało do jednej gałęzi zbiorczej. Dla odbiorcy wygląda to jak
taksonomia niedokończona: notariusz, komisariat Policji, ośrodek pomocy
społecznej i muzeum stoją w jednym worku, bo łączy je wyłącznie to, że nie
było ich w pierwotnym wykazie.

Przypisanie idzie po rodzaju, wprost i jawnie. Nie jest wyliczane ze słów
w nazwie: „Inspektorat Weterynarii" i „Inspektorat Transportu Drogowego"
dzielą słowo, a należą do dwóch różnych dziedzin. Wykaz poniżej jest
rozstrzygnięciem redakcyjnym i tak ma być czytany.

Rodzaj spoza wykazu zostaje tam, gdzie był — lepiej, żeby czekał widoczny
w gałęzi zbiorczej, niż żeby trafił do grupy dobranej zgadywaniem.
"""

WOREK = "Instytucje spoza drzewa katalogowego"

# rodzaj karty → grupa katalogowa
PRZYPISANIE = {
    # Wymiar sprawiedliwości i zawody prawnicze
    "Kancelarie notarialne": "Sądy i komornicy",
    "Zespoły kuratorskiej służby sądowej": "Sądy i komornicy",
    "Opiniodawcze zespoły sądowych specjalistów": "Sądy i komornicy",
    "Zakłady poprawcze i schroniska dla nieletnich": "Sądy i komornicy",
    "Prokuratury — jednostki pozostałe": "Prokuratury",

    # Samorząd i administracja terenowa
    "Urzędy stanu cywilnego": "Administracja",
    "Straże gminne i miejskie": "Administracja",
    "Kuratoria oświaty": "Administracja",
    "Archiwa państwowe": "Administracja",
    "Wojewódzkie urzędy ochrony zabytków": "Administracja",
    "Inspekcja geodezyjna i kartograficzna": "Administracja",
    "Urzędy miar": "Administracja",

    # Pomoc społeczna
    "Ośrodki pomocy społecznej": "Pomoc społeczna",
    "Centra usług społecznych": "Pomoc społeczna",
    "Domy pomocy społecznej": "Pomoc społeczna",
    "Placówki opiekuńczo-wychowawcze": "Pomoc społeczna",
    "Środowiskowe domy samopomocy": "Pomoc społeczna",
    "Ośrodki interwencji kryzysowej": "Pomoc społeczna",
    "Ośrodki adopcyjne": "Pomoc społeczna",

    # Służby, inspekcje i straże
    "Jednostki Policji — komendy powiatowe i komisariaty": "Służby mundurowe",
    "Komendy Państwowej Straży Pożarnej": "Służby mundurowe",
    "Jednostki Straży Granicznej": "Służby mundurowe",
    "Jednostki ABW": "Służby mundurowe",

    # Nadzór budowlany, sanitarny, weterynaryjny, środowiskowy
    "Powiatowe inspektoraty nadzoru budowlanego": "Inspekcje i nadzór",
    "Powiatowe stacje sanitarno-epidemiologiczne": "Inspekcje i nadzór",
    "Inspektoraty weterynarii": "Inspekcje i nadzór",
    "Inspektoraty ochrony roślin i nasiennictwa": "Inspekcje i nadzór",
    "Inspektoraty ochrony środowiska": "Inspekcje i nadzór",
    "Inspekcja Handlowa": "Inspekcje i nadzór",
    "Inspektoraty jakości handlowej artykułów rolno-spożywczych": "Inspekcje i nadzór",
    "Inspektoraty transportu drogowego": "Inspekcje i nadzór",
    "Urzędy górnicze": "Inspekcje i nadzór",

    # Środowisko, lasy i gospodarka wodna
    "Jednostki Wód Polskich": "Środowisko i gospodarka przestrzenna",
    "Regionalne dyrekcje ochrony środowiska": "Środowisko i gospodarka przestrzenna",
    "Nadleśnictwa": "Środowisko i gospodarka przestrzenna",
    "Parki narodowe": "Środowisko i gospodarka przestrzenna",
    "Parki krajobrazowe": "Środowisko i gospodarka przestrzenna",
    "Państwowa Straż Rybacka": "Środowisko i gospodarka przestrzenna",

    # Rolnictwo i rynki rolne
    "Placówki ARiMR": "Rolnictwo i rynki rolne",
    "Oddziały KOWR": "Rolnictwo i rynki rolne",

    # Transport i drogi
    "Zarządy dróg powiatowych": "Transport i drogi",
    "Zarządy dróg wojewódzkich": "Transport i drogi",
    "Oddziały GDDKiA": "Transport i drogi",
    "Wojewódzkie ośrodki ruchu drogowego": "Transport i drogi",

    # Kultura
    "Muzea wpisane do Państwowego Rejestru Muzeów": "Kultura",
    "Państwowe instytucje kultury": "Kultura",

    # Administracja skarbowa
    "Oddziały celne": "Krajowa administracja skarbowa",
    "Krajowa Informacja Skarbowa": "Krajowa administracja skarbowa",
    "Krajowa administracja skarbowa — jednostki pozostałe": "Krajowa administracja skarbowa",

    # Nauka i szkolnictwo wyższe
    "Uczelnie publiczne": "Nauka i szkolnictwo wyższe",
    "Instytuty Polskiej Akademii Nauk": "Nauka i szkolnictwo wyższe",
    "Instytuty badawcze": "Nauka i szkolnictwo wyższe",
    "Okręgowe komisje egzaminacyjne": "Nauka i szkolnictwo wyższe",

    # Samorządy zawodowe spoza zawodów prawniczych
    "Okręgowe izby lekarskie": "Samorządy zawodowe",
    "Okręgowe izby pielęgniarek i położnych": "Samorządy zawodowe",
    "Okręgowe izby aptekarskie": "Samorządy zawodowe",
    "Okręgowe izby lekarsko-weterynaryjne": "Samorządy zawodowe",
    "Okręgowe izby architektów": "Samorządy zawodowe",
    "Okręgowe izby inżynierów budownictwa": "Samorządy zawodowe",
}


def zastosuj(baza):
    liczby = {"przeniesionych": 0, "galezi": 0, "zostalo_w_worku": 0}
    galezie = set()
    for rodzaj, grupa in PRZYPISANIE.items():
        zmienione = baza.execute(
            "UPDATE karty SET grupa = ? WHERE rodzaj = ? AND grupa = ?",
            (grupa, rodzaj, WOREK),
        ).rowcount
        if zmienione:
            liczby["przeniesionych"] += zmienione
            galezie.add(rodzaj)
        baza.execute(
            "UPDATE katalog SET grupa = ? WHERE rodzaj = ? AND grupa = ?",
            (grupa, rodzaj, WOREK),
        )
    liczby["galezi"] = len(galezie)
    liczby["zostalo_w_worku"] = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE grupa = ?", (WOREK,)).fetchone()[0]
    return liczby


def sprawdz(baza):
    uwagi = []
    zostalo = baza.execute(
        "SELECT rodzaj, COUNT(*) FROM karty WHERE grupa = ?"
        " GROUP BY rodzaj ORDER BY COUNT(*) DESC", (WOREK,)).fetchall()
    for rodzaj, ile in zostalo:
        uwagi.append("rodzaj bez przypisanej grupy: %s (%d kart)" % (rodzaj, ile))
    rozjazd = baza.execute(
        "SELECT COUNT(*) FROM katalog k JOIN karty c ON c.tree = k.tree"
        " WHERE k.grupa <> c.grupa").fetchone()[0]
    if rozjazd:
        uwagi.append("karty w innej grupie niż ich gałąź katalogu: %d" % rozjazd)
    return uwagi
