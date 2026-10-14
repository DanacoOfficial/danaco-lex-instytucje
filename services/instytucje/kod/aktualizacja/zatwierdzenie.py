"""Ręczne wydanie kandydata z przedsionka na produkcję (plan pkt 84, 96, 97).

Jedno polecenie po weryfikacji: ponowny bieg bramki, nadanie werdyktu zielonego,
zapis zatwierdzonych podmian w źródle prawdy (do tyłu) i przestawienie produkcji
na wydanie zbudowane z nowego stanu (do przodu). Zielony werdykt nadaje wyłącznie
ta droga — bieg z zegara nigdy (pkt 83).

Odmawia, jeżeli:

* kandydata nie ma albo nie czeka w przedsionku (werdykt inny niż pomarańczowy);
* produkcja zmieniła się od chwili postawienia kandydata — wydanie cofnęłoby
  zmiany wprowadzone w międzyczasie (pkt 84);
* układ nie jest zmigrowany na wydania (``produkcja/`` to zwykły katalog) —
  odmowa zapada przed zapisem do źródła prawdy, bo podmiana i tak by odmówiła (pkt 104);
* ponowny bieg bramki daje werdykt czerwony.

Zapis do źródła prawdy i przebudowa bazy idą przez interfejs części 4
(``kod/zrodlo``: ``zastosuj_zestaw``, ``zbuduj_baze``). Dopóki część 4 nie
dostarczy modułu, produkcję obejmuje baza kandydata bez zmian, a potrzeba zapisu
do źródła prawdy zostaje odnotowana — piszemy pod interfejs (kontrakt K4).

    kod/aktualizacja/zatwierdz_bieg.sh 20260927
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
import time
from pathlib import Path

from kod.aktualizacja import bramka
from kod.zrodla_otwarte import odrzucone as modul_odrzucone
from kod.aktualizacja import przelaczanie
from kod.aktualizacja import wydania

from kod import ustawienia as ust


def _plik_odrzuconych() -> Path:
    """Położenie listy odrzuconych z ``ustawienia`` (repozytorium danych, K4).

    Czytane przez funkcję, nie stałą, żeby test i drugi serwer mogły je przestawić
    przez ``ustawienia`` (zmienna ``DANACO_INSTYTUCJE_ODRZUCONE``), bez ścieżki
    wpisanej na sztywno do katalogu roboczego orkiestracji.
    """
    return ust.ODRZUCONE_PODMIANY


def teraz() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def dopisz_dziennik(wpis: dict) -> None:
    ust.DZIENNIK_BIEGOW.parent.mkdir(parents=True, exist_ok=True)
    with ust.DZIENNIK_BIEGOW.open("a", encoding="utf-8") as f:
        f.write(json.dumps(wpis, ensure_ascii=False) + "\n")


def znajdz_kandydata(bieg: str | None, wydanie: str | None) -> Path | None:
    """Kandydat do zatwierdzenia — szukany w przedsionku, bo tam i tylko tam czeka.

    ``--wydanie`` podaje numer wprost; szukamy go w całym cyklu życia, żeby dało
    się wskazać także wydanie już zastąpione (droga ręczna, cofnięcie).
    """
    if wydanie:
        return wydania.znajdz_wydanie(wydanie)
    czekajacy = wydania.kandydat_przedsionka()
    # Skrót tylko dla kandydata pomarańczowego. Po nieudanej podmianie w przedsionku
    # zostaje też wydanie „zatwierdzany” z tym samym biegiem, a jego numer nosi datę
    # zatwierdzenia, więc jest NOWSZE od kandydata — skrót zwracałby je i ponowienie
    # odmawiało („zatwierdzać można tylko pomarańczowy”). Wtedy szukamy niżej.
    if czekajacy and wydania.czytaj_manifest(czekajacy).get("werdykt") == "pomaranczowy" and (
            bieg is None or wydania.czytaj_manifest(czekajacy).get("bieg") == bieg):
        return czekajacy
    for w in wydania.kandydaci_przedsionka():
        manifest = wydania.czytaj_manifest(w)
        if manifest.get("bieg") == bieg and manifest.get("werdykt") == "pomaranczowy":
            return w
    return None


def zapisz_odrzucone(odrzucone: list[str], zatwierdzajacy: str, bieg: str | None,
                     zestaw: Path | None = None) -> int:
    """Dopisuje odrzucone podmiany do listy biegu (pkt 97, część 3).

    Wpis niesie klucz odrzucenia części 3 (tabela, klucz, pole, po) wzięty z wiersza
    zestawu o tym `id_zmiany` — po nim bieg pomija tę samą wartość w następnym
    kwartale — oraz ślad decyzji (id zmiany, bieg, kto, kiedy).
    """
    if not odrzucone:
        return 0
    wiersze = {}
    if zestaw is not None and zestaw.exists():
        for linia in zestaw.read_text(encoding="utf-8").splitlines():
            if linia.strip():
                wiersz = json.loads(linia)
                wiersze[str(wiersz.get("id_zmiany"))] = wiersz
    wpisy = []
    for id_zmiany in odrzucone:
        w = wiersze.get(id_zmiany, {})
        wpisy.append({"tabela": w.get("tabela", ""), "klucz": w.get("klucz", ""),
                      "pole": w.get("pole", ""), "przed": w.get("przed", ""),
                      "po": w.get("po", ""), "id_zmiany": id_zmiany, "bieg": bieg,
                      "odrzucil": zatwierdzajacy, "czas": teraz()})
    return modul_odrzucone.dopisz(_plik_odrzuconych(), wpisy)


def wczytaj_zrodlo():
    """Moduł źródła prawdy części 4 (``kod.zrodlo``) albo None, gdy nie daje się wczytać."""
    try:
        return importlib.import_module("kod.zrodlo")
    except Exception:  # noqa: BLE001
        return None


def zestaw_bez_odrzuconych(zestaw: Path, odrzucone: list[str]) -> Path:
    """Zestaw do zapisu w źródle prawdy z wyłączonymi podmianami odrzuconymi (pkt 3.6).

    Odrzucone podmiany nie mają trafić do źródła prawdy ani na produkcję — usuwamy
    wiersze o ich ``id_zmiany`` i piszemy okrojony zestaw do warstwy roboczej.
    """
    if not odrzucone:
        return zestaw
    do_pominiecia = set(odrzucone)
    cel = ust.KATALOG_KANDYDATA / "zatwierdzenie" / "zestaw-zatwierdzony.jsonl"
    cel.parent.mkdir(parents=True, exist_ok=True)
    with zestaw.open(encoding="utf-8") as we, cel.open("w", encoding="utf-8") as wy:
        for wiersz in we:
            if not wiersz.strip():
                continue
            try:
                rekord = json.loads(wiersz)
            except ValueError:
                continue
            if rekord.get("id_zmiany") in do_pominiecia:
                continue
            wy.write(json.dumps(rekord, ensure_ascii=False) + "\n")
    return cel


def zbuduj_ze_zrodla_prawdy(kandydat: Path, zestaw: Path | None, odrzucone: list[str],
                            zatwierdzajacy: str,
                            powod: str) -> tuple[Path | None, str | None, str, bool]:
    """Zapisuje zestaw w źródle prawdy i buduje bazę z nowego stanu (część 4).

    Zwraca (baza, rewizja_źródła, notatka, odmowa). ``odmowa=True`` przerywa
    zatwierdzenie: bez zestawu (przy dostępnym module) nie wolno wydać bazy
    kandydata z pominięciem źródła prawdy (pkt 2.1, 3.7), a w drodze zastępczej
    (bez modułu) nie wolno wydać kandydata, gdy są odrzucone podmiany — baza
    kandydata nadal je niesie (pkt 3.6). Bez modułu i bez odrzuconych zwraca
    (None, None, notatka, False) — wołający wyda tę samą bazę kandydata.

    **Bez podwójnego zapisu (zarzut 2b).** ``zastosuj_zestaw`` pisze do źródła
    prawdy dokładnie raz. Rewizję zapisujemy natychmiast w manifeście kandydata
    (``zrodlo_zastosowane``); gdy podmiana na produkcję zawiedzie i Operator
    ponowi zatwierdzenie, drugie wejście **nie** stosuje zestawu ponownie —
    odczytuje zapisaną rewizję i tylko odbudowuje z niej bazę.
    """
    zrodlo = wczytaj_zrodlo()
    if zrodlo is None:
        if odrzucone:
            return (None, None,
                    "brak modułu części 4, a lista odrzuconych niepusta — baza kandydata "
                    "nadal niesie odrzucone wartości; zatwierdzenie odmówione (pkt 3.6)", True)
        return None, None, "moduł części 4 (kod/zrodlo) niedostępny — zapis do źródła prawdy oczekuje", False
    if zestaw is None or not zestaw.exists():
        return (None, None,
                "brak zestawu zmian — nie wolno wydać bazy kandydata bez zapisu w źródle "
                "prawdy; zatwierdzenie odmówione (pkt 2.1, 3.7)", True)
    cel = ust.KATALOG_KANDYDATA / "zatwierdzenie" / ust.NAZWA_BAZY
    cel.parent.mkdir(parents=True, exist_ok=True)
    juz = wydania.czytaj_manifest(kandydat).get("zrodlo_zastosowane")
    if juz and juz.get("rewizja"):
        # Ponowienie po nieudanej podmianie: zestaw już w źródle prawdy — nie piszemy
        # drugi raz, tylko odbudowujemy bazę z tej samej rewizji (zarzut 2b).
        rewizja = juz["rewizja"]
        baza = zrodlo.zbuduj_baze(str(cel), rewizja=rewizja)
        return (Path(baza), str(rewizja),
                f"źródło prawdy już zapisane (rewizja {rewizja}) — baza odbudowana bez "
                "powtórnego zapisu", False)
    zestaw_do_zapisu = zestaw_bez_odrzuconych(zestaw, odrzucone)
    rewizja = zrodlo.zastosuj_zestaw(str(zestaw_do_zapisu), zatwierdzajacy, powod)
    # Ślad zapisu w manifeście kandydata — zanim zbudujemy bazę i ruszymy produkcję,
    # żeby ponowienie po awarii nie zastosowało zestawu po raz drugi.
    m = wydania.czytaj_manifest(kandydat)
    m["zrodlo_zastosowane"] = {"rewizja": str(rewizja), "o": teraz()}
    wydania.zapisz_manifest(kandydat, m)
    baza = zrodlo.zbuduj_baze(str(cel), rewizja=rewizja)
    return Path(baza), str(rewizja), f"źródło prawdy zapisane, rewizja {rewizja}", False


def _zdejmij_z_przedsionka(kandydat: Path, wydanie: Path) -> None:
    """Kandydat schodzi z przedsionka po zatwierdzeniu (pkt 84).

    Dwie drogi kończą się inaczej. Gdy zatwierdzenie zbudowało **nowe** wydanie ze
    źródła prawdy, kandydat zostaje w przedsionku ze statusem „zatwierdzony” (nie
    „zastąpiony” — nie zostanie tak oznaczony przez następny bieg): nie ma już nic
    do weryfikacji, ale ślad zostaje. Gdy na produkcję pojechał sam kandydat (droga
    zastępcza), jego katalog fizycznie wyprowadził się z przedsionka i nie ma czego
    oznaczać.
    """
    if not kandydat.exists() or not ust.manifest_wydania(kandydat).exists():
        return
    if wydania.nazwa_wydania(wydanie) != wydania.nazwa_wydania(kandydat):
        m = wydania.czytaj_manifest(kandydat)
        m["werdykt"] = "zatwierdzony"
        m["zatwierdzony_jako"] = wydania.nazwa_wydania(wydanie)
        m["zatwierdzony_o"] = teraz()
        wydania.zapisz_manifest(kandydat, m)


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

    # Bez domyślnego getpass.getuser(): wydanie na produkcję to ręczna decyzja
    # człowieka, więc zatwierdzający musi być podany wprost (pkt 83).
    zatwierdzajacy = a.zatwierdzajacy or os.environ.get("DANACO_ZATWIERDZAJACY")
    if not zatwierdzajacy:
        print("zatwierdzenie wymaga --zatwierdzajacy (albo DANACO_ZATWIERDZAJACY)", file=sys.stderr)
        return 2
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
    biezaca_prod = wydania.wydanie_produkcyjne()
    biezaca_nazwa = wydania.nazwa_wydania(biezaca_prod) if biezaca_prod else None
    if manifest.get("przy_produkcji") not in (None, biezaca_nazwa):
        print(f"produkcja zmieniła się od postawienia kandydata "
              f"(kandydat wobec {manifest.get('przy_produkcji')}, teraz {biezaca_nazwa}) — "
              "wydanie cofnęłoby zmiany z międzyczasu; zbuduj kandydata na nowo",
              file=sys.stderr)
        return 2

    # Układ musi być zmigrowany na wydania PRZED zapisem do źródła prawdy (zarzut 2).
    # Na starym układzie (``produkcja/`` to zwykły katalog) podmiana i tak odmówi
    # z ``RuntimeError`` przed zatrzymaniem usług — gdybyśmy najpierw zbudowali bazę
    # ze źródła prawdy, ``zastosuj_zestaw`` zapisałby rewizję, której podmiana nigdy
    # nie wprowadzi. Sprawdzamy tu, zanim dotkniemy źródła prawdy.
    if not ust.uklad_zmigrowany():
        print("zatwierdzenie odmówione przed zapisem do źródła prawdy — układ nie "
              f"zmigrowany na wydania ({ust.PRODUKCJA} nie jest katalogiem wydania); "
              "uruchom migrację (pkt 104)", file=sys.stderr)
        dopisz_dziennik({"bieg": manifest.get("bieg"), "wydanie": kandydat.name,
                         "czas": teraz(),
                         "decyzja": "zatwierdzenie odmówione — układ nie zmigrowany"})
        return 2

    # Zgoda na zmianę składu z manifestu kandydata (zarzut 5c): ponowna bramka musi
    # dostać tę samą zgodę, którą dostał bieg, inaczej zgłosiłaby zmianę składu jako
    # zarzut i zablokowała wydanie świadomie przyjętego złożenia (pkt 84).
    zgoda_skladu = manifest.get("zmiana_skladu") or {}
    zmiana_skladu = bool(zgoda_skladu.get("zgoda"))
    powod_skladu = zgoda_skladu.get("powod", "")

    # Ponowny bieg bramki na kandydacie wobec produkcji. SPRAWDZENIA IDĄ PRZED
    # zapisem do źródła prawdy (zarzut 2): dopiero po zielonym/pomarańczowym tej
    # bramki dotykamy źródła prawdy.
    odniesienie = ust.baza_produkcji() if biezaca_prod else ust.baza_wydania(kandydat)
    if not Path(odniesienie).exists():
        odniesienie = ust.baza_wydania(kandydat)
    # Zestaw zmian: z argumentu albo z dziennika kandydata (tam kopiuje go wejście,
    # pkt 96); bez sięgania do warstwy roboczej biegu, która bywa już posprzątana.
    # Bramka kandydata dostaje go do warty 91: kandydat = źródło prawdy + zestaw.
    zestaw = Path(a.zestaw) if a.zestaw else None
    if zestaw is None:
        z_dziennika = kandydat / ust.PODKAT_DZIENNIK / "zestaw-zmian.jsonl"
        if z_dziennika.exists():
            zestaw = z_dziennika
    # Wykaz świadomych zmian, z którym kandydat stanął w przedsionku (wejście, pkt 83).
    _swiadome = kandydat / ust.PODKAT_DZIENNIK / "swiadome-zmiany.json"
    swiadome: Path | None = _swiadome if _swiadome.exists() else None

    wynik_json = kandydat / ust.PODKAT_DZIENNIK / "bramka-zatwierdzenie.json"
    werdykt, wynik = bramka.uruchom(
        ust.baza_wydania(kandydat), odniesienie, tryb="wydanie", wynik=wynik_json,
        zmiana_skladu=zmiana_skladu, powod_skladu=powod_skladu,
        zestaw=zestaw if zestaw is not None and zestaw.exists() else None,
        swiadome_zmiany=swiadome)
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

    zapisano_odrzucone = zapisz_odrzucone(odrzucone, zatwierdzajacy, a.bieg, zestaw)

    # Zapis do źródła prawdy i baza z nowego stanu (część 4). Odrzucone podmiany
    # wyłączone z zestawu (pkt 3.6); bez zestawu przy dostępnym module — odmowa.
    baza_nowa, rewizja_zp, notatka_zp, odmowa = zbuduj_ze_zrodla_prawdy(
        kandydat, zestaw, odrzucone, zatwierdzajacy, a.powod)
    if odmowa:
        print(f"zatwierdzenie odmówione — {notatka_zp}", file=sys.stderr)
        dopisz_dziennik({"bieg": manifest.get("bieg"), "wydanie": kandydat.name,
                         "czas": teraz(), "decyzja": "zatwierdzenie odmówione",
                         "zrodlo_prawdy": notatka_zp})
        return 2

    if baza_nowa is not None:
        # Baza ze źródła prawdy dostaje ten sam stempel co kandydat (pkt 17) i idzie
        # przez bramkę przed podmianą (pkt 84) — bramka biegła dotąd na kandydacie.
        stan_na = manifest.get("stan_na") or ""
        user_version = wydania.wersja_danych(ust.baza_wydania(kandydat))
        if stan_na:
            wydania.ostempluj_wersja(baza_nowa, user_version, stan_na)
        wynik_json_zp = kandydat / ust.PODKAT_DZIENNIK / "bramka-zrodlo-prawdy.json"
        werdykt_zp, wynik_zp = bramka.uruchom(
            baza_nowa, odniesienie, tryb="wydanie", wynik=wynik_json_zp,
            zmiana_skladu=zmiana_skladu, powod_skladu=powod_skladu,
            swiadome_zmiany=swiadome)
        if werdykt_zp == "czerwony":
            print(f"bramka bazy ze źródła prawdy: czerwony — {'; '.join(wynik_zp.get('zarzuty', []))}",
                  file=sys.stderr)
            dopisz_dziennik({"bieg": manifest.get("bieg"), "wydanie": kandydat.name,
                             "czas": teraz(), "decyzja": "zatwierdzenie odrzucone — bramka bazy źródła",
                             "zarzuty": wynik_zp.get("zarzuty", [])})
            return 2
        # Wydanie produkcyjne budujemy z MIGAWKI KANDYDATA (zarzut 4): kod, kod usług
        # i podgląd biorą się z kandydata, a rewizja kodu — z jego manifestu, nie
        # z bieżącego stanu w chwili zatwierdzenia. Werdykt jeszcze NIE „zielony”:
        # nadamy go dopiero po udanej podmianie (zarzut 2). Znacznik ``zatwierdzone``
        # autoryzuje samą podmianę (pkt 83).
        wydanie = wydania.zbuduj_wydanie(
            baza_nowa, werdykt="zatwierdzany", bieg=manifest.get("bieg"),
            kod_zrodlo=kandydat / ust.PODKAT_KOD,
            uslugi_zrodlo=None,  # kod usług jest już w migawce kod/ kandydata
            podglad_zrodlo=(kandydat / ust.PODKAT_PODGLAD
                            if (kandydat / ust.PODKAT_PODGLAD).is_dir() else None),
            rewizja_zrodla_prawdy=rewizja_zp,
            rewizja_kodu_jawna=manifest.get("rewizja_kodu"),
            rewizja_brudna_jawna=bool(manifest.get("rewizja_brudna")),
            zatwierdzajacy=zatwierdzajacy, powod=a.powod,
            dodatki_manifestu={"z_kandydata": kandydat.name, "notatka_zrodla": notatka_zp,
                               "stan_na": stan_na, "zatwierdzone": True,
                               "zmiana_skladu": zgoda_skladu})
    else:
        # Droga zastępcza bez modułu części 4 i bez odrzuconych: promujemy ten sam
        # kandydat. AUTORYZUJEMY podmianę znacznikiem ``zatwierdzone`` (baza bez zmian,
        # stempel już na niej jest), ale NIE nadajemy jeszcze „zielonego” — nada go
        # dopiero udana podmiana (zarzut 2a).
        manifest.update({"zatwierdzone": True, "zatwierdzajacy": zatwierdzajacy,
                         "powod": a.powod, "zatwierdzono": teraz(),
                         "notatka_zrodla": notatka_zp})
        wydania.zapisz_manifest(kandydat, manifest)
        wydanie = kandydat

    # Numer zapamiętany PRZED podmianą: udana podmiana przenosi katalog wydania pod
    # nazwę ``produkcja``, więc ścieżka w ``wydanie`` przestaje istnieć i wszystko,
    # co dzieje się potem, musi szukać wydania po numerze (``znajdz_wydanie``).
    numer_wydania = wydania.nazwa_wydania(wydanie)
    nazwa_kandydata = wydania.nazwa_wydania(kandydat)
    try:
        stan = przelaczanie.podmien_produkcje(
            wydanie, zatwierdzajacy=zatwierdzajacy, powod=a.powod, restartuj=not a.bez_restartu)
    except (PermissionError, RuntimeError) as blad:
        print(str(blad), file=sys.stderr)
        return 2
    wydanie = wydania.znajdz_wydanie(numer_wydania) or wydanie
    kandydat = wydania.znajdz_wydanie(nazwa_kandydata) or kandydat

    # Werdykt „zielony” DOPIERO po udanej podmianie (zarzut 2): teraz wydanie
    # naprawdę weszło na produkcję. Przy niepowodzeniu zostaje „zatwierdzany”
    # (nie liczy się jako sprawne, nie jest celem cofnięcia), a Operator może ponowić.
    znacznik = None
    if stan.get("udane"):
        m = wydania.czytaj_manifest(wydanie)
        m["werdykt"] = "zielony"
        m["zatwierdzono"] = teraz()
        wydania.zapisz_manifest(wydanie, m)
        if not a.bez_znacznika:
            # Znacznik na rewizji kodu z manifestu wydania, nie na bieżącym HEAD (pkt 76).
            znacznik = wydania.znacznik_wydania(numer_wydania, rewizja=m.get("rewizja_kodu"))
            if znacznik:
                m["znacznik"] = znacznik
                wydania.zapisz_manifest(wydanie, m)
    if stan.get("udane"):
        # Kandydat przestał czekać: jeżeli zbudowano nowe wydanie ze źródła prawdy,
        # zostaje w przedsionku ze statusem „zatwierdzony”; jeżeli na produkcję
        # pojechał on sam, jego katalog już się stamtąd wyprowadził (pkt 84).
        _zdejmij_z_przedsionka(kandydat, wydanie)
        wydania.sprzataj_przedsionek()
        wydania.sprzataj_robocze()

    wpis = {"bieg": manifest.get("bieg"), "wydanie": numer_wydania, "czas": teraz(),
            "werdykt": "zielony" if stan.get("udane") else "zatwierdzany (podmiana nieudana)",
            "zatwierdzajacy": zatwierdzajacy, "powod": a.powod,
            "zrodlo_prawdy": notatka_zp, "rewizja_zrodla_prawdy": rewizja_zp,
            "odrzuconych_podmian": zapisano_odrzucone, "znacznik": znacznik,
            "decyzja": stan.get("decyzja"), "podmiana": stan}
    dopisz_dziennik(wpis)
    print(json.dumps({"wydanie": numer_wydania, "udane": stan.get("udane"),
                      "decyzja": stan.get("decyzja"), "znacznik": znacznik,
                      "zrodlo_prawdy": notatka_zp}, ensure_ascii=False))
    return 0 if stan.get("udane") else 2


if __name__ == "__main__":
    sys.exit(main())
