"""S9 — dobiera brakujące pola z Katalogu Podmiotów Publicznych.

Katalog był już przerobiony przez sekcje, więc zostaje niewiele — ale to, co zostaje,
ma dowód w wykazie urzędowym i nie ma powodu tego zostawiać. Dopasowanie idzie po
numerze REGON, a gdy go brak — po nazwie i mieście, zawsze przy dokładnie jednym
kandydacie po obu stronach.

Numeru infolinii krajowej nie przepisujemy: katalog podaje przy 368 urzędach skarbowych
numer Krajowej Informacji Skarbowej zamiast numeru urzędu, a wpisanie go drugi raz
niczego nie poprawia.
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import unicodedata
from pathlib import Path

csv.field_size_limit(10 ** 7)

POBRANO = "2026-09-15T00:00:00Z"
ID_NOWYCH_OD = 200000
INFOLINIE = {"48223300330", "48225601600"}
POLA = (("ade", "Adres do e-doręczeń (ADE)"), ("epuap", "Adresy elektroniczne (ESP)"),
        ("telefon", "Telefon"), ("www", "Strona www"))


def klucz(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower().replace("ł", "l"))
    s = "".join(z for z in s if unicodedata.category(z) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s)).strip()


def telefon(surowy: str) -> str:
    """Katalog zapisuje numer ciągiem cyfr — doprowadzamy do postaci z bazy.

    Bierzemy wyłącznie numery dziewięciocyfrowe. Katalog zapisuje część numerów bez
    numeru kierunkowego („5516355") albo z doklejonym prefiksem („0480486755517") —
    takiego numeru nie da się wybrać, więc nie jest to uzupełnienie, tylko śmieć.
    """
    c = re.sub(r"\D", "", surowy or "")
    c = re.sub(r"^(?:0048|48|0)(?=\d{9}$)", "", c)
    if len(c) != 9:
        return ""
    return f"+48 {c[:2]} {c[2:5]} {c[5:7]} {c[7:]}"


def main():
    p = argparse.ArgumentParser(description="Dobiera brakujące pola z Katalogu Podmiotów Publicznych.")
    p.add_argument("--baza", required=True)
    p.add_argument("--katalog", required=True, help="export_gov.csv z dane.gov.pl")
    p.add_argument("--wyjscie", required=True)
    a = p.parse_args()

    with open(a.katalog, encoding="utf-8", errors="replace") as f:
        kpp = list(csv.DictReader(f, delimiter=";"))
    po_regon, po_nazwie = collections.defaultdict(list), collections.defaultdict(list)
    for x in kpp:
        regon = (x.get("REGON") or "").strip()
        if regon:
            po_regon[regon].append(x)
        po_nazwie[(klucz(x["Nazwa podmiotu"]), klucz(x.get("Miasto siedziby", "")))].append(x)

    with open(Path(a.baza) / "urzedy.tsv", encoding="utf-8") as f:
        urzedy = [r for r in csv.DictReader(f, delimiter="\t")
                  if str(r.get("id", "")).isdigit() and int(r["id"]) < ID_NOWYCH_OD]

    zrodlo = (f"{a.katalog} (dane.gov.pl zbiór 3520, Katalog Podmiotów Publicznych) — "
              "dopasowanie po REGON-ie albo po nazwie i mieście, przy jednym kandydacie")
    wynik, stat = [], collections.Counter()
    for r in urzedy:
        braki = [(pole, kol) for pole, kol in POLA if not (r.get(pole) or "").strip()]
        if not braki:
            continue
        regon = (r.get("regon") or "").strip()
        kandydaci = po_regon.get(regon, []) if regon else []
        if len(kandydaci) != 1:
            kandydaci = po_nazwie.get((klucz(r["nazwa"]), klucz(r["miejscowosc"])), [])
        if len(kandydaci) != 1:
            continue
        katalogowy = kandydaci[0]
        for pole, kol in braki:
            wartosc = (katalogowy.get(kol) or "").strip()
            if not wartosc:
                continue
            if pole == "telefon":
                wartosc = telefon(wartosc)
                if not wartosc:
                    stat["telefon:numer_niepelny_pominiety"] += 1
                    continue
                if re.sub(r"\D", "", wartosc) in INFOLINIE:
                    stat["telefon:infolinia_pominieta"] += 1
                    continue
            wynik.append({"plik": "urzedy.tsv", "id": int(r["id"]), "klucz": r["klucz"],
                          "pole": pole, "bylo": "", "jest": wartosc, "zrodlo": zrodlo,
                          "metoda": "katalog-podmiotow-publicznych", "pewnosc": "wysoka",
                          "sprawdzono": POBRANO})
            stat[f"{pole}:dobrane"] += 1

    wyjscie = Path(a.wyjscie)
    wyjscie.mkdir(parents=True, exist_ok=True)
    with open(wyjscie / "uzupelnienia.jsonl", "a", encoding="utf-8") as f:
        f.writelines(json.dumps(w, ensure_ascii=False) + "\n" for w in wynik)
    print(json.dumps({"dobranych": len(wynik), **stat}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
