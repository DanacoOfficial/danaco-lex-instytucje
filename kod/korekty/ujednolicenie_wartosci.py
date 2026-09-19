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

import contextlib
import re
import sqlite3

PEWNOSC_KANONICZNA = {
    "zależna od rodzaju sprawy": "zależne od rodzaju sprawy",
}
# Zbiór dopuszczalny, nie tylko wykaz znanych błędów: kontrola pilnująca samych
# błędnych zapisów przepuściłaby w milczeniu czwartą, nową wartość.
PEWNOSC_DOPUSZCZALNA = frozenset(
    {"z przepisu", "zależne od rodzaju sprawy", "nieustalona"})
PODWOJNY_SCHEMAT = re.compile(r"^www\.(https?://)", re.I)

# Relacje, w których wiersz wskazuje kartę. Ten sam wykaz co w bramce
# (`kod/aktualizacja/bramka_bazy.py`): korekta sprząta to, co bramka liczy.
# Kolumny `jednostka_nadrzedna_id` tu nie ma — karty nie kasujemy za wskazanie,
# tylko zerujemy je w module scalającym.
ODSYLACZE_DO_KART = (
    ("karty_katalog", "karta_id"),
    ("komorki", "instytucja_id"),
    ("osoby", "instytucja_id"),
    ("wlasciwosc", "instytucja_id"),
    ("rachunki", "instytucja_id"),
    ("powiazania", "instytucja_id"),
    ("powiazania", "cel_id"),
    ("sciezki_odwolawcze", "instytucja_id"),
    ("podstawy_prawne", "instytucja_id"),
    ("przedrostki_nazw", "instytucja_id"),
)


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

    # Odsyłacz do karty, której nie ma — we wszystkich relacjach warstwy, nie
    # w samym katalogu. Zostają po scaleniu, które kartę zdjęło, a wiersza nie
    # sprzątnęło; w produkcji siedziało tak dziesięć przedrostków nazw.
    liczby["sieroty_katalogu"] = 0
    for tablica, kolumna in ODSYLACZE_DO_KART:
        with contextlib.suppress(sqlite3.DatabaseError):
            liczby["sieroty_katalogu"] += baza.execute(
                "DELETE FROM %s WHERE %s IS NOT NULL AND NOT EXISTS"
                " (SELECT 1 FROM karty k WHERE k.id = %s.%s)"
                % (tablica, kolumna, tablica, kolumna)).rowcount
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
    sieroty = 0
    for tablica, kolumna in ODSYLACZE_DO_KART:
        with contextlib.suppress(sqlite3.DatabaseError):
            sieroty += baza.execute(
                "SELECT COUNT(*) FROM %s AS x WHERE x.%s IS NOT NULL AND NOT EXISTS"
                " (SELECT 1 FROM karty k WHERE k.id = x.%s)"
                % (tablica, kolumna, kolumna)).fetchone()[0]
    if sieroty:
        uwagi.append("wiersze wskazujące nieistniejącą kartę: %d" % sieroty)
    return uwagi
