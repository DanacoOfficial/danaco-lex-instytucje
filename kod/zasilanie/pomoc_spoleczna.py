"""Wczytanie placówek pomocy społecznej do warstwy kart.

Zbiór pochodzi z rejestrów prowadzonych przez wojewodów i marszałków
województw, publikowanych w BIP w postaci plików PDF, XLS i tabel HTML.
Rejestry nie mają wspólnego formatu ani wspólnego identyfikatora, więc
tożsamość karty budujemy z nazwy, miejscowości i rodzaju — to jedyne
pola obecne w każdym z szesnastu źródeł.

Moduł dokłada karty do istniejącej bazy i wolno go uruchomić powtórnie:
karta o tym samym kluczu tożsamości zostaje zaktualizowana, nie zdublowana.
"""

import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "szukaj"))
from normalizacja import bez_znakow  # noqa: E402

GRUPA = "Administracja"

# Drzewo katalogowe nie ma gałęzi dla placówek pomocy społecznej — ma tylko
# organy (PCPR, MOPS). Zakładamy gałęzie obok nich, w tej samej grupie.
RODZAJE = {
    "dom_pomocy_spolecznej": ("pomoc_dps", "Domy pomocy społecznej"),
    "placowka_opiekunczo_wychowawcza": ("pomoc_pow", "Placówki opiekuńczo-wychowawcze"),
    "srodowiskowy_dom_samopomocy": ("pomoc_sds", "Środowiskowe domy samopomocy"),
    "osrodek_adopcyjny": ("pomoc_osrodki_adopcyjne", "Ośrodki adopcyjne"),
    "osrodek_interwencji_kryzysowej": ("pomoc_oik", "Ośrodki interwencji kryzysowej"),
}

POLA_KARTY = (
    "nazwa", "ulica", "kod_pocztowy", "miejscowosc", "wojewodztwo", "powiat",
    "gmina", "telefon", "email", "www", "epuap", "edoreczenia", "nip", "regon",
    "teryt_siedziby",
)


def klucz_tozsamosci(rekord):
    """Tożsamość placówki: rodzaj, nazwa i miejscowość bez znaków diakrytycznych.

    Rejestry wojewódzkie nie podają NIP ani REGON placówki, a numer wpisu
    jest lokalny dla województwa i zmienia się przy przenumerowaniu rejestru.
    Nazwa z miejscowością to jedyny klucz stabilny między wydaniami.
    """
    return "%s|%s|%s" % (
        rekord.get("rodzaj", ""),
        bez_znakow(rekord.get("nazwa", "")),
        bez_znakow(rekord.get("miejscowosc", "")),
    )


def zapewnij_galezie(baza, rodzaje_uzyte):
    """Zakłada brakujące gałęzie katalogu i zwraca mapę rodzaj -> tree."""
    kolejnosc = baza.execute("SELECT COALESCE(MAX(kolejnosc), 0) FROM katalog").fetchone()[0]
    mapa = {}
    for rodzaj in rodzaje_uzyte:
        if rodzaj not in RODZAJE:
            raise ValueError("nieznany rodzaj placówki: %s" % rodzaj)
        tree, nazwa_rodzaju = RODZAJE[rodzaj]
        mapa[rodzaj] = tree
        istnieje = baza.execute("SELECT 1 FROM katalog WHERE tree = ?", (tree,)).fetchone()
        if istnieje:
            continue
        kolejnosc += 1
        baza.execute(
            "INSERT INTO katalog (tree, grupa, podgrupa, rodzaj, kolejnosc, liczba, zrodlo)"
            " VALUES (?, ?, '', ?, ?, 0, ?)",
            (tree, GRUPA, nazwa_rodzaju, kolejnosc, "rejestry wojewodów"),
        )
    return mapa


def znajdz_nadrzedna(baza, nazwa_organu):
    """Szuka karty organu prowadzącego po nazwie sprowadzonej do postaci prostej."""
    if not nazwa_organu:
        return None
    wiersz = baza.execute(
        "SELECT id FROM karty WHERE nazwa_norm = ? LIMIT 1", (bez_znakow(nazwa_organu),)
    ).fetchone()
    return wiersz[0] if wiersz else None


def zbuduj_uwagi(rekord):
    """Zbiera to, czego nie ma gdzie zapisać w kolumnach karty.

    Organ prowadzący rejestry podają nazwą jednostki samorządu („Powiat
    Bocheński"), a karty w bazie noszą nazwy urzędów („Starostwo Powiatowe
    w Bochni"), więc wiązanie po nazwie najczęściej nie trafia. Nazwę organu
    zapisujemy wtedy słownie, żeby nie przepadła.
    """
    czlony = []
    if rekord.get("jednostka_nadrzedna"):
        czlony.append("organ prowadzący: %s" % rekord["jednostka_nadrzedna"])
    if rekord.get("obszar"):
        czlony.append(rekord["obszar"])
    return "; ".join(czlony)


def wczytaj(baza, sciezka_jsonl):
    """Dokłada karty placówek z pliku JSONL. Powtórne uruchomienie nie tworzy dubletów."""
    rekordy = []
    with open(sciezka_jsonl, encoding="utf-8") as plik:
        for wiersz in plik:
            wiersz = wiersz.strip()
            if wiersz:
                rekordy.append(json.loads(wiersz))

    mapa_trees = zapewnij_galezie(baza, {r.get("rodzaj", "") for r in rekordy})

    # Klucze kart już obecnych w gałęziach tego modułu — stąd wiadomo,
    # czy rekord jest nowy, czy jest kolejnym wydaniem tego samego wpisu.
    zastane = {}
    for tree in set(mapa_trees.values()):
        for ident, nazwa, miejscowosc, rodzaj_karty in baza.execute(
            "SELECT id, nazwa, miejscowosc, rodzaj FROM karty WHERE tree = ?", (tree,)
        ):
            odwrotna = {v[1]: k for k, v in RODZAJE.items()}
            zastane[
                "%s|%s|%s" % (odwrotna.get(rodzaj_karty, ""), bez_znakow(nazwa or ""),
                              bez_znakow(miejscowosc or ""))
            ] = ident

    nastepny = baza.execute("SELECT COALESCE(MAX(id), 0) FROM karty").fetchone()[0]
    nowe = zmienione = 0

    for rekord in rekordy:
        klucz = klucz_tozsamosci(rekord)
        tree = mapa_trees[rekord["rodzaj"]]
        nazwa_rodzaju = RODZAJE[rekord["rodzaj"]][1]
        nadrzedna = znajdz_nadrzedna(baza, rekord.get("jednostka_nadrzedna", ""))
        wartosci = {pole: (rekord.get(pole) or "") for pole in POLA_KARTY}
        wartosci.update({
            "tree": tree,
            "grupa": GRUPA,
            "podgrupa": "",
            "rodzaj": nazwa_rodzaju,
            "nazwa_glowna": rekord.get("nazwa") or "",
            "nazwa_norm": bez_znakow(rekord.get("nazwa") or ""),
            "miejscowosc_norm": bez_znakow(rekord.get("miejscowosc") or ""),
            "jednostka_nadrzedna_id": nadrzedna,
            "kind": "pomoc_spoleczna",
            "zrodla": rekord.get("zrodlo") or "",
            "uwagi": zbuduj_uwagi(rekord),
        })

        ident = zastane.get(klucz)
        if ident is None:
            nastepny += 1
            ident = nastepny
            kolumny = ["id"] + list(wartosci)
            baza.execute(
                "INSERT INTO karty (%s) VALUES (%s)"
                % (", ".join(kolumny), ", ".join("?" * len(kolumny))),
                [ident] + [wartosci[k] for k in wartosci],
            )
            nowe += 1
        else:
            baza.execute(
                "UPDATE karty SET %s WHERE id = ?" % ", ".join("%s = ?" % k for k in wartosci),
                [wartosci[k] for k in wartosci] + [ident],
            )
            zmienione += 1
        zastane[klucz] = ident

        baza.execute(
            "INSERT OR REPLACE INTO karty_katalog (karta_id, tree, glowna) VALUES (?, ?, 1)",
            (ident, tree),
        )

    for tree in set(mapa_trees.values()):
        baza.execute(
            "UPDATE katalog SET liczba = (SELECT COUNT(*) FROM karty WHERE tree = ?)"
            " WHERE tree = ?",
            (tree, tree),
        )
    baza.commit()
    return {"nowe": nowe, "zmienione": zmienione, "wczytane": len(rekordy)}


def main():
    if len(sys.argv) != 3:
        print("użycie: pomoc_spoleczna.py <baza.db> <zbior.jsonl>", file=sys.stderr)
        return 2
    baza = sqlite3.connect(sys.argv[1])
    wynik = wczytaj(baza, sys.argv[2])
    print(json.dumps(wynik, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
