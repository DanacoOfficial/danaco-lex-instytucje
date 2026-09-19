"""Generator zestawu zmian dla pkt 9 — NIP i REGON urzędów gmin.

Warstwa zastana bazy trzymała jeden NIP/REGON urzędu i rozdawała go wszystkim
gminom o tej samej nazwie (załącznik 1 planu). Reguła Operatora: identyfikator
idzie za podmiotem karty — karta „Urząd Gminy X" niesie NIP i REGON URZĘDU.

Źródło: Katalog Podmiotów Publicznych (dane.gov.pl, CC0) — rejestr urzędowy z
NIP i REGON każdego urzędu, rozróżniający urzędy imienniczki po powiecie. Zgodne
z ustaleniami załącznika 1 (potwierdzenia z BIP-ów), a dla dwóch kart o innej
nazwie siedziby dodatkowo sprawdzone na stronie/BIP gminy.

Uruchomienie:
    python3 kod/poprawki/gen_gminy.py <baza> <katalog_wyjscia>
"""

import sqlite3
import sys

import kpp
from zestaw import Wykaz, Zestaw

# Karty urzędów gmin z załącznika 1 planu (27 pozycji).
KARTY_9 = [6106, 6155, 7729, 10264, 6806, 6207, 7011, 7261, 8070, 7653, 7890,
           7923, 6737, 7177, 7188, 6039, 7540, 6227, 6725, 6792, 10136, 7071,
           6278, 6365, 6650, 10173, 7661]

# Karty o innej nazwie siedziby niż miejscowość karty — dopasowane zapasowo po
# powiecie, dodatkowo potwierdzone na stronie/BIP gminy (dowód w uwadze).
KORROBORACJA_BIP = {
    6207: "potwierdzone: ugwierzbica.bip.lubelskie.pl (Wierzbica-Osiedle, "
          "NIP 5631567598)",
    7177: "potwierdzone: czarna.biuletyn.net BIP (URZĄD GMINY W CZARNEJ, "
          "Czarna Górna, NIP 6891097670, REGON 000541517; NIP 6891190205 należy "
          "do GMINY, nie urzędu)",
}


def generuj(baza, katalog):
    idx, wg_powiatu = kpp.wczytaj_urzedy_gmin()
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(9)
    w = Wykaz(9)
    for kid in KARTY_9:
        r = c.execute("select id,nazwa,miejscowosc,powiat,nip,regon from karty "
                      "where id=?", (kid,)).fetchone()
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
        uwaga = KORROBORACJA_BIP.get(kid, "")
        if m["NIP"] and m["NIP"] != r["nip"]:
            z.dodaj("karty", kid, "nip", r["nip"], m["NIP"],
                    kpp.DOMENA, dowod, uwagi=uwaga)
        if m["REGON"] and m["REGON"] != r["regon"]:
            z.dodaj("karty", kid, "regon", r["regon"], m["REGON"],
                    kpp.DOMENA, dowod, uwagi=uwaga)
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
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
