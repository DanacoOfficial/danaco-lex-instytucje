"""Kontrola zgodności skrzynki e-Doręczeń oddziału z macierzystym inspektoratem.

Oddziały wojewódzkich inspektoratów (np. WIORiN) nie mają własnego adresu do
e-Doręczeń — korzystają ze skrzynki inspektoratu wojewódzkiego. Karta oddziału,
która niesie inny adres ADE niż jej inspektorat, wskazuje na pomyłkę (pkt 11:
oddział w Prudniku dostał skrzynkę WIORiN w Poznaniu).

Kontrola dopasowuje oddział do inspektoratu po nazwie: nazwa oddziału to nazwa
inspektoratu z dopiskiem „ Oddział …". Zwraca listę niezgodności — nadaje się
do wpięcia w bramkę (część 1) jako warta.
"""

import re

_ODDZIAL = re.compile(r"^(.*?)\s+Oddział\b")


def macierz(nazwa):
    """Nazwa inspektoratu macierzystego z nazwy oddziału albo None."""
    m = _ODDZIAL.match(nazwa or "")
    return m.group(1) if m else None


def niezgodnosci(polacz):
    """Lista (id_oddzialu, ade_oddzialu, id_macierzy, ade_macierzy).

    `polacz` to połączenie sqlite. Bierze karty z „ Oddział " w nazwie i ADE
    ustawionym; dopasowuje inspektorat po nazwie; zgłasza różnicę adresów.
    Używa własnego kursora, żeby nie ruszać `row_factory` wywołującego.
    """
    macierze = {}
    for kid, nazwa, ade in polacz.execute(
            "select id,nazwa,edoreczenia from karty "
            "where nazwa not like '% Oddział %'").fetchall():
        if ade:
            macierze[nazwa] = (kid, ade)
    wynik = []
    for kid, nazwa, ade in polacz.execute(
            "select id,nazwa,edoreczenia from karty "
            "where nazwa like '% Oddział %'").fetchall():
        if not ade:
            continue
        rodzic = macierz(nazwa)
        if rodzic and rodzic in macierze:
            id_m, ade_m = macierze[rodzic]
            if ade != ade_m:
                wynik.append((kid, ade, id_m, ade_m))
    return wynik
