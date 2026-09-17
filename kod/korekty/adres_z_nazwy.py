"""Wydzielenie adresu wklejonego w nazwę i uzupełnienie schematu witryny.

Rejestry wojewódzkie podają dom pomocy społecznej jednym ciągiem: „Dom Pomocy
Społecznej Wroniniec 59". Miejscowość i numer są tam nazwą, a pole `ulica`
zostaje puste — karta nie ma adresu, choć adres jest widoczny gołym okiem.
Dotyczy 223 kart pomocy społecznej.

Wydzielamy ostrożnie i tylko wtedy, gdy ogon nazwy ma kształt adresu: nazwa
miejscowa z numerem na końcu, przy pustym polu `ulica`. Nazwa własna z liczbą
w środku („Dom Pomocy Społecznej nr 2 w Krakowie") zostaje nietknięta, bo liczba
nie stoi na końcu.

Przy okazji schemat adresu witryny: „gov.pl/armenia" bez „https://" nie jest
odnośnikiem — przeglądarka czyta go jako ścieżkę względną.
"""

import re

# Ogon nazwy: JEDNO słowo pisane wielką literą, a po nim numer domu. Numer
# bywa z literą („12A") albo z łamanym („12/3"). Dwa słowa celowo nie są
# dopuszczone: wariant dwuwyrazowy zjadał człon rodzaju („Społecznej Wroniniec
# 59") albo odmienioną nazwę miejscową („Szarocinie Szarocin 1").
OGON_ADRESOWY = re.compile(
    r"\s+([A-ZĄĆĘŁŃÓŚŹŻ][\w\-]+\s+\d+[A-Za-z]?(?:/\d+[A-Za-z]?)?)\s*$"
)
# Nazwa nie może kończyć się przyimkiem — to znak, że odcięliśmy za dużo.
OGONY_URWANE = ("w", "we", "przy", "im", "dla", "nad", "pod")
SCHEMAT = re.compile(r"^[a-z][a-z0-9+.-]*://", re.I)

RODZAJE = ("%pomocy społecznej%", "%opiekuńczo%", "%samopomocy%")


def _rozdziel(nazwa):
    """Zwraca (nazwa bez ogona, adres) albo (nazwa, '') gdy ogona nie ma."""
    dopasowanie = OGON_ADRESOWY.search(nazwa or "")
    if not dopasowanie:
        return nazwa, ""
    skrocona = (nazwa[: dopasowanie.start()]).strip(" ,-")
    # Nazwa po odcięciu musi zostać nazwą, a nie samym rodzajem w urwanej formie.
    czlony = skrocona.split()
    if len(czlony) < 3 or czlony[-1].lower() in OGONY_URWANE:
        return nazwa, ""
    return skrocona, dopasowanie.group(1).strip()


def zastosuj(baza):
    liczby = {"adres_wydzielony": 0, "witryna_ze_schematem": 0}
    znaki = " OR ".join("rodzaj LIKE ?" for _ in RODZAJE)
    wiersze = baza.execute(
        "SELECT id, nazwa FROM karty WHERE IFNULL(TRIM(ulica), '') = ''"
        " AND nazwa GLOB '*[0-9]*' AND (%s)" % znaki, RODZAJE
    ).fetchall()
    for ident, nazwa in wiersze:
        skrocona, adres = _rozdziel(nazwa)
        if not adres:
            continue
        # Nazwa zostaje w brzmieniu rejestru w `nazwa_glowna`, żeby dało się
        # wrócić do zapisu źródłowego przy sporze o dane.
        baza.execute(
            "UPDATE karty SET ulica = ?,"
            " nazwa_glowna = CASE WHEN IFNULL(TRIM(nazwa_glowna),'') = ''"
            "                     THEN nazwa ELSE nazwa_glowna END"
            " WHERE id = ?", (adres, ident))
        liczby["adres_wydzielony"] += 1

    for ident, www in baza.execute(
        "SELECT id, www FROM karty WHERE www <> '' AND www NOT LIKE '%://%'"
    ).fetchall():
        baza.execute("UPDATE karty SET www = ? WHERE id = ?",
                     ("https://" + www.strip().lstrip("/"), ident))
        liczby["witryna_ze_schematem"] += 1
    return liczby


def sprawdz(baza):
    uwagi = []
    bez_schematu = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE www <> '' AND www NOT LIKE '%://%'"
    ).fetchone()[0]
    if bez_schematu:
        uwagi.append("adresy witryn bez schematu: %d" % bez_schematu)
    znaki = " OR ".join("rodzaj LIKE ?" for _ in RODZAJE)
    bez_adresu = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE IFNULL(TRIM(ulica), '') = '' AND (%s)" % znaki,
        RODZAJE).fetchone()[0]
    if bez_adresu:
        uwagi.append("karty pomocy społecznej bez adresu: %d" % bez_adresu)
    return uwagi
