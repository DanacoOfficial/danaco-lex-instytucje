"""Organem jest piastun, nie urząd, który go obsługuje.

Ścieżki odwoławcze wskazywały adresata odwołania nazwą jednostki: „Małopolski
Urząd Wojewódzki w Krakowie" zamiast „Wojewoda Małopolski". Urząd wojewódzki
nie wydaje decyzji i odwołania nie rozpatruje — jest aparatem pomocniczym
wojewody (art. 51 ustawy o wojewodzie i administracji rządowej w województwie).
Dla odbiorcy to różnica praktyczna: odwołanie adresuje się do organu.

Przepisywane są wyłącznie kształty nazw, w których piastun wynika wprost
z ustawy. Samorządowe kolegium odwoławcze i sądy zostają, bo tam organem jest
sam kolegialny podmiot. Karta jednostki obsługującej zostaje wskazana bez
zmian w `organ_id` — pod tym adresem odwołanie się składa.
"""

import re

PRZEPISANIA = (
    # Wojewoda: przymiotnik województwa stoi już w nazwie urzędu.
    (re.compile(r"^([\w-]+) Urząd Wojewódzki (?:w|we) .+$"), r"Wojewoda \1"),
    (re.compile(r"^Izba Administracji Skarbowej (w|we) (.+)$"),
     r"Dyrektor Izby Administracji Skarbowej \1 \2"),
    (re.compile(r"^Wojewódzki Inspektorat Nadzoru Budowlanego (w|we) (.+)$"),
     r"Wojewódzki Inspektor Nadzoru Budowlanego \1 \2"),
    (re.compile(r"^Wojewódzka Stacja Sanitarno-Epidemiologiczna (w|we) (.+)$"),
     r"Państwowy Wojewódzki Inspektor Sanitarny \1 \2"),
    # Bywa „z Siedzibą w Krośnie" i bywa sama nazwa bez miasta — stąd człon
    # siedziby nieobowiązkowy i dopuszczone „we".
    (re.compile(r"^Wojewódzki Inspektorat Weterynarii(?:\s+z Siedzibą)?"
                r"(?:\s+(w|we)\s+(.+))?$"),
     r"Wojewódzki Lekarz Weterynarii \1 \2"),
    (re.compile(r"^Główny Inspektorat Weterynarii$"), "Główny Lekarz Weterynarii"),
    (re.compile(r"^Wojewódzki Inspektorat Ochrony Roślin i Nasiennictwa (w|we) (.+)$"),
     r"Wojewódzki Inspektor Ochrony Roślin i Nasiennictwa \1 \2"),
    (re.compile(r"^Główny Inspektorat Ochrony Roślin i Nasiennictwa$"),
     "Główny Inspektor Ochrony Roślin i Nasiennictwa"),
    (re.compile(r"^Komenda Wojewódzka Policji (w|we) (.+)$"),
     r"Komendant Wojewódzki Policji \1 \2"),
    (re.compile(r"^Komenda Wojewódzka Państwowej Straży Pożarnej (w|we) (.+)$"),
     r"Komendant Wojewódzki Państwowej Straży Pożarnej \1 \2"),
    (re.compile(r"^Regionalna Dyrekcja Lasów Państwowych (w|we) (.+)$"),
     r"Dyrektor Regionalnej Dyrekcji Lasów Państwowych \1 \2"),
    (re.compile(r"^Główny Urząd Nadzoru Budowlanego$"),
     "Główny Inspektor Nadzoru Budowlanego"),
    (re.compile(r"^Główny Inspektorat Sanitarny$"), "Główny Inspektor Sanitarny"),
)


def organ(nazwa):
    """Nazwa piastuna albo pusty ciąg, gdy kształt nazwy nic nie przesądza.

    Człon siedziby bywa nieobecny (sam „Wojewódzki Inspektorat Weterynarii"),
    a wtedy podstawienie zostawia po sobie puste miejsca — zwijamy je, żeby
    nazwa organu nie kończyła się spacjami.
    """
    for wzor, zamiana in PRZEPISANIA:
        if wzor.match(nazwa or ""):
            return " ".join(wzor.sub(zamiana, nazwa).split())
    return ""


def zastosuj(baza):
    liczby = {"krokow": 0, "nazw": 0}
    for nazwa, in baza.execute(
        "SELECT DISTINCT organ_nazwa FROM sciezki_odwolawcze"
        " WHERE organ_nazwa IS NOT NULL").fetchall():
        piastun = organ(nazwa)
        if not piastun:
            continue
        # Jednostka obsługująca zostaje odnotowana — pod jej adresem organ
        # urzęduje. Nie jest to pośrednik odwołania: odwołanie wnosi się za
        # pośrednictwem organu pierwszej instancji (art. 129 § 1 k.p.a.).
        zmienione = baza.execute(
            "UPDATE sciezki_odwolawcze SET organ_nazwa = ?,"
            " uwaga = TRIM(COALESCE(uwaga || '; ', '') || ?)"
            " WHERE organ_nazwa = ?",
            (piastun, "obsługę organu prowadzi: " + nazwa, nazwa),
        ).rowcount
        liczby["krokow"] += zmienione
        liczby["nazw"] += 1
    return liczby


def sprawdz(baza):
    zostale = [n for n, in baza.execute(
        "SELECT DISTINCT organ_nazwa FROM sciezki_odwolawcze"
        " WHERE organ_nazwa IS NOT NULL") if organ(n)]
    return ["ścieżki wskazujące urząd zamiast organu: %d nazw" % len(zostale)] \
        if zostale else []
