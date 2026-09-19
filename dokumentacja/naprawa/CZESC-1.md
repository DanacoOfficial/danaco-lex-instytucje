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

## Interfejs bramki (KONTRAKTY K4)

`python3 kod/aktualizacja/bramka_bazy.py --kandydat <baza> --biezaca <baza>
--tryb bieg|wydanie --wynik <json>`. `--tryb` jest **obowiązkowy** (K4 nie
przewiduje wartości domyślnej). Wynik zawiera `werdykt`
(`zielony`|`czerwony`|`bez zmian`), `zarzuty`, `uwagi`, `liczby`, `testy`
(`{srodowisko, przebieglo}`) i `czasy_zapytan_s`; zapisywany jest na **każdej**
ścieżce wyjścia, także przy braku pliku kandydata i przy błędzie wywołania (część 2
czyta plik). Dawny werdykt `pusty` zmieniony na `bez zmian`; werdykt pomarańczowy
nadaje część 2, zielony — tylko ręczne zatwierdzenie.

## Pozycje planu

| nr | stan | dowód |
|---|---|---|
| 2 | wykonane | `PODLOGI` i próg 2 % objęły `sciezki_odwolawcze` (≥ 60000), `przedrostki_nazw` (≥ 58000), `podstawy_prawne` (≥ 950), `terminy_zaskarzenia` (≥ 10) — `TABELE_WARSTWY_PRAWNEJ`, `porownanie()`. |
| 3 | wykonane | Odcisk treści osobno per tabela: `odcisk_tabeli`, `odciski_tabel` (warstwa scalona i zastana). „Bez zmian" ustępuje przy zmianie treści każdej z nich. Zakres biegu (`zarzuty_zakresu_biegu`) jako lista pól dozwolonych per tabela; w trybie `wydanie` raport tabela po tabeli (`raport_zmian_tabel`). |
| 4 | częściowo | `[dependency-groups] test`, `uv.lock` zamrożony; `requires-python ≥ 3.13`. `wynik_testow`/`polecenie_testow`: gotowy interpreter → „obecne"; jego brak → `uv run --frozen --group test`. Werdykt czerwony wyłącznie przy porażce instalacji. **Ograniczenie zewnętrzne:** `/danaco/programy` należy do roota, `sudo` zakazane (K2). Patrz „Kroki wymagające decyzji Operatora". |
| 5 | wykonane | Cztery ciche warty zgłaszają zarzut: `zarzuty_warstwy_prawnej`, `zarzuty_dokumentacji`, `rozjazd_licznikow`, odcisk pełnotekstowy nieczytelny. |
| 24 | częściowo | `sprawdz_swiezosc.py` + test `test_swiezosc.py`. Wpięcie w `bieg_kwartalny.sh` i „sprawdzenie kopii" należą do części 2 — patrz „Zmiany wymagane u innych". |
| 35 | wykonane | `odcisk_schematu` z pełnej treści `sqlite_master.sql` — `CHECK`, klucze obce, wyzwalacze, widoki. |
| 69 | wykonane | `zarzuty_kolejnosci_korekt` — `KOLEJNOSC` z `nanies.py` zgodna z plikami `*.py`. |
| 72 | wykonane | `git mv test_bazy.py bramka_bazy.py`; importy w testach przestawione. |
| 86 | wykonane | `zarzuty_zakazu_usuwania`: „wartość → pustka" w każdej wspólnej kolumnie każdej wspólnej tabeli po kluczu; tabela usunięta w całości i ubytek wierszy to zarzut. Tryb `bieg` bez czytelnej bazy bieżącej — zarzut w `main()`. |
| 91 | wykonane (atrapa) | `zarzuty_zrodla_prawdy`: porównuje wszystkie tabele obu baz (wyjątek: `metryka` i tabele indeksu pełnotekstowego, jawnie); tabela po jednej stronie to zarzut; budowa w `ROBOCZE` w katalogu projektu. Warta 91 działa **tylko** w trybie wydanie (R7). Rejestr `zbuduj_baze` dostarcza część 4. |
| 29 (warta) | wykonane | `zarzuty_teryt`: `teryt_siedziby` wobec TERC, `teryt_miejscowosci` wobec SIMC; kolumny wedle plików GUS; położenie z `KATALOG_DANYCH` (K4). Sam rejestr składa część 3. |
| 61 (warta) | wykonane | `zarzuty_jednostek_systemd`: obejmuje każdą jednostkę repozytorium (`git ls-files`), z drop-inami `*.service.d/*.conf`; `systemctl cat` wyłącznie do odczytu. |
| 101 (warta) | wykonane | `zarzuty_formatow`: telefon, faks, e-mail, NIP, REGON, TERYT w tabelach warstwy scalonej i zastanej; separator dokładnie „; ", wartość bez obcinania. |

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

## Poprawki zakresowe — runda 2

Zakres: sześć zarzutów weryfikatora rundy 1 (W1, R5, R7, R10a, W2). Punkt wyjścia — rewizja
`2227c5e`. Kod czytany wyłącznie w miejscach wskazanych zarzutami. Kopia bazy do prób zdjęta
wedle K1 do `produkcja/biezaca/instytucje.db`.

| nr | co zrobiono | polecenie i wynik |
|---|---|---|
| W1 | `_warunek_klucza` złącza po **surowych** kolumnach klucza (`m.k = b.k`) zamiast `COALESCE(CAST(…))` po obu stronach — SQLite używa indeksu klucza. | `EXPLAIN QUERY PLAN` dla `slowa`: przedtem `SCAN m`+`SCAN b`, po poprawce `SCAN m`+`SEARCH b USING PRIMARY KEY`. Pełna bramka `--tryb bieg --bez-testow --wynik w.json` na kopii: **4 min 31 s** (przedtem timeout 30:00), `w.json` powstaje z werdyktem. `zarzuty_zakazu_usuwania` na kopii: 253 s (przedtem > 600 s). Trzy UPDATE z R1 (`komornicy_dodatkowe.telefony`, `jednostki_identyfikatory.teryt_siedziby`, `rachunki.numer`) → „bieg opróżnił pola (wartość → pustka): 3". |
| R5 | `KONTAKT_ZASTANE_DOZWOLONE`: dla tabel kontaktowych spoza rdzenia wykaz kolumn dozwolonych (kontakt, adres, identyfikatory, źródło); `zarzuty_nazw_biegu` zgłasza każdą kolumnę spoza wykazu (i nazwy osobnym komunikatem). | Na kopii `UPDATE komornicy_dodatkowe SET sad_rejonowy_id='99999', status_kancelarii='zlikwidowana', numer_kancelarii='KM 0'` na 10 wierszach → trzy zarzuty „bieg zmienił kolumnę spoza zakresu" dla tych kolumn; zmiana `telefony`/`emaile` → cisza. `pytest -k r5` obejmuje nowe testy. |
| R7 | Dopisano pozycję „Część 4 — R7" w „Zmianach wymaganych u innych": zależność warty 91 od `zbuduj_baze` i `zastosuj_zestaw`; warta 91 działa tylko w wydaniu, w biegu kandydat = źródło + zestaw. | `grep -n 'część 4 — R7' dokumentacja/naprawa/CZESC-1.md` → pozycja obecna. |
| R10a | `FORMATY_POL` objęły `wlasciwosc.teryt`, `wlasciwosc_miejscowa.teryt`, `urzedy_wlasciwosc_miejscowa.teryt` (wzór TERC 2/4/7 cyfr) oraz `zus_placowki.telefon_centrum_obslugi` (format telefonu). | `{(t,k) for t,k,*_ in FORMATY_POL}` zawiera cztery pary. 0 fałszywych trafień na produkcji: 51 781 wartości TERYT właściwości i 316 wartości telefonu ZUS. |
| W2 | Przywrócono z `08fa0df` sekcje „Interfejs bramki (KONTRAKTY K4)" i „Pozycje planu"; do „Zmian wymaganych u innych" wrócono pozycje `wejscie_na_produkcje.py`, `bieg_kwartalny.sh`, `zbuduj_baze` (część 4), `ujednolicenie_wartosci.py` (część 8), `[project]` w `pyproject.toml`, `UKLAD.md`/`README.md`; przywrócono kroki 1–3 dla scalającego. | `grep -n 'test_bazy' kod/aktualizacja/wejscie_na_produkcje.py` → wiersz 50, więc pozycja zlecająca zmianę jest potrzebna i obecna. |

Kontrola rundy 2: `pytest -q kod/aktualizacja/testy/test_bramka_runda1.py` → zielono; `ruff check`
na `bramka_bazy.py` i `test_bramka_runda1.py` → czysto; skryptów powłoki runda nie zmieniła.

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
- **`kod/aktualizacja/wejscie_na_produkcje.py` · część 2.** Stała `TEST = … / "test_bazy.py"`
  → `"bramka_bazy.py"`; wywołanie bramki uzupełnić o `--tryb` (obowiązkowy); obsłużyć werdykt
  `bez zmian` (kod wyjścia 1) zamiast dawnego `pusty`. `grep -n 'test_bazy'
  kod/aktualizacja/wejscie_na_produkcje.py` wciąż wskazuje wiersz 50 — bez tej zmiany scalenie
  zepsuje wejście na produkcję.
- **`kod/aktualizacja/bieg_kwartalny.sh` · część 2.** (a) przed pobraniem dodać krok świeżości
  `python3 kod/aktualizacja/sprawdz_swiezosc.py --wynik <plik>`; (b) sprawdzenie kopii (pkt 24)
  dokładnie poleceniem z K1 (`integrity_check` na kopii do odczytu); (c) wywołanie bramki jako
  `bramka_bazy.py --kandydat <przedsionek> --biezaca produkcja/biezaca/instytucje.db --tryb bieg
  --wynik <plik>` (bez `--biezaca` tryb bieg kończy się zarzutem).
- **`kod/zrodlo/` · część 4 — R7.** Warta źródła prawdy (91) działa **tylko** w trybie wydanie:
  porównuje kandydata z bazą zbudowaną ze źródła prawdy przez `zbuduj_baze(cel, rewizja=None) ->
  Path`. W biegu warta 91 jest pominięta, bo kandydat biegu to źródło z naniesionym zestawem
  (`zastosuj_zestaw`), a porównanie ze źródłem bez zestawu byłoby fałszywym czerwonym. Część 4
  ma dostarczyć `zbuduj_baze` (tabele o tych samych nazwach i kolumnach co warstwa scalona) oraz
  `zastosuj_zestaw`, żeby część 2 mogła w biegu złożyć kandydata `źródło + zestaw` i podać go
  bramce; po wpięciu `zbuduj_baze` warta 91 w trybie wydanie przechodzi z uwagi w twardy zarzut.
- **`kod/korekty/ujednolicenie_wartosci.py` · część 8.** Komentarz odsyłający do
  `kod/aktualizacja/test_bazy.py` → `bramka_bazy.py`.
- **`pyproject.toml` sekcja `[project]` · do wiedzy scalającego i części 8.** Część 1 dodała
  `[project] name/version/requires-python = ">=3.13"` (bez `[build-system]`, projekt pozostaje
  wirtualny) — konieczne, żeby `uv lock --check` przechodziło pod serwerowym pythonem. K3
  przypisuje części 8 sekcje `[tool.*]`, a części 1 `[dependency-groups]`; `[project]` można
  przenieść do zakresu części 8 bez zmiany treści.
- **`dokumentacja/UKLAD.md` (część 2), `README.md` (część 8).** Opis polecenia bramki i nazwy
  `bramka_bazy.py`, z obowiązkowym `--tryb`.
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
- Kroki wpięcia zależności i pierwszego biegu:
  1. Warty 91 i 29 same wykrywają wpięcie zależności (`kod/zrodlo/`, rejestr TERC/SIMC): po
     scaleniu części 3 i 4 ich uwaga „niewpięte" znika bez ręcznej zmiany w bramce.
  2. Uruchomić pełną bramkę na pierwszym kandydacie zbudowanym ze źródła prawdy — po korektach
     części 5 (telefony pkt 101, REGON pkt 17) format przestaje być zarzutem.
  3. Wprowadzić zmiany z „Zmian wymaganych u innych" w plikach części 2, 3, 4, 7, 8 (właściciele
     ich nie tkną).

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

## Weryfikacja zakresowa — runda 1

Werdykt: **do poprawy**. Sprawdzono rewizje `08fa0df..2227c5e` własnymi poleceniami, na
świeżej kopii bazy produkcyjnej (zdjętej przez `sqlite backup`, tylko do odczytu) i na
podbazach z prawdziwymi wierszami tabel, których dotyczy zarzut.

| nr | ocena | uzasadnienie |
|---|---|---|
| R1 | nieusunięty | Logika działa na prawdziwych danych: po opróżnieniu 5 wartości w `komornicy_dodatkowe.telefony`, `rachunki.numer` i `jednostki_identyfikatory.teryt_siedziby` pojawia się zarzut „opróżnił pola: 5”, a zmiana numeru nie daje zarzutu. Sprawdzenie wskazane w zarzucie (`bramka --tryb bieg` na kopii bazy) nie kończy się jednak nawet na kopii bez zmian — patrz regresja W1. |
| R2 | nieusunięty | Na kopii bazy przenumerowanie karty 27217 na 29198 daje zarzuty „zgubił klucze karty: 1” i „dołożył klucze karty: 1”, ale ta sama warta (`_zarzuty_kluczy`) złącza tabele kwadratowo i blokuje bieg (W1). |
| R3 | usunięty | `UPDATE wydzialy SET aktywna=0` na 200 wierszach daje zarzut `wydzialy.aktywna (200 wierszy)` w 0,5 s, a zmiana telefonu nie daje zarzutu. |
| R4 | usunięty | `DROP COLUMN edoreczenia` na kopii bazy daje zarzut `karty.edoreczenia`; przy zgodnym schemacie zarzutu nie ma. |
| R5 | nieusunięty | Tabele zamknięte działają: zarzut dają zmiana `sciezki_odwolawcze.organ_id`, zmiana `wlasciwosc.teryt` i dopisany wiersz, a baza bez zmian przechodzi bez zarzutu. Brakuje jednak wykazu kolumn dozwolonych dla tabel kontaktowych spoza rdzeniowych siedmiu: zmiana `komornicy_dodatkowe.sad_rejonowy_id`, `status_kancelarii` i `numer_kancelarii` (10 wierszy) nie daje zarzutu w żadnej z pięciu wart biegu. |
| R6 | usunięty | Po `UPDATE adwokaci SET nazwisko='X'` porównanie daje `bez_zmian=False`, a w `zmiany_tabel` jest `adwokaci` z `tresc_zmieniona: true`; dla identycznych baz wynik to `bez_zmian=True`. |
| R7 | nieusunięty | W trybie bieg warta 91 nie jest uruchamiana, co potwierdza test `main()`. Zarzut wymaga jednak opisu zależności dla części 2 i 4, a raport opisuje tylko część 2. Pozycja dla części 4 (`zbuduj_baze`) zniknęła razem z dawną sekcją — patrz W2. |
| R8 | usunięty | `zarzuty_teryt` na plikach `.dane-robocze/czesc-3/pobrania/_calosc/teryt/2026-01-01/*.csv` (z BOM) daje zarzuty merytoryczne (gmina, województwo, powiat), a nie „bez rozpoznanych kolumn” jak w `08fa0df`. `_znajdz_plik_teryt` znajduje oba pliki. |
| R9 | usunięty | Z domyślnym `_dropiny_repo` wynik jest zgodny z oczekiwaniem: jednostka z `pamiec.conf` zgodna z `systemctl cat` nie daje zarzutu, a różny albo brakujący drop-in daje zarzut „rozjechana”. |
| R10 | nieusunięty | Zrobione są (b) i (c): na produkcji jest 0 fałszywych zarzutów dla 5049 wartości `teryt_jednostki`, w tym 314 czterocyfrowych, a `+48 618 956 980` i `+48 53 605 53 11` dają zarzut. Punkt (a) jest niepełny: `FORMATY_POL` nie obejmuje pól TERYT `wlasciwosc.teryt`, `wlasciwosc_miejscowa.teryt` i `urzedy_wlasciwosc_miejscowa.teryt` (52 tys. wartości na poziomach 2, 4 i 7) ani `zus_placowki.telefon_centrum_obslugi`, a raport nie podaje dla nich jawnego wyjątku. |
| R11 | usunięty | (a) Prawdziwy `pytest` ze złym shebangiem albo bez modułu pytest przechodzi na `uv run --frozen --group test` (wywołanie odnotowane przez atrapę uv). (b) Krok Operatora obejmuje zapisywalną pamięć podręczną, `uv sync --frozen --group test` i wpis do `/context/rejestr`, a ścieżki zgadzają się z `SRODOWISKO_UV`. Wykonanie należy do Operatora, bo sudo jest zablokowane. |
| R12 | usunięty | Raport podaje polecenie `kopia_bezpieczenstwa.py --sprawdz` i porównanie z `MANIFEST.json`. Opis zgadza się z kodem: liczby tabel wobec `KOPIA.json` oraz `integrity_check`. |
| R13 | usunięty | `test_bramka_runda1.py` zawiera 40 testów na schematach z prawdziwymi kluczami, z przypadkiem zgodnym i naruszeniem dla R1–R11. Przypadek zgodny dla R6 to `test_bez_zmian_gdy_bazy_identyczne`. |
| R14 | usunięty | Raport zawiera wskazane punkty: R8b i R10b dla scalającego, stan pkt 91, krok Operatora R11b oraz konflikt z pkt 91 (R7) i drop-iny (R9) w „Zmianach u innych”. Utraconą przy przepisaniu treść opisuje W2. |
| R15 | usunięty | Przy `DANACO_INSTYTUCJE_ROBOCZE=/danaco/proba/robocze` wartość `ROBOCZE` to `/danaco/proba/robocze`, a przy `DANACO_INSTYTUCJE_DANE` — `KATALOG_DANYCH`. Bez zmiennych obowiązują wartości domyślne, a gdy `kod/ustawienia.py` nie istnieje, `_UST` ma wartość `None`. |

### Regresje

- **W1 — bramka w trybie bieg nie kończy pracy na prawdziwej bazie.** `_warunek_klucza`
  obejmuje obie strony klucza wyrażeniem `COALESCE(CAST(…))`, więc SQLite nie może użyć
  indeksu. `EXPLAIN QUERY PLAN` pokazuje `SCAN m` i `SCAN b` dla `slowa` (482 041 wierszy),
  `karty` i `radcowie_prawni`. Pomiary na kopii bez zmian:
  - `zarzuty_zakazu_usuwania(kopia, kopia)`: ponad 600 s, przerwane (w `08fa0df` — 2,0 s);
  - pełne `bramka_bazy.py --tryb bieg --bez-testow`: przerwane przez `timeout` po 30:00, bez
    pliku `--wynik` (w `08fa0df` — 5,4 s z werdyktem).

  Część 2 czeka na ten plik, więc bieg kwartalny by się zawiesił. Warunek zaliczenia:
  złączenie po surowych kolumnach klucza (plan bez `SCAN` po obu stronach) i pełna bramka
  na kopii w czasie liczonym w minutach, zakończona zarzutem dla trzech opróżnień z R1.
- **W2 — przy przepisaniu raportu zniknęła treść zatwierdzona w poprzednich rundach.**
  Brakuje sekcji „Interfejs bramki (KONTRAKTY K4)” i „Pozycje planu”. Z sekcji „Zmiany
  wymagane u innych” zniknęły pozycje:
  - część 2: `wejscie_na_produkcje.py` ma `TEST = … "test_bazy.py"` — do zmiany na
    `bramka_bazy.py`, z `--tryb` i werdyktem `bez zmian`; `bieg_kwartalny.sh` — krok
    świeżości i wywołanie z `--tryb bieg`;
  - część 4: `zbuduj_baze`;
  - część 8: komentarz w `ujednolicenie_wartosci.py`;
  - `[project]` w `pyproject.toml`, `UKLAD.md` i `README.md`.

  Zniknęły też kroki 1–3 dla scalającego. `wejscie_na_produkcje.py:50` nadal wskazuje
  `test_bazy.py`, więc bez tej pozycji scalenie zepsuje wejście na produkcję. Porównanie:
  `git show 08fa0df:dokumentacja/naprawa/CZESC-1.md`.

Regresja testów: `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` w katalogu pracy
(z kopią bazy wedle K1) — **369 passed** w 120 s. `ruff check` na zmienionych plikach `.py`
kończy się bez uwag. Zmienione pliki nie obejmują skryptów powłoki. Zakazy są dotrzymane:
- `main` = `a4ba596`, a status głównego katalogu jest czysty;
- suma produkcji wynosi `ea15f534…9fd1`;
- usługi `szukaj` (PID 2160441) i `api` (PID 2159397) działają bez restartu;
- `08fa0df..HEAD` nie zawiera danych instytucji ani plików `lex-drzewo`.

## Weryfikacja zakresowa — runda 2

Werdykt: **do poprawy** (pozostaje tylko W1). Sprawdzono rewizje `1edb242..65bfded` własnymi
poleceniami na świeżej kopii bazy (K1) i na kopiach z naniesionymi zmianami z zarzutów.

| nr | ocena | uzasadnienie |
|---|---|---|
| W1 | nieusunięty | Złączenie idzie po surowych kolumnach klucza, pełna bramka `--tryb bieg --bez-testow` kończy się w 276 s z plikiem `--wynik`, a trzy opróżnienia z R1 dają „opróżnił pola: 5”. Zapytanie `NOT EXISTS` w `_zarzuty_kluczy` ma jednak nadal plan `SCAN b` z podzapytaniem `SCAN m` dla `radcowie_prawni` (122,7 s) i `adwokaci` (43,7 s), czyli dla dwóch tabel wskazanych w zarzucie; te dwa zapytania zajmują 60 % czasu bramki. |
| R5 | usunięty | `UPDATE komornicy_dodatkowe` (`sad_rejonowy_id`, `status_kancelarii`, `numer_kancelarii`) na 10 wierszach daje w pełnej bramce trzy zarzuty „kolumna spoza zakresu”, a baza bez zmian i kopia z opróżnieniami z R1 nie dają zarzutu tej warty. |
| R7 | usunięty | W „Zmianach wymaganych u innych” jest pozycja „`kod/zrodlo/` · część 4 — R7”. Opisuje `zbuduj_baze`, `zastosuj_zestaw` i działanie warty 91 tylko w wydaniu. |
| R10a | usunięty | `{(t,k) for t,k,*_ in FORMATY_POL}` zawiera wszystkie cztery pary. Wzór TERC 2/4/7 cyfr działa zgodnie z oczekiwaniem, a `zarzuty_formatow` na kopii produkcji nie zgłasza żadnej z tych par. |
| W2 | usunięty | Sekcja K4 jest identyczna z `08fa0df`, pozycje planu są przywrócone ze stanami, a w raporcie są wszystkie wymienione zmiany u innych i kroki 1–3 dla scalającego. `wejscie_na_produkcje.py:50` nadal wskazuje `test_bazy.py`, więc pozycja zlecająca zmianę jest potrzebna. |

Do poprawy: W1. W `kod/aktualizacja/bramka_bazy.py`, funkcja `_zarzuty_kluczy`, trzeba
zastąpić `NOT EXISTS` złączeniem, które pozwala na indeks, np. `biez.t b LEFT JOIN main.t m
ON <klucz> WHERE m.<k1> IS NULL`, i tak samo w zapytaniu o nowe klucze. Na kopii taki plan to
`SEARCH m USING AUTOMATIC COVERING INDEX`, a wynik (0) przychodzi w 0,04 s i 0,02 s.
Sprawdzenie: `EXPLAIN QUERY PLAN` dla `radcowie_prawni` i `adwokaci` nie może mieć `SCAN`
po obu stronach.

Regresja: `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` w katalogu pracy (z kopią
bazy wedle K1) daje **371 passed** w 88,6 s. `ruff check` na zmienionych plikach `.py`
i na `kod produkcja` kończy się bez uwag. Zmienione pliki nie obejmują skryptów powłoki.
Klucze na produkcji nie zawierają `NULL`, więc złączenie po surowych kolumnach nie gubi
wierszy. Zakazy są dotrzymane:
- `main` = `a4ba596`, a status głównego katalogu jest czysty;
- suma produkcji wynosi `ea15f534…9fd1`;
- usługi `szukaj` (PID 2160441) i `api` (PID 2159397) działają bez restartu;
- `08fa0df..HEAD` zmienia tylko `bramka_bazy.py`, `test_bramka_runda1.py` i ten raport.

## Poprawki zakresowe — runda 3

- **W1 → usunięty.** W `kod/aktualizacja/bramka_bazy.py`, funkcja `_zarzuty_kluczy`,
  oba zapytania `NOT EXISTS` (klucze zgubione i nowe) zastąpiono anty-złączeniem
  `LEFT JOIN … WHERE <k0> IS NULL` po pierwszej kolumnie klucza (niepustej):
  zgubione — `biez.t b LEFT JOIN main.t m ON <klucz> WHERE m.<k0> IS NULL`; nowe —
  `main.t m LEFT JOIN biez.t b ON <klucz> WHERE b.<k0> IS NULL`.
  - Polecenie: `EXPLAIN QUERY PLAN` obu zapytań dla `radcowie_prawni` i `adwokaci`
    na kopii bazy (K1). Wynik: brak podwójnego `SCAN` — tabela dołączana ma teraz
    `SEARCH … USING AUTOMATIC COVERING INDEX … LEFT-JOIN`, tabela wiodąca `SCAN`
    (nieunikniony przy `COUNT(*)`). Czasy: `radcowie_prawni` 0,059 s / 0,062 s,
    `adwokaci` 0,027 s / 0,022 s — wcześniej 122,7 s i 43,7 s.
  - Polecenie: `python3 kod/aktualizacja/bramka_bazy.py --kandydat <kopia>
    --biezaca <kopia> --tryb bieg --bez-testow --wynik w.json` (kandydat = kopia
    bieżącej z naniesionymi trzema `UPDATE` z R1). Wynik: `w.json` zapisany;
    werdykt nadal zawiera „bieg opróżnił pola (wartość → pustka): 7350 — zakaz
    z pkt 86”. Pełny przebieg 7,4 s.
  - Test: `kod/aktualizacja/testy/test_bramka_runda1.py::test_r2_zliczenia_kluczy_zgubione_i_nowe`
    sprawdza dokładne liczby (karty: zgubione 1, nowe 2; radcowie_prawni: zgubione 2,
    bez nowego klucza — tabela spoza struktury), potwierdzając, że `LEFT JOIN`
    liczy tak samo jak dawne `NOT EXISTS`.

Regresja: `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` w katalogu pracy
(z kopią bazy wedle K1) — **372 passed** w 88,4 s. `ruff check` na zmienionych plikach
bez uwag. Zmiany nie obejmują skryptów powłoki.

## Weryfikacja zakresowa — runda 3

Werdykt: **zatwierdzone**. Sprawdzono rewizje `a682873..f3e523a` własnymi poleceniami na
świeżej kopii bazy (K1) i na dwóch kopiach roboczych: z trzema opróżnieniami z R1 oraz
z usuniętymi po 3 wierszami z każdej tabeli z kluczem, przenumerowanymi kluczami
(`radcowie_prawni` 2, `adwokaci` 4) i nowymi kluczami w `karty` (2), `wydzialy` (1)
i `jednostki` (3).

| nr | ocena | uzasadnienie |
|---|---|---|
| W1 | usunięty | Oba zapytania w `_zarzuty_kluczy` są anty-złączeniem `LEFT JOIN … IS NULL`, a `EXPLAIN QUERY PLAN` dla `radcowie_prawni` i `adwokaci` daje `SCAN` tylko tabeli wiodącej i `SEARCH … USING AUTOMATIC COVERING INDEX` po drugiej stronie, w 0,05 s i 0,02 s. Pełna bramka `--tryb bieg --bez-testow` zapisuje `--wynik` w 9 s z zarzutem „opróżnił pola: 7350”, a stara i nowa `_zarzuty_kluczy` dają te same 34 zarzuty z tymi samymi liczbami (276 s wobec 0,39 s). |

Regresja: `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` w katalogu pracy (z kopią
bazy wedle K1) daje **372 passed** w 82 s. `ruff check` na zmienionych plikach `.py`
kończy się bez uwag. Zmienione pliki nie obejmują skryptów powłoki. Zakazy są dotrzymane:
- `main` = `a4ba596`, a status głównego katalogu jest czysty;
- suma produkcji wynosi `ea15f534…9fd1`;
- usługi `szukaj` (PID 2160441) i `api` (PID 2159397) działają bez restartu;
- `a682873..HEAD` zmienia tylko `bramka_bazy.py`, `test_bramka_runda1.py` i ten raport,
  bez danych instytucji i bez pięciu plików z `robocza/zrodla/2026-09-16-lex-drzewo`.
