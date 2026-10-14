"""Sprawdzenie wydania wobec jego manifestu — kopią bezpieczeństwa jest wydanie zastąpione.

W układzie wydań (pkt 104) nie ma osobnej kopii bazy: kopią bezpieczeństwa są
wydania w ``wydania/`` — te, które zeszły z produkcji i czekają gotowe na cofnięcie
(pkt 31, 32). To narzędzie nie kopiuje niczego — sprawdza, czy baza wydania zgadza
się z tym, co mówi jego ``MANIFEST.json`` (SHA-256, liczby tabel,
``integrity_check``). Kopia, której nikt nie otworzył, nie jest kopią, tylko
plikiem tej samej wielkości.

    python3 -m kod.aktualizacja.kopia_bezpieczenstwa                 # wydanie na produkcji
    python3 -m kod.aktualizacja.kopia_bezpieczenstwa --wydanie 2026-09-18-01
    python3 -m kod.aktualizacja.kopia_bezpieczenstwa --wszystkie     # cały cykl życia
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from kod.aktualizacja import wydania

from kod import ustawienia as ust


def sprawdz_wydanie(wydanie: Path) -> tuple[bool, dict]:
    """Porównuje bazę wydania z jego manifestem — wiersz po wierszu i sumą."""
    manifest = wydania.czytaj_manifest(wydanie)
    if not manifest:
        return False, {"powod": f"brak manifestu w {wydanie}"}
    baza = ust.baza_wydania(wydanie)
    if not baza.exists():
        # Wydanie odchudzone przy sprzątaniu — manifest i dziennik zostają na
        # zawsze, ciężka baza mogła zejść (pkt 33). To nie jest wada.
        return True, {"stan": "baza zdjęta — wydanie archiwalne, manifest zachowany"}
    zapisane = manifest.get("baza", {})
    sha = wydania.odcisk_pliku(baza)
    liczby = wydania.liczby_tabel(baza)
    integralnosc = wydania.integralnosc(baza)
    rozne = {t: {"manifest": zapisane.get("liczby", {}).get(t), "baza": liczby.get(t)}
             for t in liczby if zapisane.get("liczby", {}).get(t) != liczby.get(t)}
    zgodne = (sha == zapisane.get("sha256") and not rozne and integralnosc == "ok")
    return zgodne, {"sha256_zgodne": sha == zapisane.get("sha256"),
                    "integrity_check": integralnosc, "rozne": rozne}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--wydanie", default=None, help="nazwa katalogu wydania; domyślnie produkcja")
    ap.add_argument("--wszystkie", action="store_true", help="sprawdź każde wydanie z bazą")
    a = ap.parse_args()

    if a.wszystkie:
        # Cały cykl życia, nie sam skład zastąpionych: kandydat w przedsionku
        # też ma się zgadzać ze swoim manifestem, zanim ktokolwiek go zatwierdzi.
        wszystkie = list(wydania.kandydaci_przedsionka()) + wydania.lista_wydan()
        prod = wydania.wydanie_produkcyjne()
        if prod is not None:
            wszystkie.insert(0, prod)
        wynik = {}
        wszystko_ok = True
        for w in wszystkie:
            zgodne, szczegoly = sprawdz_wydanie(w)
            wynik[wydania.nazwa_wydania(w)] = {"zgodne": zgodne, **szczegoly}
            wszystko_ok = wszystko_ok and zgodne
        print(json.dumps(wynik, ensure_ascii=False, indent=1))
        return 0 if wszystko_ok else 2

    if a.wydanie:
        wydanie = wydania.znajdz_wydanie(a.wydanie)
    else:
        wydanie = wydania.wydanie_produkcyjne()
    if wydanie is None or not wydanie.is_dir():
        print("nie ma wydania do sprawdzenia (produkcja pusta albo zła nazwa wydania)",
              file=sys.stderr)
        return 2

    zgodne, szczegoly = sprawdz_wydanie(wydanie)
    print(json.dumps({"wydanie": wydanie.name, "zgodne": zgodne, **szczegoly},
                     ensure_ascii=False, indent=1))
    return 0 if zgodne else 2


if __name__ == "__main__":
    sys.exit(main())
