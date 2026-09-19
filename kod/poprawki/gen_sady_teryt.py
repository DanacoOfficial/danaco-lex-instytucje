"""Generator dla pkt 12 — TERYT obszarów właściwości sądów wskazujące obcy obszar.

Przy ładowaniu ten sam kod TERYT trafił do obszarów o powtarzającej się nazwie
w różnych sądach (kolizja nazw). Każdy obszar niesie teraz kod swojej właściwej
jednostki/miejscowości — z rejestru TERC/SIMC (GUS). Poprawiane są obie warstwy:
`wlasciwosc` (karty) i `wlasciwosc_miejscowa` (jednostki).

Rozstrzygnięcia (instytucja, obszar → poprawny kod) w pliku wejściowym
`wejscie/pkt12-sady.jsonl` (poza kodem, K2.4); dowód każdego kodu to wiersz
rejestru TERC/SIMC. Delegatury dużych miast (Warszawa, Kraków, Łódź, Poznań,
Wrocław) mają własne kody; dzielnice Gdańska własnego kodu nie mają, więc obszar
wskazuje gminę miejską Gdańsk (2261011).

Pozostałe wiersze z tym samym kodem współdzielonym na wyższych instancjach
(sądy okręgowe, apelacyjne) trafiają do wykazu — ich obszar wynika z
rozporządzenia o obszarach właściwości sądów, do rozstrzygnięcia sąd po sądzie.

Uruchomienie:
    python3 kod/poprawki/gen_sady_teryt.py <baza> <katalog_wyjscia>
"""

import json
import os
import sqlite3
import sys

from zestaw import Wykaz, Zestaw

# kody współdzielone, które wskazywały obcy obszar (do wykazu na wyższych instancjach)
KODY = ["0414063", "0414064", "0662011", "1464011", "1465108", "1608062", "3216022"]


def _klucz_wlasc(instytucja_id, obszar, rodzaj_obszaru, teryt):
    return json.dumps({"instytucja_id": instytucja_id, "obszar": obszar,
                       "rodzaj_obszaru": rodzaj_obszaru, "teryt": teryt},
                      ensure_ascii=False)


def _wczytaj(katalog):
    sciezka = os.path.join(katalog, "wejscie", "pkt12-sady.jsonl")
    with open(sciezka, encoding="utf-8") as f:
        return [json.loads(w) for w in f if w.strip()]


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(12)
    w = Wykaz(12)
    objete = set()  # (instytucja_id, obszar) rozstrzygnięte — nie dublować w wykazie
    for r in _wczytaj(katalog):
        dowod = (f"rejestr TERC/SIMC (GUS) {r['terc']} → {r['teryt_po']}; "
                 f"{r['sad']}; kod {r['teryt_przed']} wskazywał obcy obszar "
                 "(kolizja nazw przy ładowaniu)")
        if r["tabela"] == "wlasciwosc":
            klucz = _klucz_wlasc(r["instytucja_id"], r["obszar"],
                                 r["rodzaj_obszaru"], r["teryt_przed"])
            z.dodaj("wlasciwosc", klucz, "teryt", r["teryt_przed"], r["teryt_po"],
                    "stat.gov.pl (TERC/SIMC)", dowod, uwagi="pkt 12: kod obszaru")
            objete.add((r["instytucja_id"], r["obszar"]))
        else:  # wlasciwosc_miejscowa — klucz to id
            z.dodaj("wlasciwosc_miejscowa", r["id"], "teryt", r["teryt_przed"],
                    r["teryt_po"], "stat.gov.pl (TERC/SIMC)", dowod,
                    uwagi="pkt 12: warstwa zastana")

    # pozostałe rozjazdy tego samego kodu na sądach okręgowych/apelacyjnych
    for kod in KODY:
        for row in c.execute(
                "select w.instytucja_id,w.obszar,w.rodzaj_obszaru,k.nazwa,"
                "k.rodzaj from wlasciwosc w join karty k on k.id=w.instytucja_id "
                "where w.teryt=? and k.rodzaj like 'Sądy%'", (kod,)):
            if (row["instytucja_id"], row["obszar"]) in objete:
                continue
            rodzaj = (row["rodzaj"] or "")
            if rodzaj.startswith("Sądy rejonowe"):
                # sąd rejonowy nierozstrzygnięty w pliku — do wykazu
                w.dodaj("wlasciwosc",
                        _klucz_wlasc(row["instytucja_id"], row["obszar"],
                                     row["rodzaj_obszaru"], kod),
                        "teryt",
                        f"kod {kod} przy '{row['nazwa']}', obszar '{row['obszar']}'",
                        "ustalić kod obszaru z rejestru TERC/SIMC i rozporządzenia "
                        "o obszarach właściwości sądów (kolizja nazw)",
                        uwagi="pkt 12: sąd rejonowy do rozstrzygnięcia")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 12: {len(z)} zmian → {sz}")
    print(f"pkt 12: {len(w)} do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
