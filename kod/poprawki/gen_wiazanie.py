"""Generator zestawu zmian dla pkt 10 — wiązanie gmin o tej samej nazwie.

Gmina o nazwie powtarzającej się w kilku powiatach dostała przy ładowaniu kod
TERC i powiązanie (`tabela_zastana`/`id_zastany`) swojej imienniczki z innego
powiatu, a druga karta pary została bez powiązania. Naprawa (pkt 10 w całości
należy do części 5):

* **przepięcie kart na właściwe wiersze urzedy** — każda karta wskazuje wiersz
  `urzedy` swojego powiatu;
* **teryt_siedziby** — kod TERC właściwy dla powiatu karty;
* **nadanie karty 11 urzędom bez karty** — urząd właściwego powiatu, dotąd bez
  karty, po przepięciu ma kartę (drugi wiersz pary).

Pary i docelowe kody trzymane są w pliku wejściowym `wejscie/pkt10-pary.jsonl`
(poza kodem, K2.4). Dowód każdego kodu to wiersz rejestru TERC (GUS,
`rejestry/TERC_Urzedowy_*.csv`) oraz wiersz `urzedy` docelowego urzędu.

Uruchomienie:
    python3 kod/poprawki/gen_wiazanie.py <baza> <katalog_wyjscia>
"""

import json
import os
import sqlite3
import sys

from zestaw import Wykaz, Zestaw


def _pary(katalog):
    sciezka = os.path.join(katalog, "wejscie", "pkt10-pary.jsonl")
    with open(sciezka, encoding="utf-8") as f:
        return [json.loads(w) for w in f if w.strip()]


def _zastane(katalog):
    sciezka = os.path.join(katalog, "wejscie", "pkt10-zastane.jsonl")
    with open(sciezka, encoding="utf-8") as f:
        return [json.loads(w) for w in f if w.strip()]


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(10)
    w = Wykaz(10)
    for r in _pary(katalog):
        kid = r["karta"]
        k = c.execute("select teryt_siedziby,tabela_zastana,id_zastany "
                      "from karty where id=?", (kid,)).fetchone()
        if k is None:
            w.dodaj("karty", kid, "id_zastany", "", "brak karty w bazie")
            continue
        u = c.execute("select nazwa,powiat,teryt_siedziby,nip,regon,kpp_id "
                      "from urzedy where id=?", (r["urzad"],)).fetchone()
        dowod = (f"rejestr TERC (GUS) {r['terc']} → {r['teryt']} "
                 f"(woj. {r['wojewodztwo']}, powiat {r['powiat']}); "
                 f"urzedy/{r['urzad']}: {u['nazwa']} (powiat {u['powiat']}, "
                 f"NIP {u['nip']}); {r['rola']}")
        zrodlo = "stat.gov.pl (TERC)"
        # teryt_siedziby
        if (k["teryt_siedziby"] or "") != r["teryt"]:
            z.dodaj("karty", kid, "teryt_siedziby", k["teryt_siedziby"],
                    r["teryt"], zrodlo, dowod, uwagi="pkt 10: przepięcie gminy")
        # tabela_zastana
        if (k["tabela_zastana"] or "") != "urzedy":
            z.dodaj("karty", kid, "tabela_zastana", k["tabela_zastana"],
                    "urzedy", zrodlo, dowod, uwagi="pkt 10: przepięcie gminy")
        # id_zastany
        if (k["id_zastany"] or "") != r["urzad"]:
            z.dodaj("karty", kid, "id_zastany", k["id_zastany"], r["urzad"],
                    zrodlo, dowod, uwagi="pkt 10: przepięcie na właściwy urząd")
    # Warstwa zastana: wiersze `urzedy` z błędnym kodem TERC (imienniczka gminy
    # z innego rodzaju/powiatu). Wartości i dowód poza kodem — wejscie/pkt10-zastane.jsonl.
    for r in _zastane(katalog):
        u = c.execute("select teryt_siedziby from urzedy where id=?",
                      (r["urzad"],)).fetchone()
        if u and (u["teryt_siedziby"] or "") != r["po"]:
            z.dodaj("urzedy", r["urzad"], r["pole"], u["teryt_siedziby"],
                    r["po"], "stat.gov.pl (TERC)", r["dowod"],
                    uwagi=r.get("uwagi", ""))
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 10: {len(z)} zmian → {sz}")
    print(f"pkt 10: {len(w)} do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
