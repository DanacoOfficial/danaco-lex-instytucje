"""Generator zestawu zmian dla pkt 100 — uzupełnienie danych TERYT z rejestru.

Źródło: rejestry TERC i SIMC (GUS), pobrane procedurą z pamięci projektu i złożone
w `rejestry/` (moduł `rejestry.py`). Dwa kierunki:

* **kod → nazwa.** Karta ma 7-cyfrowy kod TERC gminy siedziby, brak nazwy
  województwa/powiatu/gminy. Nazwy pobierane wprost z rejestru TERC (dowód: kod i
  nazwa z rejestru). Uzupełniane wyłącznie puste pola.

* **nazwa → kod.** Karta ma miejscowość i powiat, brak kodu. Kod gminy siedziby
  ustalany z rejestru SIMC (miejscowość → gmina) w granicach powiatu karty
  (rejestr TERC). Jednoznaczny → wpisywany; wieloznaczny albo powiat nierozpoznany
  → wykaz z kandydatami (nie zgadujemy).

Uruchomienie:
    python3 kod/poprawki/gen_teryt.py <baza> <katalog_wyjscia>
"""

import sqlite3
import sys

import rejestry
from zestaw import Wykaz, Zestaw


def generuj(baza, katalog):
    woj_m, pow_m, gmi_m = rejestry.wczytaj_terc()
    pow_idx = rejestry.indeks_powiatow(woj_m, pow_m)
    simc = rejestry.wczytaj_simc()
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(100)
    w = Wykaz(100)

    # --- kod → nazwa ---
    for r in c.execute("select id,teryt_siedziby,wojewodztwo,powiat,gmina "
                       "from karty where teryt_siedziby is not null "
                       "and length(teryt_siedziby)=7"):
        t = r["teryt_siedziby"]
        woj_n = woj_m.get(t[:2])
        pow_n = pow_m.get(t[:4])
        gmi_n = gmi_m.get(t)
        dowod = (f"rejestr TERC (GUS): kod {t} → województwo {woj_n}, powiat "
                 f"{pow_n}, gmina {gmi_n}")
        if woj_n and not r["wojewodztwo"]:
            z.dodaj("karty", r["id"], "wojewodztwo", r["wojewodztwo"],
                    woj_n.lower(), "stat.gov.pl (TERC)", dowod,
                    uwagi="pkt 100: kod→nazwa z rejestru TERC")
        if pow_n and not r["powiat"]:
            z.dodaj("karty", r["id"], "powiat", r["powiat"], pow_n,
                    "stat.gov.pl (TERC)", dowod,
                    uwagi="pkt 100: kod→nazwa z rejestru TERC")
        if gmi_n and not r["gmina"]:
            z.dodaj("karty", r["id"], "gmina", r["gmina"], gmi_n,
                    "stat.gov.pl (TERC)", dowod,
                    uwagi="pkt 100: kod→nazwa z rejestru TERC")
        if not gmi_n and (not r["powiat"] or not r["gmina"]) and not pow_n:
            w.dodaj("karty", r["id"], "powiat/gmina",
                    f"teryt={t}, powiat={r['powiat']}, gmina={r['gmina']}",
                    "kod TERC nie występuje w rejestrze — sprawdzić poprawność kodu")

    # --- nazwa → kod ---
    for r in c.execute("select id,miejscowosc,powiat,wojewodztwo,kod_pocztowy "
                       "from karty where (teryt_siedziby is null or "
                       "teryt_siedziby='') and miejscowosc is not null "
                       "and miejscowosc!=''"):
        kand = simc.get(rejestry.norm(r["miejscowosc"]), [])
        pow_kody = pow_idx.get((rejestry.norm(r["wojewodztwo"]),
                                rejestry.norm(r["powiat"])), set()) if r["powiat"] else set()
        if pow_kody:
            kand = [k for k in kand if (k["woj"] + k["pow"]) in pow_kody]
        gminy = {k["gmina7"] for k in kand}
        # bez powiatu rozstrzygamy tylko nazwy jednoznaczne w całym kraju
        if len(gminy) == 1:
            kod = next(iter(gminy))
            k0 = next(k for k in kand if k["gmina7"] == kod)
            gdzie = (f"w powiecie {r['powiat']}" if r["powiat"]
                     else "jednoznacznie w skali kraju")
            z.dodaj("karty", r["id"], "teryt_siedziby", "", kod,
                    "stat.gov.pl (SIMC/TERC)",
                    f"rejestr SIMC: miejscowość {k0['nazwa']} (SYM {k0['sym']}) "
                    f"{gdzie} → gmina siedziby {kod} (TERC)",
                    uwagi="pkt 100: nazwa→kod z rejestru SIMC (jednoznaczne)")
        else:
            trop = ""
            if gminy:
                trop = "; kandydaci SIMC: " + ", ".join(sorted(gminy))
            w.dodaj("karty", r["id"], "teryt_siedziby",
                    f"miejscowosc={r['miejscowosc']}, powiat={r['powiat']}, "
                    f"wojewodztwo={r['wojewodztwo']}, kod_poczt={r['kod_pocztowy']}",
                    "sprawdzono rejestr SIMC po miejscowości i powiecie karty; "
                    + ("brak dopasowania w tym powiecie" if not gminy
                       else "kilka gmin o tej nazwie — rozstrzygnąć kodem "
                            "pocztowym/współrzędnymi") + trop,
                    uwagi="pkt 100: nazwa→kod — do weryfikacji")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 100: {len(z)} zmian → {sz}")
    print(f"pkt 100: {len(w)} do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
