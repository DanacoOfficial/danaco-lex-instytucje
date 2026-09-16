"""S9 — dublety i usterki punktowe w złożonej bazie.

Dublet rozpoznajemy po trzech rzeczach naraz: ten sam rodzaj, ta sama nazwa i ten sam
kod TERYT siedziby. Sama nazwa nie wystarcza — Urząd Gminy Świdnica jest w dolnośląskim
i w lubuskim, to dwa różne urzędy.

Rozstrzygamy tylko te przypadki, w których oba rekordy stoją pod tym samym adresem
i mają ten sam telefon: wtedy to jedna instytucja wpisana dwa razy. Gdy adresy się
różnią, w grę wchodzi filia albo dwie instytucje o tej samej nazwie (ośrodek gminy
wiejskiej i ośrodek miasta), więc sprawa idzie do `watpliwe`, nie do usunięcia.

Zostaje rekord pełniejszy — o większej liczbie wypełnionych pól, a przy remisie
o niższym `id`.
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
# Rekordy dopisane przez sekcje dostają `id` dopiero przy scalaniu — numer z tej bazy
# nie przetrwa następnego biegu, więc takich rekordów nie wskazujemy do usunięcia.
ID_NOWYCH_OD = 200000
POLA_ADRESU = ("ulica", "nr_domu", "kod_pocztowy", "miejscowosc")
POLA_TRESCI = ("ulica", "nr_domu", "kod_pocztowy", "miejscowosc", "telefon", "faks", "email",
               "www", "nip", "regon", "epuap", "ade", "teryt_siedziby")


def klucz(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower().replace("ł", "l"))
    s = "".join(z for z in s if unicodedata.category(z) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s)).strip()


def cyfry(s: str) -> str:
    return re.sub(r"\D", "", s or "")


def wczytaj(p: Path) -> list[dict]:
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def pelnosc(r: dict) -> int:
    return sum(1 for p in POLA_TRESCI if (r.get(p) or "").strip())


def ten_sam_adres(a: dict, b: dict) -> bool:
    return all(klucz(a.get(p, "")) == klucz(b.get(p, "")) for p in POLA_ADRESU)


def ten_sam_telefon(a: dict, b: dict) -> bool:
    x, y = cyfry(a.get("telefon", "")), cyfry(b.get("telefon", ""))
    return not x or not y or x == y


ZRODLO = ("baza-instytucji-20260915/urzedy.tsv — dwa rekordy o tym samym rodzaju, nazwie, "
          "kodzie TERYT, adresie i telefonie opisują jedną instytucję")


def dublety(urzedy, usuniecia, watpliwe, stat):
    grupy = collections.defaultdict(list)
    for r in urzedy:
        grupy[(r["rodzaj"], klucz(r["nazwa"]), (r.get("teryt_siedziby") or "").strip())].append(r)

    for (rodzaj, _, teryt), w in grupy.items():
        if len(w) < 2 or not teryt:
            continue
        w = sorted(w, key=lambda r: (-pelnosc(r), int(r["id"])))
        zostaje, reszta = w[0], w[1:]
        for r in reszta:
            if ten_sam_adres(zostaje, r) and ten_sam_telefon(zostaje, r):
                usuniecia.append({
                    "plik": "urzedy.tsv", "id": int(r["id"]), "klucz": r["klucz"],
                    "nazwa": r["nazwa"], "zostaje": int(zostaje["id"]),
                    "zrodlo": ZRODLO, "metoda": "porownanie-wewnatrz-bazy",
                    "pewnosc": "wysoka", "sprawdzono": POBRANO,
                })
                stat[f"{rodzaj}:usuniety"] += 1
            else:
                watpliwe.append({
                    "plik": "urzedy.tsv", "id": int(r["id"]), "klucz": r["klucz"],
                    "pole": "(cały rekord)", "bylo": r["nazwa"], "jest": "",
                    "zrodlo": ZRODLO, "metoda": "porownanie-wewnatrz-bazy", "pewnosc": "niska",
                    "sprawdzono": POBRANO,
                    "dlaczego": (f"ta sama nazwa i TERYT co rekord #{zostaje['id']}, ale inny adres "
                                 f"({r.get('ulica')} {r.get('nr_domu')} wobec "
                                 f"{zostaje.get('ulica')} {zostaje.get('nr_domu')}) — "
                                 "filia albo dwie instytucje o tej samej nazwie"),
                })
                stat[f"{rodzaj}:do_rozstrzygniecia"] += 1


def main():
    p = argparse.ArgumentParser(description="Znajduje dublety w złożonej bazie instytucji.")
    p.add_argument("--baza", required=True)
    p.add_argument("--wyjscie", required=True)
    a = p.parse_args()

    baza, wyjscie = Path(a.baza), Path(a.wyjscie)
    wyjscie.mkdir(parents=True, exist_ok=True)
    urzedy = [r for r in wczytaj(baza / "urzedy.tsv")
              if str(r.get("id", "")).isdigit() and int(r["id"]) < ID_NOWYCH_OD]

    usuniecia, watpliwe, stat = [], [], collections.Counter()
    dublety(urzedy, usuniecia, watpliwe, stat)

    with open(wyjscie / "usuniecia.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(w, ensure_ascii=False) + "\n" for w in usuniecia)
    istniejace = (wyjscie / "watpliwe.jsonl").read_text(encoding="utf-8") if (wyjscie / "watpliwe.jsonl").exists() else ""
    with open(wyjscie / "watpliwe.jsonl", "w", encoding="utf-8") as f:
        f.write(istniejace)
        f.writelines(json.dumps(w, ensure_ascii=False) + "\n" for w in watpliwe)
    print(json.dumps({"usunietych": len(usuniecia), "do_rozstrzygniecia": len(watpliwe),
                      **stat}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
