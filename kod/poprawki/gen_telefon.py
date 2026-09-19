"""Generator zestawu zmian dla pkt 101 — ujednolicenie zapisu telefonów.

Obejmuje pola telefonu i faksu we wszystkich warstwach danych kontaktowych:
karty, komórki (wydziały) i osoby funkcyjne (`osoby`). Dla każdego pola:

* separator ujednolicony na `; `, każdy numer w postaci kanonicznej `+48 …`;
* dopisek przy numerze (wewnętrzny „wew.", słowny „(komornik)", „(sekretariat)",
  „Telefoniczna Informacja Pacjenta") przeniesiony do pola `<pole>_dopisek`, z
  zachowaniem powiązania z numerem — **żadna treść nie ginie** (pkt 101, zasada
  „naprawiać, nie usuwać");
* numer nieczytelny (zła liczba cyfr) → całe pole do wykazu, bez kasowania.

Pola `<pole>_dopisek` zakłada część 4 w źródle prawdy (patrz raport, „Zmiany
wymagane u innych").

`wyklucz` — zbiór (tabela, klucz, pole), których nie ruszamy, bo poprawia je inny
zestaw (pkt 16 podmienia wartość numeru); zapobiega kolizji między zestawami.

Uruchomienie:
    python3 kod/poprawki/gen_telefon.py <baza> <katalog_wyjscia>
"""

import sqlite3
import sys

import telefon
from zestaw import Wykaz, Zestaw

# (tabela, kolumna klucza, pola telefoniczne)
CELE = [
    ("karty", "id", ("telefon", "faks")),
    ("komorki", "id", ("telefon", "faks")),
    ("osoby", "id", ("telefon",)),
]


def generuj(baza, katalog, wyklucz=None):
    wyklucz = wyklucz or set()
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(101)
    w = Wykaz(101)
    for tabela, pk, pola in CELE:
        kolumny = ", ".join((pk, *pola))
        for r in c.execute(f"select {kolumny} from {tabela}"):
            klucz = r[pk]
            for pole in pola:
                surowe = r[pole]
                if not surowe or not surowe.strip():
                    continue
                val, dop = telefon.znormalizowane_pole(surowe)
                if val is None:
                    w.dodaj(tabela, klucz, pole, surowe,
                            "numer niekanoniczny (zła liczba cyfr albo treść "
                            "nieczytelna) — ustalić poprawny ze strony instytucji",
                            uwagi="pkt 101: nie kasujemy, nie zgadujemy")
                    continue
                # kontrola: żadna litera z pola źródłowego nie może zniknąć
                utrata = telefon.litery(surowe) - telefon.litery(val) - telefon.litery(dop)
                if utrata:
                    w.dodaj(tabela, klucz, pole, surowe,
                            f"nie udało się zachować całej treści (litery {utrata}) "
                            "— ustalić ze strony instytucji",
                            uwagi="pkt 101: ochrona przed utratą treści")
                    continue
                if val != surowe and (tabela, str(klucz), pole) not in wyklucz:
                    z.dodaj(tabela, klucz, pole, surowe, val, "format kanoniczny",
                            "pkt 101: ujednolicenie separatora i postaci numeru "
                            "(KONTRAKTY.md K4); treść słowna przeniesiona do "
                            f"{pole}_dopisek", uwagi="pkt 101: format")
                pole_dop = f"{pole}_dopisek"
                if dop and (tabela, str(klucz), pole_dop) not in wyklucz:
                    z.dodaj(tabela, klucz, pole_dop, "", dop, "format kanoniczny",
                            "pkt 101: dopisek przeniesiony z numeru (żadna treść "
                            "nie ginie)", uwagi="pkt 101: dopisek")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 101: {len(z)} zmian → {sz}")
    print(f"pkt 101: {len(w)} do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
