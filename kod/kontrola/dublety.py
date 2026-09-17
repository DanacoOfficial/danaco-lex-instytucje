#!/usr/bin/env python3
"""Wskazanie par kart, które mogą opisywać ten sam podmiot.

To jest **kontrola, nie scalanie**. Narzędzie wypisuje pary do przejrzenia
przez człowieka wraz z oceną pewności i tym, co je różni; decyzję zostawia
człowiekowi. Powód jest konkretny: dwie jednostki pod jednym adresem
o zbliżonej nazwie to w tej bazie sytuacja normalna — Powiatowe Centrum Pomocy
Rodzinie i zespół orzekania o niepełnosprawności w Będzinie siedzą razem,
a scalenie ich byłoby utratą danych. Scalanie na pewnych przesłankach wykonuje
korekta `wielokrotny_katalog`.

Reguła tożsamości jest ta sama, co tam, i celowo nie jest pisana drugi raz:
identyfikatory rozstrzygają, ale tylko gdy niesie je każda karta pary; REGON
porównuje się w pełnym brzmieniu, bo czternastocyfrowy REGON jednostki lokalnej
zaczyna się od REGON-u podmiotu macierzystego, a jednostka lokalna jest osobną
kartą.
"""

import argparse
import os
import sqlite3
import sys

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KORZEN, "kod", "zasilanie"))
from wspolne import identyfikator  # noqa: E402

POLA_ROZNICE = ("telefon", "email", "www", "nip", "regon", "ulica", "rodzaj")


def _pary_po_nazwie(baza):
    return baza.execute(
        "SELECT GROUP_CONCAT(id) FROM karty"
        " WHERE IFNULL(TRIM(nazwa_norm), '') <> ''"
        " GROUP BY nazwa_norm, miejscowosc_norm HAVING COUNT(*) > 1"
    ).fetchall()


def _pary_po_identyfikatorze(baza):
    wyniki = []
    for kolumna in ("nip", "regon"):
        wyniki += baza.execute(
            "SELECT GROUP_CONCAT(id) FROM karty"
            " WHERE IFNULL(TRIM(%s), '') <> ''"
            " GROUP BY REPLACE(REPLACE(%s,'-',''),' ','') HAVING COUNT(*) > 1"
            % (kolumna, kolumna)
        ).fetchall()
    return wyniki


def _ocena(wiersze):
    """Pewność, z jaką para opisuje ten sam podmiot."""
    identyfikatory = [identyfikator(w["nip"], w["regon"]) for w in wiersze]
    if all(nip or regon for nip, regon in identyfikatory):
        nipy = {n for n, _ in identyfikatory if n}
        regony = {r for _, r in identyfikatory if r}
        if len(nipy) > 1 or len(regony) > 1:
            return "różne — identyfikatory się nie zgadzają"
        return "wysoka — zgodne identyfikatory"
    kontakty = {(w["telefon"] or "", w["email"] or "") for w in wiersze
                if (w["telefon"] or "") or (w["email"] or "")}
    if len(kontakty) > 1:
        return "niska — różny kanał kontaktu"
    return "średnia — brak identyfikatorów, kontakt zgodny"


def zbadaj(sciezka_bazy):
    baza = sqlite3.connect("file:%s?mode=ro" % sciezka_bazy, uri=True)
    baza.row_factory = sqlite3.Row
    widziane, znaleziska = set(), []
    for (wykaz,) in _pary_po_nazwie(baza) + _pary_po_identyfikatorze(baza):
        numery = tuple(sorted(int(x) for x in wykaz.split(",")))
        if numery in widziane:
            continue
        widziane.add(numery)
        wiersze = baza.execute(
            "SELECT * FROM karty WHERE id IN (%s)" % ",".join("?" * len(numery)), numery
        ).fetchall()
        roznice = [
            pole for pole in POLA_ROZNICE
            if len({(w[pole] or "").strip() for w in wiersze}) > 1
        ]
        znaleziska.append({
            "karty": numery,
            "nazwa": wiersze[0]["nazwa"],
            "miejscowosc": wiersze[0]["miejscowosc"],
            "pewnosc": _ocena(wiersze),
            "roznia_sie": roznice,
        })
    baza.close()
    return sorted(znaleziska, key=lambda z: (z["pewnosc"], z["nazwa"]))


def raport(znaleziska):
    wiersze = [
        "# Pary kart do przejrzenia — możliwy ten sam podmiot",
        "",
        "Wykaz jest **wskazaniem, nie rozstrzygnięciem**. Dwie jednostki pod jednym",
        "adresem o zbliżonej nazwie to w tej bazie sytuacja normalna, więc decyzję",
        "podejmuje człowiek, a nie narzędzie.",
        "",
        "| karty | nazwa | miejscowość | pewność | różnią się |",
        "|---|---|---|---|---|",
    ]
    for z in znaleziska:
        wiersze.append("| %s | %s | %s | %s | %s |" % (
            ", ".join(str(x) for x in z["karty"]), z["nazwa"][:60],
            z["miejscowosc"] or "—", z["pewnosc"],
            ", ".join(z["roznia_sie"]) or "niczym"))
    wiersze.append("")
    wiersze.append("Par wskazanych: **%d**." % len(znaleziska))
    return "\n".join(wiersze) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baza", required=True)
    parser.add_argument("--raport", default="")
    argumenty = parser.parse_args()
    znaleziska = zbadaj(argumenty.baza)
    tresc = raport(znaleziska)
    if argumenty.raport:
        os.makedirs(os.path.dirname(argumenty.raport) or ".", exist_ok=True)
        open(argumenty.raport, "w", encoding="utf-8").write(tresc)
    pewne = sum(1 for z in znaleziska if z["pewnosc"].startswith("wysoka"))
    print("par wskazanych: %d, w tym o wysokiej pewności: %d" % (len(znaleziska), pewne))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
