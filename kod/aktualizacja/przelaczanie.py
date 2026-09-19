"""Przestawianie wskaźników przedsionka i produkcji — wspólne dla zatwierdzenia i cofnięcia.

Podmiana produkcji nie jest kopiowaniem: przestawiamy dowiązanie na inne wydanie
(pkt 21, 30, 104). Kod tej podmiany **odmawia pracy bez ręcznego zatwierdzenia**
(pkt 83) — funkcja wymaga podania człowieka zatwierdzającego, więc bieg z zegara,
który go nie poda, nie otworzy sobie drogi na produkcję. Przy podmianie:

1. usługi w dół i sprawdzenie, że **naprawdę** stanęły (pkt 7);
2. atomowe przestawienie wskaźnika;
3. usługi w górę i potwierdzenie zdrowia;
4. przy niepowodzeniu — automatyczne cofnięcie pary kod+baza do poprzedniego
   wydania (pkt 30).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import uslugi as U  # noqa: E402
import wydania  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ustawienia as ust  # noqa: E402


def postaw_przedsionek(wydanie: Path) -> dict:
    """Przestawia wskaźnik przedsionka na kandydata.

    Kandydat pomarańczowy, na którego przyszedł nowszy bieg, dostaje status
    „zastąpiony” i zostaje w archiwum — nie jest kasowany (pkt 84).
    """
    wynik = {"wydanie": wydanie.name, "czas": wydania.teraz()}
    poprzedni = wydania.wskazywane(ust.PRZEDSIONEK)
    if poprzedni and poprzedni.resolve() != wydanie.resolve():
        manifest = wydania.czytaj_manifest(poprzedni)
        if manifest.get("werdykt") == "pomaranczowy":
            manifest["werdykt"] = "zastapiony"
            manifest["zastapiony_przez"] = wydanie.name
            manifest["zastapiony_o"] = wydania.teraz()
            wydania.zapisz_manifest(poprzedni, manifest)
            wynik["zastapiony"] = poprzedni.name
    wydania.przestaw_wskaznik(ust.PRZEDSIONEK, wydanie)
    return wynik


def podmien_produkcje(wydanie: Path, *, zatwierdzajacy: str, powod: str,
                      restartuj: bool = True) -> dict:
    """Przestawia produkcję na wydanie. Wymaga ręcznego zatwierdzenia (pkt 83)."""
    if not (zatwierdzajacy and zatwierdzajacy.strip()):
        raise PermissionError(
            "podmiana produkcji wymaga ręcznego zatwierdzenia — brak zatwierdzającego (pkt 83)")

    poprzednie = wydania.wskazywane(ust.PRODUKCJA)
    wynik = {
        "zdarzenie": "produkcja",
        "wydanie": wydanie.name,
        "poprzednie": poprzednie.name if poprzednie else None,
        "zatwierdzajacy": zatwierdzajacy, "powod": powod,
        "czas": wydania.teraz(), "udane": False,
    }

    if restartuj:
        wynik["stop"] = U.uslugi("stop")
        oporne = U.stanely()
        wynik["oporne_po_stop"] = oporne
        if oporne:
            # Nie ruszamy wskaźnika, dopóki usługa trzyma uchwyt do bazy (pkt 7).
            U.uslugi("start")
            wynik["decyzja"] = f"przerwane — usługi nie stanęły: {', '.join(oporne)}"
            return wynik

    wydania.przestaw_wskaznik(ust.PRODUKCJA, wydanie)

    if restartuj:
        wynik["start"] = U.uslugi("start")
        time.sleep(3)
        zdrowie = U.odpytaj_zdrowie()
        zywa = U.usluga_zywa()
        chore = U.chore_uslugi(zdrowie)
        wynik.update({"zdrowie": zdrowie, "uslugi_zywe": zywa})
        if chore or not zywa:
            if poprzednie:
                wydania.przestaw_wskaznik(ust.PRODUKCJA, poprzednie)
                U.uslugi("stop")
                U.stanely()
                U.uslugi("start")
                time.sleep(3)
                wynik["auto_cofniecie"] = poprzednie.name
                wynik["zdrowie_po_cofnieciu"] = U.odpytaj_zdrowie()
            wynik["decyzja"] = "nieudana podmiana — cofnięto parę kod+baza do poprzedniego wydania"
            return wynik

    wynik["udane"] = True
    wynik["decyzja"] = "produkcja przestawiona"
    wydania.dopisz_dziennik_wydania(wydanie, wynik)
    if poprzednie:
        wydania.dopisz_dziennik_wydania(
            poprzednie, {"zdarzenie": "zeszło z produkcji", "na": wydanie.name,
                         "czas": wydania.teraz()})
    return wynik


def cofnij(*, zatwierdzajacy: str, powod: str, do: Path | None = None,
           restartuj: bool = True) -> dict:
    """Cofa produkcję na poprzednie sprawne wydanie — kod i baza razem (pkt 30)."""
    biezace = wydania.wskazywane(ust.PRODUKCJA)
    cel = do or wydania.poprzednie_sprawne(biezace)
    if cel is None:
        return {"udane": False, "decyzja": "brak poprzedniego sprawnego wydania do cofnięcia",
                "biezace": biezace.name if biezace else None}
    wynik = podmien_produkcje(cel, zatwierdzajacy=zatwierdzajacy,
                              powod=f"cofnięcie: {powod}", restartuj=restartuj)
    wynik["zdarzenie"] = "cofnięcie"
    return wynik
