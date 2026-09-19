"""Generator zestawu zmian dla pkt 9 — NIP i REGON urzędów gmin.

Warstwa zastana bazy trzymała jeden NIP/REGON urzędu i rozdawała go wszystkim
gminom o tej samej nazwie (załącznik 1 planu). Reguła Operatora: identyfikator
idzie za podmiotem karty — karta „Urząd Gminy X" niesie NIP i REGON URZĘDU.

Źródło: Katalog Podmiotów Publicznych (dane.gov.pl, CC0) — rejestr urzędowy z
NIP i REGON każdego urzędu, rozróżniający urzędy imienniczki po powiecie.

Poprawka obejmuje dwie warstwy (WYMAGANIA-STALE 2.2 — dane tej samej instytucji
w każdej lokalizacji identyczne):
* **kartę** — `karty.nip`, `karty.regon`;
* **warstwę zastaną** — gdy karta wskazuje wiersz `urzedy` swojego powiatu, a ten
  niesie cudzy NIP/REGON/kpp_id (rozdany imienniczce), poprawiany jest też wiersz
  `urzedy`. Karty przepięte na inny powiat prostuje pkt 10 (przepięcie na wiersz
  z poprawnymi danymi).

Lista kart w pliku wejściowym `wejscie/pkt9-karty.jsonl` (poza kodem, K2.4).

Uruchomienie:
    python3 kod/poprawki/gen_gminy.py <baza> <katalog_wyjscia>
"""

import json
import os
import sqlite3
import sys

import kpp
from zestaw import Wykaz, Zestaw


def _karty(katalog):
    sciezka = os.path.join(katalog, "wejscie", "pkt9-karty.jsonl")
    with open(sciezka, encoding="utf-8") as f:
        return [json.loads(w) for w in f if w.strip()]


def _cele_pkt10(katalog):
    """Mapa karta → docelowy wiersz `urzedy` przepięcia z pkt 10.

    Po przepięciu (pkt 10) karta wskazuje ten wiersz, więc to jego warstwa
    zastana wymaga poprawy NIP/REGON/kpp_id, nie wiersza zastanego z bazy.
    """
    sciezka = os.path.join(katalog, "wejscie", "pkt10-pary.jsonl")
    if not os.path.exists(sciezka):
        return {}
    cele = {}
    with open(sciezka, encoding="utf-8") as f:
        for w in f:
            if w.strip():
                r = json.loads(w)
                cele[r["karta"]] = r["urzad"]
    return cele


def generuj(baza, katalog):
    idx, wg_powiatu = kpp.wczytaj_urzedy_gmin()
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(9)
    w = Wykaz(9)
    cele_pkt10 = _cele_pkt10(katalog)
    for wejscie in _karty(katalog):
        kid = wejscie["karta"]
        uwaga = wejscie.get("korroboracja", "")
        r = c.execute("select id,nazwa,miejscowosc,powiat,nip,regon,id_zastany "
                      "from karty where id=?", (kid,)).fetchone()
        if r is None:
            w.dodaj("karty", kid, "nip", "", "brak karty w bazie")
            continue
        m = kpp.dopasuj(idx, wg_powiatu, r["powiat"], r["miejscowosc"])
        if m is None:
            w.dodaj("karty", kid, "nip", f"{r['nip']}/{r['regon']}",
                    f"urząd gminy '{r['nazwa']}' w powiecie {r['powiat']} w KPP "
                    "(dane.gov.pl) — brak jednoznacznego dopasowania",
                    uwagi="ustalić NIP/REGON urzędu ze strony/BIP gminy")
            continue
        dowod = (f"KPP dane.gov.pl KPPID {m['KPPID']}: "
                 f"{m['Nazwa podmiotu']} (powiat {m['Powiat siedziby']}), "
                 f"NIP {m['NIP']}, REGON {m['REGON']}")
        # warstwa karty
        if m["NIP"] and m["NIP"] != r["nip"]:
            z.dodaj("karty", kid, "nip", r["nip"], m["NIP"],
                    kpp.DOMENA, dowod, uwagi=uwaga)
        if m["REGON"] and m["REGON"] != r["regon"]:
            z.dodaj("karty", kid, "regon", r["regon"], m["REGON"],
                    kpp.DOMENA, dowod, uwagi=uwaga)
        # warstwa zastana: poprawiamy wiersz `urzedy`, który karta wskazuje po
        # naprawie — docelowy wiersz przepięcia z pkt 10, a gdy karty nie
        # przepinano, wiersz zastany z bazy. Warunek zgodności powiatu chroni
        # przed poprawą cudzej imienniczki (przepięcia między powiatami — pkt 10).
        cel = cele_pkt10.get(kid) or r["id_zastany"]
        if cel:
            u = c.execute("select powiat,nip,regon,kpp_id from urzedy where id=?",
                          (cel,)).fetchone()
            if u and kpp.norm(u["powiat"]) == kpp.norm(r["powiat"]):
                dow_u = dowod + f"; wiersz urzedy/{cel} niósł dane " \
                                "rozdane imienniczce z innego powiatu"
                if m["NIP"] and (u["nip"] or "") != m["NIP"]:
                    z.dodaj("urzedy", cel, "nip", u["nip"], m["NIP"],
                            kpp.DOMENA, dow_u, uwagi="pkt 9: warstwa zastana")
                if m["REGON"] and (u["regon"] or "") != m["REGON"]:
                    z.dodaj("urzedy", cel, "regon", u["regon"],
                            m["REGON"], kpp.DOMENA, dow_u,
                            uwagi="pkt 9: warstwa zastana")
                if m["KPPID"] and (u["kpp_id"] or "") != m["KPPID"]:
                    z.dodaj("urzedy", cel, "kpp_id", u["kpp_id"],
                            m["KPPID"], kpp.DOMENA, dow_u,
                            uwagi="pkt 9: warstwa zastana")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    print(f"pkt 9: {len(z)} zmian → {sz}")
    if len(w):
        sw = w.zapisz(sys.argv[2])
        print(f"pkt 9: {len(w)} do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
