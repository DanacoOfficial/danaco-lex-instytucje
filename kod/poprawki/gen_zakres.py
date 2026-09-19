"""Generator dla pkt 13 — pole `zakres` właściwości sądów.

Struktura właściwości sądu w tabeli `wlasciwosc`:
* wiersze **terytorialne** (`rodzaj_obszaru` = gmina / miejscowość / dzielnica) —
  wskazują obszar; pole `zakres` jest w nich puste **z założenia** (zakres
  przedmiotowy nie jest własnością pojedynczej gminy);
* jeden wiersz **`zakres spraw`** na sąd — opisuje zakres przedmiotowy.

Trzy podpunkty planu:

1. **Doklejona tablica JSON** w wierszu `zakres spraw` — przenoszona do pola
   `zakres_kategorie` (kolumnę dokłada część 4), z `zakres` usuwana. Operacja
   maszynowa; dowód to treść pola.
2. **Urwane zdanie** — 377 wierszy `zakres spraw` zaczyna się od „oraz…"
   (zgubiony człon główny; człon terytorialny jest w wierszach terytorialnych).
   Pełne brzmienie daje rozporządzenie Ministra Sprawiedliwości z 28.12.2018 w
   sprawie ustalenia siedzib i obszarów właściwości sądów (Dz.U. 2018 poz. 2548
   ze zm.) — do wykazu z tym adresem (nie zgadujemy brzmienia).
3. **2608 pustych `zakres` sądów rejonowych** — to wiersze terytorialne
   (2155 gmin, 407 miejscowości, 46 dzielnic); puste `zakres` jest tu poprawne,
   bo zakres przedmiotowy niesie wiersz `zakres spraw` (obecny dla wszystkich
   319 sądów rejonowych). Nie uzupełniamy — podmiana na treść byłaby błędem;
   pozycja opisana w wykazie.

Klucz zmiany jednoznacznie wskazuje wiersz: {instytucja_id, rodzaj_obszaru, obszar}.

Uruchomienie:
    python3 kod/poprawki/gen_zakres.py <baza> <katalog_wyjscia>
"""

import json
import os
import re
import sqlite3
import sys

from zestaw import Wykaz, Zestaw

_TABLICA = re.compile(r"^(.*?)\s*(\[.*\])\s*$", re.S)
ROZP = ("rozporządzenie Ministra Sprawiedliwości z 28.12.2018 w sprawie ustalenia "
        "siedzib i obszarów właściwości sądów apelacyjnych, okręgowych i rejonowych "
        "oraz zakresu rozpoznawanych spraw, Dz.U. 2018 poz. 2548 ze zm.")

# Fragmenty strukturalne t.j., które przy wydobyciu z PDF potrafią przywrzeć do
# brzmienia zakresu jednego sądu: nagłówek kolejnego punktu (następny okręg/
# apelacja), przypis nowelizacji, przypis tekstu jednolitego oraz kolejny
# paragraf lub ogon obwieszczenia. Brzmienie sądu kończy się przed nimi.
_OBCE = [
    re.compile(r"[;,]\s*\d+[a-z]?\)\s+w obszarze właściwości Sądu"),
    re.compile(r"[;,]\s*\d+\)\s+W brzmieniu ustalonym przez"),
    re.compile(r"[;,]\s*\d+\)\s+Zmiany tekstu jednolitego"),
    re.compile(r"\s*§\s*\d+[a-z]?\."),
]
_OGON_UCHYLONA = re.compile(r"[;,]\s*[a-z]\)\s*\(uchylona\)\s*$")


def _przytnij(po):
    """Ucina brzmienie zakresu do treści danego sądu — bez doklejonych nagłówków
    kolejnych punktów, przypisów, paragrafów ani ogona obwieszczenia (t.j. bywa
    wydobyty z PDF ciągiem). Zabezpiecza wydobycie, gdy źródło jest przepełnione;
    na już oczyszczonym pliku wejściowym jest bez działania."""
    cut = len(po)
    for rx in _OBCE:
        m = rx.search(po)
        if m and m.start() < cut:
            cut = m.start()
    po = po[:cut]
    while True:
        m = _OGON_UCHYLONA.search(po)
        if not m:
            break
        po = po[:m.start()]
    return po.rstrip(" ;,.")


def _pelne_brzmienie(katalog):
    """Mapa (id, obszar) → pełne brzmienie pola `zakres` z t.j. Dz.U. 2026 poz. 492.

    Plik `wejscie/pkt13-zakres.jsonl` wytworzono z jednolitego tekstu rozporządzenia
    (ELI DU/2026/492) — treść i dowód (adres, cytat) poza kodem (K2.4). Uzupełnia
    zgubiony człon główny zdania („Sąd … – obejmujący obszar właściwości …”), przez
    co pole nie zaczyna się już od „oraz”.
    """
    sciezka = os.path.join(katalog, "wejscie", "pkt13-zakres.jsonl")
    if not os.path.exists(sciezka):
        return {}
    mapa = {}
    with open(sciezka, encoding="utf-8") as f:
        for w in f:
            if w.strip():
                r = json.loads(w)
                mapa[(str(r["id"]), r["obszar"])] = r
    return mapa


def _klucz(instytucja_id, rodzaj_obszaru, obszar):
    return json.dumps({"instytucja_id": instytucja_id,
                       "rodzaj_obszaru": rodzaj_obszaru, "obszar": obszar},
                      ensure_ascii=False)


def generuj(baza, katalog):
    c = sqlite3.connect(f"file:{baza}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    z = Zestaw(13)
    w = Wykaz(13)
    pelne = _pelne_brzmienie(katalog)
    for r in c.execute("select instytucja_id,obszar,rodzaj_obszaru,zakres "
                       "from wlasciwosc where rodzaj_obszaru='zakres spraw' "
                       "and zakres is not null and zakres!=''"):
        klucz = _klucz(r["instytucja_id"], r["rodzaj_obszaru"], r["obszar"])
        m = _TABLICA.match(r["zakres"])
        if not m:
            continue
        zdanie = m.group(1).strip()
        tablica = m.group(2)
        try:
            kategorie = json.loads(tablica)
        except json.JSONDecodeError:
            w.dodaj("wlasciwosc", klucz, "zakres", r["zakres"],
                    "tablica kategorii nieczytelna jako JSON — sprawdzić ręcznie")
            continue
        z.dodaj("wlasciwosc", klucz, "zakres_kategorie", "",
                json.dumps(kategorie, ensure_ascii=False),
                "treść pola zakres (doklejona tablica)",
                "wydzielenie tablicy kategorii spraw do pola ustrukturyzowanego",
                uwagi="rodzaj_obszaru='zakres spraw'; kolumnę dokłada część 4")
        p = pelne.get((str(r["instytucja_id"]), r["obszar"]))
        if p is not None:
            # pełne brzmienie z t.j. Dz.U. 2026 poz. 492 — uzupełnia zgubiony człon
            # główny; tablicę kategorii i tak wydzielamy do zakres_kategorie wyżej.
            po = _przytnij(p["po"])
            dowod = p["dowod"]
            url = p.get("url")
            if url and url not in dowod:
                dowod = f"{dowod} Źródło (ELI): {url}"
            z.dodaj("wlasciwosc", klucz, "zakres", r["zakres"], po,
                    p["zrodlo"], dowod,
                    uwagi="rodzaj_obszaru='zakres spraw'; pełne brzmienie z t.j.")
        elif zdanie.lower().startswith("oraz"):
            # brak dopasowania w źródle — nie zgadujemy, całość do wykazu
            z.dodaj("wlasciwosc", klucz, "zakres", r["zakres"], zdanie,
                    "treść pola zakres", "usunięcie doklejonej tablicy JSON z pola "
                    "tekstowego (treść przeniesiona do zakres_kategorie)",
                    uwagi="rodzaj_obszaru='zakres spraw'")
            w.dodaj("wlasciwosc", klucz, "zakres", zdanie,
                    "pełne brzmienie członu głównego zdania ze źródła: " + ROZP
                    + "; brak dopasowania sądu w pliku pełnych brzmień — uzupełnić",
                    uwagi="pkt 13: urwane zdanie — uzupełnić z rozporządzenia")
        else:
            z.dodaj("wlasciwosc", klucz, "zakres", r["zakres"], zdanie,
                    "treść pola zakres", "usunięcie doklejonej tablicy JSON z pola "
                    "tekstowego (treść przeniesiona do zakres_kategorie)",
                    uwagi="rodzaj_obszaru='zakres spraw'")
    # 2608 pustych zakresów sądów rejonowych — wiersze terytorialne (nie defekt)
    puste = c.execute(
        "select w.rodzaj_obszaru, count(*) c from wlasciwosc w join karty k "
        "on k.id=w.instytucja_id where k.rodzaj='Sądy rejonowe' and "
        "coalesce(w.zakres,'')='' group by w.rodzaj_obszaru").fetchall()
    rozpis = ", ".join(f"{r['rodzaj_obszaru']}: {r['c']}" for r in puste)
    laczna = sum(r["c"] for r in puste)
    w.dodaj("wlasciwosc", "(wiersze terytorialne sądów rejonowych)", "zakres",
            f"{laczna} wierszy z pustym zakres ({rozpis})",
            "sprawdzono strukturę: to wiersze terytorialne (obszar gminy/"
            "miejscowości/dzielnicy); puste 'zakres' jest tu poprawne, bo zakres "
            "przedmiotowy niesie osobny wiersz 'zakres spraw', obecny dla "
            "wszystkich 319 sądów rejonowych. Nie uzupełniamy (podmiana na treść "
            "byłaby błędem). Źródło zakresu przedmiotowego: " + ROZP,
            uwagi="pkt 13: 2608 pustych — struktura poprawna, nie defekt")
    c.close()
    return z, w


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    z, w = generuj(sys.argv[1], sys.argv[2])
    sz = z.zapisz(sys.argv[2])
    sw = w.zapisz(sys.argv[2])
    print(f"pkt 13: {len(z)} zmian → {sz}")
    print(f"pkt 13: {len(w)} do weryfikacji → {sw}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    raise SystemExit(main())
