"""Ręczne wydanie kandydata z przedsionka na produkcję (plan pkt 84, 96, 97).

Jedno polecenie po weryfikacji: ponowny bieg bramki, nadanie werdyktu zielonego,
zapis zatwierdzonych podmian w źródle prawdy (do tyłu) i przestawienie produkcji
na wydanie zbudowane z nowego stanu (do przodu). Zielony werdykt nadaje wyłącznie
ta droga — bieg z zegara nigdy (pkt 83).

Odmawia, jeżeli:

* kandydata nie ma albo nie czeka w przedsionku (werdykt inny niż pomarańczowy);
* produkcja zmieniła się od chwili postawienia kandydata — wydanie cofnęłoby
  zmiany wprowadzone w międzyczasie (pkt 84);
* ponowny bieg bramki daje werdykt czerwony.

Zapis do źródła prawdy i przebudowa bazy idą przez interfejs części 4
(``kod/zrodlo``: ``zastosuj_zestaw``, ``zbuduj_baze``). Dopóki część 4 nie
dostarczy modułu, produkcję obejmuje baza kandydata bez zmian, a potrzeba zapisu
do źródła prawdy zostaje odnotowana — piszemy pod interfejs (kontrakt K4).

    kod/aktualizacja/zatwierdz_bieg.sh 20260927
"""
from __future__ import annotations

import argparse
import getpass
import importlib
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bramka  # noqa: E402
import przelaczanie  # noqa: E402
import wydania  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ustawienia as ust  # noqa: E402

# Odrzucone podmiany — dane, więc poza gitem kodu (K2 pkt 4): automat nie ma ich
# proponować co kwartał (pkt 97).
ODRZUCONE = ust.KORZEN / ".dane-robocze" / "czesc-2" / "odrzucone-podmiany.jsonl"


def teraz() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def dopisz_dziennik(wpis: dict) -> None:
    ust.DZIENNIK_BIEGOW.parent.mkdir(parents=True, exist_ok=True)
    with ust.DZIENNIK_BIEGOW.open("a", encoding="utf-8") as f:
        f.write(json.dumps(wpis, ensure_ascii=False) + "\n")


def znajdz_kandydata(bieg: str | None, wydanie: str | None) -> Path | None:
    if wydanie:
        sciezka = ust.WYDANIA / wydanie
        return sciezka if sciezka.is_dir() else None
    wsk = wydania.wskazywane(ust.PRZEDSIONEK)
    if wsk and (bieg is None or wydania.czytaj_manifest(wsk).get("bieg") == bieg):
        return wsk
    for w in wydania.lista_wydan():
        manifest = wydania.czytaj_manifest(w)
        if manifest.get("bieg") == bieg and manifest.get("werdykt") == "pomaranczowy":
            return w
    return None


def zapisz_odrzucone(odrzucone: list[str], zatwierdzajacy: str, bieg: str | None) -> int:
    if not odrzucone:
        return 0
    ODRZUCONE.parent.mkdir(parents=True, exist_ok=True)
    with ODRZUCONE.open("a", encoding="utf-8") as f:
        for id_zmiany in odrzucone:
            f.write(json.dumps({"id_zmiany": id_zmiany, "bieg": bieg,
                                "odrzucil": zatwierdzajacy, "czas": teraz()},
                               ensure_ascii=False) + "\n")
    return len(odrzucone)


def wczytaj_zrodlo():
    """Moduł źródła prawdy części 4, jeśli już istnieje (``kod/zrodlo``)."""
    try:
        return importlib.import_module("zrodlo")
    except Exception:  # noqa: BLE001
        try:
            sys.path.insert(0, str(ust.KORZEN / "kod" / "zrodlo"))
            return importlib.import_module("zrodlo")
        except Exception:  # noqa: BLE001
            return None


def zbuduj_ze_zrodla_prawdy(zestaw: Path | None, zatwierdzajacy: str,
                            powod: str) -> tuple[Path | None, str | None, str]:
    """Zapisuje zestaw w źródle prawdy i buduje bazę z nowego stanu (część 4).

    Zwraca (baza, rewizja_źródła, notatka). Bez modułu części 4 zwraca (None, None,
    powód) — wołający obejmie produkcją bazę kandydata i odnotuje dług.
    """
    zrodlo = wczytaj_zrodlo()
    if zrodlo is None:
        return None, None, "moduł części 4 (kod/zrodlo) niedostępny — zapis do źródła prawdy oczekuje"
    if zestaw is None or not zestaw.exists():
        return None, None, "brak zestawu zmian — produkcja z bazy kandydata"
    rewizja = zrodlo.zastosuj_zestaw(str(zestaw), zatwierdzajacy, powod)
    cel = ust.ROBOCZE / "zatwierdzenie" / ust.NAZWA_BAZY
    cel.parent.mkdir(parents=True, exist_ok=True)
    baza = zrodlo.zbuduj_baze(str(cel), rewizja=rewizja)
    return Path(baza), str(rewizja), f"źródło prawdy zapisane, rewizja {rewizja}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bieg", default=None, help="numer biegu kandydata w przedsionku")
    ap.add_argument("--wydanie", default=None, help="nazwa katalogu wydania (zamiast --bieg)")
    ap.add_argument("--zatwierdzajacy", default=None, help="człowiek zatwierdzający wydanie")
    ap.add_argument("--powod", default="ręczne wydanie po weryfikacji")
    ap.add_argument("--zestaw", default=None, help="zestaw zmian do zapisu w źródle prawdy")
    ap.add_argument("--odrzucone", default=None,
                    help="plik z id_zmiany podmian odrzuconych w weryfikacji (pkt 97)")
    ap.add_argument("--bez-restartu", action="store_true", help="nie restartuj usług")
    ap.add_argument("--bez-znacznika", action="store_true", help="nie zakładaj znacznika gita")
    a = ap.parse_args()

    zatwierdzajacy = (a.zatwierdzajacy or os.environ.get("DANACO_ZATWIERDZAJACY")
                      or getpass.getuser())
    kandydat = znajdz_kandydata(a.bieg, a.wydanie)
    if kandydat is None:
        print("nie ma kandydata do zatwierdzenia (brak w przedsionku albo zły numer)",
              file=sys.stderr)
        return 2
    manifest = wydania.czytaj_manifest(kandydat)
    if manifest.get("werdykt") != "pomaranczowy":
        print(f"kandydat {kandydat.name} ma werdykt „{manifest.get('werdykt')}” — "
              "zatwierdzać można tylko pomarańczowy", file=sys.stderr)
        return 2

    # Pkt 84 — produkcja nie zmieniła się od postawienia kandydata.
    biezaca_prod = wydania.wskazywane(ust.PRODUKCJA)
    biezaca_nazwa = biezaca_prod.name if biezaca_prod else None
    if manifest.get("przy_produkcji") not in (None, biezaca_nazwa):
        print(f"produkcja zmieniła się od postawienia kandydata "
              f"(kandydat wobec {manifest.get('przy_produkcji')}, teraz {biezaca_nazwa}) — "
              "wydanie cofnęłoby zmiany z międzyczasu; zbuduj kandydata na nowo",
              file=sys.stderr)
        return 2

    # Ponowny bieg bramki na kandydacie wobec produkcji.
    odniesienie = ust.baza_przez_wskaznik(ust.PRODUKCJA) if biezaca_prod else ust.baza_wydania(kandydat)
    wynik_json = kandydat / ust.PODKAT_DZIENNIK / "bramka-zatwierdzenie.json"
    werdykt, wynik = bramka.uruchom(
        ust.baza_wydania(kandydat), odniesienie, tryb="wydanie", wynik=wynik_json)
    if werdykt == "czerwony":
        print(f"bramka przy zatwierdzeniu: czerwony — {'; '.join(wynik.get('zarzuty', []))}",
              file=sys.stderr)
        dopisz_dziennik({"bieg": a.bieg, "wydanie": kandydat.name, "czas": teraz(),
                         "decyzja": "zatwierdzenie odrzucone — bramka czerwona",
                         "zarzuty": wynik.get("zarzuty", [])})
        return 2

    # Odrzucone podmiany — do listy, żeby automat ich nie proponował (pkt 97).
    odrzucone = []
    if a.odrzucone and Path(a.odrzucone).exists():
        odrzucone = [w.strip() for w in Path(a.odrzucone).read_text(encoding="utf-8").splitlines()
                     if w.strip()]
    zapisano_odrzucone = zapisz_odrzucone(odrzucone, zatwierdzajacy, a.bieg)

    # Zapis do źródła prawdy i baza z nowego stanu (część 4). Bez modułu — baza
    # kandydata; wtedy zatwierdzamy to samo wydanie, relabelując werdykt.
    baza_nowa, rewizja_zp, notatka_zp = zbuduj_ze_zrodla_prawdy(
        Path(a.zestaw) if a.zestaw else None, zatwierdzajacy, a.powod)

    if baza_nowa is not None:
        wydanie = wydania.zbuduj_wydanie(
            baza_nowa, werdykt="zielony", bieg=manifest.get("bieg"),
            rewizja_zrodla_prawdy=rewizja_zp, zatwierdzajacy=zatwierdzajacy, powod=a.powod,
            dodatki_manifestu={"z_kandydata": kandydat.name, "notatka_zrodla": notatka_zp})
    else:
        # Promujemy ten sam kandydat — relabel na zielony (baza bez zmian).
        manifest.update({"werdykt": "zielony", "zatwierdzajacy": zatwierdzajacy,
                         "powod": a.powod, "zatwierdzono": teraz(),
                         "notatka_zrodla": notatka_zp})
        wydania.zapisz_manifest(kandydat, manifest)
        wydanie = kandydat

    try:
        stan = przelaczanie.podmien_produkcje(
            wydanie, zatwierdzajacy=zatwierdzajacy, powod=a.powod, restartuj=not a.bez_restartu)
    except PermissionError as blad:
        print(str(blad), file=sys.stderr)
        return 2

    znacznik = None
    if stan.get("udane") and not a.bez_znacznika:
        znacznik = wydania.znacznik_wydania(wydanie.name)
        if znacznik:
            m = wydania.czytaj_manifest(wydanie)
            m["znacznik"] = znacznik
            wydania.zapisz_manifest(wydanie, m)
    if stan.get("udane"):
        wydania.sprzataj_ciezkie_bazy()

    wpis = {"bieg": manifest.get("bieg"), "wydanie": wydanie.name, "czas": teraz(),
            "werdykt": "zielony" if stan.get("udane") else "czerwony",
            "zatwierdzajacy": zatwierdzajacy, "powod": a.powod,
            "zrodlo_prawdy": notatka_zp, "rewizja_zrodla_prawdy": rewizja_zp,
            "odrzuconych_podmian": zapisano_odrzucone, "znacznik": znacznik,
            "decyzja": stan.get("decyzja"), "podmiana": stan}
    dopisz_dziennik(wpis)
    print(json.dumps({"wydanie": wydanie.name, "udane": stan.get("udane"),
                      "decyzja": stan.get("decyzja"), "znacznik": znacznik,
                      "zrodlo_prawdy": notatka_zp}, ensure_ascii=False))
    return 0 if stan.get("udane") else 2


if __name__ == "__main__":
    sys.exit(main())
