"""Generator zestawu zmian dla pkt 100 — uzupełnienie danych TERYT.

Dwa kierunki, o różnej pewności:

* **kod → nazwa** (bezpieczny). Karta ma identyfikator TERC gminy siedziby, ale
  brak nazwy powiatu lub gminy. Identyfikator jednoznacznie wyznacza nazwy —
  odwzorowanie kod→nazwa jest 1:1 w rejestrze TERC. Budujemy mapę z kart, które
  mają komplet (kod i nazwy), i uzupełniamy braki tam, gdzie kod jest w bazie
  jednoznaczny. Do potwierdzenia rejestrem TERC (pkt 29, część 3).

* **nazwa → kod** (niepewny). Karta ma miejscowość i powiat, ale brak kodu.
  Wyznaczenie kodu z nazwy jest wieloznaczne (te same nazwy w różnych miejscach —
  to źródło błędów z pkt 12), więc tych kart nie ruszamy: idą do wykazu do
  weryfikacji rejestrem SIMC. Nie zgadujemy.

Uruchomienie:
    python3 kod/poprawki/gen_teryt.py <baza> <katalog_wyjscia>
"""

import collections
import sqlite3
import sys

from zestaw import Wykaz, Zestaw


def _mapy(c):
    """Jednoznaczne odwzorowania z bazy: gmina(7)→nazwy, powiat(4)→nazwy."""
    gmina = collections.defaultdict(collections.Counter)
    powiat = collections.defaultdict(collections.Counter)
    for r in c.execute("select teryt_siedziby,wojewodztwo,powiat,gmina from karty "
                       "where teryt_siedziby is not null and length(teryt_siedziby)=7"):
        t, woj, pow, gm = r
        if woj and pow and gm:
            gmina[t][(woj, pow, gm)] += 1
        if woj and pow:
            powiat[t[:4]][(woj, pow)] += 1
    gmina1 = {t: next(iter(v)) for t, v in gmina.items() if len(v) == 1}
    powiat1 = {t: next(iter(v)) for t, v in powiat.items() if len(v) == 1}
    return gmina1, powiat1


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    gmina1, powiat1 = _mapy(c)
    z = Zestaw(100)
    w = Wykaz(100)
    c.row_factory = sqlite3.Row
    # kod → nazwa: uzupełnij województwo, powiat, gminę z jednoznacznego kodu
    for r in c.execute("select id,teryt_siedziby,wojewodztwo,powiat,gmina "
                       "from karty where teryt_siedziby is not null "
                       "and length(teryt_siedziby)=7"):
        t = r["teryt_siedziby"]
        nazwy = gmina1.get(t)
        if nazwy:
            woj, pow, gm = nazwy
            dowod = (f"identyfikator TERC {t} w bazie jednoznacznie odpowiada "
                     f"województwu {woj}, powiatowi {pow}, gminie {gm}")
            uwagi = "kod→nazwa (1:1); do potwierdzenia rejestrem TERC (pkt 29)"
            if not r["wojewodztwo"]:
                z.dodaj("karty", r["id"], "wojewodztwo", r["wojewodztwo"], woj,
                        "rejestr TERC (GUS)", dowod, uwagi=uwagi)
            if not r["powiat"]:
                z.dodaj("karty", r["id"], "powiat", r["powiat"], pow,
                        "rejestr TERC (GUS)", dowod, uwagi=uwagi)
            if not r["gmina"]:
                z.dodaj("karty", r["id"], "gmina", r["gmina"], gm,
                        "rejestr TERC (GUS)", dowod, uwagi=uwagi)
        else:
            pow_nazwy = powiat1.get(t[:4])
            if pow_nazwy and (not r["powiat"] or not r["wojewodztwo"]):
                woj, pow = pow_nazwy
                dowod = (f"identyfikator TERC powiatu {t[:4]} w bazie jednoznacznie "
                         f"odpowiada województwu {woj}, powiatowi {pow}")
                uwagi = "kod→nazwa powiatu; gmina wieloznaczna — do rejestru TERC"
                if not r["wojewodztwo"]:
                    z.dodaj("karty", r["id"], "wojewodztwo", r["wojewodztwo"], woj,
                            "rejestr TERC (GUS)", dowod, uwagi=uwagi)
                if not r["powiat"]:
                    z.dodaj("karty", r["id"], "powiat", r["powiat"], pow,
                            "rejestr TERC (GUS)", dowod, uwagi=uwagi)
            elif not r["powiat"] or not r["gmina"]:
                w.dodaj("karty", r["id"], "powiat/gmina",
                        f"teryt={t}, powiat={r['powiat']}, gmina={r['gmina']}",
                        "kod TERC wieloznaczny w bazie — nazwy powiatu/gminy z "
                        "rejestru TERC (pkt 29)")
    # nazwa → kod: karty bez kodu — do weryfikacji rejestrem SIMC (nie zgadujemy)
    for r in c.execute("select id,miejscowosc,powiat,wojewodztwo from karty "
                       "where (teryt_siedziby is null or teryt_siedziby='') "
                       "and miejscowosc is not null and miejscowosc!=''"):
        w.dodaj("karty", r["id"], "teryt_siedziby",
                f"miejscowosc={r['miejscowosc']}, powiat={r['powiat']}, "
                f"wojewodztwo={r['wojewodztwo']}",
                "kod TERC/SIMC z rejestru GUS po miejscowości i powiecie; przy "
                "nazwie niejednoznacznej rozstrzyga kod pocztowy albo współrzędne "
                "(pkt 100) — nie zgadujemy")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 100: {len(z)} zmian (kod→nazwa) → {sz}")
    print(f"pkt 100: {len(w)} do weryfikacji (nazwa→kod, kod wieloznaczny) → {sw}")
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
