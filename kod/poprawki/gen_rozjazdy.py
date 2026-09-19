"""Generator dla pkt 16 — rozjazdy telefonów i e-maili między kartą a warstwą zastaną.

Karta (warstwa bieżąca) i wiersz warstwy zastanej (`urzedy`/`jednostki`) opisują
tę samą instytucję, ale różnią się telefonem albo e-mailem. Reguła Operatora:
dla każdej różnicy ustalić wartość aktualną ze źródła publicznego i wpisać ją.

* **Telefon.** Źródło: Katalog Podmiotów Publicznych (dane.gov.pl, otwarty),
  dopasowany po NIP, a w braku po REGON. Gdzie KPP niesie numer inny niż karta —
  wpisujemy numer z KPP (postać kanoniczna). Różnice tylko w formacie rozstrzyga
  pkt 101; tu liczą się różnice wartości. Bez dopasowania KPP → wykaz.
* **E-mail.** KPP nie zawiera adresu e-mail, więc każdą różnicę rozstrzyga strona
  instytucji — 464 pozycje trafiają do wykazu z adresem www z KPP jako tropem
  (nie zgadujemy).

Uruchomienie:
    python3 kod/poprawki/gen_rozjazdy.py <baza> <katalog_wyjscia>
"""

import csv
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


def generuj(baza, katalog):
    nip_idx, regon_idx = _indeks_kpp()
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(16)
    w = Wykaz(16)
    for warstwa in ("urzedy", "jednostki"):
        for r in c.execute(
                f"select k.id kid,k.telefon kt,k.email ke,k.nip,k.regon,"
                f"z.telefon zt,z.email ze from karty k join {warstwa} z on "
                f"k.tabela_zastana='{warstwa}' and k.id_zastany=z.id"):
            # --- telefon: różnica wartości (nie samego formatu) ---
            if r["kt"] and r["zt"]:
                a, _ = znormalizowane_pole(r["kt"])
                b, _ = znormalizowane_pole(r["zt"])
                if a and b and a != b:  # realna różnica numerów
                    kpp = _kpp_dla(nip_idx, regon_idx, r["nip"], r["regon"])
                    karta_num, _, _ = rozbierz(r["kt"])
                    kpp_num, _, _ = rozbierz(kpp[0]) if kpp and kpp[0] else ([], [], [])
                    # Bezpiecznie tylko gdy oba to pojedynczy numer — podmiana
                    # numeru wielokrotnego groziłaby utratą wartości (pkt 87).
                    if len(karta_num) == 1 and len(kpp_num) == 1 and kpp_num[0] != karta_num[0]:
                        z.dodaj("karty", r["kid"], "telefon", r["kt"], kpp_num[0],
                                "dane.gov.pl (KPP)",
                                f"telefon aktualny z KPP (dopasowanie po NIP "
                                f"{r['nip']}/REGON {r['regon']}); karta i warstwa "
                                f"zastana rozjechane ('{r['kt']}' vs '{r['zt']}')",
                                uwagi="pkt 16: rozjazd telefonu (numer pojedynczy)")
                    else:
                        trop = ""
                        if kpp and kpp[0]:
                            trop = f"; KPP podaje '{kpp[0]}'"
                        w.dodaj("karty", r["kid"], "telefon",
                                f"karta '{r['kt']}' vs zastana '{r['zt']}'",
                                "aktualny telefon ze strony instytucji" + trop
                                + " (numer wielokrotny albo brak jednoznacznego "
                                "numeru w KPP — nie zmniejszamy liczby wartości)")
            # --- e-mail: KPP nie ma adresu, każda różnica na stronę instytucji ---
            if r["ke"] and r["ze"] and r["ke"].strip().lower() != r["ze"].strip().lower():
                kpp = _kpp_dla(nip_idx, regon_idx, r["nip"], r["regon"])
                www = kpp[1] if kpp else ""
                w.dodaj("karty", r["kid"], "email",
                        f"karta '{r['ke']}' vs zastana '{r['ze']}'",
                        "aktualny e-mail ze strony instytucji"
                        + (f" ({www})" if www else "") + "; KPP nie zawiera e-maila",
                        uwagi="pkt 16: rozjazd e-maila")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 16: {len(z)} zmian telefonu z KPP → {sz}")
    print(f"pkt 16: {len(w)} rozjazdów do weryfikacji ze strony instytucji → {sw}")
    return 0


if __name__ == "__main__":
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
