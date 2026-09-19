"""Model wydań wzorem Vercela — nienaruszalne wydania i wskaźniki.

Wydanie (``wydania/<data>-<nr>/``) to jedna jednostka: ``kod/`` usługi,
``baza/instytucje.db``, ``podglad/``, ``MANIFEST.json`` i ``dziennik/``. Po
zbudowaniu nikt go nie zmienia — baza dostaje atrybut tylko-do-odczytu.
``przedsionek`` i ``produkcja`` to dowiązania na katalog wydania; zatwierdzenie
i cofnięcie przestawiają dowiązanie, nic nie kopiując (plan pkt 21, 30, 31, 104).

Kopią bezpieczeństwa jest poprzednie wydanie — nie ma osobnego kopiowania bazy
przed podmianą (pkt 32 odpada). Trzy ostatnie sprawne wydania trzymają swoją
ciężką bazę gotową do przełączenia; ze starszych i z odrzuconych zostają na
zawsze ``MANIFEST.json`` i ``dziennik/`` (pkt 33, 99).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import stat
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ustawienia as ust  # noqa: E402

# Ile wydań trzyma swoją ciężką bazę gotową do natychmiastowego przełączenia.
# Reszta jest odtwarzalna z rewizji kodu i źródła prawdy (pkt 99, 104).
ZACHOWANYCH_BAZ = 3

# Tabele, których liczebność wchodzi do manifestu — obie warstwy bazy, żeby
# manifest mówił o całości, nie o jednej połowie.
MIARY = ("karty", "osoby", "komorki", "wlasciwosc", "katalog",
         "jednostki", "urzedy", "osoby_funkcyjne", "wydzialy",
         "wlasciwosc_miejscowa", "komornicy_dodatkowe")

# Czego nie kopiujemy do migawki kodu wydania — śmieci narzędzi i testy.
POMIJANE_W_KODZIE = shutil.ignore_patterns(
    "__pycache__", "*.pyc", ".pytest_cache", ".ruff_cache", "testy")


def teraz() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def dzis() -> str:
    return time.strftime("%Y-%m-%d")


def odcisk_pliku(sciezka: Path) -> str:
    """SHA-256 pliku, czytany strumieniem — baza waży ponad sto megabajtów."""
    h = hashlib.sha256()
    with sciezka.open("rb") as plik:
        for kawalek in iter(lambda: plik.read(1 << 20), b""):
            h.update(kawalek)
    return h.hexdigest()


def _polaczenie_ro(baza: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{baza}?mode=ro", uri=True)


def liczby_tabel(baza: Path, tabele=MIARY) -> dict[str, int]:
    pol = _polaczenie_ro(baza)
    wynik = {}
    for t in tabele:
        try:
            wynik[t] = int(pol.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0])
        except sqlite3.Error:
            wynik[t] = -1
    pol.close()
    return wynik


def integralnosc(baza: Path) -> str:
    pol = _polaczenie_ro(baza)
    try:
        return pol.execute("pragma integrity_check").fetchone()[0]
    finally:
        pol.close()


def wersja_danych(baza: Path) -> int:
    pol = _polaczenie_ro(baza)
    try:
        return int(pol.execute("pragma user_version").fetchone()[0])
    finally:
        pol.close()


def wersja_schematu(baza: Path) -> str | None:
    """Wersja schematu z tabeli ``metryka`` (klucz wpisywany przez część 4, pkt 36).

    Dopóki część 4 nie doda klucza ``wersja_schematu``, sięgamy po ``indeks_wersja``
    jako miarę zastępczą — dowolny stały odcisk stanu bazy, z którym kod się zgadza.
    """
    pol = _polaczenie_ro(baza)
    try:
        for klucz in ("wersja_schematu", "indeks_wersja"):
            try:
                wiersz = pol.execute(
                    "SELECT wartosc FROM metryka WHERE klucz = ?", (klucz,)).fetchone()
            except sqlite3.Error:
                return None
            if wiersz:
                return str(wiersz[0])
        return None
    finally:
        pol.close()


def rewizja_kodu(korzen: Path | None = None) -> str | None:
    """Rewizja repozytorium kodu (HEAD). Poza repozytorium — ``None``."""
    korzen = korzen or ust.KORZEN
    wynik = subprocess.run(["git", "-C", str(korzen), "rev-parse", "HEAD"],
                           capture_output=True, text=True, check=False)
    return wynik.stdout.strip() if wynik.returncode == 0 else None


def numer_wydania(data: str, korzen_wydan: Path | None = None) -> str:
    """Kolejny numer w obrębie dnia — ``01``, ``02``, … (pkt 104: ``<data>-<nr>``)."""
    korzen_wydan = korzen_wydan or ust.WYDANIA
    najwyzszy = 0
    if korzen_wydan.is_dir():
        for k in korzen_wydan.iterdir():
            if k.is_dir() and k.name.startswith(data + "-"):
                ogon = k.name[len(data) + 1:]
                if ogon.isdigit():
                    najwyzszy = max(najwyzszy, int(ogon))
    return f"{najwyzszy + 1:02d}"


def _tylko_do_odczytu(sciezka: Path) -> None:
    biezace = sciezka.stat().st_mode
    sciezka.chmod(biezace & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))


def _zwolnij_zapis(sciezka: Path) -> None:
    sciezka.chmod(sciezka.stat().st_mode | stat.S_IWUSR)


def skopiuj_baze_czysto(zrodlo: Path, cel: Path) -> None:
    """Zdejmuje bazę przez ``VACUUM INTO`` — bez plików pobocznych WAL i bez luk.

    Zastępuje ``cp`` żywej bazy z audytu (pkt 32): ``VACUUM INTO`` czyta bazę
    spójnie i pisze pojedynczy, zwarty plik, nawet gdy oryginał jest w trybie WAL.
    """
    cel.parent.mkdir(parents=True, exist_ok=True)
    if cel.exists():
        _zwolnij_zapis(cel)
        cel.unlink()
    pol = _polaczenie_ro(zrodlo)
    try:
        pol.execute("VACUUM INTO ?", (str(cel),))
    finally:
        pol.close()


def zbuduj_wydanie(baza_zrodlowa: Path, *, werdykt: str,
                   kod_zrodlo: Path | None = None,
                   podglad_zrodlo: Path | None = None,
                   bieg: str | None = None,
                   rewizja_zrodla_prawdy: str | None = None,
                   zatwierdzajacy: str | None = None,
                   powod: str | None = None,
                   wpisy_dziennika: dict[str, Path] | None = None,
                   dodatki_manifestu: dict | None = None,
                   data: str | None = None,
                   korzen_wydan: Path | None = None) -> Path:
    """Składa nienaruszalne wydanie z bazy, migawki kodu i podglądu; zwraca katalog.

    Baza trafia przez ``VACUUM INTO`` i dostaje atrybut tylko-do-odczytu. Manifest
    niesie rewizję kodu i źródła prawdy oraz sumy — dowód, czym jest to wydanie.
    """
    korzen_wydan = korzen_wydan or ust.WYDANIA
    data = data or dzis()
    nr = numer_wydania(data, korzen_wydan)
    wydanie = korzen_wydan / f"{data}-{nr}"
    (wydanie / ust.PODKAT_BAZY).mkdir(parents=True, exist_ok=True)
    (wydanie / ust.PODKAT_DZIENNIK).mkdir(parents=True, exist_ok=True)

    # Baza — czysta kopia, potem zamknięta na zapis.
    baza_cel = ust.baza_wydania(wydanie)
    skopiuj_baze_czysto(baza_zrodlowa, baza_cel)

    # Migawka kodu — usługa wydania biegnie z niej, nie z bieżącego `kod/` (pkt 21).
    kod_zrodlo = kod_zrodlo if kod_zrodlo is not None else (ust.KORZEN / "kod")
    if kod_zrodlo and Path(kod_zrodlo).is_dir():
        shutil.copytree(kod_zrodlo, wydanie / ust.PODKAT_KOD, ignore=POMIJANE_W_KODZIE)

    # Podgląd — jeżeli warstwa robocza zdążyła go złożyć.
    if podglad_zrodlo and Path(podglad_zrodlo).is_dir():
        shutil.copytree(podglad_zrodlo, wydanie / ust.PODKAT_PODGLAD, dirs_exist_ok=True)

    for nazwa, plik in (wpisy_dziennika or {}).items():
        if plik and Path(plik).exists():
            shutil.copy2(plik, wydanie / ust.PODKAT_DZIENNIK / nazwa)

    manifest = {
        "numer": f"{data}-{nr}",
        "data": data,
        "utworzono": teraz(),
        "bieg": bieg,
        "werdykt": werdykt,
        "rewizja_kodu": rewizja_kodu(),
        "rewizja_zrodla_prawdy": rewizja_zrodla_prawdy,
        "wersja_schematu": wersja_schematu(baza_cel),
        "user_version": wersja_danych(baza_cel),
        "baza": {
            "plik": f"{ust.PODKAT_BAZY}/{ust.NAZWA_BAZY}",
            "bajtow": baza_cel.stat().st_size,
            "sha256": odcisk_pliku(baza_cel),
            "integrity_check": integralnosc(baza_cel),
            "liczby": liczby_tabel(baza_cel),
        },
        "zatwierdzajacy": zatwierdzajacy,
        "powod": powod,
    }
    if dodatki_manifestu:
        manifest.update(dodatki_manifestu)
    zapisz_manifest(wydanie, manifest)
    _tylko_do_odczytu(baza_cel)
    return wydanie


def zapisz_manifest(wydanie: Path, dane: dict) -> None:
    plik = ust.manifest_wydania(wydanie)
    if plik.exists():
        _zwolnij_zapis(plik)
    plik.write_text(json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def czytaj_manifest(wydanie: Path) -> dict:
    plik = ust.manifest_wydania(wydanie)
    if not plik.exists():
        return {}
    try:
        return json.loads(plik.read_text(encoding="utf-8"))
    except ValueError:
        return {}


def dopisz_dziennik_wydania(wydanie: Path, wpis: dict) -> None:
    """Dziennik wydania (``dziennik/dziennik.jsonl``) — ślad przełączeń i cofnięć."""
    kat = ust.dziennik_wydania(wydanie)
    kat.mkdir(parents=True, exist_ok=True)
    with (kat / "dziennik.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(wpis, ensure_ascii=False) + "\n")


def przestaw_wskaznik(wskaznik: Path, cel: Path) -> None:
    """Atomowo przestawia dowiązanie na katalog wydania — bez kopiowania.

    Cel zapisujemy względem katalogu wskaźnika, żeby przeniesienie projektu nie
    rozspoiło dowiązań. Podmiana idzie przez plik tymczasowy i ``os.replace`` —
    w żadnej chwili wskaźnik nie znika.
    """
    cel = cel.resolve()
    wzgledny = os.path.relpath(cel, wskaznik.parent)
    tymczasowy = wskaznik.with_name(wskaznik.name + ".nowy")
    if tymczasowy.is_symlink() or tymczasowy.exists():
        tymczasowy.unlink()
    tymczasowy.symlink_to(wzgledny)
    os.replace(tymczasowy, wskaznik)


def wskazywane(wskaznik: Path) -> Path | None:
    """Katalog wydania, na który patrzy wskaźnik — albo ``None``."""
    if not wskaznik.exists():
        return None
    return wskaznik.resolve()


def lista_wydan(korzen_wydan: Path | None = None) -> list[Path]:
    """Wydania od najnowszego. Porządek po nazwie ``<data>-<nr>`` jest czasowy."""
    korzen_wydan = korzen_wydan or ust.WYDANIA
    if not korzen_wydan.is_dir():
        return []
    return sorted((k for k in korzen_wydan.iterdir()
                   if k.is_dir() and ust.manifest_wydania(k).exists()),
                  key=lambda k: k.name, reverse=True)


def wydania_sprawne(korzen_wydan: Path | None = None) -> list[Path]:
    """Wydania, które weszły na produkcję (werdykt zielony) — od najnowszego."""
    return [w for w in lista_wydan(korzen_wydan)
            if czytaj_manifest(w).get("werdykt") == "zielony"]


def poprzednie_sprawne(biezace: Path | None, korzen_wydan: Path | None = None) -> Path | None:
    """Ostatnie sprawne wydanie inne niż bieżące — cel cofnięcia (pkt 30).

    Lista sprawnych jest malejąca w czasie, więc pierwsze wydanie różne od
    bieżącego jest najnowszym, na które wolno się cofnąć. Cofnięcie wymaga bazy
    gotowej na miejscu — wydania z bazą zdjętą przy sprzątaniu są pomijane.
    """
    biezace_r = biezace.resolve() if biezace else None
    for w in wydania_sprawne(korzen_wydan):
        if w.resolve() == biezace_r:
            continue
        if ust.baza_wydania(w).exists():
            return w
    return None


def sprzataj_ciezkie_bazy(zachowanych: int = ZACHOWANYCH_BAZ,
                          korzen_wydan: Path | None = None) -> list[str]:
    """Zdejmuje ciężką bazę ze starszych wydań, zostawiając manifest i dziennik.

    Trzymamy bazę trzech ostatnich sprawnych wydań (gotowe do przełączenia).
    Wydania spoza tej trójki — starsze i odrzucone — tracą sam plik bazy; ich
    manifest i dziennik zostają na zawsze (pkt 33, 99, 104). Bazy chronione przed
    zdjęciem to te, na które patrzą wskaźniki.
    """
    sprawne = wydania_sprawne(korzen_wydan)
    chronione = {w.resolve() for w in sprawne[:zachowanych]}
    for wskaznik in (ust.PRODUKCJA, ust.PRZEDSIONEK):
        wsk = wskazywane(wskaznik)
        if wsk:
            chronione.add(wsk.resolve())
    zdjete = []
    for w in lista_wydan(korzen_wydan):
        if w.resolve() in chronione:
            continue
        baza = ust.baza_wydania(w)
        if baza.exists():
            _zwolnij_zapis(baza)
            baza.unlink()
            zdjete.append(w.name)
    return zdjete


def znacznik_wydania(numer: str, korzen: Path | None = None) -> str | None:
    """Znacznik gita wskazujący rewizję kodu wydania (pkt 76).

    Nazwa ``wydanie-<data>-<nr>``. Tworzony tylko w repozytorium i tylko gdy go
    jeszcze nie ma — nie na ``main`` (pracujemy na własnej gałęzi) i bez wypchnięcia.
    Poza repozytorium zwraca ``None``.
    """
    korzen = korzen or ust.KORZEN
    if rewizja_kodu(korzen) is None:
        return None
    nazwa = f"wydanie-{numer}"
    istnieje = subprocess.run(
        ["git", "-C", str(korzen), "rev-parse", "--verify", "--quiet", nazwa],
        capture_output=True, check=False)
    if istnieje.returncode == 0:
        return nazwa
    utworz = subprocess.run(
        ["git", "-C", str(korzen), "tag", "-a", nazwa, "-m", f"Wydanie {numer}"],
        capture_output=True, text=True, check=False)
    return nazwa if utworz.returncode == 0 else None
