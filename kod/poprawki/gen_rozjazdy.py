"""Generator dla pkt 16 — rozjazdy między warstwą bieżącą (karty) a zastaną.

Karta i wiersz warstwy zastanej (`urzedy`/`jednostki`) opisują tę samą instytucję,
lecz różnią się wartością. Reguła Operatora: dla każdej różnicy ustalić wartość
aktualną ze źródła publicznego i wpisać ją; czego nie da się ustalić — do wykazu
z opisem, **czego szukano** (nie tylko czego szukać).

Zakres (za planem): telefony, e-maile, osoby kierujące, właściwość, rachunki.

* **Telefon.** Źródło: Katalog Podmiotów Publicznych (dane.gov.pl), dopasowany po
  NIP/REGON. Gdy KPP niesie pojedynczy numer inny niż karta — wpisujemy go
  (postać kanoniczna). Numer wielokrotny → wykaz (nie zmniejszamy liczby wartości,
  pkt 87).
* **E-mail.** Adres ustalany ze strony kontaktowej instytucji — plik
  `wejscie/pkt16-email.jsonl` (kid, adres, URL, cytat). Rozjazd z ustalonym adresem
  → zmiana warstwy, która się różni (karta i/lub zastana), z URL i cytatem. Rozjazd
  bez ustalonego adresu → wykaz ze wskazaniem strony kontaktowej do odczytu.
* **Osoby kierujące.** Zweryfikowane poprawki (np. Pierwszy Prezes SN) z pliku
  `wejscie/pkt16-osoby.jsonl`. Pozostałe różnice nazwisk tej samej funkcji → wykaz
  z opisem, co sprawdzono (obie warstwy, ta sama funkcja, różne nazwisko;
  nierozstrzygnięte źródłem — do ustalenia na stronie/BIP).
* **Właściwość.** Zbiór kodów TERYT warstwy bieżącej (`wlasciwosc`) porównywany ze
  zbiorem warstwy zastanej (`wlasciwosc_miejscowa`/`urzedy_wlasciwosc_miejscowa`);
  różnica → wykaz z wypisem kodów po obu stronach (rozstrzygnąć rozporządzeniem).
* **Rachunki.** Różnice między warstwami → wykaz (nie usuwać wartości).

Uruchomienie:
    python3 kod/poprawki/gen_rozjazdy.py <baza> <katalog_wyjscia>
"""

import csv
import json
import os
import sqlite3
import sys

from telefon import rozbierz, znormalizowane_pole
from zestaw import Wykaz, Zestaw

KPP = ("/danaco/projekty/danaco-lex-instytucje/robocza/zrodla/2026-09-17-kpp/"
       "export_gov.csv")


def _indeks_kpp():
    nip, regon = {}, {}
    with open(KPP, encoding="utf-8", errors="replace", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            row = (r.get("Telefon") or "").strip(), (r.get("Strona www") or "").strip()
            n = (r.get("NIP") or "").strip()
            rg = (r.get("REGON") or "").strip()
            if n:
                nip.setdefault(n, row)
            if rg:
                regon.setdefault(rg, row)
    return nip, regon


def _kpp_dla(nip_idx, regon_idx, nip, regon):
    if nip and nip in nip_idx:
        return nip_idx[nip]
    if regon and regon in regon_idx:
        return regon_idx[regon]
    return None


def _email_ustalone(katalog):
    """Mapa kid → {po, url, cytat} — adresy ustalone ze stron kontaktowych.

    Plik `wejscie/pkt16-email.jsonl` powstaje z odczytu stron kontaktowych
    instytucji (URL i cytat w rekordzie); treść poza kodem (K2.4). Adresów
    nieustalonych plik nie zawiera — rozjazd bez wpisu trafia do wykazu.
    """
    sciezka = os.path.join(katalog, "wejscie", "pkt16-email.jsonl")
    mapa = {}
    if not os.path.exists(sciezka):
        return mapa
    with open(sciezka, encoding="utf-8") as f:
        for linia in f:
            if linia.strip():
                r = json.loads(linia)
                mapa[str(r["kid"])] = r
    return mapa


def _osoby_zweryfikowane(katalog, c, z):
    """Nanosi zweryfikowane poprawki osób z pliku wejściowego. Zwraca zbiór kluczy."""
    sciezka = os.path.join(katalog, "wejscie", "pkt16-osoby.jsonl")
    objete = set()
    if not os.path.exists(sciezka):
        return objete
    with open(sciezka, encoding="utf-8") as f:
        for linia in f:
            if not linia.strip():
                continue
            r = json.loads(linia)
            tab, klucz = r["tabela"], r["klucz"]
            objete.add((tab, klucz))
            row = c.execute(f"select * from {tab} where id=?", (klucz,)).fetchone()
            for zm in r["zmiany"]:
                przed = row[zm["pole"]] if row else ""
                if (przed or "") != zm["po"]:
                    z.dodaj(tab, klucz, zm["pole"], przed, zm["po"], r["domena"],
                            r["dowod"], uwagi="pkt 16: osoba kierująca (zweryfikowane)")
    return objete


def generuj(baza, katalog):
    nip_idx, regon_idx = _indeks_kpp()
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(16)
    w = Wykaz(16)
    osoby_objete = _osoby_zweryfikowane(katalog, c, z)
    email_ust = _email_ustalone(katalog)

    for warstwa in ("urzedy", "jednostki"):
        www_kol = "www"
        for r in c.execute(
                f"select k.id kid,k.telefon kt,k.email ke,k.nip,k.regon,"
                f"z.id zid,z.telefon zt,z.email ze,z.{www_kol} zwww from karty k "
                f"join {warstwa} z on k.tabela_zastana='{warstwa}' "
                f"and k.id_zastany=z.id"):
            # --- telefon: różnica wartości (nie samego formatu) ---
            if r["kt"] and r["zt"]:
                a, _ = znormalizowane_pole(r["kt"])
                b, _ = znormalizowane_pole(r["zt"])
                if a and b and a != b:
                    kpp = _kpp_dla(nip_idx, regon_idx, r["nip"], r["regon"])
                    karta_num, _, _ = rozbierz(r["kt"])
                    kpp_num, _, _ = rozbierz(kpp[0]) if kpp and kpp[0] else ([], [], [])
                    if len(karta_num) == 1 and len(kpp_num) == 1 and kpp_num[0] != karta_num[0]:
                        z.dodaj("karty", r["kid"], "telefon", r["kt"], kpp_num[0],
                                "dane.gov.pl (KPP)",
                                f"telefon aktualny z KPP (dopasowanie po NIP "
                                f"{r['nip']}/REGON {r['regon']}); karta i warstwa "
                                f"zastana rozjechane ('{r['kt']}' vs '{r['zt']}')",
                                uwagi="pkt 16: rozjazd telefonu (numer pojedynczy)")
                    else:
                        trop = f"; KPP podaje '{kpp[0]}'" if kpp and kpp[0] else ""
                        w.dodaj("karty", r["kid"], "telefon",
                                f"karta '{r['kt']}' vs zastana '{r['zt']}'",
                                "sprawdzono KPP (dane.gov.pl); numer wielokrotny albo "
                                "brak pojedynczego numeru w KPP — ustalić aktualny ze "
                                "strony instytucji, nie zmniejszając liczby wartości"
                                + trop)
            # --- e-mail: adres aktualny ze strony kontaktowej instytucji ---
            if r["ke"] and r["ze"] and r["ke"].strip().lower() != r["ze"].strip().lower():
                ust = email_ust.get(str(r["kid"]))
                if ust is not None:
                    po = ust["po"]
                    dowod = (f"karta {r['kid']}: adres ze strony kontaktowej "
                             f"instytucji ({ust['url']}): {ust['cytat']}")
                    # poprawiamy tę warstwę, która różni się od ustalonego adresu
                    if (r["ke"] or "").strip().lower() != po.strip().lower():
                        z.dodaj("karty", r["kid"], "email", r["ke"], po,
                                ust["url"], dowod, uwagi="pkt 16: e-mail ze strony")
                    if (r["ze"] or "").strip().lower() != po.strip().lower():
                        z.dodaj(warstwa, r["zid"], "email", r["ze"], po,
                                ust["url"], dowod,
                                uwagi="pkt 16: e-mail ze strony (warstwa zastana)")
                else:
                    kpp = _kpp_dla(nip_idx, regon_idx, r["nip"], r["regon"])
                    www = (kpp[1] if kpp else "") or (r["zwww"] or "")
                    w.dodaj("karty", r["kid"], "email",
                            f"karta '{r['ke']}' vs zastana '{r['ze']}'",
                            "adres nieustalony automatycznie w tej rundzie; strona "
                            "kontaktowa do odczytu: "
                            + (www or "brak URL w KPP i warstwie zastanej")
                            + " — odczytać adres i uzupełnić wejscie/pkt16-email.jsonl",
                            uwagi="pkt 16: rozjazd e-maila (do odczytu ze strony)")

    # --- osoby kierujące: różnice nazwisk tej samej funkcji między warstwami ---
    for r in c.execute(
            "select k.id kid,k.nazwa,o.id oid,o.funkcja of,o.imie oimie,"
            "o.nazwisko onaz,f.id fid,f.funkcja ff,f.imie fimie,f.nazwisko fnaz "
            "from karty k "
            "join osoby o on o.instytucja_id=k.id and o.kieruje=1 "
            "join jednostki j on k.tabela_zastana='jednostki' and k.id_zastany=j.id "
            "join osoby_funkcyjne f on f.jednostka_id=j.id "
            "where lower(trim(o.funkcja))=lower(trim(f.funkcja))"):
        if ("osoby", str(r["oid"])) in osoby_objete or ("osoby_funkcyjne", str(r["fid"])) in osoby_objete:
            continue
        okart = f"{r['oimie']} {r['onaz']}".strip()
        ozast = f"{r['fimie']} {r['fnaz']}".strip()
        if okart.lower() != ozast.lower():
            w.dodaj("osoby", r["oid"], "nazwisko",
                    f"karta '{okart}' vs zastana '{ozast}' (funkcja {r['of']}, "
                    f"instytucja {r['nazwa']})",
                    "sprawdzono: obie warstwy niosą tę samą funkcję "
                    f"('{r['of']}'), lecz różne nazwisko osoby kierującej; "
                    "zgodności nie rozstrzygnięto źródłem publicznym w tej rundzie "
                    "(nie zgadujemy, która warstwa jest aktualna) — ustalić bieżącą "
                    "osobę na stronie/BIP instytucji, część rekordów zastanych bywa "
                    "zniekształcona przy ładowaniu",
                    uwagi="pkt 16: rozjazd osoby kierującej (nierozstrzygnięty)")

    # --- właściwość: porównanie zbiorów TERYT warstwy bieżącej i zastanej ---
    # wlasciwosc (karta) vs wlasciwosc_miejscowa (jednostki) / urzedy_wlasciwosc_miejscowa (urzedy)
    def _teryt_karty(kid):
        return {x["teryt"] for x in c.execute(
            "select teryt from wlasciwosc where instytucja_id=? and "
            "coalesce(teryt,'')!='' and rodzaj_obszaru!='zakres spraw'", (kid,))}

    zastane = {
        "jednostki": ("wlasciwosc_miejscowa", "jednostka_id"),
        "urzedy": ("urzedy_wlasciwosc_miejscowa", "urzad_id"),
    }
    for warstwa, (tab_z, kol_z) in zastane.items():
        for r in c.execute(
                f"select k.id kid,k.nazwa,z.id zid from karty k "
                f"join {warstwa} z on k.tabela_zastana='{warstwa}' "
                f"and k.id_zastany=z.id"):
            ka = _teryt_karty(r["kid"])
            za = {x["teryt"] for x in c.execute(
                f"select teryt from {tab_z} where {kol_z}=? and "
                f"coalesce(teryt,'')!='' and coalesce(aktywna,'1')='1'", (r["zid"],))}
            if not ka or not za or ka == za:
                continue
            tylko_k = sorted(ka - za)
            tylko_z = sorted(za - ka)
            w.dodaj("wlasciwosc", r["kid"], "teryt",
                    f"instytucja {r['nazwa']}: zbiór TERYT właściwości warstwy "
                    f"bieżącej (wlasciwosc) i zastanej ({tab_z}) różny",
                    "sprawdzono: porównano kody TERYT obu warstw; tylko w karcie "
                    f"({len(tylko_k)}): {', '.join(tylko_k) or '—'}; tylko w "
                    f"warstwie zastanej ({len(tylko_z)}): {', '.join(tylko_z) or '—'}"
                    "; rozbieżność rozstrzygnąć obszarem właściwości z rozporządzenia "
                    "(t.j. Dz.U. 2026 poz. 492), nie usuwając wartości",
                    uwagi="pkt 16: rozjazd właściwości (zbiór TERYT)")

    # --- rachunki: różnice między warstwami ---
    for r in c.execute(
            "select k.id kid,k.nazwa,ur.rodzaj_rachunku rr,ur.numer_rachunku zn "
            "from karty k join urzedy u on k.tabela_zastana='urzedy' "
            "and k.id_zastany=u.id join urzedy_rachunki ur on ur.urzad_id=u.id "
            "where not exists (select 1 from rachunki ra where ra.instytucja_id=k.id "
            "and replace(ra.numer,' ','')=replace(ur.numer_rachunku,' ',''))"):
        if not (r["zn"] or "").strip():
            continue
        w.dodaj("rachunki", r["kid"], "numer",
                f"warstwa zastana (urzedy_rachunki): {r['rr']} {r['zn']} — brak "
                f"odpowiednika w rachunki karty {r['nazwa']}",
                "sprawdzić aktualny numer rachunku na stronie/BIP instytucji przed "
                "scaleniem warstw (nie usuwać wartości)",
                uwagi="pkt 16: rozjazd rachunku")

    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 16: {len(z)} zmian → {sz}")
    print(f"pkt 16: {len(w)} do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
