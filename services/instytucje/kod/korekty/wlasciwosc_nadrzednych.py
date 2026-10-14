"""Obszar właściwości jednostki nadrzędnej jako suma obszarów jej podległych.

Prokuratura okręgowa we Wrocławiu ma w bazie 39 wpisów o właściwości i żaden
z nich nie obejmuje Wrocławia — a przecież prokuratura okręgowa obejmuje obszar
swoich prokuratur rejonowych, w tym tych, które siedzą w mieście jej siedziby.
To luka wykazu źródłowego, nie stan rzeczy: zapytanie o komplet organów dla
Wrocławia nie zwracało prokuratury okręgowej.

Dopełniamy obszar z dołu: jednostka nadrzędna dziedziczy obszary jednostek,
które są jej podległe. To nie jest domysł — hierarchia stoi na rozporządzeniu
o siedzibach i obszarach właściwości, a obszar podległej pochodzi z tego samego
aktu. Jeżeli prokuratura rejonowa obejmuje gminę, to obejmuje ją też okręgowa,
która nad nią stoi; inaczej sprawa nie miałaby drugiej instancji.

Dopełniamy wyłącznie tam, gdzie zwierzchnictwo jest ustalone i gdzie oba
szczeble należą do jednej drabiny (prokuratura do prokuratury, sąd do sądu).
Nie przenosimy obszaru w dół ani w poprzek.
"""

# Szczeble, dla których dziedziczenie obszaru z dołu jest prawdziwe. Wykaz jest
# zamknięty celowo: dla urzędu gminy i starostwa taka reguła byłaby fałszem,
# bo starostwo nie obejmuje obszaru gminy w sensie właściwości instancyjnej.
DRABINY = (
    ("Prokuratury rejonowe", "Prokuratury okręgowe"),
    ("Prokuratury okręgowe", "Prokuratury regionalne"),
    ("Sądy rejonowe", "Sądy okręgowe"),
    ("Sądy okręgowe", "Sądy apelacyjne"),
)


def zastosuj(baza):
    liczby = {"obszarow_dopelnionych": 0, "jednostek": 0}
    jednostki = set()
    for rodzaj_podleglej, rodzaj_nadrzednej in DRABINY:
        wiersze = baza.execute(
            "SELECT DISTINCT nad.id, w.teryt, w.rodzaj_obszaru, w.obszar"
            "  FROM wlasciwosc w"
            "  JOIN karty pod ON pod.id = w.instytucja_id"
            "  JOIN karty nad ON nad.id = pod.jednostka_nadrzedna_id"
            " WHERE pod.rodzaj = ? AND nad.rodzaj = ?"
            "   AND IFNULL(TRIM(w.teryt), '') <> ''"
            "   AND NOT EXISTS (SELECT 1 FROM wlasciwosc istn"
            "                    WHERE istn.instytucja_id = nad.id"
            "                      AND istn.teryt = w.teryt)",
            (rodzaj_podleglej, rodzaj_nadrzednej),
        ).fetchall()
        for nadrzedna_id, teryt, rodzaj_obszaru, obszar in wiersze:
            baza.execute(
                "INSERT INTO wlasciwosc(instytucja_id, obszar, rodzaj_obszaru, teryt, zakres)"
                " VALUES (?,?,?,?,?)",
                (nadrzedna_id, obszar, rodzaj_obszaru, teryt,
                 "obszar jednostki podległej"),
            )
            jednostki.add(nadrzedna_id)
            liczby["obszarow_dopelnionych"] += 1
    liczby["jednostek"] = len(jednostki)
    return liczby


def sprawdz(baza):
    uwagi = []
    for _, rodzaj_nadrzednej in DRABINY:
        bez = baza.execute(
            "SELECT COUNT(*) FROM karty k WHERE k.rodzaj = ?"
            " AND NOT EXISTS (SELECT 1 FROM wlasciwosc w WHERE w.instytucja_id = k.id)",
            (rodzaj_nadrzednej,),
        ).fetchone()[0]
        if bez:
            uwagi.append("%s bez obszaru właściwości: %d" % (rodzaj_nadrzednej, bez))
    return uwagi
