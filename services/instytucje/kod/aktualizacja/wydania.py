"""Model wydań wzorem Vercela — nienaruszalne wydanie wędrujące przez trzy katalogi.

Wydanie to jedna jednostka: ``kod/`` usługi, ``baza/instytucje.db``, ``podglad/``,
``MANIFEST.json`` i ``dziennik/`` (pkt 21). Po zbudowaniu nikt go nie zmienia —
baza dostaje atrybut tylko-do-odczytu. Wydanie **przeprowadza się** między
katalogami; nigdy się go nie kopiuje i nigdy nie leży w dwóch miejscach naraz::

    przedsionek/<data>-<nr>/   →   produkcja/   →   wydania/<data>-<nr>/
    (weryfikacja, tu składa         (baza              (zastąpione — trzy ostatnie
     bieg aktualizacji)              serwowana)         jako droga cofnięcia)

Bieg aktualizacji buduje **wyłącznie** w przedsionku i do ``wydania/`` nie zagląda.
Do ``wydania/`` trafia się jedną drogą: będąc zastąpionym na produkcji. Podmiana
to dwa przeniesienia katalogu (``os.rename``, jeden system plików) wykonywane przy
zatrzymanych usługach — dotychczasowa produkcja idzie do ``wydania/``, kandydat
z przedsionka wjeżdża pod nazwę ``produkcja``.

Kopią bezpieczeństwa jest wydanie zastąpione — nie ma osobnego kopiowania bazy
przed podmianą (pkt 32 odpada). Trzy ostatnie zastąpione wydania trzymają swoją
ciężką bazę gotową do cofnięcia; ze starszych i z odrzuconych kandydatów zostają
na zawsze ``MANIFEST.json`` i ``dziennik/`` (pkt 33, 99).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import stat
import subprocess
import time
from pathlib import Path

from kod import ustawienia as ust

# Ile zastąpionych wydań trzyma w ``wydania/`` swoją ciężką bazę gotową do
# cofnięcia. Reszta jest odtwarzalna z rewizji kodu i źródła prawdy (pkt 99, 104).
ZACHOWANYCH_BAZ = ust.ZACHOWANYCH_ZASTAPIONYCH

# Wartownik „argument nie podany”. Odróżnia „weź źródło domyślne” od jawnego
# ``None``, które wyłącza migawkę usług albo podglądu (piaskownica testu). Wołający
# spoza modułu podaje go wprost, gdy przekazuje ścieżkę warunkowo — inaczej musiałby
# wybierać między ``None`` (czyli „bez podglądu”) a rozwijaniem słownika argumentów.
DOMYSLNE = object()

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
    """Wersja schematu z tabeli ``metryka`` (pkt 36).

    Część 4 wpisuje ją pod kluczem ``schemat_wersja`` (budowa ze źródła prawdy
    i import). Baza starsza, bez tego klucza, ma zastępczo ``indeks_wersja`` —
    stały odcisk stanu bazy, z którym kod się zgadza.
    """
    pol = _polaczenie_ro(baza)
    try:
        for klucz in ("schemat_wersja", "indeks_wersja"):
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


# Liczby budowy ze źródła prawdy zapisane przez część 4 w `metryka` (pkt 18, 22, 36, 96).
KLUCZE_BUDOWY = ("schemat_wersja", "rewizja_zrodla", "dublety_scalone", "przedrostki_podpowiedzi")


def liczby_budowy(baza: Path) -> dict:
    """Liczby budowy bazy do manifestu wydania; bazy bez nich (starszy tor) dają pusty słownik."""
    pol = _polaczenie_ro(baza)
    try:
        wiersze = dict(pol.execute(
            "SELECT klucz, wartosc FROM metryka WHERE klucz IN (%s)"
            % ",".join("?" * len(KLUCZE_BUDOWY)), KLUCZE_BUDOWY).fetchall())
    except sqlite3.Error:
        return {}
    finally:
        pol.close()
    if "dublety_scalone" in wiersze:
        try:
            wiersze["dublety_scalone"] = json.loads(wiersze["dublety_scalone"])
        except ValueError:
            pass
    return wiersze


def rewizja_kodu(korzen: Path | None = None) -> str | None:
    """Rewizja repozytorium kodu (HEAD). Poza repozytorium — ``None``."""
    korzen = korzen or ust.KORZEN
    wynik = subprocess.run(["git", "-C", str(korzen), "rev-parse", "HEAD"],
                           capture_output=True, text=True, check=False)
    return wynik.stdout.strip() if wynik.returncode == 0 else None


def drzewo_brudne(korzen: Path | None = None) -> bool:
    """Czy w drzewie kodu są zmiany niezatwierdzone — migawka nie odwzoruje HEAD.

    Migawka ``kod/`` pochodzi z drzewa roboczego, nie z rewizji. Jeżeli drzewo
    ma zmiany niezatwierdzone, ``rewizja_kodu`` (HEAD) nie opisuje wiernie tego,
    co trafiło do wydania — manifest odnotowuje to znacznikiem ``rewizja_brudna``
    (pkt 31, 76). Znacznik gita i tak powstaje na rewizji z manifestu (HEAD), a
    ``rewizja_brudna`` w manifeście jest ostrzeżeniem, że wydanie mogło nieść
    zmiany spoza tej rewizji.
    """
    korzen = korzen or ust.KORZEN
    wynik = subprocess.run(["git", "-C", str(korzen), "status", "--porcelain"],
                           capture_output=True, text=True, check=False)
    if wynik.returncode != 0:
        return False
    return bool(wynik.stdout.strip())


def rewizja_danych(katalog: Path | None = None) -> str | None:
    """Rewizja repozytorium danych (HEAD ``KATALOG_DANYCH``), pkt 4.1. Poza repo — ``None``.

    Zwraca rewizję **tylko** wtedy, gdy ``KATALOG_DANYCH`` jest korzeniem własnego
    repozytorium git (pkt 2.3, 4.1: dane i kod osobno). Dopóki podziału kod/dane
    nie ma, ``dane/`` bywa zwykłym podkatalogiem repozytorium kodu — wtedy
    ``git rev-parse HEAD`` zwróciłby HEAD **kodu** i wpisał go do manifestu jako
    rewizję danych, co jest fałszem. W takim wypadku zwracamy ``None``: manifest
    zaznaczy brak rewizji danych, zamiast podać cudzą.
    """
    katalog = Path(katalog or ust.KATALOG_DANYCH)
    if not katalog.is_dir():
        return None
    korzen = subprocess.run(["git", "-C", str(katalog), "rev-parse", "--show-toplevel"],
                            capture_output=True, text=True, check=False)
    if korzen.returncode != 0:
        return None
    if Path(korzen.stdout.strip()).resolve() != katalog.resolve():
        # ``dane/`` jest podkatalogiem cudzego repozytorium (np. kodu) — nie jego korzeniem.
        return None
    wynik = subprocess.run(["git", "-C", str(katalog), "rev-parse", "HEAD"],
                           capture_output=True, text=True, check=False)
    return wynik.stdout.strip() if wynik.returncode == 0 else None


def numer_wydania(data: str, korzen_wydan: Path | None = None) -> str:
    """Kolejny numer w obrębie dnia — ``01``, ``02``, … (pkt 104: ``<data>-<nr>``).

    Numer musi być jedyny w całym cyklu życia, nie w jednym katalogu: wydanie
    zbudowane dziś w przedsionku jutro wjedzie na produkcję, a pojutrze zostanie
    wypchnięte do ``wydania/`` pod tą samą nazwą. Dlatego liczymy po wszystkich
    trzech przystankach — inaczej wypchnięcie nadpisałoby cudzy katalog.
    """
    najwyzszy = 0
    korzenie = [korzen_wydan] if korzen_wydan else [ust.PRZEDSIONEK, ust.WYDANIA]
    for korzen in korzenie:
        if korzen and korzen.is_dir():
            for k in korzen.iterdir():
                if k.is_dir() and k.name.startswith(data + "-"):
                    ogon = k.name[len(data) + 1:]
                    if ogon.isdigit():
                        najwyzszy = max(najwyzszy, int(ogon))
    nazwa_prod = czytaj_manifest(ust.PRODUKCJA).get("numer", "")
    if nazwa_prod.startswith(data + "-"):
        ogon = nazwa_prod[len(data) + 1:]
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
                   uslugi_zrodlo: Path | None | object = DOMYSLNE,
                   podglad_zrodlo: Path | None | object = DOMYSLNE,
                   bieg: str | None = None,
                   rewizja_zrodla_prawdy: str | None = None,
                   rewizja_kodu_jawna: str | None | object = DOMYSLNE,
                   rewizja_brudna_jawna: bool | object = DOMYSLNE,
                   zatwierdzajacy: str | None = None,
                   powod: str | None = None,
                   wpisy_dziennika: dict[str, Path] | None = None,
                   dodatki_manifestu: dict | None = None,
                   data: str | None = None,
                   korzen_wydan: Path | None = None) -> Path:
    """Składa nienaruszalne wydanie z bazy, migawki kodu, kodu usług i podglądu.

    Wydanie to „kod + baza + podgląd” (pkt 21): oprócz drzewa ``kod/`` migawka
    obejmuje **kod usług** w ``kod/usluga`` (``ust.KOD_USLUGA`` — z repozytorium
    kodu, poza katalogiem ``produkcja``), więc usługę wydania da się uruchomić
    z jego własnej migawki. **Bez kodu usług wydanie się nie buduje** (odmowa),
    żeby nie powstało wydanie, którego usług nie ma z czego podnieść (pkt 21) —
    chyba że wołający jawnie poda ``uslugi_zrodlo=None`` (piaskownica testu albo
    kod usług już w ``kod_zrodlo``). Baza trafia przez ``VACUUM INTO`` i dostaje
    atrybut tylko-do-odczytu. Manifest niesie rewizję kodu i źródła prawdy,
    znacznik brudnego drzewa oraz sumy — dowód, czym jest to wydanie (pkt 31).

    ``rewizja_kodu_jawna`` i ``rewizja_brudna_jawna`` pozwalają wpisać rewizję
    z migawki kandydata, a nie z bieżącego HEAD: zatwierdzenie buduje wydanie
    produkcyjne z kodu kandydata, więc i rewizja ma pochodzić z jego manifestu,
    nie z chwili zatwierdzenia (pkt 84).
    """
    # Domyślne miejsce budowy to PRZEDSIONEK — wydanie rodzi się jako kandydat
    # w weryfikacji. Do ``wydania/`` nie buduje nikt: tam się wyłącznie wypycha
    # to, co zeszło z produkcji.
    korzen_wydan = korzen_wydan or ust.PRZEDSIONEK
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

    # Kod usług do migawki — bez niego usług nie da się podnieść z wydania (pkt 21).
    # Domyślnie ``ust.KOD_USLUGA`` (repozytorium kodu, poza katalogiem produkcji);
    # ``None`` wyłącza (piaskownica testu albo kod usług już wewnątrz ``kod_zrodlo``).
    if uslugi_zrodlo is DOMYSLNE:
        uslugi_zrodlo = ust.KOD_USLUGA
    if isinstance(uslugi_zrodlo, (str, Path)) and Path(uslugi_zrodlo).is_dir():
        shutil.copytree(uslugi_zrodlo, wydanie / ust.PODKAT_KOD / "usluga",
                        ignore=POMIJANE_W_KODZIE, dirs_exist_ok=True)

    # Odmowa budowy bez kodu usług (pkt 21): wydanie ma być samowystarczalne.
    # Sprawdzamy, czy w migawce znalazł się kod usług (którakolwiek z tras API).
    # ``uslugi_zrodlo is None`` znaczy „wołający świadomie nie dokłada usług”
    # (piaskownica) — wtedy nie odmawiamy, ale nie udajemy, że kod usług tam jest.
    if uslugi_zrodlo is not None:
        migawka_uslug = wydanie / ust.PODKAT_KOD / "usluga"
        ma_api = any((migawka_uslug / n).exists()
                     for n in ("api_szukaj.py", "api_instytucje.py"))
        if not ma_api:
            shutil.rmtree(wydanie, ignore_errors=True)
            raise RuntimeError(
                "odmowa budowy wydania — brak kodu usług (api_szukaj.py/api_instytucje.py) "
                f"w migawce; źródło kodu usług: {uslugi_zrodlo}. Kod usług musi być w "
                "repozytorium kodu (kod/usluga), poza katalogiem produkcji (pkt 21, 104)")

    # Podgląd — domyślnie `kod/podglad/statyczne`; ``None`` wyłącza.
    if podglad_zrodlo is DOMYSLNE:
        podglad_zrodlo = ust.KORZEN / "kod" / "podglad" / "statyczne"
    if isinstance(podglad_zrodlo, (str, Path)) and Path(podglad_zrodlo).is_dir():
        shutil.copytree(podglad_zrodlo, wydanie / ust.PODKAT_PODGLAD, dirs_exist_ok=True)

    for nazwa, plik in (wpisy_dziennika or {}).items():
        if plik and Path(plik).exists():
            shutil.copy2(plik, wydanie / ust.PODKAT_DZIENNIK / nazwa)

    rew_kodu = rewizja_kodu() if rewizja_kodu_jawna is DOMYSLNE else rewizja_kodu_jawna
    brudne = drzewo_brudne() if rewizja_brudna_jawna is DOMYSLNE else bool(rewizja_brudna_jawna)
    manifest = {
        "numer": f"{data}-{nr}",
        "data": data,
        "utworzono": teraz(),
        "bieg": bieg,
        "werdykt": werdykt,
        "rewizja_kodu": rew_kodu,
        "rewizja_brudna": brudne,
        "rewizja_zrodla_prawdy": rewizja_zrodla_prawdy if rewizja_zrodla_prawdy is not None
        else rewizja_danych(),
        "wersja_schematu": wersja_schematu(baza_cel),
        "user_version": wersja_danych(baza_cel),
        "budowa": liczby_budowy(baza_cel),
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


def nazwa_wydania(wydanie: Path) -> str:
    """Numer wydania (``<data>-<nr>``), nie nazwa katalogu, w którym akurat leży.

    Wydanie na produkcji leży pod nazwą ``produkcja`` — do dzienników, manifestów
    i komunikatów ma iść jego własny numer, inaczej historia mówiłaby „produkcja
    zastąpiła produkcję”.
    """
    return czytaj_manifest(wydanie).get("numer") or wydanie.name


def wydanie_produkcyjne() -> Path | None:
    """Wydanie serwowane dziś — katalog ``produkcja/``, o ile jest wydaniem.

    ``None`` znaczy: produkcji jeszcze nie ma albo pod tą nazwą leży stan maszyny
    sprzed układu wydań (``biezaca/``, ``usluga/``), nie wydanie.
    """
    if ust.uklad_zmigrowany() and ust.manifest_wydania(ust.PRODUKCJA).exists():
        return ust.PRODUKCJA
    return None


def kandydaci_przedsionka(przedsionek: Path | None = None) -> list[Path]:
    """Kandydaci czekający w przedsionku — od najnowszego."""
    przedsionek = przedsionek or ust.PRZEDSIONEK
    if not przedsionek.is_dir() or przedsionek.is_symlink():
        return []
    return sorted((k for k in przedsionek.iterdir()
                   if k.is_dir() and ust.manifest_wydania(k).exists()),
                  key=lambda k: k.name, reverse=True)


def kandydat_przedsionka(przedsionek: Path | None = None) -> Path | None:
    """Najnowszy kandydat czekający na wejście — cel zatwierdzenia (pkt 83, 84).

    Liczą się wyłącznie kandydaci w drodze na produkcję: pomarańczowy (czeka na
    człowieka) i zatwierdzany (człowiek już podpisał, podmiana w toku). Odrzucony,
    zastąpiony i nieudany zostają w przedsionku jako ślad, ale nie są celem.
    """
    for k in kandydaci_przedsionka(przedsionek):
        if czytaj_manifest(k).get("werdykt") in ("pomaranczowy", "zatwierdzany"):
            return k
    return None


def lista_wydan(korzen_wydan: Path | None = None) -> list[Path]:
    """Wydania zastąpione — od tego, które **ostatnio zeszło z produkcji**.

    Porządek idzie po **kolejności zejścia** (``kolejnosc_zejscia`` — licznik nadawany
    przy wypchnięciu), nie po numerze wydania: po cofnięciu na produkcji stoi wydanie
    o starszym numerze, więc przy następnej podmianie schodzi ono do wydań jako
    najnowsze zastąpione. Gdyby liczył numer, sprzątanie zdjęłoby mu bazę zaraz po
    wypchnięciu i najbliższe cofnięcie nie miałoby na co wrócić. Licznik, a nie
    znacznik czasu: dwie podmiany w tej samej sekundzie muszą dać się rozróżnić.
    Nazwa rozstrzyga remis i wpisy sprzed wprowadzenia licznika.
    """
    korzen_wydan = korzen_wydan or ust.WYDANIA
    if not korzen_wydan.is_dir():
        return []
    return sorted((k for k in korzen_wydan.iterdir()
                   if k.is_dir() and ust.manifest_wydania(k).exists()),
                  key=lambda k: (czytaj_manifest(k).get("kolejnosc_zejscia") or 0, k.name),
                  reverse=True)


def _nastepna_kolejnosc_zejscia(korzen_wydan: Path | None = None) -> int:
    """Kolejny numer zejścia z produkcji — rośnie zawsze, niezależnie od zegara."""
    korzen_wydan = korzen_wydan or ust.WYDANIA
    if not korzen_wydan.is_dir():
        return 1
    najwyzszy = 0
    for k in korzen_wydan.iterdir():
        if k.is_dir() and ust.manifest_wydania(k).exists():
            najwyzszy = max(najwyzszy, int(czytaj_manifest(k).get("kolejnosc_zejscia") or 0))
    return najwyzszy + 1


def znajdz_wydanie(numer: str) -> Path | None:
    """Katalog wydania o danym numerze — gdziekolwiek w cyklu życia akurat leży.

    Kolejność przeszukiwania idzie za cyklem: zastąpione, produkcja, przedsionek.
    """
    if not numer:
        return None
    kandydat = ust.WYDANIA / numer
    if ust.manifest_wydania(kandydat).exists():
        return kandydat
    prod = wydanie_produkcyjne()
    if prod is not None and nazwa_wydania(prod) == numer:
        return prod
    kandydat = ust.PRZEDSIONEK / numer
    if ust.manifest_wydania(kandydat).exists():
        return kandydat
    return None


def wydania_sprawne(korzen_wydan: Path | None = None) -> list[Path]:
    """Wydania zastąpione, które były sprawne na produkcji (werdykt zielony).

    To są jedyne cele cofnięcia: każde z nich naprawdę obsłużyło ruch, a potem
    zeszło z produkcji na rzecz nowszego. Lista jest malejąca w czasie.
    """
    return [w for w in lista_wydan(korzen_wydan)
            if czytaj_manifest(w).get("werdykt") == "zielony"]


def poprzednie_sprawne(biezace: Path | None = None,
                       korzen_wydan: Path | None = None) -> Path | None:
    """Wydanie, na które wolno się cofnąć (pkt 30) — najnowsze zastąpione i sprawne.

    Cofnięcie wymaga bazy gotowej na miejscu, więc wydania z bazą zdjętą przy
    sprzątaniu są pomijane. ``biezace`` (produkcja) nie może być celem: leży
    w ``produkcja/``, nie w ``wydania/``, ale sprawdzamy to jawnie, bo wołający
    bywa w trakcie podmiany.
    """
    biezace_r = biezace.resolve() if biezace else None
    for w in wydania_sprawne(korzen_wydan):
        if biezace_r is not None and w.resolve() == biezace_r:
            continue
        if ust.baza_wydania(w).exists():
            return w
    return None


def ustaw_produkcje(wydanie: Path) -> dict:
    """Wstawia wydanie do ``produkcja/``, wypychając dotychczasowe do ``wydania/``.

    Jedyna droga do ``wydania/``: zejście z produkcji. Oba kroki to przeniesienia
    katalogu w obrębie jednego systemu plików, więc żaden bajt bazy nie jest
    kopiowany i baza nigdy nie istnieje w dwóch miejscach. Gdy drugie przeniesienie
    zawiedzie, pierwsze jest cofane — nie zostawiamy produkcji pustej.

    Wołający zatrzymuje usługi przed wywołaniem i podnosi po nim (``przelaczanie``).
    Zwraca ``{"produkcja": Path, "wypchniete": Path | None, "numer": str}``;
    ``wypchniete`` to nowe położenie poprzedniej produkcji — cel ewentualnego
    natychmiastowego cofnięcia, bo stara ścieżka po przeniesieniu już nie istnieje.
    """
    wydanie = Path(wydanie)
    numer = nazwa_wydania(wydanie)
    if wydanie.resolve() == ust.PRODUKCJA.resolve():
        return {"produkcja": ust.PRODUKCJA, "wypchniete": None, "numer": numer}
    if not ust.manifest_wydania(wydanie).exists():
        raise RuntimeError(f"to nie jest wydanie — brak {ust.NAZWA_MANIFESTU} w {wydanie}")

    biezace = wydanie_produkcyjne()
    if biezace is None and (ust.PRODUKCJA.exists() or ust.PRODUKCJA.is_symlink()):
        raise RuntimeError(
            f"podmiana odmówiona — pod {ust.PRODUKCJA} nie leży wydanie "
            "(układ sprzed migracji albo pozostałość); nie wolno tego wypchnąć do wydań")

    wypchniete = None
    kolejnosc = 0
    if biezace is not None:
        ust.WYDANIA.mkdir(parents=True, exist_ok=True)
        kolejnosc = _nastepna_kolejnosc_zejscia()
        wypchniete = ust.WYDANIA / nazwa_wydania(biezace)
        if wypchniete.exists():
            raise RuntimeError(f"w wydaniach leży już {wypchniete.name} — numeracja się rozjechała")
        os.rename(ust.PRODUKCJA, wypchniete)

    try:
        os.rename(wydanie, ust.PRODUKCJA)
    except OSError:
        if wypchniete is not None:          # produkcja nie może zostać pusta
            os.rename(wypchniete, ust.PRODUKCJA)
        raise

    if wypchniete is not None:
        manifest = czytaj_manifest(wypchniete)
        manifest["zeszlo_z_produkcji"] = teraz()
        manifest["kolejnosc_zejscia"] = kolejnosc
        manifest["zastapione_przez"] = numer
        zapisz_manifest(wypchniete, manifest)
        # Skład zastąpionych przycinamy dokładnie wtedy, gdy coś do niego wpada —
        # nigdzie indziej. Dzięki temu katalog wydań dotyka wyłącznie podmiana.
        sprzataj_wydania()
    return {"produkcja": ust.PRODUKCJA, "wypchniete": wypchniete, "numer": numer}


def sprzataj_wydania(zachowanych: int = ZACHOWANYCH_BAZ,
                     korzen_wydan: Path | None = None) -> list[str]:
    """Zostawia w ``wydania/`` trzy ostatnie ciężkie bazy; starsze tracą sam plik bazy.

    Operator: „w tym katalogu mają być zawsze 3 ostatnie wersje bazy, które
    zostały zastąpione”. Manifest i dziennik zostają na zawsze, także po zdjęciu
    bazy — historia wydania nie znika (pkt 33, 99).
    """
    zdjete = []
    for w in lista_wydan(korzen_wydan)[zachowanych:]:
        baza = ust.baza_wydania(w)
        if baza.exists():
            _zwolnij_zapis(baza)
            baza.unlink()
            zdjete.append(w.name)
    return zdjete


def sprzataj_przedsionek(zachowanych: int = ZACHOWANYCH_BAZ,
                         przedsionek: Path | None = None) -> list[str]:
    """Zdejmuje ciężkie bazy z kandydatów, których droga się skończyła.

    Kandydat czekający na człowieka (pomarańczowy) i ten w trakcie podmiany
    (zatwierdzany) zachowują bazę zawsze — bez niej nie ma czego zatwierdzić.
    Z odrzuconych, zastąpionych i nieudanych trzymamy trzy ostatnie do wglądu
    (pkt 33, 83); ze starszych zostaje manifest i dziennik.
    """
    chronione: set[Path] = set()
    for k in kandydaci_przedsionka(przedsionek):
        werdykt = czytaj_manifest(k).get("werdykt")
        if werdykt in ("pomaranczowy", "zatwierdzany"):
            chronione.add(k.resolve())
    for werdykt in ("czerwony", "zastapiony", "nieudany", "cofniete"):
        for k in [w for w in kandydaci_przedsionka(przedsionek)
                  if czytaj_manifest(w).get("werdykt") == werdykt][:zachowanych]:
            chronione.add(k.resolve())
    zdjete = []
    for k in kandydaci_przedsionka(przedsionek):
        if k.resolve() in chronione:
            continue
        baza = ust.baza_wydania(k)
        if baza.exists():
            _zwolnij_zapis(baza)
            baza.unlink()
            zdjete.append(k.name)
    return zdjete


def sprzataj_robocze(zachowanych: int = ZACHOWANYCH_BAZ,
                     robocze: Path | None = None) -> list[str]:
    """Usuwa robocze katalogi biegu (``kandydat-*``, ``podmiany-*``) spoza trójki ostatnich.

    ``bieg_kwartalny.sh`` zostawia po sobie ``kandydat/kandydat-<bieg>/`` (baza ~140 MB)
    i ``kandydat/podmiany-<bieg>/``; po zbudowaniu wydania baza kandydata jest już
    w wydaniu, więc robocze można sprzątać. Trzymamy trzy ostatnie każdego rodzaju
    do wglądu (pkt 7 „zero śmieci w katalogach”).
    """
    robocze = robocze or ust.KATALOG_KANDYDATA
    usuniete: list = []
    if not robocze.is_dir():
        return usuniete
    for prefiks in ("kandydat-", "podmiany-"):
        katalogi = sorted((k for k in robocze.iterdir()
                           if k.is_dir() and k.name.startswith(prefiks)),
                          key=lambda k: k.name, reverse=True)
        for k in katalogi[zachowanych:]:
            for plik in k.rglob("*"):
                if plik.is_file():
                    _zwolnij_zapis(plik)
            shutil.rmtree(k, ignore_errors=True)
            usuniete.append(k.name)
    return usuniete


def oznacz_nieudane(wydanie: Path, powod: str) -> None:
    """Zdejmuje z wydania werdykt „zielony” po nieudanej podmianie (pkt 30, 99).

    Wydanie, którego podmiana nie przeszła kontroli zdrowia, nie jest sprawne:
    ``wydania_sprawne`` przestaje je liczyć, więc nie trafi do chronionej trójki
    ani nie stanie się celem cofnięcia. Zdarzenie ląduje w jego dzienniku.
    """
    manifest = czytaj_manifest(wydanie)
    manifest["werdykt"] = "nieudany"
    manifest["nieudana_podmiana"] = {"powod": powod, "czas": teraz()}
    zapisz_manifest(wydanie, manifest)
    dopisz_dziennik_wydania(
        wydanie, {"zdarzenie": "nieudana podmiana", "powod": powod, "czas": teraz()})


def oznacz_cofniete(wydanie: Path, powod: str, na: str | None = None) -> None:
    """Zdejmuje z wydania werdykt „zielony” po ręcznym cofnięciu z niego (pkt 30, 99).

    Wydanie, z którego produkcję cofnięto, przestało być sprawne — cofnięto z niego
    właśnie dlatego, że coś było nie tak. ``wydania_sprawne`` przestaje je liczyć,
    więc nie wejdzie do chronionej trójki (pkt 99) ani nie stanie się celem
    następnego cofnięcia (inaczej drugie cofnięcie wróciłoby na wydanie zdjęte
    pierwszym). Manifest i dziennik zostają na zawsze (pkt 33).
    """
    manifest = czytaj_manifest(wydanie)
    manifest["werdykt"] = "cofniete"
    manifest["cofniecie"] = {"powod": powod, "na": na, "czas": teraz()}
    zapisz_manifest(wydanie, manifest)
    dopisz_dziennik_wydania(
        wydanie, {"zdarzenie": "cofnięte z produkcji", "na": na, "powod": powod,
                  "czas": teraz()})


def przenies_slad(bieg: str, sciezki, korzen_wydan: Path | None = None) -> str | None:
    """Przenosi log i list biegu do dziennika wydania, które ten bieg zbudował (pkt 104).

    Dopóki bieg nie ma wydania (przerwany, „bez zmian”), jego ślad zostaje w
    ``dzienniki/``. Gdy wydanie powstało, ślad wędruje do jego ``dziennik/``, żeby
    dziennik biegu leżał tam, gdzie jego wynik. Szukamy w całym cyklu życia —
    świeże wydanie biegu stoi w przedsionku, starsze bywa już na produkcji albo
    w wydaniach. Zwraca numer wydania albo ``None``.
    """
    szukane = lista_wydan(korzen_wydan) + kandydaci_przedsionka()
    prod = wydanie_produkcyjne()
    if prod is not None:
        szukane.append(prod)
    cel_wyd = None
    for w in szukane:
        if czytaj_manifest(w).get("bieg") == bieg:
            cel_wyd = w
            break
    if cel_wyd is None:
        return None
    kat = ust.dziennik_wydania(cel_wyd)
    kat.mkdir(parents=True, exist_ok=True)
    for sciezka in sciezki:
        p = Path(sciezka)
        if p.exists():
            shutil.move(str(p), str(kat / p.name))
    return nazwa_wydania(cel_wyd)


def znacznik_wydania(numer: str, rewizja: str | None = None,
                     korzen: Path | None = None) -> str | None:
    """Znacznik gita na **rewizji kodu z manifestu** wydania (pkt 31, 76).

    Nazwa ``wydanie-<data>-<nr>``. Znacznik zakładamy na ``rewizja`` (z manifestu
    wydania), nie na bieżącym HEAD — kandydat zatwierdzony po dniach w przedsionku
    dostaje wtedy znacznik na tej samej rewizji, z której powstała jego migawka.
    Tworzony tylko w repozytorium i tylko gdy go jeszcze nie ma; nie na ``main``
    i bez wypchnięcia. Bez znanej rewizji (poza repozytorium) zwraca ``None``.
    """
    korzen = korzen or ust.KORZEN
    rewizja = rewizja or rewizja_kodu(korzen)
    if rewizja is None:
        return None
    nazwa = f"wydanie-{numer}"
    istnieje = subprocess.run(
        ["git", "-C", str(korzen), "rev-parse", "--verify", "--quiet", nazwa],
        capture_output=True, check=False)
    if istnieje.returncode == 0:
        return nazwa
    utworz = subprocess.run(
        ["git", "-C", str(korzen), "tag", "-a", nazwa, "-m", f"Wydanie {numer}", rewizja],
        capture_output=True, text=True, check=False)
    return nazwa if utworz.returncode == 0 else None


def ostempluj_wersja(baza: Path, user_version: int, stan_na: str) -> None:
    """Nadaje bazie ``user_version`` i ``metryka.stan_na`` razem (pkt 17).

    Używane w drodze zatwierdzenia przez część 4: baza zbudowana ze źródła prawdy
    ma dostać ten sam stempel co kandydat, zanim wejdzie na produkcję.
    """
    pol = sqlite3.connect(baza)
    try:
        pol.execute(f"pragma user_version = {int(user_version)}")
        pol.execute("INSERT INTO metryka(klucz, wartosc) VALUES('stan_na', ?)"
                    " ON CONFLICT(klucz) DO UPDATE SET wartosc = excluded.wartosc", (stan_na,))
        pol.commit()
    finally:
        pol.close()
