"""Generator dla pkt 12 — TERYT obszarów właściwości sądów wskazujące kilka województw.

7 kodów TERYT jest przypisanych do sądów z różnych województw — skutek kolizji
nazw przy ładowaniu (ten sam kod trafił do jednostek o tak samo brzmiącym
obszarze). Każdy kod należy do jednego sądu (zgodnego województwem z kodem);
pozostałe sądy niosą go dla SWOJEGO obszaru o tej samej nazwie, który ma inny,
własny kod.

Rozstrzygalne ze źródła publicznego (poprawiane):
* **1465108** (Śródmieście, Warszawa) — poprawny: Sąd Rejonowy dla
  Warszawy-Śródmieścia. Błędnie noszą go: Sąd Rejonowy dla Krakowa-Śródmieścia
  (własny kod delegatury 1261059) i dla Łodzi-Śródmieścia (1061059). Kody
  delegatur z rejestru TERC (wykaz.rky.pl / GUS).

Wymagające rejestru SIMC i rozporządzenia (do wykazu, bez zgadywania):
* pozostałe 6 kodów — dzielnice Gdańska (Chełm, Siedlce, Rudniki, Brzeźno) oraz
  miejscowości o powtarzalnych nazwach (Nowe, Nowe Miasto…). Poprawny kod SIMC
  ich własnego obszaru wymaga rejestru SIMC (pkt 29, część 3).

Uruchomienie:
    python3 kod/poprawki/gen_sady_teryt.py <baza> <katalog_wyjscia>
"""

import collections
import json
import sqlite3
import sys

from zestaw import Wykaz, Zestaw

WOJ = {"02": "dolnośląskie", "04": "kujawsko-pomorskie", "06": "lubelskie",
       "08": "lubuskie", "10": "łódzkie", "12": "małopolskie", "14": "mazowieckie",
       "16": "opolskie", "18": "podkarpackie", "20": "podlaskie", "22": "pomorskie",
       "24": "śląskie", "26": "świętokrzyskie", "28": "warmińsko-mazurskie",
       "30": "wielkopolskie", "32": "zachodniopomorskie"}

KODY = ["0414063", "0414064", "0662011", "1464011", "1465108", "1608062", "3216022"]

# Poprawki rozstrzygnięte ze źródła: (kod, id_sądu) -> (nowy_teryt, dowód)
POPRAWKI = {
    ("1465108", 8832): ("1261059",
                        "delegatura Kraków-Śródmieście, TERC 1261059 (rejestr "
                        "TERC, wykaz.rky.pl/p1261); 1465108 to Śródmieście "
                        "Warszawy"),
    ("1465108", 8833): ("1061059",
                        "delegatura Łódź-Śródmieście, TERC 1061059 (rejestr "
                        "TERC, wykaz.rky.pl/p1061); 1465108 to Śródmieście "
                        "Warszawy"),
}


def _klucz(instytucja_id, obszar, rodzaj_obszaru, teryt):
    return json.dumps({"instytucja_id": instytucja_id, "obszar": obszar,
                       "rodzaj_obszaru": rodzaj_obszaru, "teryt": teryt},
                      ensure_ascii=False)


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(12)
    w = Wykaz(12)
    for kod in KODY:
        woj_kod = WOJ.get(kod[:2])
        rows = c.execute(
            "select w.instytucja_id,w.obszar,w.rodzaj_obszaru,k.nazwa,"
            "k.wojewodztwo,k.rodzaj from wlasciwosc w join karty k "
            "on k.id=w.instytucja_id where w.teryt=?", (kod,)).fetchall()
        sady = [r for r in rows if (r["rodzaj"] or "").lower().startswith("sądy rejonowe")]
        for r in sady:
            klucz_zm = ("1465108", r["instytucja_id"]) if kod == "1465108" else None
            if klucz_zm in POPRAWKI:
                nowy, dowod = POPRAWKI[klucz_zm]
                z.dodaj("wlasciwosc",
                        _klucz(r["instytucja_id"], r["obszar"], r["rodzaj_obszaru"], kod),
                        "teryt", kod, nowy, "rejestr TERC (GUS)", dowod,
                        uwagi="pkt 12: kod obszaru wskazywał obcy sąd")
            elif r["wojewodztwo"] != woj_kod:
                w.dodaj("wlasciwosc",
                        _klucz(r["instytucja_id"], r["obszar"], r["rodzaj_obszaru"], kod),
                        "teryt",
                        f"kod {kod} przy sądzie '{r['nazwa']}' ({r['wojewodztwo']}), "
                        f"obszar '{r['obszar']}'",
                        f"właściwy kod SIMC/TERC obszaru '{r['obszar']}' tego sądu "
                        f"(kod {kod} należy do woj. {woj_kod}); ustalić z rejestru "
                        "SIMC (pkt 29) i rozporządzenia o obszarach właściwości sądów",
                        uwagi="pkt 12: kolizja nazw obszaru")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 12: {len(z)} zmian (Śródmieście) → {sz}")
    print(f"pkt 12: {len(w)} kolizji do weryfikacji rejestrem SIMC → {sw}")
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
