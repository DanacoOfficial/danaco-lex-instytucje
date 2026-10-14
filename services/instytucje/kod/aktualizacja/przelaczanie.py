"""Wprowadzanie wydania na produkcję i cofanie — wspólne dla zatwierdzenia i cofnięcia.

Podmiana produkcji nie jest kopiowaniem: katalog wydania **przeprowadza się**
z przedsionka pod nazwę ``produkcja``, a dotychczasowa produkcja wypychana jest
do ``wydania/`` (pkt 21, 30, 104). Do ``wydania/`` nie da się trafić inaczej niż
schodząc z produkcji — bieg aktualizacji tam nie zagląda.

Kod tej podmiany **odmawia pracy** (pkt 83), gdy:

* brak człowieka zatwierdzającego, albo wydanie nie ma werdyktu zielonego z zapisem
  zatwierdzenia (sam napis ``zatwierdzajacy`` niczego nie otwiera — ``PermissionError``);
* pod ``produkcja/`` nie leży wydanie, tylko stan maszyny sprzed migracji — odmowa
  zapada **przed** zatrzymaniem usług (``RuntimeError``), żeby nie zostawić ich w dół;
* wydanie produkcyjne — kopia i droga cofnięcia (pkt 104) — nie zgadza się ze swoim
  ``MANIFEST.json`` (suma, liczby tabel, ``integrity_check``; R12 części 1, pkt 24).
  Cofnięcie tej kontroli nie robi: cofa się właśnie z wydania, które zawiodło.

Przy podmianie:

1. usługi w dół i sprawdzenie, że **naprawdę** stanęły (pkt 7);
2. dwa przeniesienia katalogu (produkcja → wydania, przedsionek → produkcja)
   w ``try/finally`` — każdy wyjątek podnosi usługi;
3. usługi w górę i potwierdzenie zdrowia;
4. przy niepowodzeniu — automatyczne cofnięcie pary kod+baza na wydanie właśnie
   wypchnięte do ``wydania/``, zdjęcie werdyktu „zielony” z nieudanego wydania
   i ślad w dzienniku obu wydań (pkt 30, 99).
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from kod.aktualizacja import kopia_bezpieczenstwa
from kod.aktualizacja import uslugi as U
from kod.aktualizacja import wydania

from kod import ustawienia as ust


def postaw_przedsionek(wydanie: Path) -> dict:
    """Odnotowuje, że w przedsionku czeka nowy kandydat.

    Kandydat rodzi się już na miejscu — bieg buduje go wprost w ``przedsionek/``,
    więc nie ma czego przestawiać. Zostaje jedno: kandydat pomarańczowy, na
    którego przyszedł nowszy bieg, dostaje status „zastąpiony” i zostaje
    w przedsionku jako ślad — nie jest kasowany (pkt 84).
    """
    wynik: dict[str, Any] = {"wydanie": wydania.nazwa_wydania(wydanie), "czas": wydania.teraz()}
    zastapieni = []
    for poprzedni in wydania.kandydaci_przedsionka():
        if poprzedni.resolve() == Path(wydanie).resolve():
            continue
        manifest = wydania.czytaj_manifest(poprzedni)
        if manifest.get("werdykt") == "pomaranczowy":
            manifest["werdykt"] = "zastapiony"
            manifest["zastapiony_przez"] = wynik["wydanie"]
            manifest["zastapiony_o"] = wydania.teraz()
            wydania.zapisz_manifest(poprzedni, manifest)
            zastapieni.append(poprzedni.name)
    if zastapieni:
        wynik["zastapiony"] = zastapieni[0] if len(zastapieni) == 1 else zastapieni
    return wynik


def _sprawdz_zgode(wydanie: Path, zatwierdzajacy: str) -> None:
    """Odmowa podmiany bez ręcznego zatwierdzenia i bez zapisu zatwierdzenia (pkt 83).

    Podmiana wymaga człowieka (``zatwierdzajacy``) **i** wydania z zapisem
    zatwierdzenia w manifeście: albo już sprawnego (werdykt „zielony” — cel
    cofnięcia), albo świeżo autoryzowanego do wejścia na produkcję (znacznik
    ``zatwierdzone`` nadany przez ``zatwierdzenie.py`` przed podmianą). Napis
    ``zatwierdzajacy`` sam z siebie niczego nie otwiera: bieg z zegara, który poda
    ``zatwierdzajacy='bieg_kwartalny'`` na wydaniu czerwonym albo pomarańczowym,
    dostaje ``PermissionError`` — nie ma ani „zielonego”, ani znacznika
    ``zatwierdzone``.

    Werdykt „zielony” nadaje **dopiero** ``zatwierdzenie.py`` po UDANEJ podmianie
    (pkt 84) — tu go nie wymagamy przed podmianą, żeby wydanie nie stawało się
    zielone, zanim faktycznie weszło na produkcję.

    Znacznik ``zatwierdzone`` jest TRWAŁY w manifeście, więc autoryzuje podmianę
    **tylko** dopóki wydanie czeka przed wejściem (werdykt ``pomaranczowy`` w drodze
    zastępczej albo ``zatwierdzany`` w drodze części 4). Gdy podmiana zawiedzie,
    ``oznacz_nieudane`` przestawia werdykt na ``nieudany`` — znacznik zostaje, ale
    już nie otwiera drogi: inaczej ``cofnij(do=to_wydanie)`` z dowolnym
    zatwierdzającym przestawiłby na nie produkcję (regresja). Tak samo nie otwierają
    go werdykty ``cofniete`` i ``zastapiony``.
    """
    if not (zatwierdzajacy and zatwierdzajacy.strip()):
        raise PermissionError(
            "podmiana produkcji wymaga ręcznego zatwierdzenia — brak zatwierdzającego (pkt 83)")
    manifest = wydania.czytaj_manifest(wydanie)
    werdykt = manifest.get("werdykt")
    autoryzacja = werdykt == "zielony" or (
        bool(manifest.get("zatwierdzone")) and werdykt in ("pomaranczowy", "zatwierdzany"))
    if not autoryzacja or not manifest.get("zatwierdzajacy"):
        raise PermissionError(
            f"podmiana odmówiona — wydanie {wydania.nazwa_wydania(wydanie)} nie ma zapisu "
            f"zatwierdzenia (werdykt „{werdykt}”, zatwierdzone={bool(manifest.get('zatwierdzone'))}, "
            f"zatwierdził „{manifest.get('zatwierdzajacy')}”); pkt 83")


def podmien_produkcje(wydanie: Path, *, zatwierdzajacy: str, powod: str,
                      restartuj: bool = True, sprawdz_kopie: bool = True) -> dict:
    """Wprowadza wydanie na produkcję. Wymaga ręcznego zatwierdzenia (pkt 83).

    Osłony przed zatrzymaniem usług (pkt 104): odmowa, gdy pod ``produkcja/`` nie
    leży wydanie, tylko stan maszyny sprzed migracji — przeniesienie takiego
    katalogu do ``wydania/`` byłoby wstawieniem tam czegoś, co nigdy wydaniem nie
    było. Po zatrzymaniu usług cała reszta idzie w ``try/finally``, które przy
    każdym wyjątku podnosi usługi z powrotem.
    """
    wydanie = Path(wydanie)
    _sprawdz_zgode(wydanie, zatwierdzajacy)
    if not ust.uklad_zmigrowany():
        raise RuntimeError(
            "podmiana odmówiona przed zatrzymaniem usług — układ nie zmigrowany na wydania "
            f"({ust.PRODUKCJA} nie jest katalogiem wydania); uruchom migrację (pkt 104)")

    poprzednie = wydania.wydanie_produkcyjne()
    nazwa_poprzedniego = wydania.nazwa_wydania(poprzednie) if poprzednie else None
    if sprawdz_kopie and poprzednie is not None:
        zgodne, szczegoly = kopia_bezpieczenstwa.sprawdz_wydanie(poprzednie)
        if not zgodne:
            raise RuntimeError(
                f"podmiana odmówiona przed zatrzymaniem usług — wydanie produkcyjne "
                f"{nazwa_poprzedniego} (kopia i droga cofnięcia) niezgodne z manifestem: {szczegoly}")
    nazwa_nowego = wydania.nazwa_wydania(wydanie)
    wynik: dict[str, Any] = {
        "zdarzenie": "produkcja",
        "wydanie": nazwa_nowego,
        "poprzednie": nazwa_poprzedniego,
        "zatwierdzajacy": zatwierdzajacy, "powod": powod,
        "czas": wydania.teraz(), "udane": False,
    }

    if not restartuj:
        ruch = wydania.ustaw_produkcje(wydanie)
        wynik["udane"] = True
        wynik["decyzja"] = "produkcja przestawiona"
        wynik["wypchniete_do_wydan"] = ruch["wypchniete"].name if ruch["wypchniete"] else None
        _zapisz_udana(ust.PRODUKCJA, ruch["wypchniete"], wynik)
        return wynik

    wynik["stop"] = U.uslugi("stop")
    oporne = U.stanely()
    wynik["oporne_po_stop"] = oporne
    if oporne:
        # Nie ruszamy katalogów, dopóki usługa trzyma uchwyt do bazy (pkt 7).
        U.uslugi("start")
        wynik["decyzja"] = f"przerwane — usługi nie stanęły: {', '.join(oporne)}"
        return wynik

    # Od tej chwili usługi są zatrzymane — każdy wyjątek musi je podnieść (pkt 104).
    wypchniete: Path | None = None
    try:
        ruch = wydania.ustaw_produkcje(wydanie)
        wypchniete = ruch["wypchniete"]
        wynik["wypchniete_do_wydan"] = wypchniete.name if wypchniete else None
        wynik["start"] = U.uslugi("start")
        time.sleep(3)
        zdrowie = U.odpytaj_zdrowie()
        zywa = U.usluga_zywa()
        chore = U.chore_uslugi(zdrowie)
        wynik.update({"zdrowie": zdrowie, "uslugi_zywe": zywa})
        if chore or not zywa:
            _nieudana_podmiana(ust.PRODUKCJA, wypchniete, wynik, chore, zywa)
            return wynik
    except BaseException as blad:  # także KeyboardInterrupt: usługi muszą wstać, potem raise
        # Łapiemy BaseException, nie Exception: przerwanie z klawiatury (Ctrl-C) albo
        # SystemExit w połowie podmiany nie może zostawić usług w dół (zarzut 9a).
        try:
            if wypchniete is not None:
                wydania.ustaw_produkcje(wypchniete)
        finally:
            U.uslugi("start")
        wynik["decyzja"] = f"wyjątek przy podmianie — usługi podniesione: {blad}"
        wynik["wyjatek"] = str(blad)
        nieudane = wydania.znajdz_wydanie(nazwa_nowego)
        if nieudane is not None:
            wydania.oznacz_nieudane(nieudane, f"wyjątek przy podmianie: {blad}")
        raise

    wynik["udane"] = True
    wynik["decyzja"] = "produkcja przestawiona"
    _zapisz_udana(ust.PRODUKCJA, wypchniete, wynik)
    return wynik


def _zapisz_udana(wydanie: Path, poprzednie: Path | None, wynik: dict) -> None:
    wydania.dopisz_dziennik_wydania(wydanie, wynik)
    if poprzednie is not None:
        wydania.dopisz_dziennik_wydania(
            poprzednie, {"zdarzenie": "zeszło z produkcji", "na": wynik["wydanie"],
                         "czas": wydania.teraz()})


def _nieudana_podmiana(wydanie: Path, poprzednie: Path | None, wynik: dict,
                       chore: list[str], zywa: bool) -> None:
    """Auto-cofnięcie po nieudanej podmianie; ślad w dzienniku obu wydań (pkt 30, 99).

    ``poprzednie`` leży już w ``wydania/`` — zostało tam wypchnięte chwilę wcześniej,
    gdy nowe wydanie wjeżdżało na produkcję. Cofnięcie wprowadza je z powrotem,
    a nieudane wydanie idzie tą samą drogą do ``wydania/``.
    """
    powod = f"kontrola zdrowia po podmianie: chore={chore or '—'}, usługi_żywe={zywa}"
    nazwa_nieudanego = wydania.nazwa_wydania(wydanie)
    if poprzednie is not None:
        nazwa_poprzedniego = wydania.nazwa_wydania(poprzednie)
        U.uslugi("stop")
        U.stanely()
        wydania.ustaw_produkcje(poprzednie)
        U.uslugi("start")
        time.sleep(3)
        wynik["auto_cofniecie"] = nazwa_poprzedniego
        wynik["zdrowie_po_cofnieciu"] = U.odpytaj_zdrowie()
        wydania.dopisz_dziennik_wydania(
            ust.PRODUKCJA, {"zdarzenie": "auto-cofnięcie po nieudanej podmianie",
                            "z": nazwa_nieudanego, "powod": powod, "czas": wydania.teraz()})
    # Nieudane wydanie traci „zielony” — nie jest sprawne, nie trafi do trójki
    # ani nie stanie się celem cofnięcia (pkt 30, 99); zdarzenie w jego dzienniku.
    nieudane = wydania.znajdz_wydanie(nazwa_nieudanego)
    if nieudane is not None:
        wydania.oznacz_nieudane(nieudane, powod)
    wynik["decyzja"] = (
        "nieudana podmiana — cofnięto parę kod+baza do poprzedniego wydania"
        if poprzednie is not None else
        "nieudana podmiana — nie ma na co cofnąć (to pierwsze wydanie); "
        "wydanie zostaje na produkcji z werdyktem „nieudany”")


def cofnij(*, zatwierdzajacy: str, powod: str, do: Path | None = None,
           restartuj: bool = True) -> dict:
    """Cofa produkcję na poprzednie sprawne wydanie — kod i baza razem (pkt 30).

    Celem cofnięcia jest wydanie z ``wydania/``: to właśnie katalog bezpieczeństwa,
    w którym leżą bazy zastąpione na produkcji. Wydanie, z którego cofamy, wjeżdża
    tam w tym samym ruchu i po udanym cofnięciu traci „zielony”
    (``oznacz_cofniete``): przestaje być sprawne, więc następne cofnięcie nie wróci
    na nie (w0→w1→w2, cofnij→w1, cofnij→w0 — nie z powrotem na w2), a chroniona
    trójka sprawnych go nie liczy (pkt 30, 99).
    """
    biezace = wydania.wydanie_produkcyjne()
    nazwa_biezacego = wydania.nazwa_wydania(biezace) if biezace else None
    cel = do or wydania.poprzednie_sprawne(biezace)
    if cel is None:
        return {"udane": False, "decyzja": "brak poprzedniego sprawnego wydania do cofnięcia",
                "biezace": nazwa_biezacego}
    wynik = podmien_produkcje(cel, zatwierdzajacy=zatwierdzajacy,
                              powod=f"cofnięcie: {powod}", restartuj=restartuj,
                              sprawdz_kopie=False)
    wynik["zdarzenie"] = "cofnięcie"
    # Wydanie zdjęte cofnięciem nie jest już sprawne (pkt 30, 99): zdejmujemy z niego
    # „zielony” dopiero po UDANYM cofnięciu i tylko gdy różni się od celu.
    if wynik.get("udane") and nazwa_biezacego and nazwa_biezacego != wydania.nazwa_wydania(cel):
        zdjete = wydania.znajdz_wydanie(nazwa_biezacego)
        if zdjete is not None and wydania.czytaj_manifest(zdjete).get("werdykt") == "zielony":
            wydania.oznacz_cofniete(zdjete, powod=powod, na=wydania.nazwa_wydania(cel))
            wynik["cofniete_wydanie"] = nazwa_biezacego
    return wynik
