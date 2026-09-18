"""Właściwość organów, których obszar jest ich własną gminą albo powiatem.

Ośrodek pomocy społecznej działa dla swojej gminy, powiatowy urząd pracy dla
swojego powiatu — to nie jest wniosek z danych, tylko ustrój: jednostka
organizacyjna gminy albo powiatu ma właściwość równą obszarowi tej jednostki
samorządu. Warstwa właściwości obejmowała dotąd 33 % kart, bo budowano ją
wyłącznie z rozporządzeń o obszarach sądów, prokuratur i urzędów skarbowych —
a tam, gdzie obszar wynika wprost z ustroju, nie było żadnego wpisu.

Wpisujemy wyłącznie tam, gdzie karta ma i kod TERYT, i nazwę obszaru: kod bez
nazwy albo nazwa bez kodu dawałaby wpis, którego nie da się ani pokazać, ani
wyszukać. Zakres opisujemy słowem „zadania własne", żeby było widać, że to
właściwość ustrojowa, a nie obszar wskazany rozporządzeniem.

Czego tu nie ma: notariuszy i komorników. Komornik ma rewir, ale wyznacza go
obszar sądu rejonowego, a nie gmina jego kancelarii; notariusz obszaru
właściwości nie ma w ogóle — czynności dokonuje w kancelarii, niezależnie od
miejsca zamieszkania stron. Wpisanie im gminy siedziby byłoby nieprawdą.
"""

PODSTAWA = "zadania własne jednostki samorządu"

RODZAJE_GMINNE = (
    "Ośrodki pomocy społecznej",
    "Miejskie Ośrodki Pomocy Społecznej/Miejskie Ośrodki Pomocy Rodzinie",
    "Centra usług społecznych",
    "Straże gminne i miejskie",
    "Urzędy stanu cywilnego",
    "Urzędy gmin",
    "Urzędy dzielnic",
)

RODZAJE_POWIATOWE = (
    "Powiatowe Centra Pomocy Rodzinie",
    "Powiatowe Urzędy Pracy",
    "Powiatowe inspektoraty nadzoru budowlanego",
    "Powiatowe stacje sanitarno-epidemiologiczne",
    "Inspektoraty weterynarii",
    "Komendy Państwowej Straży Pożarnej",
    "Jednostki Policji — komendy powiatowe i komisariaty",
    "Powiatowe zespoły do spraw orzekania o stopniu niepełnosprawności",
    "Zarządy dróg powiatowych",
    "Starostwa powiatowe",
    "Urzędy miast na prawach powiatu",
)

# Nazwy, po których poznajemy jednostkę szczebla wyższego wewnątrz rodzaju —
# komenda wojewódzka nie jest organem powiatowym i obszaru powiatu nie dostaje.
POMIJANE = ("Wojewódzk", "Komenda Główna", "Główny", "Stołeczn")


def _wpisy(baza, rodzaje, kolumna_nazwy, rodzaj_obszaru, dlugosc):
    znaki = ",".join("?" * len(rodzaje))
    wiersze = baza.execute(
        "SELECT k.id, k.nazwa, k.%s,"
        "       COALESCE(NULLIF(k.teryt_jednostki, ''), k.teryt_siedziby)"
        "  FROM karty AS k"
        " WHERE k.rodzaj IN (%s)"
        "   AND IFNULL(TRIM(k.%s), '') <> ''"
        "   AND LENGTH(COALESCE(NULLIF(k.teryt_jednostki, ''), k.teryt_siedziby)) >= ?"
        "   AND NOT EXISTS (SELECT 1 FROM wlasciwosc w WHERE w.instytucja_id = k.id)"
        % (kolumna_nazwy, znaki, kolumna_nazwy),
        (*rodzaje, dlugosc),
    ).fetchall()
    for kartoteka, nazwa, obszar, teryt in wiersze:
        if any(slowo in (nazwa or "") for slowo in POMIJANE):
            continue
        yield kartoteka, obszar.strip(), rodzaj_obszaru, teryt[:dlugosc]


def zastosuj(baza):
    liczby = {"gminnych": 0, "powiatowych": 0}
    for nazwa_liczby, rodzaje, kolumna, rodzaj_obszaru, dlugosc in (
        ("gminnych", RODZAJE_GMINNE, "gmina", "gmina", 7),
        ("powiatowych", RODZAJE_POWIATOWE, "powiat", "powiat", 4),
    ):
        for kartoteka, obszar, typ, teryt in _wpisy(
                baza, rodzaje, kolumna, rodzaj_obszaru, dlugosc):
            baza.execute(
                "INSERT INTO wlasciwosc (instytucja_id, obszar, rodzaj_obszaru,"
                " teryt, zakres) VALUES (?, ?, ?, ?, ?)",
                (kartoteka, obszar, typ, teryt, PODSTAWA))
            liczby[nazwa_liczby] += 1
    return liczby


def sprawdz(baza):
    uwagi = []
    for rodzaje, kolumna, dlugosc in ((RODZAJE_GMINNE, "gmina", 7),
                                      (RODZAJE_POWIATOWE, "powiat", 4)):
        zostalo = sum(1 for _ in _wpisy(baza, rodzaje, kolumna, "", dlugosc))
        if zostalo:
            uwagi.append("jednostki samorządowe bez obszaru własnego (%s): %d"
                         % (kolumna, zostalo))
    return uwagi
