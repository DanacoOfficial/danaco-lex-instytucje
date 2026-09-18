"""Właściwość organów, których obszar wynika wprost z ustroju terenowego.

Warstwa właściwości powstawała z rozporządzeń o obszarach sądów, prokuratur
i urzędów skarbowych, więc obejmowała 33 % kart. Tam, gdzie obszar wynika
z samego umiejscowienia organu, nie było żadnego wpisu — a jest ich większość.

**Rozróżnienie, na którym ten moduł stoi.** Nie każdy organ działający na
obszarze powiatu jest jednostką samorządu. Powiatowy urząd pracy i centrum
pomocy rodzinie to jednostki organizacyjne powiatu — ich właściwość to zadanie
własne samorządu. Komenda powiatowa Policji, komenda Państwowej Straży
Pożarnej, powiatowy inspektorat nadzoru budowlanego, stacja
sanitarno-epidemiologiczna i inspektorat weterynarii są **powiatową
administracją zespoloną**, czyli administracją rządową działającą pod
zwierzchnictwem starosty (art. 33b ustawy o samorządzie powiatowym). Ich obszar
też pokrywa powiat, ale podstawa jest inna i opisanie jej jako zadania własnego
samorządu byłoby nieprawdą. Pierwsza wersja tego modułu popełniła ten błąd
wobec 2 598 wpisów.

**Czego tu nie ma i dlaczego.** Komisariatów i komend rejonowych Policji:
komisariat obejmuje **część** powiatu, a jego obszar wyznacza zarządzenie
komendanta wojewódzkiego, którego w zasobie nie ma. Wpisanie komisariatowi
całego powiatu mówiłoby obywatelowi nieprawdę o tym, gdzie ma się zgłosić.
Notariuszy — notariusz obszaru właściwości nie ma w ogóle. Komorników — rewir
wyznacza obszar sądu rejonowego, nie gmina kancelarii.
"""

ZAKRES_SAMORZAD = "zadania własne jednostki samorządu"
ZAKRES_ZESPOLONA = "obszar działania — powiatowa administracja zespolona"

RODZAJE_GMINNE = (
    "Ośrodki pomocy społecznej",
    "Miejskie Ośrodki Pomocy Społecznej/Miejskie Ośrodki Pomocy Rodzinie",
    "Centra usług społecznych",
    "Straże gminne i miejskie",
    "Urzędy stanu cywilnego",
    "Urzędy gmin",
    "Urzędy dzielnic",
)

# Jednostki organizacyjne powiatu — zadanie własne samorządu.
RODZAJE_POWIATOWE_SAMORZAD = (
    "Powiatowe Centra Pomocy Rodzinie",
    "Powiatowe Urzędy Pracy",
    "Zarządy dróg powiatowych",
    "Starostwa powiatowe",
    "Urzędy miast na prawach powiatu",
)

# Powiatowa administracja zespolona — organy rządowe pod zwierzchnictwem
# starosty. Obszar ten sam, podstawa inna.
RODZAJE_POWIATOWE_ZESPOLONA = (
    "Powiatowe inspektoraty nadzoru budowlanego",
    "Powiatowe stacje sanitarno-epidemiologiczne",
    "Inspektoraty weterynarii",
    "Komendy Państwowej Straży Pożarnej",
    "Jednostki Policji — komendy powiatowe i komisariaty",
)

# Zadanie z zakresu administracji rządowej wykonywane przez powiat — ani
# zadanie własne, ani administracja zespolona.
RODZAJE_ZLECONE = (
    "Powiatowe zespoły do spraw orzekania o stopniu niepełnosprawności",
)
ZAKRES_ZLECONE = "obszar działania — zadanie zlecone z zakresu administracji rządowej"

# Nazwy, po których poznajemy jednostkę spoza szczebla, którego reguła dotyczy.
# „Komisariat" i „Komenda Rejonowa" obejmują część powiatu — obszaru im nie
# wpisujemy wcale, bo wyznacza go zarządzenie, którego w zasobie nie ma.
POMIJANE = ("Wojewódzk", "Komenda Główna", "Główny", "Stołeczn",
            "Komisariat", "Komenda Rejonowa", "Posterunek", "Rewir")


def _kandydaci(baza, rodzaje, kolumna_nazwy, dlugosc):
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
        yield kartoteka, obszar.strip(), teryt[:dlugosc]


REGULY = (
    ("gminnych", RODZAJE_GMINNE, "gmina", "gmina", 7, ZAKRES_SAMORZAD),
    ("powiatowych_samorzad", RODZAJE_POWIATOWE_SAMORZAD, "powiat", "powiat", 4,
     ZAKRES_SAMORZAD),
    ("powiatowych_zespolona", RODZAJE_POWIATOWE_ZESPOLONA, "powiat", "powiat", 4,
     ZAKRES_ZESPOLONA),
    ("powiatowych_zlecone", RODZAJE_ZLECONE, "powiat", "powiat", 4, ZAKRES_ZLECONE),
)


def zastosuj(baza):
    liczby = {nazwa: 0 for nazwa, *_ in REGULY}
    # Wpisy z pierwszej wersji modułu: organy rządowe opisane jako zadanie
    # własne samorządu i komisariaty z obszarem całego powiatu.
    liczby["zdjete_bledne"] = _zdejmij_bledne(baza)
    for nazwa_liczby, rodzaje, kolumna, typ_obszaru, dlugosc, zakres in REGULY:
        for kartoteka, obszar, teryt in _kandydaci(baza, rodzaje, kolumna, dlugosc):
            baza.execute(
                "INSERT INTO wlasciwosc (instytucja_id, obszar, rodzaj_obszaru,"
                " teryt, zakres) VALUES (?, ?, ?, ?, ?)",
                (kartoteka, obszar, typ_obszaru, teryt, zakres))
            liczby[nazwa_liczby] += 1
    return liczby


def _zdejmij_bledne(baza):
    """Zdejmuje wpisy pierwszej wersji: złą podstawę i zły obszar komisariatu."""
    znaki = ",".join("?" * len(RODZAJE_POWIATOWE_ZESPOLONA + RODZAJE_ZLECONE))
    zdjete = baza.execute(
        "DELETE FROM wlasciwosc WHERE zakres = ? AND instytucja_id IN"
        " (SELECT id FROM karty WHERE rodzaj IN (%s))" % znaki,
        (ZAKRES_SAMORZAD, *RODZAJE_POWIATOWE_ZESPOLONA, *RODZAJE_ZLECONE)).rowcount
    zdjete += baza.execute(
        "DELETE FROM wlasciwosc WHERE zakres IN (?, ?, ?) AND instytucja_id IN"
        " (SELECT id FROM karty WHERE %s)"
        % " OR ".join("nazwa LIKE ?" for _ in POMIJANE),
        (ZAKRES_SAMORZAD, ZAKRES_ZESPOLONA, ZAKRES_ZLECONE,
         *("%s%%" % slowo for slowo in POMIJANE))).rowcount
    return zdjete


def sprawdz(baza):
    uwagi = []
    znaki = ",".join("?" * len(RODZAJE_POWIATOWE_ZESPOLONA + RODZAJE_ZLECONE))
    zle = baza.execute(
        "SELECT COUNT(*) FROM wlasciwosc WHERE zakres = ? AND instytucja_id IN"
        " (SELECT id FROM karty WHERE rodzaj IN (%s))" % znaki,
        (ZAKRES_SAMORZAD, *RODZAJE_POWIATOWE_ZESPOLONA, *RODZAJE_ZLECONE)
    ).fetchone()[0]
    if zle:
        uwagi.append("organy rządowe opisane jako zadanie własne samorządu: %d" % zle)
    czesciowe = baza.execute(
        "SELECT COUNT(*) FROM wlasciwosc w JOIN karty k ON k.id = w.instytucja_id"
        " WHERE w.rodzaj_obszaru = 'powiat' AND (%s)"
        % " OR ".join("k.nazwa LIKE ?" for _ in POMIJANE),
        tuple("%s%%" % slowo for slowo in POMIJANE)).fetchone()[0]
    if czesciowe:
        uwagi.append("jednostki obejmujące część powiatu z obszarem całego powiatu: %d"
                     % czesciowe)
    return uwagi
