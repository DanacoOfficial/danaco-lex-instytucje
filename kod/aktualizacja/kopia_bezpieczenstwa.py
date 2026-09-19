"""Sprawdzenie wydania wobec jego manifestu — kopią bezpieczeństwa jest poprzednie wydanie.

W układzie wydań (pkt 104) nie ma osobnej kopii bazy: kopią bezpieczeństwa jest
poprzednie sprawne wydanie, gotowe do przełączenia wskaźnikiem (pkt 31, 32). To
narzędzie nie kopiuje niczego — sprawdza, czy baza wydania zgadza się z tym, co
mówi jego ``MANIFEST.json`` (SHA-256, liczby tabel, ``integrity_check``). Kopia,
której nikt nie otworzył, nie jest kopią, tylko plikiem tej samej wielkości.

    python3 kopia_bezpieczenstwa.py                 # sprawdź wydanie produkcyjne
    python3 kopia_bezpieczenstwa.py --wydanie 2026-09-18-01
    python3 kopia_bezpieczenstwa.py --wszystkie     # każde wydanie z bazą na miejscu
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wydania  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ustawienia as ust  # noqa: E402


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
        wynik = {}
        wszystko_ok = True
        for w in wydania.lista_wydan():
            zgodne, szczegoly = sprawdz_wydanie(w)
            wynik[w.name] = {"zgodne": zgodne, **szczegoly}
            wszystko_ok = wszystko_ok and zgodne
        print(json.dumps(wynik, ensure_ascii=False, indent=1))
        return 0 if wszystko_ok else 2

    if a.wydanie:
        wydanie = ust.WYDANIA / a.wydanie
    else:
        wydanie = wydania.wskazywane(ust.PRODUKCJA)
    if wydanie is None or not wydanie.is_dir():
        print("nie ma wydania do sprawdzenia (brak wskaźnika produkcji albo złej nazwy)",
              file=sys.stderr)
        return 2

    zgodne, szczegoly = sprawdz_wydanie(wydanie)
    print(json.dumps({"wydanie": wydanie.name, "zgodne": zgodne, **szczegoly},
                     ensure_ascii=False, indent=1))
    return 0 if zgodne else 2


if __name__ == "__main__":
    sys.exit(main())
