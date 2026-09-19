"""Generator zestawu zmian dla pkt 101 — ujednolicenie telefonów i faksów.

Czyta bazę (tylko do odczytu), dla każdego pola telefonicznego liczy postać
kanoniczną i tam, gdzie różni się od zastanej, dopisuje zmianę do zestawu.
Numery, których nie da się znormalizować maszynowo (222 niekanoniczne z planu),
trafiają do wykazu do weryfikacji — nie są kasowane ani zgadywane.

Dopisek „wew. NN" wyjęty z treści trafia do osobnego pola `telefon_dopisek`
(pole ustrukturyzowane w źródle prawdy — patrz „Zmiany wymagane u innych”:
część 4 dokłada kolumnę). Zestawy zmian dla części 4, nie zmiana bazy wprost.

Uruchomienie:
    python3 kod/poprawki/gen_telefon.py <baza> <katalog_wyjscia>
"""

import sqlite3
import sys

from telefon import znormalizowane_pole
from zestaw import Wykaz, Zestaw

# (tabela, pole klucza, pole telefoniczne, pole dopisku)
POLA = (
    ("karty", "id", "telefon", "telefon_dopisek"),
    ("karty", "id", "faks", "faks_dopisek"),
    ("komorki", "id", "telefon", "telefon_dopisek"),
    ("komorki", "id", "faks", "faks_dopisek"),
)


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    z = Zestaw(101)
    w = Wykaz(101)
    for tabela, klucz, pole, pole_dopisku in POLA:
        for kid, wartosc in c.execute(
                f"select {klucz},{pole} from {tabela} "
                f"where {pole} is not null and {pole}!=''"):
            nowe, dopisek = znormalizowane_pole(wartosc)
            if nowe is None:
                w.dodaj(tabela, kid, pole, wartosc,
                        "postać kanoniczna ze stron instytucji (plan numeracji "
                        "krajowej); numer o złej liczbie cyfr albo z treścią "
                        "nieczytelną — do ustalenia ze strony instytucji")
                continue
            if nowe != wartosc:
                z.dodaj(tabela, kid, pole, wartosc, nowe,
                        "plan numeracji krajowej UKE",
                        "ujednolicenie separatora na '; ' i układu cyfr do "
                        "postaci kanonicznej +48; treść numerów zachowana",
                        uwagi="normalizacja formatu (pkt 101)")
            if dopisek:
                z.dodaj(tabela, kid, pole_dopisku, "", dopisek,
                        "treść pola telefon zastanego",
                        "dopisek wewnętrzny wyjęty z numeru do osobnego pola "
                        "(pkt 101: dopiski w treści → osobne pole)",
                        uwagi="wymaga kolumny w schemacie źródła prawdy (część 4)")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    baza, katalog = sys.argv[1], sys.argv[2]
    z, w = generuj(baza, katalog)
    sz = z.zapisz(katalog)
    sw = w.zapisz(katalog)
    print(f"pkt 101: {len(z)} zmian → {sz}")
    print(f"pkt 101: {len(w)} pozycji do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
