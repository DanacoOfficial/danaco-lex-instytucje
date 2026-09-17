"""Nieregularna odmiana nazw miejscowych.

Rdzeniowanie obcina jedną regularną końcówkę i tyle wystarcza dla większości
słów. Polskie nazwy miejscowe odmieniają się jednak nieregularnie i ta reguła
ich nie łapie: użytkownik pisze „sąd w Łodzi", a indeks trzyma „lodz" —
„lodzi" po obcięciu daje „lodz" tylko przypadkiem, a „Gnieźnie" wobec
„Gniezno" albo „Pile" wobec „Piła" nie daje wcale.

Wykaz jest zamknięty i ręczny, bo obejmuje przypadki, w których reguła nie
działa. Zakres celowo wąski: wyłącznie miejscowości, bo tam nieregularność boli
najbardziej, a zbiór jest skończony. Forma spoza wykazu przechodzi dawną drogą.
"""

# forma odmieniona (bez znaków diakrytycznych) → mianownik w zapisie indeksu
FORMY = {
    "lodzi": "lodz", "lodzia": "lodz", "lodzią": "lodz",
    "gnieznie": "gniezno", "gniezna": "gniezno",
    "pile": "pila", "pily": "pila",
    "suwalkach": "suwalki", "suwalk": "suwalki",
    "katowicach": "katowice", "katowic": "katowice",
    "kielcach": "kielce", "kielc": "kielce",
    "gliwicach": "gliwice", "gliwic": "gliwice",
    "tychach": "tychy", "tych": "tychy",
    "bielsku": "bielsko", "bielska": "bielsko",
    "ostrowie": "ostrow", "ostrowa": "ostrow",
    "krakowie": "krakow", "krakowa": "krakow",
    "wroclawiu": "wroclaw", "wroclawia": "wroclaw",
    "poznaniu": "poznan", "poznania": "poznan",
    "gdansku": "gdansk", "gdanska": "gdansk",
    "szczecinie": "szczecin", "szczecina": "szczecin",
    "bydgoszczy": "bydgoszcz",
    "lublinie": "lublin", "lublina": "lublin",
    "bialymstoku": "bialystok", "bialegostoku": "bialystok",
    "rzeszowie": "rzeszow", "rzeszowa": "rzeszow",
    "torunie": "torun", "torunia": "torun",
    "olsztynie": "olsztyn", "olsztyna": "olsztyn",
    "opolu": "opole", "opola": "opole",
    "zielonej": "zielona", "gorze": "gora", "gory": "gora",
    "warszawie": "warszawa", "warszawy": "warszawa",
    "czestochowie": "czestochowa", "czestochowy": "czestochowa",
    "radomiu": "radom", "radomia": "radom",
    "sosnowcu": "sosnowiec", "sosnowca": "sosnowiec",
    "gdyni": "gdynia",
    "plocku": "plock", "plocka": "plock",
    "elblagu": "elblag", "elblaga": "elblag",
    "walbrzychu": "walbrzych", "walbrzycha": "walbrzych",
    "wloclawku": "wloclawek", "wloclawka": "wloclawek",
    "tarnowie": "tarnow", "tarnowa": "tarnow",
    "chorzowie": "chorzow", "chorzowa": "chorzow",
    "kaliszu": "kalisz", "kalisza": "kalisz",
    "legnicy": "legnica",
    "grudziadzu": "grudziadz", "grudziadza": "grudziadz",
    "slupsku": "slupsk", "slupska": "slupsk",
    "jaworznie": "jaworzno", "jaworzna": "jaworzno",
    "jeleniej": "jelenia",
    "nowym": "nowy", "starym": "stary",
}


def mianownik(slowo):
    """Zwraca mianownik nazwy miejscowej albo None, gdy formy nie znamy."""
    return FORMY.get((slowo or "").strip().lower())
