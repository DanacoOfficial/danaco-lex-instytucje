"""S9 — spina komórki bez własnej podmiotowości z jednostką nadrzędną.

Zespół kuratorski, opiniodawczy zespół specjalistów, inspektorat ZUS i zespół
orzekania o niepełnosprawności nie mają własnego adresu do doręczeń, bo nie są
odrębnym podmiotem: kuratorzy to komórka sądu rejonowego, inspektorat to komórka
oddziału ZUS, zespół orzekania działa przy starostwie. Narzędzie ustala
powiązanie i zapisuje je w `jednostka_nadrzedna_id`.

Adresu nadrzędnej NIE kopiuje do pól dziecka — to powtórzyłoby wadę opisaną
w `S7/RAPORT.md` (adres macierzysty jako własny adres placówki). Kanał doręczeń
pokazuje karta, czerpiąc go z powiązania.

Dopasowanie sądów idzie po członie miejscowym nazwy („w Legnicy"), identycznym
w nazwie komórki i w nazwie sądu, więc odmiana nie ma znaczenia. Zespoły
orzekania idą po czteroznakowym kodzie TERYT powiatu.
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
# Rekordy dopisane przez sekcje dostają `id` dopiero przy scalaniu, więc numer widziany
# w złożonej bazie nie przetrwa następnego biegu. Takich rekordów tu nie ruszamy.
ID_NOWYCH_OD = 200000
METODA = "wyprowadzenie-ze-struktury-ustrojowej"


def klucz(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower().replace("ł", "l"))
    s = "".join(z for z in s if unicodedata.category(z) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s)).strip()


def wczytaj(p: Path) -> list[dict]:
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def z_wykazu(rekordy: list[dict]) -> list[dict]:
    return [r for r in rekordy if str(r.get("id", "")).isdigit() and int(r["id"]) < ID_NOWYCH_OD]


POZIOM = re.compile(r"\bs[aą]d\w*\s+(rejonow\w+|okr[eę]gow\w+|apelacyjn\w+)\s+", re.IGNORECASE)

POZIOMY = {"rejonow": "rejonowy", "okregow": "okregowy", "apelacyjn": "apelacyjny"}


def ogon_sadu(nazwa: str):
    """Zwraca (szczebel, reszta nazwy po członie poziomu).

    Człon poziomu odmienia się („Sądzie Rejonowym" wobec „Sąd Rejonowy"), reszta nie —
    „dla Krakowa-Krowodrzy w Krakowie" brzmi tak samo w nazwie sądu i w nazwie komórki.
    """
    m = POZIOM.search(nazwa)
    if not m:
        return None, None
    slowo = klucz(m.group(1))[:9]
    szczebel = next((v for k, v in POZIOMY.items() if slowo.startswith(k)), None)
    reszta = klucz(nazwa[m.end():])
    reszta = re.split(r"\bz siedzib", reszta)[0].strip()
    return szczebel, re.sub(r"^we?\s+", "", reszta)


def pokrywa(ogon: str, ogon_sadu_kand: str) -> bool:
    """Człon komórki i człon sądu to ta sama nazwa, gdy jeden jest początkiem drugiego.

    Nazwa komórki bywa ucięta („dla Krakowa-Krowodrzy" wobec pełnego „… w Krakowie"),
    więc dopuszczamy oba kierunki, ale tylko na granicy wyrazu i od ośmiu znaków w górę —
    krótszy próg zlewa Legnicę z Legionowem.
    """
    if ogon == ogon_sadu_kand:
        return True
    dluzszy, krotszy = sorted((ogon, ogon_sadu_kand), key=len, reverse=True)
    return (len(dluzszy) > len(krotszy) >= 8 and dluzszy.startswith(krotszy + " "))


def rdzenie(tekst: str, dlugosc: int = 3) -> tuple:
    """Tokeny obcięte do rdzenia — porównanie odporne na odmianę („Woli" wobec „Wola")."""
    return tuple(z[:dlugosc] for z in tekst.split() if z)


def ustalenie(rek, wartosc, zrodlo, dlaczego=None):
    w = {
        "plik": "urzedy.tsv",
        "id": int(rek["id"]),
        "klucz": rek["klucz"],
        "pole": "jednostka_nadrzedna_id",
        "bylo": "",
        "jest": str(wartosc),
        "zrodlo": zrodlo,
        "metoda": METODA,
        "pewnosc": "wysoka",
        "sprawdzono": POBRANO,
    }
    if dlaczego:
        w["pewnosc"] = "niska"
        w["dlaczego"] = dlaczego
    return w


def spnij_sadowe(urzedy, sady, wynik, watpliwe, stat, wlasciwosc=None):
    """Zespoły kuratorskie → sąd rejonowy, opiniodawcze → sąd okręgowy."""
    idx = collections.defaultdict(list)
    for s in sady:
        szczebel, ogon = ogon_sadu(s["nazwa"])
        if ogon:
            idx[szczebel].append((ogon, s))
    for szczebel in idx:
        idx[szczebel].sort(key=lambda x: -len(x[0]))

    sady_po_id = {s["id"]: s for s in sady}
    zrodlo = "jednostki.tsv — nazwa komórki zawiera nazwę sądu obecnego w tym samym wykazie"
    reguly = (("zespol_kuratorskiej_sluzby", "rejonowy"),
              ("opiniodawczy_zespol_specjalistow", "okregowy"))
    for rodzaj, szczebel in reguly:
        for r in urzedy:
            if r["rodzaj"] != rodzaj or r.get("jednostka_nadrzedna_id", "").strip():
                continue
            _, ogon = ogon_sadu(r["nazwa"])
            sad = None
            if ogon:
                for ogon_kand, kand in idx[szczebel]:
                    if pokrywa(ogon, ogon_kand):
                        sad = kand
                        break
            if sad is None and wlasciwosc is not None:
                sad = sad_wlasciwy(r, wlasciwosc, sady_po_id)
                if sad is not None:
                    w = ustalenie(r, sad["id"], WLASCIWOSC_ZRODLO)
                    w["tabela_nadrzednej"] = "jednostki"
                    wynik.append(w)
                    stat[f"{rodzaj}:spiete_wlasciwoscia"] += 1
                    continue
            if sad is None:
                watpliwe.append(ustalenie(r, "", zrodlo,
                                          f"nazwa nie wskazuje sądu obecnego w wykazie ({ogon!r})"))
                stat[f"{rodzaj}:nieznaleziona"] += 1
                continue
            w = ustalenie(r, sad["id"], zrodlo)
            w["tabela_nadrzednej"] = "jednostki"
            wynik.append(w)
            stat[f"{rodzaj}:spiete"] += 1


WLASCIWOSC_ZRODLO = ("wlasciwosc_miejscowa.tsv — sąd rejonowy właściwy dla miejscowości "
                     "siedziby komórki, wg rozporządzenia o ustaleniu siedzib i obszarów sądów")


def sad_wlasciwy(rek, wlasciwosc, sady_po_id):
    """Sąd rejonowy właściwy dla siedziby komórki — gdy nazwa sądu nie podaje."""
    miejsce = klucz(rek.get("miejscowosc", ""))
    kandydaci = {w["jednostka_id"] for w in wlasciwosc
                 if w["rodzaj_obszaru"] == "miejscowosc" and klucz(w["nazwa_obszaru"]) == miejsce}
    rejonowe = [sady_po_id[i] for i in kandydaci
                if i in sady_po_id and sady_po_id[i]["szczebel"] == "rejonowy"]
    return rejonowe[0] if len(rejonowe) == 1 else None


def spnij_orzekanie(urzedy, wynik, watpliwe, stat):
    """Zespół orzekania o niepełnosprawności → starostwo albo urząd miasta na prawach powiatu."""
    idx = {}
    for r in urzedy:
        if r["rodzaj"] not in ("starostwo_powiatowe", "urzad_miasta_na_prawach_powiatu"):
            continue
        t = (r.get("teryt_siedziby") or "").strip()
        if len(t) >= 4:
            idx.setdefault(t[:4], r)
    zrodlo = ("urzedy.tsv — zespół orzekania działa przy starostwie powiatu swojej siedziby "
              "(art. 6 ust. 1 ustawy o rehabilitacji zawodowej i społecznej)")
    for r in urzedy:
        if r["rodzaj"] != "zespol_orzekania_o_niepelnosprawnosci" or r.get("jednostka_nadrzedna_id", "").strip():
            continue
        t = (r.get("teryt_siedziby") or "").strip()
        rodzic = idx.get(t[:4]) if len(t) >= 4 else None
        if rodzic is None:
            watpliwe.append(ustalenie(r, "", zrodlo, f"brak starostwa dla powiatu TERYT {t[:4]!r}"))
            stat["orzekanie:nieznaleziona"] += 1
            continue
        w = ustalenie(r, rodzic["id"], zrodlo)
        w["tabela_nadrzednej"] = "urzedy"
        wynik.append(w)
        stat["orzekanie:spiete"] += 1


ZUS_ZRODLO = ("https://www.zus.pl/documents/10182/0/Zus+jednostki/"
              "6cb7e5a5-dc99-48f2-847c-34d6c2b8c158 — urzędowy wykaz jednostek ZUS, "
              "pobrano 2026-09-15; każda jednostka ma przy nazwie „(podlega pod: ZUS … Oddział …)")


RZYMSKA = re.compile(r"^((?:i{1,3}|iv|v)\s+)?(.*)$")


def rozbierz_zus(nazwa: str) -> tuple:
    """Zwraca (liczba rzymska, człon) z nazwy jednostki ZUS.

    Liczba jest częścią tożsamości: „II Inspektorat w Łodzi" i „Inspektorat w Łodzi"
    to dwie jednostki pod dwoma różnymi oddziałami, obie przy tej samej ulicy.
    """
    n = klucz(nazwa).replace("zaklad ubezpieczen spolecznych ", "")
    liczba, reszta = RZYMSKA.match(n).groups()
    for przedrostek in ("inspektorat ", "biuro terenowe ", "punkt obslugi klientow "):
        reszta = reszta.removeprefix(przedrostek)
    return (liczba or "").strip(), reszta.removeprefix("w ")


def spnij_zus(urzedy, podleglosc, wynik, watpliwe, stat):
    """Inspektorat i biuro terenowe ZUS → oddział, wprost z wykazu ZUS."""
    oddzialy = {}
    for r in urzedy:
        if r["rodzaj"] == "zus_oddzial":
            oddzialy[klucz(r["nazwa"]).replace("zaklad ubezpieczen spolecznych ", "")] = r
    rodzaje = {"Inspektorat": "zus_inspektorat", "Biuro Terenowe": "zus_biuro_terenowe"}

    wykaz, wg_rdzenia = {}, {}
    for p in podleglosc:
        rodzaj = rodzaje.get(p["rodzaj"])
        if not rodzaj:
            continue
        liczba = klucz(p.get("liczba", ""))
        czlon = klucz(p["czlon"]).removeprefix("w ")
        wykaz[(rodzaj, liczba, czlon)] = klucz(p["oddzial"])
        wg_rdzenia.setdefault((rodzaj, liczba, rdzenie(czlon)), []).append(klucz(p["oddzial"]))

    uzyte = collections.Counter()
    for r in urzedy:
        if r["rodzaj"] not in rodzaje.values() or r.get("jednostka_nadrzedna_id", "").strip():
            continue
        liczba, czlon = rozbierz_zus(r["nazwa"])
        wpis = (r["rodzaj"], liczba, czlon)
        nazwa_oddzialu = wykaz.get(wpis)
        if nazwa_oddzialu is None:
            kandydaci = set(wg_rdzenia.get((r["rodzaj"], liczba, rdzenie(czlon)), []))
            if len(kandydaci) == 1:
                nazwa_oddzialu = kandydaci.pop()
        rodzic = oddzialy.get(nazwa_oddzialu) if nazwa_oddzialu else None
        uzyte[wpis] += 1
        if rodzic is None or uzyte[wpis] > 1:
            powod = (f"wykaz ZUS nie wiąże {liczba + ' ' if liczba else ''}{czlon!r} z oddziałem z bazy"
                     if rodzic is None else
                     f"w bazie są dwa rekordy o tej samej nazwie, a wykaz ZUS zna tylko jeden — "
                     f"drugi to zapewne „Inspektorat w {czlon}” bez liczby, pod innym oddziałem")
            watpliwe.append(ustalenie(r, rodzic["id"] if rodzic else "", ZUS_ZRODLO, powod))
            stat[f"{r['rodzaj']}:nierozstrzygniete"] += 1
            continue
        w = ustalenie(r, rodzic["id"], ZUS_ZRODLO)
        w["tabela_nadrzednej"] = "urzedy"
        wynik.append(w)
        stat[f"{r['rodzaj']}:spiete"] += 1


URZEDY_GMINY = ("urzad_gminy", "urzad_miasta", "urzad_miasta_i_gminy", "urzad_dzielnicy",
                "urzad_miasta_na_prawach_powiatu")

ADRES_ZRODLO = ("urzedy.tsv — komórka urzędu stoi pod adresem swojego urzędu; dopasowanie "
                "po adresie, a gdy adres zapisano inaczej — po kodzie TERYT siedziby albo "
                "po nazwie gminy, zawsze tylko przy dokładnie jednym kandydacie")

PRZEDROSTKI_GMINY = ("urzad stanu cywilnego ", "urzad miasta i gminy ", "urzad miejski w ",
                     "urzad miasta w ", "urzad gminy w ", "urzad miejski ", "urzad miasta ",
                     "urzad gminy ", "urzad dzielnicy ", "urzad m st ")


def nazwa_gminy(nazwa: str) -> str:
    """Zostawia samą nazwę gminy — „Urząd Gminy Krasnystaw" i „Urząd Stanu Cywilnego
    Krasnystaw" sprowadzają się do tego samego „krasnystaw"."""
    n = klucz(nazwa)
    for przedrostek in PRZEDROSTKI_GMINY:
        if n.startswith(przedrostek):
            return n[len(przedrostek):]
    return n


def spnij_po_adresie(urzedy, wynik, stat):
    """Urząd stanu cywilnego i straż gminna → urząd gminy pod tym samym adresem.

    Urząd stanu cywilnego nie jest odrębnym podmiotem, tylko komórką urzędu gminy;
    adres jest tu dowodem wystarczającym, bo komórka nie ma własnej siedziby.
    """
    idx, wg_teryt, wg_nazwy = (collections.defaultdict(list) for _ in range(3))
    for r in urzedy:
        if r["rodzaj"] in URZEDY_GMINY:
            idx[(klucz(r["miejscowosc"]), klucz(r["ulica"]), klucz(r["nr_domu"]))].append(r)
            wg_teryt[(r.get("teryt_siedziby") or "").strip()].append(r)
            wg_nazwy[nazwa_gminy(r["nazwa"])].append(r)

    for r in urzedy:
        if r["rodzaj"] not in ("urzad_stanu_cywilnego", "straz_gminna"):
            continue
        if r.get("jednostka_nadrzedna_id", "").strip():
            continue
        for kandydaci, etykieta in (
                (idx.get((klucz(r["miejscowosc"]), klucz(r["ulica"]), klucz(r["nr_domu"])), []), "adresem"),
                (wg_teryt.get((r.get("teryt_siedziby") or "").strip(), []), "terytem"),
                (wg_nazwy.get(nazwa_gminy(r["nazwa"]), []), "nazwa")):
            if len(kandydaci) == 1:
                pod = kandydaci
                break
        else:
            stat[f"{r['rodzaj']}:bez_urzedu"] += 1
            continue
        stat[f"{r['rodzaj']}:spiete_{etykieta}"] += 1
        w = ustalenie(r, pod[0]["id"], ADRES_ZRODLO)
        w["tabela_nadrzednej"] = "urzedy"
        wynik.append(w)



DELEGATURA_ZRODLO = ("urzedy.tsv — nazwa delegatury zaczyna się od nazwy organu, "
                     "przy którym działa, obecnego w tym samym wykazie")


def spnij_delegatury(urzedy, wynik, stat):
    """Delegatura organu centralnego → ten organ. Jeden podmiot, jedna skrytka."""
    organy = {}
    for r in urzedy:
        if r["rodzaj"] == "organ_centralny":
            organy[klucz(r["nazwa"])] = r
    for r in urzedy:
        if r["rodzaj"] != "delegatura_organu_centralnego" or r.get("jednostka_nadrzedna_id", "").strip():
            continue
        n = klucz(r["nazwa"])
        trafienia = [o for nazwa, o in organy.items() if n.startswith(nazwa + " delegatura")]
        if len(trafienia) != 1:
            stat["delegatura:bez_organu"] += 1
            continue
        w = ustalenie(r, trafienia[0]["id"], DELEGATURA_ZRODLO)
        w["tabela_nadrzednej"] = "urzedy"
        wynik.append(w)
        stat["delegatura:spiete"] += 1


def main():
    p = argparse.ArgumentParser(description="Spina komórki bez podmiotowości z jednostką nadrzędną.")
    p.add_argument("--baza", required=True, help="katalog złożonej bazy")
    p.add_argument("--zus-podleglosc", required=True, help="zus_podleglosc.json z wykazu ZUS")
    p.add_argument("--wyjscie", required=True, help="katalog sekcji S9")
    a = p.parse_args()

    baza, wyjscie = Path(a.baza), Path(a.wyjscie)
    wyjscie.mkdir(parents=True, exist_ok=True)
    urzedy = z_wykazu(wczytaj(baza / "urzedy.tsv"))
    sady = [x for x in wczytaj(baza / "jednostki.tsv") if x["rodzaj"] == "sad"]
    podleglosc = json.loads(Path(a.zus_podleglosc).read_text(encoding="utf-8"))

    wynik, watpliwe, stat = [], [], collections.Counter()
    wlasciwosc = wczytaj(baza / "wlasciwosc_miejscowa.tsv")
    spnij_sadowe(urzedy, sady, wynik, watpliwe, stat, wlasciwosc)
    spnij_orzekanie(urzedy, wynik, watpliwe, stat)
    spnij_zus(urzedy, podleglosc, wynik, watpliwe, stat)
    spnij_po_adresie(urzedy, wynik, stat)
    spnij_delegatury(urzedy, wynik, stat)

    for nazwa, dane in (("uzupelnienia.jsonl", wynik), ("watpliwe.jsonl", watpliwe)):
        with open(wyjscie / nazwa, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(w, ensure_ascii=False) + "\n" for w in dane)
    print(json.dumps({"spietych": len(wynik), "watpliwych": len(watpliwe), **stat},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
