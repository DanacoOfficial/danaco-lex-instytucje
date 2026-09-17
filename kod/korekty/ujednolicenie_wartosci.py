"""Ujednolicenie wartości, które powinny być słownikiem, a rozjechały się zapisem.

Trzy usterki jednej klasy, wykazane audytem z 17.09.2026: pole ma skończony
zbiór dopuszczalnych wartości, ale zapis w bazie ma ich więcej, niż zbiór
przewiduje. Odbiorca filtrujący po takim polu gubi część zasobu i nawet się
o tym nie dowiaduje.

* **`sciezki_odwolawcze.pewnosc`** — 30 236 kroków „zależne od rodzaju sprawy"
  i 2 668 „zależna od rodzaju sprawy". Ta sama treść, inny rodzaj gramatyczny.
  Klient pytający o pierwszą postać gubił 2 668 kroków.
* **Adres witryny z podwójnym przedrostkiem** — `www.https://…` powstaje, gdy
  jedna korekta dołoży schemat do wartości, w której „www." już stało.
* **Przynależność katalogowa bez karty** — wiersz w `karty_katalog` wskazujący
  kartę, której już nie ma. Zostaje po scaleniu dubletu, które kartę zdjęło,
  a wiersza przynależności nie sprzątnęło. Drzewo obiecuje wtedy kartę, której
  nie da się otworzyć.
"""

import re

PEWNOSC_KANONICZNA = {
    "zależna od rodzaju sprawy": "zależne od rodzaju sprawy",
}
# Zbiór dopuszczalny, nie tylko wykaz znanych błędów: kontrola pilnująca samych
# błędnych zapisów przepuściłaby w milczeniu czwartą, nową wartość.
PEWNOSC_DOPUSZCZALNA = frozenset(
    {"z przepisu", "zależne od rodzaju sprawy", "nieustalona"})
PODWOJNY_SCHEMAT = re.compile(r"^www\.(https?://)", re.I)


def zastosuj(baza):
    liczby = {"pewnosc_ujednolicona": 0, "witryna_bez_dubla": 0, "sieroty_katalogu": 0}

    for zle, dobre in PEWNOSC_KANONICZNA.items():
        liczby["pewnosc_ujednolicona"] += baza.execute(
            "UPDATE sciezki_odwolawcze SET pewnosc = ? WHERE pewnosc = ?",
            (dobre, zle)).rowcount

    for ident, www in baza.execute(
        "SELECT id, www FROM karty WHERE www LIKE 'www.http%'"
    ).fetchall():
        baza.execute("UPDATE karty SET www = ? WHERE id = ?",
                     (PODWOJNY_SCHEMAT.sub(r"\1", www), ident))
        liczby["witryna_bez_dubla"] += 1

    liczby["sieroty_katalogu"] = baza.execute(
        "DELETE FROM karty_katalog WHERE NOT EXISTS"
        " (SELECT 1 FROM karty k WHERE k.id = karty_katalog.karta_id)").rowcount
    if liczby["sieroty_katalogu"]:
        # Licznik gałęzi liczy się z `karty_katalog`, więc po zdjęciu wiersza
        # trzeba go przeliczyć — inaczej bramka zgłosi rozjazd liczników.
        baza.execute(
            "UPDATE katalog SET liczba ="
            " (SELECT COUNT(*) FROM karty_katalog kk WHERE kk.tree = katalog.tree)")
    return liczby


def sprawdz(baza):
    uwagi = []
    obce = [w[0] for w in baza.execute("SELECT DISTINCT pewnosc FROM sciezki_odwolawcze")
            if w[0] not in PEWNOSC_DOPUSZCZALNA]
    if obce:
        uwagi.append("pewność spoza słownika: %s" % "; ".join(sorted(obce)))
    dubel = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE www LIKE 'www.http%'").fetchone()[0]
    if dubel:
        uwagi.append("adresy witryn z podwójnym przedrostkiem: %d" % dubel)
    sieroty = baza.execute(
        "SELECT COUNT(*) FROM karty_katalog kk WHERE NOT EXISTS"
        " (SELECT 1 FROM karty k WHERE k.id = kk.karta_id)").fetchone()[0]
    if sieroty:
        uwagi.append("przynależności katalogowe bez karty: %d" % sieroty)
    return uwagi
