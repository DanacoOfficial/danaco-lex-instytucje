---
name: CZESC-1
description: Raport części 1 planu naprawczego — Bramka i warty
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport wykonawcy części 1
---

# Część 1 — Bramka i warty

Plik własny: `kod/aktualizacja/bramka_bazy.py` (dawniej `test_bazy.py`) i jej testy,
`kod/aktualizacja/sprawdz_swiezosc.py`, sekcja `[dependency-groups]` w `pyproject.toml`,
`uv.lock`. Wszystkie warty bramki są w `bramka_bazy.py`; testy w
`kod/aktualizacja/testy/test_bramka_warty.py` i `test_bramka_runda1.py`.

## Poprawki zakresowe — runda 1

Zakres: 15 zarzutów weryfikatora r2 (sekcja „Część 1” w `ZARZUTY-OTWARTE.md`).
Punkt wyjścia — rewizja WIP `57ed806` (praca poprzedniego wykonawcy, niezweryfikowana).
Każdy zarzut sprawdzono poleceniem z zarzutu; braki dokończono. Kod czytany wyłącznie
w miejscach wskazanych zarzutami.

| nr | co zrobiono | polecenie i wynik |
|---|---|---|
| R1 | `KLUCZE_NATURALNE` + `klucz_tabeli` dają klucz wedle rzeczywistego schematu (także złożony). **Dokończono:** `rachunki` nie mają klucza unikatowego (sprawdzone na produkcji — nawet 4 kolumny mają duplikaty), więc dołożono keyless-wartę ubytku wartości niepustych w `zarzuty_zakazu_usuwania`. | `pytest test_bramka_runda1.py -k r1` → 5 passed. Na kopii bazy `UPDATE rachunki SET numer='' WHERE …` → zarzut „opróżnił pola”; `UPDATE komornicy_dodatkowe SET telefony=''` i `UPDATE jednostki_identyfikatory SET teryt_siedziby=''` → zarzut. |
| R2 | `_zarzuty_kluczy`: klucz bieżącej nieobecny w kandydacie → zarzut; nowy klucz w tabeli struktury → zarzut. | `pytest -k r2` → 2 passed. Karta `27217`→`29198` z nową nazwą → „zgubił klucze” + „dołożył klucze”. |
| R3 | `aktywna` usunięte z pól dozwolonych; `POLA_ZRODLO` bez `aktywna`. | `pytest -k r3` → 3 passed. `UPDATE wydzialy SET aktywna=0` → zarzut `wydzialy.aktywna`; zmiana telefonu → cisza. |
| R4 | `zarzuty_schematu_biegu`: zdjęta kolumna i każda zmiana `sqlite_master` → zarzut. | `pytest -k r4` → 2 passed. `DROP COLUMN edoreczenia` → zarzut `karty.edoreczenia`. |
| R5 | `zarzuty_tabel_zamknietych_biegu` (odcisk i liczebność) + `zarzuty_nazw_biegu` (tabele kontaktowe spoza rdzenia: kontakt/identyfikatory wolno, nazwy nie). | `pytest -k r5` → 4 passed. `UPDATE wlasciwosc SET teryt`, `UPDATE sciezki_odwolawcze SET organ_id`, dopisany wiersz `sciezki_odwolawcze` → zarzut w każdym; brak zmian → cisza. |
| R6 | `tabele_do_odciskow` liczy odcisk dla każdej tabeli danych (bez FTS i `WYJATKI_ODCISKU`); `raport_zmian_tabel` daje `zmiany_tabel`. | `pytest -k r6` → 2 passed. `UPDATE adwokaci SET nazwisko='X'` → `adwokaci` w `zmiany_tabel` z `tresc_zmieniona`; `bez_zmian=False` przez `odciski_tabel`. |
| R7 | Warta źródła prawdy (91) uruchamiana **tylko** w trybie wydanie; w biegu uwaga (kandydat = źródło + zestaw). | `pytest -k r7` → 2 passed. `main --tryb bieg` nie woła `zarzuty_zrodla_prawdy` i nie daje zarzutu 91; `--tryb wydanie` woła. |
| R8 | `_wczytaj_csv` czyta `utf-8-sig` (BOM); `_znajdz_plik_teryt` szuka w `<pobrania>/_calosc/teryt/<data>/TERC.csv` (K4, pkt 89). | `pytest -k r8` → 3 passed. Plik z BOM: kontrola merytoryczna działa (zła gmina → zarzut), brak „bez rozpoznanych kolumn”. |
| R9 | `_dropiny_repo` + `zarzuty_jednostek_systemd` doliczają `*.service.d/*.conf` do strony repozytorium (bo `systemctl cat` je skleja). | `pytest -k r9` → 3 passed. Jednostka + `pamiec.conf` zgodne → cisza; drop-in różny → „rozjechana”. |
| R10 | (a) format obejmuje `komornicy_dodatkowe`, `notariusze_*`, `adwokaci`, `izby_komornicze`, `urzedy.nip_jst/regon_jst/teryt_jst`, `jednostki_identyfikatory`; (b) `RE_TERYT_JEDN` dopuszcza poziom TERC 2/4/7 cyfr — 0 fałszywych trafień na 5049 wartościach produkcyjnych; (c) grupowanie 2-3-2-2 (strefowy) / 3-3-3 (komórkowy). | `pytest -k r10` → 6 passed. `+48 618 956 980` i `+48 53 605 53 11` → zarzut; `+48 61 895 69 80` i `+48 536 055 311` → cisza. |
| R11a | `_srodowisko_uszkodzone` (OSError, kod 126/127, brak modułu pytest, brak podsumowania) → przejście na `uv run --frozen`; czerwień tylko przy porażce instalacji. | `pytest -k r11` → 5 passed. Zły shebang (OSError) → próba uv; zwykła czerwień (kod 1 z podsumowaniem) → nie uszkodzenie. |
| R11b | Krok Operatora (patrz niżej). | — |
| R12 | Polecenie sprawdzające kopię dla części 2 (patrz „Zmiany wymagane u innych”). | — |
| R13 | Testy ze schematem odwzorowującym prawdziwe klucze; przypadek zgodny i naruszenie dla R1–R11 w `test_bramka_runda1.py`. | `pytest test_bramka_runda1.py` → 40 passed. |
| R14 | Raport ujednolicony (ten dokument): kroki scalającego R8b/R10b, stan pkt 91, krok Operatora R11b, „Zmiany wymagane u innych” (R7, R9). | — |
| R15 | `_polozenie`: `ROBOCZE`, `KATALOG_DANYCH`, `KATALOG_POBRAN` z `kod/ustawienia.py` (import z zapasem), inaczej ze zmiennej środowiska (`DANACO_INSTYTUCJE_ROBOCZE` honorowana), inaczej domyślne. | `pytest -k r15` → 3 passed. |

Kontrola całości: `/danaco/programy/srodowiska/narzedzia/bin/pytest -q kod/aktualizacja/testy/`
→ **125 passed**. `ruff check` na `bramka_bazy.py` i `test_bramka_runda1.py` → czysto.
Skryptów powłoki runda nie zmieniła (shellcheck bez zakresu).

## Zmiany wymagane u innych

- **Część 2 (wydania) — R12.** Do potoku wejścia na produkcję dołączyć sprawdzenie
  kopii: `python3 kod/aktualizacja/kopia_bezpieczenstwa.py --sprawdz` (weryfikuje
  kompletność i spójność kopii przed podmianą), a w układzie części 2 — porównanie
  poprzedniego wydania z sumami z `MANIFEST.json`. Opis kroku ma być zgodny z tym
  poleceniem (dziś układ mówi o kopii ogólnie, bez polecenia sprawdzającego).
- **Część 2 (bieg) — R7.** Bramka w trybie bieg **nie** uruchamia warty źródła prawdy
  (91), bo kandydat biegu to źródło z naniesionym zestawem — porównanie ze źródłem bez
  zestawu byłoby fałszywym czerwonym. Zgodność biegu ze źródłem sprawdza część 2:
  składa kandydata jako `źródło + zestaw` i dopiero taki podaje bramce, albo woła wartę
  91 na bazie zbudowanej ze źródła po naniesieniu zestawu.
- **Część 3 (źródła) — R8b.** Rejestr TERYT w CSV (XML wyklucza `.gitignore`) ma trafiać
  do `<pobrania>/_calosc/teryt/<data>/TERC.csv` i `SIMC.csv` (K4, pkt 89), kolumny wedle
  urzędowego pliku GUS (`WOJ;POW;GMI;RODZ;NAZWA;…`, `SYM` w SIMC). Bramka czyta najświeższą
  datę z tego układu; inne położenie trzeba z częścią 3 uzgodnić.
- **Część 7 (bezpieczeństwo) — R9.** Jednostki systemd z drop-inami (`*.service.d/*.conf`,
  np. drop-in pamięci z pkt 59) trzymać w repozytorium obok pliku jednostki — bramka je
  dolicza, bo `systemctl cat` skleja je z jednostką główną.
- **Część 3/5 (dane) — uwaga z warty formatu (pkt 101).** Warta formatu reddeni
  wartości niekanoniczne obecne dziś na produkcji: `karty.telefon` z separatorem `, `
  zamiast `; ` (ok. 4000/25331 wierszy) i `komornicy_dodatkowe.telefony` zapisane jako
  tablica JSON (`["33 …"]`, 628/628 wierszy). To zadanie kanonizacji pól dla części 3/5;
  do czasu jego wykonania kandydat z tymi polami nie przejdzie bramki. Warta jest zgodna
  z K4 („jeden format, kilka wartości po `; `”) — nie jest do rozluźnienia.

## Kroki dla agenta scalającego

- Scalić `kod/aktualizacja/bramka_bazy.py` i `kod/aktualizacja/testy/test_bramka_runda1.py`.
- Pięć plików `robocza/zrodla/2026-09-16-lex-drzewo/*.json` pokazuje się jako zmienione —
  to artefakt LFS w katalogu pracy, **nie** wciągać do rewizji.
- R8b: potwierdzić z częścią 3 położenie i kolumny plików TERC/SIMC (wyżej).
- R10b: `teryt_jednostki` jest na poziomie TERC (województwo 2, powiat 4, gmina 7 cyfr) —
  warta nie czerwieni 4-cyfrowych kodów powiatów starostw; nie zawężać wzoru do 7 cyfr.

## Kroki wymagające decyzji Operatora

- **R11b — pamięć podręczna uv.** Gotowe środowisko narzędziowe stoi pod
  `/danaco/programy/srodowiska/narzedzia`; przy jego uszkodzeniu bramka odtwarza testy
  przez `uv run --frozen --group test`. Do pracy bez sieci potrzeba:
  1. katalogu pamięci podręcznej uv **zapisywalnego dla `danaco-root`**
     (`UV_CACHE_DIR=/danaco/programy/python/cache`) — dziś uv kończy się
     `Failed to initialize cache … Permission denied`;
  2. wypełnienia go z wersji zamrożonej: `uv sync --frozen --group test`
     (z `UV_PYTHON_INSTALL_DIR=/danaco/programy/python/wersje`,
     `UV_PROJECT_ENVIRONMENT=/danaco/programy/srodowiska/bramka-testy`);
  3. wpisu tych ścieżek do `/context/rejestr`.
  Zmiany katalogów systemowych i uprawnień wykonuje Operator (polityka sudo serwera:
  `rm/cp/mv/chown/chmod/install` zablokowane).
