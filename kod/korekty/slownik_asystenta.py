"""Słownik rodzajów w bazie — grunt pod asystenta na platformie docelowej.

Asystent, który ma wyszukiwać za człowieka, musi wiedzieć, jaki rodzaj
instytucji odpowiada zdaniu „gdzie wyrobię dowód". Wiedzy o polskiej
administracji nie wolno zostawiać modelowi: zmyśli. Dlatego wykaz spraw
i nazw potocznych jest **częścią zasobu** — leży w tablicy `opisy_rodzajow`
i idzie z bazą do każdego, kto ją dostanie, niezależnie od tego, jakiego
modelu użyje platforma.

Treść pochodzi z `kod/szukaj/slownik_rodzajow.py`; ten moduł tylko wnosi ją
do bazy i pilnuje, żeby żaden rodzaj nie został bez opisu.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "szukaj"))

from slownik_rodzajow import OPISY

SCHEMAT = """
CREATE TABLE IF NOT EXISTS opisy_rodzajow (
    rodzaj    TEXT PRIMARY KEY,
    sprawy    TEXT NOT NULL,
    potocznie TEXT NOT NULL DEFAULT ''
)
"""


def zastosuj(baza):
    baza.execute(SCHEMAT)
    baza.execute("DELETE FROM opisy_rodzajow")
    baza.executemany(
        "INSERT INTO opisy_rodzajow (rodzaj, sprawy, potocznie) VALUES (?, ?, ?)",
        [(rodzaj, sprawy, " | ".join(potocznie)) for rodzaj, (sprawy, potocznie)
         in sorted(OPISY.items())],
    )
    rodzaje = {w[0] for w in baza.execute("SELECT DISTINCT rodzaj FROM katalog")}
    return {
        "opisow": len(OPISY),
        "rodzajow_w_katalogu": len(rodzaje),
        "bez_opisu": len(rodzaje - set(OPISY)),
    }


def sprawdz(baza):
    uwagi = []
    try:
        opisane = {w[0] for w in baza.execute("SELECT rodzaj FROM opisy_rodzajow")}
    except sqlite3.OperationalError:
        return ["brak tablicy opisy_rodzajow"]
    rodzaje = {w[0] for w in baza.execute("SELECT DISTINCT rodzaj FROM katalog")}
    brakujace = sorted(rodzaje - opisane)
    if brakujace:
        uwagi.append("rodzaje bez opisu dla asystenta (%d): %s"
                     % (len(brakujace), "; ".join(brakujace[:3])))
    # Opis bez rodzaju w katalogu to ślad po zmianie taksonomii — sam z siebie
    # niczego nie psuje, ale znaczy, że słownik rozjechał się z drzewem.
    zbedne = sorted(opisane - rodzaje)
    if zbedne:
        uwagi.append("opisy wskazujące rodzaj spoza katalogu (%d): %s"
                     % (len(zbedne), "; ".join(zbedne[:3])))
    return uwagi
