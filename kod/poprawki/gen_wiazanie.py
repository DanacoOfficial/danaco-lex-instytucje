"""Generator zestawu zmian dla pkt 10 — wiązanie gmin o tej samej nazwie.

Zakres pkt 10 w części 5 (dane):
* **9 kart z TERYT-em siedziby z innego województwa** — gmina dostała kod TERC
  swojej imienniczki z innego województwa. Poprawny kod ustalono: 6 z kart tej
  samej gminy w bazie (kod zgodny z województwem i powiatem), 3 ze źródeł
  publicznych (ZPP, geoportal, GUS). Każdy do potwierdzenia rejestrem TERC.
* **urzędy bez karty** — do wykazu (utworzenie kart to budowa źródła prawdy,
  część 4; prawdziwe duplikaty nie dostają osobnej karty).

Dołożenie TERYT do klucza nazwy (rozróżnienie imienniczek) realizuje pkt 18
(`gen_dublety.py`). „Przepięcie kart na właściwe wiersze" wynika z warstwy
zastanej i należy do budowy źródła prawdy (część 4) — opis w raporcie.

Uruchomienie:
    python3 kod/poprawki/gen_wiazanie.py <baza> <katalog_wyjscia>
"""

import sqlite3
import sys

from zestaw import Wykaz, Zestaw

# karta -> (poprawny TERC, źródło, dowód)
TERYT_KART = {
    6207: ("0603122", "zpp.pl / stat.gov.pl",
           "gmina wiejska Wierzbica, powiat chełmski, woj. lubelskie — TERC "
           "0603122 (ZPP zpp.pl/gmina/603122); zastany 1425112 to Wierzbica "
           "w woj. mazowieckim"),
    6252: ("0608112", "zpp.pl / stat.gov.pl",
           "gmina Ostrówek, powiat lubartowski, woj. lubelskie — TERC 0608112 "
           "(ZPP zpp.pl/gmina/608112); zastany 1017062 to woj. łódzkie"),
    8232: ("3213062", "pl.wikipedia.org / stat.gov.pl",
           "gmina wiejska Sławno, powiat sławieński — TERC 3213062 (GUS); "
           "zastany 1007072 to woj. łódzkie"),
    6654: ("1205072", "baza (karty tej gminy)",
           "gmina Moszczenica, powiat gorlicki, woj. małopolskie — TERC 1205072 "
           "z innych kart tej gminy w bazie; zastany 1010062 to woj. łódzkie"),
    7540: ("2213082", "baza (karty tej gminy)",
           "gmina Osiek, powiat starogardzki, woj. pomorskie — TERC 2213082 "
           "z innych kart tej gminy; zastany 0402082 to woj. kujawsko-pomorskie"),
    7653: ("2410032", "baza (karty tej gminy)",
           "gmina Miedźna, powiat pszczyński, woj. śląskie — TERC 2410032 z "
           "innych kart tej gminy; zastany 1433062 to woj. mazowieckie"),
    7661: ("2411082", "baza (karty tej gminy)",
           "gmina Rudnik, powiat raciborski, woj. śląskie — TERC 2411082 z "
           "innych kart tej gminy; zastany 0606092 to woj. lubelskie"),
    7744: ("2604073", "baza (karty tej gminy)",
           "gmina Łagów, powiat kielecki, woj. świętokrzyskie — TERC 2604073 z "
           "innych kart tej gminy; zastany 0808022 to woj. lubuskie"),
    8070: ("3020022", "baza (karty tej gminy)",
           "gmina Czermin, powiat pleszewski, woj. wielkopolskie — TERC 3020022 "
           "z innych kart tej gminy; zastany 1811032 to woj. podkarpackie"),
}


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(10)
    for kid, (teryt, zrodlo, dowod) in TERYT_KART.items():
        r = c.execute("select teryt_siedziby from karty where id=?", (kid,)).fetchone()
        przed = r["teryt_siedziby"] if r else ""
        z.dodaj("karty", kid, "teryt_siedziby", przed, teryt, zrodlo, dowod,
                uwagi="pkt 10: karta z TERYT siedziby z innego województwa; "
                      "do potwierdzenia rejestrem TERC (pkt 29)")
    w = Wykaz(10)
    for r in c.execute(
            "select u.id,u.nazwa,u.miejscowosc,u.teryt_siedziby,u.rodzaj "
            "from urzedy u where not exists (select 1 from karty k where "
            "k.tabela_zastana='urzedy' and k.id_zastany=u.id)"):
        w.dodaj("karty", f"urzedy:{r['id']}", "(nowa karta)",
                f"{r['nazwa']} ({r['miejscowosc']}, teryt {r['teryt_siedziby']})",
                "utworzyć kartę dla urzędu bez karty przy budowie źródła prawdy "
                "(część 4); pominąć prawdziwe duplikaty (pkt 18)")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 10: {len(z)} zmian TERYT → {sz}")
    print(f"pkt 10: {len(w)} urzędów bez karty do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
