"""Generator dla pkt 18 — duplikaty, warianty i porządek `urzedy.klucz`.

Zasada Operatora: naprawiać, nie usuwać. **Różne instytucje się rozróżnia, nie
scala.** Scalać wolno wyłącznie warianty jednej pozycji (ta sama instytucja
zapisana dwa razy), bez utraty treści.

Wytwory:

1. **`zestaw-p18.jsonl`** — `urzedy.klucz`: uzupełnienie pustych (konwencja
   `rodzaj|nazwa|miejscowość`) i **rozróżnienie** kluczy zdublowanych. Rozróżnik
   dobierany w kolejności: kpp_id (różny → różna instytucja), TERYT, NIP. Dopiero
   gdy żaden nie różnicuje, a kpp_id jest wspólny → to ten sam urząd (duplikat do
   scalenia, do `dedup`).

2. **`dedup-p18.jsonl`** — scalenia bez utraty treści:
   * wiersze identyczne co do treści (`powiazania`, `rachunki`);
   * warianty zapisu jednej komórki (ten sam `instytucja_id` i `numer`, nazwa
     różna tylko formatowaniem, np. „Budżetowo - Administracyjny" /
     „Budżetowo-Administracyjny");
   * warianty jednej właściwości (ten sam `instytucja_id` i `teryt`, obszar „X" /
     „X obejmującej obszar" — urwana wersja tego samego obszaru);
   * duplikaty urzędów o wspólnym kpp_id.

3. **`wykaz-p18.jsonl`** — kolizje wymagające decyzji człowieka (różna treść przy
   tym samym kluczu, brak rozróżnika) — nie scalamy automatycznie.

Uruchomienie:
    python3 kod/poprawki/gen_dublety.py <baza> <katalog_wyjscia>
"""

import json
import os
import re
import sqlite3
import sys

from kpp import norm
from zestaw import Wykaz, Zestaw

EXACT = {
    "powiazania": ["instytucja_id", "cel_id", "rola", "cel_nazwa"],
    "rachunki": ["instytucja_id", "rodzaj_rachunku", "numer", "opis"],
}


def _norm_nazwa(s):
    """Ujednolica formatowanie nazwy: spacje wokół łącznika, wielokrotne spacje."""
    s = re.sub(r"\s*-\s*", "-", s or "")
    return " ".join(s.split()).strip().lower()


def _baza_obszaru(s):
    """Obszar bez urwanego ogona 'obejmując...'."""
    return re.split(r"\s+obejmuj", s or "", maxsplit=1)[0].strip()


def _dedup_identyczne(c):
    wynik = []
    for tabela, kol in EXACT.items():
        kc = ",".join(kol)
        for r in c.execute(f"select {kc}, count(*) n from {tabela} "
                           f"group by {kc} having n>1").fetchall():
            r = dict(r)
            n = r.pop("n")
            wynik.append({"tabela": tabela, "klucz_naturalny": r,
                          "liczba_wierszy": n, "akcja": "scal — treść identyczna"})
    return wynik


def _warianty_komorek(c):
    """Warianty zapisu tej samej komórki (instytucja_id, numer)."""
    wynik = []
    grupy = {}
    for r in c.execute("select id,instytucja_id,numer,nazwa from komorki "
                       "where numer is not null and numer!=''"):
        grupy.setdefault((r["instytucja_id"], r["numer"], _norm_nazwa(r["nazwa"])),
                         []).append((r["id"], r["nazwa"]))
    for (inst, numer, _n), wiersze in grupy.items():
        if len(wiersze) < 2:
            continue
        nazwy = {n for _, n in wiersze}
        if len(nazwy) < 2:
            continue  # dokładne duplikaty obsłuży ogólna reguła; tu warianty zapisu
        zachowac = min(nazwy, key=lambda s: (" - " in s, len(s)))
        wynik.append({"tabela": "komorki",
                      "klucz_naturalny": {"instytucja_id": inst, "numer": numer},
                      "ids": [i for i, _ in wiersze], "warianty": sorted(nazwy),
                      "zachowac": zachowac,
                      "akcja": "scal warianty zapisu nazwy — bez utraty treści"})
    return wynik


def _warianty_wlasciwosci(c):
    """Warianty jednej właściwości (instytucja_id, teryt): 'X' / 'X obejmującej…'."""
    wynik = []
    grupy = {}
    for r in c.execute("select rowid,instytucja_id,teryt,obszar,rodzaj_obszaru "
                       "from wlasciwosc where obszar is not null and obszar!=''"):
        klucz = (r["instytucja_id"], r["teryt"], norm(_baza_obszaru(r["obszar"])))
        grupy.setdefault(klucz, []).append((r["rowid"], r["obszar"]))
    for (inst, teryt, _b), wiersze in grupy.items():
        obszary = {o for _, o in wiersze}
        if len(obszary) < 2:
            continue
        zachowac = min(obszary, key=lambda s: ("obejmuj" in s.lower(), len(s)))
        wynik.append({"tabela": "wlasciwosc",
                      "klucz_naturalny": {"instytucja_id": inst, "teryt": teryt},
                      "rowids": [i for i, _ in wiersze], "warianty": sorted(obszary),
                      "zachowac": zachowac,
                      "akcja": "scal warianty obszaru (urwany zapis) — bez utraty treści"})
    return wynik


def _urzedy_klucz(c, z, w, dedup):
    for r in c.execute("select id,rodzaj,nazwa,miejscowosc,teryt_siedziby "
                       "from urzedy where klucz is null or klucz=''"):
        klucz = f"{r['rodzaj']}|{norm(r['nazwa'])}|{norm(r['miejscowosc'])}"
        z.dodaj("urzedy", r["id"], "klucz", "", klucz,
                "konwencja klucza urzedy (rodzaj|nazwa|miejscowość)",
                f"klucz zbudowany z pól urzędu: {r['nazwa']}, {r['miejscowosc']}",
                uwagi="uzupełnienie pustego klucza (pkt 18)")
    grupy = c.execute("select klucz from urzedy where klucz is not null and "
                      "klucz!='' group by klucz having count(*)>1").fetchall()
    for g in grupy:
        rows = c.execute("select id,klucz,teryt_siedziby,nazwa,miejscowosc,"
                         "kpp_id,nip from urzedy where klucz=?",
                         (g["klucz"],)).fetchall()

        def dist(col, rows=rows):
            vals = [x[col] for x in rows]
            return all(vals) and len(set(vals)) == len(vals)

        if dist("kpp_id"):
            for x in rows:
                z.dodaj("urzedy", x["id"], "klucz", x["klucz"],
                        f"{x['klucz']}|{x['kpp_id']}",
                        "rozróżnienie różnych instytucji po kpp_id",
                        f"urząd {x['nazwa']} ({x['miejscowosc']}), kpp_id "
                        f"{x['kpp_id']} — odrębny podmiot mimo tej samej nazwy",
                        uwagi="pkt 18: rozróżnienie po kpp_id (nie scalać)")
        elif dist("teryt_siedziby"):
            for x in rows:
                z.dodaj("urzedy", x["id"], "klucz", x["klucz"],
                        f"{x['klucz']}|{x['teryt_siedziby']}",
                        "rozróżnienie imienniczek TERYT-em",
                        f"urząd {x['nazwa']} ({x['miejscowosc']}, TERYT "
                        f"{x['teryt_siedziby']})",
                        uwagi="pkt 10/18: dołożenie TERYT do klucza")
        elif dist("nip"):
            for x in rows:
                z.dodaj("urzedy", x["id"], "klucz", x["klucz"],
                        f"{x['klucz']}|{x['nip']}",
                        "rozróżnienie różnych instytucji po NIP",
                        f"urząd {x['nazwa']} ({x['miejscowosc']}), NIP {x['nip']}",
                        uwagi="pkt 18: rozróżnienie po NIP (nie scalać)")
        else:
            kpps = {x["kpp_id"] for x in rows}
            if len(kpps) == 1 and "" not in kpps and None not in kpps:
                dedup.append({"tabela": "urzedy",
                              "klucz_naturalny": {"klucz": g["klucz"],
                                                  "kpp_id": next(iter(kpps))},
                              "ids": [x["id"] for x in rows],
                              "liczba_wierszy": len(rows),
                              "akcja": "scal — ten sam urząd (wspólny kpp_id)"})
            else:
                for x in rows:
                    w.dodaj("urzedy", x["id"], "klucz", x["klucz"],
                            f"ten sam klucz, brak jednoznacznego rozróżnika "
                            f"(kpp_id={x['kpp_id']}, teryt={x['teryt_siedziby']}, "
                            f"nip={x['nip']}); {x['nazwa']}, {x['miejscowosc']} — "
                            "ustalić, czy to różne podmioty, czy duplikat (nie "
                            "scalać różnych instytucji)",
                            uwagi="pkt 18: kolizja klucza bez rozróżnika")


def _kolizje_pozostale(c, w, scalone_wl):
    """Kolizje klucza naturalnego różnej treści (poza scalonymi wariantami)."""
    for r in c.execute("select instytucja_id,teryt,count(*) n from wlasciwosc "
                       "where teryt is not null and teryt!='' group by "
                       "instytucja_id,teryt having n>1").fetchall():
        if (r["instytucja_id"], r["teryt"]) in scalone_wl:
            continue
        w.dodaj("wlasciwosc",
                json.dumps({"instytucja_id": r["instytucja_id"],
                            "teryt": r["teryt"]}, ensure_ascii=False),
                "instytucja_id+teryt",
                f"{r['n']} wierszy o tym samym (instytucja_id, teryt), różny obszar",
                "rozstrzygnąć przed UNIQUE: różne obszary (zostają) czy warianty "
                "(scalić)")


def generuj(baza):
    """Zwraca (zestaw, wykaz, dedup). Nie zapisuje — zapis robi `zapisz_dedup`."""
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(18)
    w = Wykaz(18)
    dedup = _dedup_identyczne(c)
    dedup += _warianty_komorek(c)
    warianty_wl = _warianty_wlasciwosci(c)
    dedup += warianty_wl
    scalone_wl = {(d["klucz_naturalny"]["instytucja_id"],
                   d["klucz_naturalny"]["teryt"]) for d in warianty_wl}
    _urzedy_klucz(c, z, w, dedup)
    _kolizje_pozostale(c, w, scalone_wl)
    c.close()
    return z, w, dedup


def zapisz_dedup(dedup, katalog):
    """Zapisuje `dedup-p18.jsonl` do wskazanego katalogu. Zwraca ścieżkę."""
    os.makedirs(katalog, exist_ok=True)
    sciezka = os.path.join(katalog, "dedup-p18.jsonl")
    with open(sciezka, "w", encoding="utf-8") as f:
        for d in dedup:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    return sciezka


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w, dedup = generuj(sys.argv[1])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    sd = zapisz_dedup(dedup, sys.argv[2])
    print(f"pkt 18: {len(z)} zmian klucza urzedy → {sz}")
    print(f"pkt 18: {len(dedup)} grup do scalenia → {sd}")
    print(f"pkt 18: {len(w)} pozycji do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
