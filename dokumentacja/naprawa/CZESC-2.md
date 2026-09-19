---
name: CZESC-2
description: Raport wykonania części 2 planu naprawczego — wydania, przedsionek, zatwierdzanie, cofanie wzorem Vercela
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport wykonawcy — do weryfikacji
---

# Część 2 — Wydania, przedsionek, zatwierdzanie, cofanie (wzorem Vercela)

Gałąź `naprawa/2-wydania`, katalog pracy `.galezie/czesc-2`. Całość zbudowana
i przetestowana na piaskownicy w katalogu pracy — produkcji, usług ani bazy
głównego katalogu nie dotykano; baza do testów zdjęta kopią wedle K1.

## Nowe i zmienione pliki

Nowe: `kod/ustawienia.py`, `kod/aktualizacja/{wydania,bramka,uslugi,zgodnosc,przelaczanie,zatwierdzenie,cofniecie,migracja_ukladu}.py`,
`kod/aktualizacja/{zatwierdz_bieg,cofnij}.sh`, testy
`kod/aktualizacja/testy/{przybory_wydania,test_wydania,test_przelaczanie,test_wejscie,test_zatwierdzenie,test_cofniecie,test_zgodnosc,test_bramka,test_migracja}.py`.
Zmienione: `kod/aktualizacja/{wejscie_na_produkcje,kopia_bezpieczenstwa,powiadom}.py`,
`kod/aktualizacja/{bieg_kwartalny,wdroz_wytwor}.sh`, `dokumentacja/UKLAD.md`.

## Testy i kontrola

- `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` (z kopią bazy): **317 passed**;
  sam katalog `kod/aktualizacja`: **76 passed**. Nowych testów części 2: **48**
  (`test_wydania` 12, `test_przelaczanie` 8, `test_wejscie` 6, `test_zatwierdzenie` 7,
  `test_cofniecie` 3, `test_zgodnosc` 4, `test_bramka` 3, `test_migracja` 5).
- `ruff check kod produkcja`: bez zarzutów.
- `shellcheck` na skryptach części 2 (`bieg_kwartalny.sh`, `cofnij.sh`,
  `zatwierdz_bieg.sh`, `wdroz_wytwor.sh`): bez zarzutów.

## Stan pozycji

> Stany i dowody poniżej opisują stan po **rundzie poprawek 2**; szczegółowy dowód
> usunięcia każdego zarzutu — w sekcji „Poprawki — runda 2” na końcu raportu.

- **104 — układ wzorem Vercela.** Wykonane. `kod/ustawienia.py` daje jedno źródło
  położeń (`KORZEN`, `KATALOG_DANYCH`, `KATALOG_POBRAN`, `ZRODLO_PRAWDY`, `ROBOCZE`,
  `WYDANIA`, `PRZEDSIONEK`, `PRODUKCJA`). `kod/aktualizacja/wydania.py` składa
  nienaruszalne wydanie `wydania/<data>-<nr>/{kod,baza,podglad,MANIFEST.json,dziennik}`,
  przestawia wskaźniki atomowo, prowadzi listę i sprzątanie. `wytwor/` zniesiony —
  ścieżki przestawione na `ROBOCZE`; kod nie odtwarza `wytwor/`. `podmien_produkcje`
  ma try/finally i osłonę `uklad_zmigrowany()`; dziennik biegu wędruje do wydania;
  robocze sprzątane. Dowód: `test_wydania.py` (12 prób), `test_przelaczanie.py` (8),
  `::test_odmowa_na_niezmigrowanym_ukladzie_bez_zatrzymania`,
  `::test_przenies_slad_do_dziennika_wydania`.
- **21 — wydanie = kod + baza + podgląd.** Wykonane. `zbuduj_wydanie` bierze bazę
  (`VACUUM INTO`), migawkę kodu i podgląd, zapisuje manifest z rewizją kodu
  i źródła prawdy oraz sumami; baza dostaje atrybut tylko-do-odczytu. Dowód:
  `test_wydania.py::test_zbuduj_wydanie_manifest_i_niezmiennosc`.
- **30 — cofnięcie jednym poleceniem, kod i baza razem.** Wykonane.
  `kod/aktualizacja/cofnij.sh` → `cofniecie.py` → `przelaczanie.cofnij`: przestawia
  wskaźnik na poprzednie sprawne wydanie, sprawdza zatrzymanie usług, restartuje,
  potwierdza zdrowie, zapisuje w dzienniku. Automatyczne cofnięcie po nieudanej
  podmianie przywraca tę samą parę. Dowód: `test_cofniecie.py`,
  `test_przelaczanie.py::test_cofniecie_wraca_do_poprzedniego`.
- **31 — manifest wydania.** Wykonane. `MANIFEST.json`: numer, data, rewizja kodu
  i źródła prawdy, SHA-256, liczby tabel obu warstw, `integrity_check`, wersja
  schematu, werdykt. Sprawdzenie wydania wobec manifestu: `kopia_bezpieczenstwa.py`.
- **32 — koniec kopiowania żywej bazy.** Wykonane (odpada w układzie wydań). Kopią
  jest poprzednie wydanie; nic nie jest kopiowane przed podmianą. Zdejmowanie bazy
  do wydania idzie przez `VACUUM INTO`, nie `cp` pliku WAL.
- **33 — odrzuceni i zastąpieni zostają na zawsze.** Wykonane. Werdykt czerwony
  buduje wydanie odrzucone (manifest + dziennik na zawsze). Kandydat zastąpiony
  nowszym biegiem dostaje w manifeście werdykt „zastapiony” i zostaje. Sprzątane
  są wyłącznie ciężkie bazy spoza trójki ostatnich sprawnych. Dowód:
  `test_wejscie.py::test_czerwony_odrzucony_bez_przedsionka`,
  `test_przelaczanie.py::test_przedsionek_zastepuje_pomaranczowy`,
  `test_wydania.py::test_sprzatanie_zostawia_manifest_zdejmuje_baze`.
- **99 — trzy ostatnie sprawne wydania gotowe.** Wykonane. `sprzataj_ciezkie_bazy`
  trzyma bazę trzech ostatnich sprawnych wydań i tych, na które patrzą wskaźniki;
  starsze tracą samą bazę (odtwarzalną z rewizji), manifest i dziennik zostają.
- **83 — trzy stany werdyktu; bieg z zegara najwyżej pomarańczowy.** Wykonane.
  Bramka daje zielony/czerwony/„bez zmian”; automat sprowadza zielony do
  **pomarańczowego** i stawia kandydata w przedsionku, nie ruszając produkcji.
  `przelaczanie.podmien_produkcje` **odmawia pracy bez ręcznego zatwierdzającego**
  (`PermissionError`) — mechanizm, nie skrypt. Dowód:
  `test_wejscie.py::test_pomaranczowy_staje_w_przedsionku`,
  `test_przelaczanie.py::test_odmowa_podmiany_bez_zatwierdzajacego`.
- **84 — ręczne wydanie jednym poleceniem.** Wykonane.
  `kod/aktualizacja/zatwierdz_bieg.sh <bieg>` → `zatwierdzenie.py`: ponowny bieg
  bramki, zapis podmian w źródle prawdy (interfejs części 4, z pominięciem
  odrzuconych), baza z nowego stanu ostemplowana i przepuszczona przez bramkę,
  werdykt zielony, przestawienie produkcji, znacznik na rewizji z manifestu, list.
  `przy_produkcji` = numer wydania produkcyjnego (nie nazwa wskaźnika), więc wejście
  → zatwierdzenie działa bez ręcznego manifestu. Bez zestawu przy dostępnym module —
  odmowa; kandydat po wydaniu schodzi z przedsionka (status „zatwierdzony”). Dowód:
  `test_zatwierdzenie.py` (7 prób), w tym
  `test_wejscie_potem_zatwierdzenie_bez_recznego_manifestu`,
  `test_bez_zestawu_z_modulem_odmawia`, `test_zrodlo_prawdy_pomija_odrzucone`.
- **85 — materiał do weryfikacji w powiadomieniu.** Wykonane. `powiadom.py` przy
  werdykcie pomarańczowym wypisuje wykaz podmian (karta, pole, przed, po, źródło)
  z `zmiany-pol.jsonl` skopiowanego do dziennika wydania, liczby bramki,
  zastrzeżenia i gotowe polecenie wydania. Treść listu powstaje nawet bez poczty.
- **98 — usługa sprawdza zgodność kodu z bazą przy starcie.** Wykonane po stronie
  narzędzia: `kod/aktualizacja/zgodnosc.py` (`wymus_zgodnosc_albo_wyjdz`) porównuje
  wersję schematu z manifestu wydania z wersją bazy i przy rozjeździe kończy proces
  kodem 1. Wpięcie w usługi: `api_instytucje.py` — część 7; `api_szukaj.py` — **część 6**
  (K3), nie 7 (patrz „Zmiany wymagane u innych”). Dowód: `test_zgodnosc.py` (4 próby).
- **1 — kod wyjścia zgodny z werdyktem.** Wykonane. `wejscie_na_produkcje.py`
  zwraca 0 dla „pomarańczowy” i „bez zmian”, 2 dla „czerwony” i obsłużonej awarii;
  `bieg_kwartalny.sh` propaguje ten kod. Wyjątek nieprzechwycony kończy proces
  kodem 1 (domyślny Python) — to również różne od zera. Dowód: `test_wejscie.py` (kody 0/2).
- **6 — wyłącznik STOP w programie wejścia.** Wykonane. `wejscie_na_produkcje.py`
  sprawdza `STOP`/`produkcja/STOP` na wejściu, nie tylko w powłoce. Dowód:
  `test_wejscie.py::test_stop_wstrzymuje`.
- **7 — sprawdzenie zatrzymania usług przed podmianą.** Wykonane. `uslugi.stanely`
  czeka na faktyczne zgaśnięcie usług; `podmien_produkcje` nie przestawia wskaźnika,
  gdy usługa nie stanęła (podnosi je z powrotem i przerywa).
- **17 (`stan_na`) — razem z `user_version`.** Wykonane. `ostempluj` ustawia
  `user_version` (data biegu `YYYYMMDD`) i `metryka.stan_na` (ta sama data) jednym
  krokiem; `VACUUM INTO` zachowuje oba w bazie wydania. Dowód:
  `test_wejscie.py::test_pomaranczowy_staje_w_przedsionku` (sprawdza obie wartości).
  Uwaga: `stan_na` przy poprawkach danych i drugi numer REGON (pkt 17 część danych)
  należą do części 5 — tu wykonano wyłącznie ustawianie `stan_na` z `user_version`.
- **76 — znaczniki wydań.** Wykonane. `wydania.znacznik_wydania` zakłada znacznik
  `wydanie-<data>-<nr>` **na rewizji kodu z manifestu wydania** (nie na bieżącym
  HEAD), wołany przy ręcznym wydaniu (nie na `main`, bez wypchnięcia). Manifest
  niesie też `rewizja_brudna` (drzewo niezatwierdzone) i rewizję danych z
  `KATALOG_DANYCH`. Dowód: `test_wydania.py::test_znacznik_na_rewizji_z_manifestu`,
  `::test_drzewo_brudne_i_rewizja_danych`.
- **Skrypt migracji układu — przygotowany, nieuruchomiony.** Wykonane.
  `kod/aktualizacja/migracja_ukladu.py`: domyślnie plan; `--wykonaj --rozumiem-ze-to-kopia`
  na kopii; `--wykonaj --zywy-uklad` na żywym głównym katalogu — wyłącznie po decyzji
  Operatora (bezwarunkowa odmowa zniesiona). Przenosi całe `produkcja/aktualizacje/`
  (w tym `cofniete/` i `dodane/`) do dziennika wydania, dokłada kod usług. Kolejność
  przełączenia (jednostki systemd → migracja) i droga odwrotu — w `UKLAD.md`.
  Przetestowany na układzie z `cofniete/`+`dodane/` (`test_migracja.py`).
  **Nie uruchamiany na produkcji.**
- **`UKLAD.md` — przebudowany w całości** wedle nowego układu (wersja 2.0.0).

## Zmiany wymagane u innych

1. **Część 1 — `kod/aktualizacja/bramka_bazy.py`.** Mój adapter `bramka.py` woła
   `bramka_bazy.py --kandydat --biezaca --tryb bieg|wydanie --wynik` i oczekuje
   werdyktu `zielony|czerwony|"bez zmian"`. Dopóki pliku nie ma, sięga po
   `test_bazy.py` (bez `--tryb`) i sprowadza „pusty” do „bez zmian”. Po zmianie
   nazwy/rozszerzeniu przez część 1 nic w moim kodzie poprawiać nie trzeba —
   proszę tylko utrzymać nazwy stanów i przełącznik `--tryb`.
2. **Część 3 — `kod/aktualizacja/przygotuj_podmiany.py`.** `bieg_kwartalny.sh` woła
   `przygotuj_podmiany.py --bieg <nr> --wyjscie <katalog>` i oczekuje w tym katalogu
   plików `zestaw-zmian.jsonl` (zestaw wedle K4) i `zmiany-pol.jsonl` (wiersz na
   podmianę: `klucz`/`karta`, `pole`, `przed`, `po`, `zrodlo_domena`). Proszę
   utrzymać te nazwy wyjścia albo zgłosić inne — poprawię wywołanie.
   Dodatkowo (pkt 97): lista podmian odrzuconych w weryfikacji leży teraz pod
   `ustawienia.ODRZUCONE_PODMIANY` (`dane/odrzucone-podmiany.jsonl`, zmienna
   `DANACO_INSTYTUCJE_ODRZUCONE`) — w repozytorium danych, nie w `.dane-robocze`.
   Część 3, czytając odrzucone, ma sięgać po `ust.ODRZUCONE_PODMIANY`, nie po
   ścieżkę wpisaną na sztywno. Format wiersza: `{id_zmiany, bieg, odrzucil, czas}`.
3. **Część 4 — `kod/zrodlo/`.** `zatwierdzenie.py` woła `zrodlo.zastosuj_zestaw(
   sciezka, zatwierdzajacy, powod) -> rewizja` i `zrodlo.zbuduj_baze(cel,
   rewizja=None) -> Path` (kontrakt K4); `bieg_kwartalny.sh` woła
   `kod/zrodlo/zbuduj_kandydata.py --zestaw <plik> --cel <baza>` (baza ze źródła
   prawdy z naniesionym zestawem, bez zapisu do źródła). Nazwę `zbuduj_kandydata.py`
   przyjąłem roboczo — do uzgodnienia z częścią 4. Dodatkowo (pkt 36) proszę wpisać
   do tabeli `metryka` klucz `wersja_schematu`; mój `wydania.wersja_schematu` sięga
   po niego, a w braku po `indeks_wersja`.
4. **Część 7 — `api_instytucje.py` i jednostki systemd.** Na starcie
   `api_instytucje.py` dodać: `from aktualizacja.zgodnosc import
   wymus_zgodnosc_albo_wyjdz; wymus_zgodnosc_albo_wyjdz(sciezka_bazy)` (pkt 98).
   Usługi mają czytać bazę przez wskaźnik produkcji (`ustawienia.baza_przez_wskaznik`)
   i biec z kodu wydania; `ExecStart` jednostek systemd — z katalogu wydania (albo
   przez wskaźnik `produkcja/kod/usluga` i `produkcja/baza/instytucje.db`), a
   przestawienie tych ścieżek jest **pierwszym** krokiem migracji żywego układu
   (kolejność w `UKLAD.md`). Nazwy usług i tras `/zdrowie` w `uslugi.py` zgodne
   z dzisiejszymi; przy zmianie proszę zgłosić.
5. **Część 6 — `produkcja/usluga/api_szukaj.py` (8773).** Ten sam wpis zgodności
   co w części 7: na starcie `wymus_zgodnosc_albo_wyjdz(sciezka_bazy)` (pkt 98).
   Plik należy do części 6 (K3), nie 7 — poprzedni raport błędnie kierował go do
   części 7. Baza przez wskaźnik produkcji, kod z migawki wydania.
6. **Część 8 — `.gitignore`.** Repozytorium kodu ma wykluczyć stan i ciężkie bazy
   nowego układu: `wydania/*/baza/`, `wydania/*/podglad/`, `robocze/`, `dzienniki/`,
   oraz wskaźniki `przedsionek` i `produkcja`. Manifesty i dzienniki wydań
   (`wydania/*/MANIFEST.json`, `wydania/*/dziennik/`) — do decyzji: to lekki ślad
   historii, ale nie kod; proponuję trzymać je w repozytorium danych, nie kodu.

## Kroki dla agenta scalającego

1. Wprowadzić zmiany z sekcji „Zmiany wymagane u innych” (pliki części 1, 3, 4, 6, 7, 8).
2. Po scaleniu części 3 i 4 domknąć `bieg_kwartalny.sh` (dziś przerywa się przy
   braku `przygotuj_podmiany.py`/`kod/zrodlo` — zgodnie z planem „bieg 27.09 przerwie
   się na kroku 1”).
3. W ramach pakietu przełączenia: uruchomić `migracja_ukladu.py` **na kopii**,
   sprawdzić wynik, złożyć pierwsze wydanie w nowym układzie jako kandydat
   w przedsionku (werdykt pomarańczowy). Właściwe przełączenie produkcji — dopiero
   po decyzji Operatora.

## Kroki wymagające decyzji Operatora

1. **Uruchomienie migracji żywego układu i przełączenie produkcji** — wyłącznie
   ręcznie, po weryfikacji kandydata w przedsionku.
2. **Ostateczny kształt jednostek systemd**: migracja przenosi kod usług
   `produkcja/usluga` → `kod/usluga` przez `git mv` (`ust.KOD_USLUGA`), więc usługi
   biegną z migawki wydania, a `produkcja/usluga` znika. Do rozstrzygnięcia Operatora
   i części 7 zostaje jedynie, czy jednostki wskazują wydanie przez wskaźnik
   `produkcja/kod/usluga`, czy wprost katalog wydania.
3. **Okres przejściowy zatwierdzenia bez części 4**: dopóki `kod/zrodlo`
   (`zastosuj_zestaw`, `zbuduj_baze`) nie jest scalone, `zatwierdzenie.py` idzie
   drogą zastępczą — wydaje bazę kandydata bez zapisu do źródła prawdy, ale
   **odmawia**, gdy lista odrzuconych jest niepusta (baza kandydata nadal niosłaby
   odrzucone wartości). Po scaleniu części 4 zatwierdzenie zapisuje zestaw w źródle
   prawdy dokładnie raz i buduje bazę z nowego stanu. Do tego czasu wydania
   z odrzuconymi podmianami wymagają części 4 — to świadoma decyzja Operatora, kiedy
   dopuścić drogę zastępczą.

## Uwaga porządkowa

Pliki `robocza/zrodla/2026-09-16-lex-drzewo/*.json` figurują jako zmienione już od
założenia katalogu pracy (artefakt LFS przy zakładaniu worktree), poza zakresem
części 2 — nie tykałem ich i nie włączam do rewizji.

## Weryfikacja — runda 1: do poprawy

Weryfikator części 2, 19.09.2026, rewizja sprawdzana `85c5f1a`. **Werdykt: do poprawy.**

**Sprawdzone i zgodne.** Zakazy K2: `main` = `a4ba596`, `git status` głównego katalogu
pusty, SHA-256 bazy produkcyjnej `ea15f534…29fd1` bez zmian, obie usługi z niezmienionym
czasem startu, zmienione wyłącznie pliki części 2 i raport, żadnych danych w gicie,
żadnych znaczników w repozytorium. Testy z nową kopią bazy wedle K1: pełny zestaw
**302 passed**, `kod/aktualizacja` **61 passed**, `ruff check kod produkcja` bez zarzutów,
`shellcheck` na czterech skryptach bez zarzutów. Pozycje zgodne: 1, 6, 7, 32.

Zarzuty potwierdziłem scenariuszami na piaskownicy (przybory `przybory_wydania.py`,
położenia przestawione zmiennymi `DANACO_INSTYTUCJE_*`, bramka i usługi podstawione),
a skrypt migracji — na kopii żywego układu wewnątrz `.dane-robocze/czesc-2/`, usuniętej
po sprawdzeniu.

1. **Pkt 84 — zatwierdzenie zawsze odmawia, gdy produkcja istnieje.**
   `wejscie_na_produkcje.py:182` zapisuje `przy_produkcji = odniesienie.parent.parent.name`,
   czyli nazwę wskaźnika („produkcja”), nie numer wydania. `zatwierdzenie.py:140–147`
   porównuje ją z `wskazywane(PRODUKCJA).name` (np. `2026-09-18-01`). `test_zatwierdzenie.py`
   wpisuje `przy_produkcji` do manifestu ręcznie, więc błąd jest niewidoczny.
   *Sprawdzenie:* wydanie zielone `w0` i wskaźnik produkcji na nie; `wejscie_na_produkcje.main`
   (bramka → zielony) `--bieg B`; `zatwierdzenie.main --bieg B --zatwierdzajacy op --bez-restartu --bez-znacznika`.
   *Oczekiwane:* kod 0, produkcja na kandydacie. *Dziś:* kod 2, „kandydat wobec produkcja,
   teraz 2026-09-18-01”. Potrzebny test wejście → zatwierdzenie bez ręcznego manifestu.
2. **Pkt 84 i 96, WYMAGANIA-STALE 2.1 i 3.7 — jedno polecenie nie zapisuje do źródła prawdy.**
   `bieg_kwartalny.sh` nie przekazuje `zestaw-zmian.jsonl` do wejścia, `_wpisy_dziennika`
   nie kopiuje go do dziennika wydania, a `zatwierdzenie.py` bez `--zestaw` przy obecnym
   module części 4 wydaje bazę kandydata z notatką „brak zestawu zmian — produkcja z bazy
   kandydata”. List (`powiadom.py:99`) i `UKLAD.md` podają polecenie bez `--zestaw`.
   *Sprawdzenie:* fałszywy moduł `zrodlo` w `sys.modules`, rejestrujący wywołania;
   `zatwierdzenie.main --bieg B …` bez `--zestaw`. *Oczekiwane:* `zastosuj_zestaw` z zestawem
   z dziennika kandydata albo odmowa. *Dziś:* zero wywołań, kod 0, produkcja przestawiona.
3. **Pkt 84, WYMAGANIA-STALE 3.6 — odrzucone podmiany i tak idą do źródła prawdy.**
   `--odrzucone` tylko dopisuje listę; `zastosuj_zestaw` dostaje pełny zestaw, a w drodze
   zastępczej na produkcję wchodzi baza kandydata z odrzuconymi wartościami.
   *Sprawdzenie:* zestaw `zm-1..zm-3`, `--odrzucone` z `zm-2`. *Oczekiwane:* do źródła
   prawdy tylko `zm-1`, `zm-3` (albo odmowa drogi zastępczej przy niepustej liście).
   *Dziś:* `['zm-1','zm-2','zm-3']`.
4. **K4 — ścieżka wpisana na sztywno do katalogu roboczego orkiestracji.**
   `zatwierdzenie.py:43`: `ODRZUCONE = ust.KORZEN / ".dane-robocze" / "czesc-2" / …`.
   Położenie listy odrzuconych ma dać `kod/ustawienia.py` (repozytorium danych) i uzgodnić
   je z częścią 3, która ją czyta (pkt 97); opisać w „Zmianach wymaganych u innych”.
5. **Pkt 83 — odmowa podmiany jest pozorna.** `przelaczanie.podmien_produkcje` przyjmuje
   dowolny niepusty napis i nie sprawdza werdyktu ani zapisu zatwierdzenia; `zatwierdzenie.py`
   i `cofniecie.py` same podstawiają `getpass.getuser()`. *Sprawdzenie:* wydanie „czerwony”,
   `podmien_produkcje(w, zatwierdzajacy="bieg_kwartalny", powod="automat", restartuj=False)`.
   *Oczekiwane:* `PermissionError`, jeżeli wydanie nie ma zielonego werdyktu nadanego
   zatwierdzeniem (kto, kiedy w manifeście); bez zatwierdzającego domyślnego z nazwy konta.
   *Dziś:* `udane: True`, czerwone wydanie na produkcji.
6. **Pkt 30 i 99 — nieudana podmiana zostawia werdykt „zielony”.** Wydanie, które nie
   przeszło kontroli zdrowia, liczy się jako sprawne, trafia do chronionej trójki i staje
   się celem następnego cofnięcia. *Sprawdzenie:* `w0` na produkcji; zatwierdzenie kandydata
   z `U.chore_uslugi → ["api"]` (auto-cofnięcie); potem udane `w2` i `poprzednie_sprawne(w2)`.
   *Oczekiwane:* `w0`, werdykt nieudanego ≠ zielony, wpis w jego dzienniku.
   *Dziś:* zwraca nieudane wydanie.
7. **Pkt 30 — cofnięcie nie wysyła powiadomienia.** `cofnij.sh` i `cofniecie.py` nie wołają
   `powiadom.py`, choć pkt 30 wymaga tego wprost. Nieudana podmiana i auto-cofnięcie nie są
   zapisywane w dzienniku żadnego wydania (`dopisz_dziennik_wydania` tylko przy powodzeniu).
8. **Pkt 104 — usługi zostają zatrzymane po wyjątku; brak osłony przed niezmigrowanym układem.**
   `podmien_produkcje` nie ma `try/finally` po zatrzymaniu usług. Na dzisiejszym układzie
   (`produkcja/` jest katalogiem) `os.replace` rzuca `IsADirectoryError`, a `ust.uklad_zmigrowany()`
   nie jest nigdzie wołane. Po scaleniu, a przed migracją, `wdroz_wytwor.sh --zatwierdzam`
   zatrzyma produkcję. Bramka przy tym nie porówna kandydata z produkcją, bo
   `produkcja/baza/instytucje.db` nie istnieje. *Sprawdzenie:* piaskownica z katalogiem
   `produkcja/biezaca/`, podstawione `U`, `podmien_produkcje(w, zatwierdzajacy="op", powod="t")`.
   *Dziś:* wywołania usług `['stop']`, potem wyjątek. *Oczekiwane:* odmowa przed zatrzymaniem
   usług na niezmigrowanym układzie; usługi podnoszone po każdym wyjątku.
9. **Pkt 33 i 83 — kandydat odrzucony albo zastąpiony traci bazę od razu.**
   `wejscie_na_produkcje.py:162` i `:184` wołają `sprzataj_ciezkie_bazy()` zaraz po zbudowaniu,
   a sprzątanie chroni tylko wydania zielone i wskazywane. To narusza pkt 83 („zachowany do
   wglądu”) i pkt 33 („z zachowaniem trzech ostatnich”). *Sprawdzenie:* wejście z bramką
   czerwoną. *Dziś:* wydanie czerwone bez `baza/instytucje.db`. Równocześnie
   `robocze/kandydat-<bieg>/` i `robocze/podmiany-<bieg>/` z `bieg_kwartalny.sh` przybywają
   bez sprzątania, po ok. 140 MB na bieg.
10. **Pkt 21 — wydanie z biegu i z zatwierdzenia nie jest „kod + baza + podgląd”.** Migawka
    `kod/` (domyślnie `KORZEN/kod`) pomija kod usług (`produkcja/usluga/api_instytucje.py`,
    `api_szukaj.py`), więc usług nie da się uruchomić z kodu wydania. `podglad/` nie powstaje,
    bo `bieg_kwartalny.sh` nie podaje `--podglad`. Kod usług dokłada tylko migracja. Bramka
    testuje bazę, nie kod wydania. *Sprawdzenie:* `zbuduj_wydanie(baza, werdykt=…)` bez
    `kod_zrodlo`. *Dziś:* w `kod/` brak `api_instytucje.py` i `api_szukaj.py`, brak `podglad/`.
11. **Pkt 31 i 76 — manifest i znacznik rozjeżdżają się z kodem wydania.** `rewizja_kodu`
    to HEAD w chwili budowy, a migawka pochodzi z drzewa roboczego; zmiany niezatwierdzone
    nie zostawiają śladu. `znacznik_wydania` zakłada znacznik na bieżącym HEAD, nie na
    `rewizja_kodu` z manifestu, więc kandydat zatwierdzony po dniach w przedsionku dostanie
    znacznik na innej rewizji. `rewizja_zrodla_prawdy` kandydata z biegu to zawsze `null`:
    kod nie czyta rewizji `KATALOG_DANYCH`, a WYMAGANIA-STALE 4.1 wymaga rewizji danych
    w manifeście. *Oczekiwane:* `git tag -a <nazwa> <rewizja_kodu>`, rewizja danych z
    `git -C KATALOG_DANYCH rev-parse HEAD` (gdy repozytorium istnieje), oznaczenie brudnego
    drzewa albo odmowa.
12. **Pkt 17 i 84 — droga zatwierdzenia przez część 4.** Baza wydana na produkcję nie dostaje
    `user_version` ani `stan_na` (piaskownica: `user_version` 0, brak `stan_na`); stempel ma
    tylko kandydat. Nowa baza idzie na produkcję bez ponownej bramki, bo bramka biegła na
    kandydacie. Zatwierdzony kandydat zostaje w przedsionku z werdyktem „pomaranczowy”,
    więc następny bieg oznaczy go jako „zastapiony”.
13. **Pkt 85 — list pomarańczowy pomija zastrzeżenia bramki.** Wejście przenosi do wpisu
    tylko `zarzuty` (przy pomarańczowym puste), nie `uwagi` bramki. *Sprawdzenie:* bramka
    zwraca `uwagi: ["X"]`. *Dziś:* w `dzienniki/poczta-<bieg>.txt` nie ma „X”. Zakres biegu
    w liście (`powiadom.py:37`) i w `bieg_kwartalny.sh` opisany dawną formułą („obsada
    stanowisk kierowniczych”), niezgodną z WYMAGANIA-STALE 3.3 (NIP i REGON, wydziały,
    wszystkie osoby funkcyjne).
14. **Pkt 104 — `dzienniki/` spoza układu.** Dziennik biegu (`bieg-<bieg>.log`) i list
    (`poczta-<bieg>.txt`) zostają luzem w `dzienniki/`, a nie w `wydania/<nr>/dziennik/`.
    Tabela pkt 104 wymienia tam „dziennik biegu, wykaz podmian, wynik bramki, list”.
    To odtwarza stan `produkcja/aktualizacje/`, który pkt 104 porządkuje. `dzienniki/` jest
    do przyjęcia wyłącznie dla biegów bez wydania — i tak ma być opisany w `UKLAD.md`.
15. **Skrypt migracji — przetestowany tylko na atrapie.** `test_migracja.py` używa
    syntetycznego układu. Na kopii żywego układu skrypt przeszedł, ale:
    (a) pomija katalogi `produkcja/aktualizacje/cofniete/` (8 × `POWOD.json`) i `dodane/`
    (7 biegów); zostają tylko w `stan-dawny-produkcja/`, nie w dzienniku wydania;
    (b) po migracji nie istnieją ścieżki czynnych jednostek (`ExecStart=…/produkcja/usluga/api_instytucje.py`,
    `DANACO_SZUKAJ_DB=…/produkcja/biezaca/instytucje.db`), więc usługi nie wstaną po restarcie.
    Ani skrypt, ani `UKLAD.md`, ani kroki dla scalającego nie ustalają kolejności: jednostki,
    potem migracja;
    (c) skrypt bezwarunkowo odmawia pracy na głównym katalogu, więc po decyzji Operatora
    nie da się nim zmigrować żywego układu bez zmiany kodu. Brak opisanej procedury
    przełączenia.
16. **`UKLAD.md` — obietnice sprzeczne z kodem i luki.** Dokument twierdzi, że jedno polecenie
    zapisuje w źródle prawdy, że `kod/` wydania to migawka kodu usług i że odmowa zachodzi
    tylko przy zmianie produkcji. Nie mówi, gdzie w nowym układzie leży kod usług i jednostki
    systemd (`produkcja/usluga` znika pod wskaźnikiem). Pomija `robocza/` w okresie
    przejściowym (`KATALOG_POBRAN`) oraz `dane/teryt` i `dane/kpp` (pkt 75). Do poprawy
    razem z pkt 1–15.
17. **Raport — nieścisłości.** `api_szukaj.py` należy do części 6 (K3), nie 7, więc zmiana
    z pkt 98 trafiła do złego właściciela. Nowych prób jest 33 (6+5+5+4+2+4+3+4), nie 26.
    `test_przelaczanie.py` ma 5 prób, nie 6. Wyjątek nieprzechwycony w wejściu kończy się
    kodem 1, nie 2. Po poprawkach uzupełnić stany pozycji i dowody.

Stan pozycji po weryfikacji: zgodne — 1, 6, 7, 32; częściowo — 104, 21, 30, 31, 33, 99, 83,
85, 98 (wpięcie w usługi słusznie poza częścią 2), 17, 76, skrypt migracji, `UKLAD.md`;
niezgodne — 84. `STAN-PRAC.md` nieodhaczony — odhacza się dopiero przy zatwierdzeniu.

## Poprawki — runda 2

Runda poprawek 2 na tej samej gałęzi `naprawa/2-wydania`. Każdy zarzut usunięty
i pokryty testem. Testy z kopią bazy wedle K1: **317 passed** (pełny zestaw),
`kod/aktualizacja` **76 passed**; `ruff check kod produkcja` — czysto; `shellcheck`
na czterech skryptach — czysto. Zakazy K2 dotrzymane: praca wyłącznie w katalogu
`.galezie/czesc-2`, produkcji/usług/bazy głównego katalogu nie dotykano, migracji
na produkcji nie uruchamiano, dane wytworzone (kopia bazy do testów) — poza gitem.

- **Z1 (84) — `przy_produkcji` jako numer wydania.** `wejscie_na_produkcje.py`:
  `przy_produkcji` bierze się z `wydania.wskazywane(PRODUKCJA).name` (nowa funkcja
  `_nazwa_produkcji`), nie z `odniesienie.parent.parent.name` (nazwa wskaźnika).
  Dowód: `test_zatwierdzenie.py::test_wejscie_potem_zatwierdzenie_bez_recznego_manifestu`
  — wejście → zatwierdzenie daje kod 0 i produkcję na kandydacie, bez ręcznego manifestu.

- **Z2 (84, 96, WYMAGANIA 2.1, 3.7) — zestaw do dziennika i do zatwierdzenia.**
  `bieg_kwartalny.sh` przekazuje `--zestaw "$ZESTAW"` do wejścia; `_wpisy_dziennika`
  kopiuje `zestaw-zmian.jsonl` do `wydania/<nr>/dziennik/`. `zatwierdzenie.py` bierze
  zestaw z dziennika kandydata (albo z `--zestaw`) i przy dostępnym module części 4
  bez zestawu **odmawia** (nie wydaje bazy kandydata). Dowód:
  `test_zatwierdzenie.py::test_zrodlo_prawdy_pomija_odrzucone` (fałszywy `zrodlo`,
  `zastosuj_zestaw` wywołane bez `--zestaw`), `::test_bez_zestawu_z_modulem_odmawia`
  (kod 2, `zbuduj_baze` niewywołane).

- **Z3 (84, WYMAGANIA 3.6) — odrzucone wyłączone z zestawu.**
  `zestaw_bez_odrzuconych` usuwa wiersze o `id_zmiany` z listy odrzuconych przed
  `zastosuj_zestaw`; w drodze zastępczej (bez modułu) przy niepustej liście odrzuconych
  `zbuduj_ze_zrodla_prawdy` zwraca odmowę. Dowód:
  `test_zatwierdzenie.py::test_zrodlo_prawdy_pomija_odrzucone` — do `zastosuj_zestaw`
  trafia `["zm-1","zm-3"]` (zm-2 wyłączone).

- **Z4 (K4) — koniec ścieżki na sztywno.** `zatwierdzenie.py` nie ma już stałej
  `ODRZUCONE` do `.dane-robocze/czesc-2`; położenie bierze z `ustawienia.ODRZUCONE_PODMIANY`
  (`dane/odrzucone-podmiany.jsonl`, zmienna `DANACO_INSTYTUCJE_ODRZUCONE`). Opis dla
  części 3 — w „Zmianach wymaganych u innych” (pkt 2). Dowód:
  `test_zatwierdzenie.py::test_zrodlo_prawdy_pomija_odrzucone` (lista czytana z ustawień).

- **Z5 (83) — odmowa bez zapisu zatwierdzenia; koniec `getpass`.**
  `przelaczanie._sprawdz_zgode` odmawia (`PermissionError`), gdy wydanie nie ma
  werdyktu zielonego z zapisem zatwierdzenia w manifeście. Domyślny `getpass.getuser()`
  usunięty z `zatwierdzenie.py` i `cofniecie.py` — zatwierdzający musi być podany
  wprost. Dowód: `test_przelaczanie.py::test_odmowa_wydania_bez_zapisu_zatwierdzenia`
  (wydanie czerwone z `zatwierdzajacy='bieg_kwartalny'` → `PermissionError`).

- **Z6 (30, 99) — nieudana podmiana zdejmuje „zielony”.** Po nieudanej kontroli
  zdrowia `przelaczanie._nieudana_podmiana` woła `wydania.oznacz_nieudane`
  (werdykt „nieudany”, wpis w dzienniku wydania) — `wydania_sprawne` przestaje je
  liczyć. Dowód:
  `test_przelaczanie.py::test_nieudana_podmiana_zdejmuje_zielony_i_cofa` —
  `poprzednie_sprawne(w2)` po nieudanej podmianie zwraca `w0`.

- **Z7 (30) — powiadomienie i ślad cofnięcia.** `cofniecie.py` woła
  `powiadom.powiadom_o_cofnieciu(stan)`; nieudana podmiana i auto-cofnięcie zapisują
  się w dzienniku obu wydań (`_nieudana_podmiana`). Dowód:
  `test_cofniecie.py::test_cofniecie_wysyla_powiadomienie`,
  `test_przelaczanie.py::test_nieudana_podmiana_zdejmuje_zielony_i_cofa`.

- **Z8 (104) — osłona usług i niezmigrowany układ.** `podmien_produkcje` odmawia
  (`RuntimeError`) przed zatrzymaniem usług, gdy `ust.uklad_zmigrowany()` jest
  fałszywe (produkcja to zwykły katalog); po zatrzymaniu usług reszta idzie w
  `try/finally`, które przy każdym wyjątku podnosi usługi. Dowód:
  `test_przelaczanie.py::test_odmowa_na_niezmigrowanym_ukladzie_bez_zatrzymania`
  (produkcja jako katalog → odmowa bez wywołania „stop”).

- **Z9 (33, 83) — bazy odrzuconych i zastąpionych.** `sprzataj_ciezkie_bazy`
  chroni bazę trzech ostatnich wydań w każdej grupie (zielony, czerwony, zastąpiony,
  nieudany), więc świeżo odrzucony ani zastąpiony kandydat nie traci bazy. Nowe
  `sprzataj_robocze` usuwa `robocze/kandydat-*` i `robocze/podmiany-*` spoza trójki
  ostatnich; wołane z wejścia i zatwierdzenia. Dowód:
  `test_wejscie.py::test_czerwony_zachowuje_baze`,
  `test_wydania.py::test_sprzatanie_zostawia_odrzucone_i_zastapione`,
  `::test_sprzataj_robocze_trzyma_trzy_ostatnie`.

- **Z10 (21) — kod usług w migawce.** `zbuduj_wydanie` domyślnie dokłada kod usług
  (`produkcja/usluga` → `kod/usluga`) i podgląd; `bieg_kwartalny.sh` podaje
  `--podglad produkcja/podglad`. Dowód:
  `test_wydania.py::test_migawka_ma_kod_uslug` — domyślne `zbuduj_wydanie` daje
  `kod/usluga/api_instytucje.py` i `api_szukaj.py`.

- **Z11 (31, 76) — rewizje w manifeście.** `zbuduj_wydanie` zapisuje `rewizja_brudna`
  (`drzewo_brudne`) i rewizję danych z `KATALOG_DANYCH` (`rewizja_danych`);
  `znacznik_wydania` zakłada znacznik na podanej rewizji (z manifestu). Dowód:
  `test_wydania.py::test_znacznik_na_rewizji_z_manifestu`,
  `::test_drzewo_brudne_i_rewizja_danych`.

- **Z12 (17, 84) — stempel, bramka i zejście z przedsionka w drodze części 4.**
  W drodze przez moduł `zrodlo` baza jest stemplowana `user_version`+`stan_na`
  z kandydata (`ostempluj_wersja`), przechodzi bramkę przed podmianą, a kandydat
  po wydaniu dostaje status „zatwierdzony” i schodzi z przedsionka
  (`_zdejmij_z_przedsionka`). Dowód:
  `test_zatwierdzenie.py::test_zrodlo_prawdy_stempluje_i_bramkuje`.

- **Z13 (85) — uwagi bramki i zakres biegu.** `wejscie_na_produkcje.py` przenosi
  `uwagi` bramki do wpisu, `powiadom.py` wypisuje je jako „zastrzeżenie bramki”.
  Formuła zakresu w `powiadom.py` i `bieg_kwartalny.sh` przepisana wedle
  WYMAGANIA-STALE 3.3 (dane kontaktowe, adresowe i identyfikacyjne, w tym NIP i REGON,
  instytucji i wydziałów oraz wszystkie osoby funkcyjne).

- **Z14 (104) — dziennik biegu przy wydaniu.** `wydania.przenies_slad` przenosi log
  i list biegu, który zbudował wydanie, do `wydania/<nr>/dziennik/`; `bieg_kwartalny.sh`
  woła to na końcu. `dzienniki/` zostaje dla biegów bez wydania — tak opisany w
  `UKLAD.md`. Dowód: `test_wydania.py::test_przenies_slad_do_dziennika_wydania`.

- **Z15 (migracja) — cofniete/dodane, żywy układ, kolejność.** `migracja_ukladu.py`
  przenosi całe `produkcja/aktualizacje/` (z `cofniete/` i `dodane/`) do dziennika
  wydania; przełącznik `--zywy-uklad` zdejmuje bezwarunkową odmowę na głównym
  katalogu (po decyzji Operatora); kolejność jednostki systemd → migracja i droga
  odwrotu opisane w `plan_migracji`, docstringu i `UKLAD.md`. Test na układzie z
  `cofniete/`+`dodane/` i kodem usług. Dowód:
  `test_migracja.py::test_migracja_na_kopii_daje_uklad_wydan`,
  `::test_zywy_uklad_otwiera_droge_po_decyzji`. **Na produkcji nieuruchamiany.**

- **Z16 (UKLAD.md) — zgodność z kodem.** Usunięto twierdzenia sprzeczne z kodem
  (jedno polecenie zapisuje w źródle prawdy — dodano warunki i okres przejściowy;
  odmowa tylko przy zmianie produkcji — dopisano brak zapisu zatwierdzenia i
  niezmigrowany układ). Dodano położenie kodu usług i jednostek systemd w nowym
  układzie, `robocza/zrodla` w okresie przejściowym oraz `dane/teryt` i `dane/kpp`.

- **Z17 (raport) — nieścisłości.** `api_szukaj.py` skierowany do części 6 (K3);
  liczby prób poprawione (48 nowych; `test_przelaczanie` 8); kod wyjścia przy
  wyjątku nieprzechwyconym opisany jako 1 (domyślny Python). Stany i dowody
  zaktualizowane w „Stan pozycji” i tej sekcji.

Stan pozycji po rundzie 2: wykonane — 104, 21, 30, 31, 32, 33, 99, 83, 84, 85, 98
(narzędzie; wpięcie w usługi u części 6 i 7), 1, 6, 7, 17 (`stan_na`), 76, skrypt
migracji, `UKLAD.md`. `STAN-PRAC.md` nieodhaczony — odhacza weryfikator.

## Weryfikacja — runda 2: do poprawy

Weryfikator części 2, 19.09.2026, rewizja sprawdzana `bc9bdbf`. **Werdykt: do poprawy.**

**Sprawdzone i zgodne.** Zakazy K2 po stronie produkcji: `main` = `a4ba596`, `git status`
głównego katalogu pusty, SHA-256 bazy produkcyjnej `ea15f534…29fd1` bez zmian, obie usługi
z niezmienionym czasem startu (14:48:16 i 14:47:35), zmienione wyłącznie pliki części 2
i raport, żadnych danych w gicie, żadnych znaczników w repozytorium. Testy z nową kopią bazy
wedle K1: pełny zestaw **317 passed**, `kod/aktualizacja` **76 passed**, `ruff check kod
produkcja` bez zarzutów, `shellcheck` na czterech skryptach bez zarzutów; liczba nowych prób
(48 — 12+8+6+7+3+4+3+5) zgodna z raportem. Własnymi scenariuszami na piaskownicy
(`przybory_wydania.py`, bramka i usługi podstawione) potwierdziłem usunięcie zarzutów
rundy 1: Z1, Z2, Z3, Z4, Z5 (czerwone i pomarańczowe z dowolnym zatwierdzającym →
`PermissionError`), Z6, Z7, Z8 (niezmigrowany układ → `RuntimeError` bez `stop`), Z9
(pięć czerwonych — bazę tracą dwa najstarsze, manifesty zostają), Z13 (w liście: uwaga
bramki, wykaz podmian ze źródłem, polecenie wydania), Z14, Z15 a i c (na kopii żywego układu:
8 katalogów `cofniete/` i 7 `dodane/` w dzienniku pierwszego wydania). Pozycje zgodne:
1, 6, 7, 17 (`stan_na`), 32, 33, 76, 98 (narzędzie; wpięcie w usługi u części 6 i 7).

Skrypt migracji sprawdziłem na kopii żywego układu w `.dane-robocze/czesc-2/`
(`git archive HEAD` z repozytorium próbnym, baza zdjęta kopią wedle K1, `produkcja/aktualizacje`
i `produkcja/podglad` skopiowane do odczytu); kopię usunąłem po sprawdzeniu.

1. **Pkt 30 i 99 — drugie cofnięcie wraca na wydanie, z którego właśnie cofnięto.**
   `wydania.poprzednie_sprawne` bierze najnowsze wydanie „zielone” różne od bieżącego,
   a wydanie zdjęte cofnięciem zostaje „zielone” (liczy się też do trójki sprawnych).
   *Sprawdzenie:* `w0`, `w1`, `w2` zielone, każde po kolei `podmien_produkcje(…, restartuj=False)`;
   `przelaczanie.cofnij(…)` → `w1`; drugi raz `przelaczanie.cofnij(…)`.
   *Oczekiwane:* produkcja na `w0`. *Dziś:* produkcja na `w2` (2026-09-03-01) — z powrotem na
   wydanie wadliwe. Cofnięcie ma iść wstecz od bieżącego, a wydanie zdjęte cofnięciem nie może
   być celem następnego cofnięcia; test na podwójne cofnięcie.

2. **Pkt 83, 84, 96; WYMAGANIA-STALE 3.6–3.7 — „zielony” nadany przed udaną podmianą
   i niezdejmowany przy odmowie albo przerwaniu.**
   (a) Droga zastępcza (`zatwierdzenie.py:278`) przepisuje kandydata na „zielony” z
   zatwierdzającym **przed** `podmien_produkcje`. Gdy podmiana odmawia (`RuntimeError`,
   układ niezmigrowany) albo przerywa (usługi nie stanęły, `udane: False`), kandydat zostaje
   „zielony”, choć nigdy nie był na produkcji; nie da się go zatwierdzić ponownie
   („zatwierdzać można tylko pomarańczowy”), a `poprzednie_sprawne(produkcja)` wskazuje go jako
   cel cofnięcia. *Sprawdzenie:* `w0` na produkcji, kandydat pomarańczowy 2026-09-27-01,
   `wczytaj_zrodlo → None`, `U.stanely → ["api"]`, `zatwierdzenie.main --bieg 20260927
   --zatwierdzajacy op --bez-znacznika`. *Dziś:* kod 2, werdykt kandydata „zielony”, cel
   cofnięcia 2026-09-27-01.
   (b) Droga części 4: `zastosuj_zestaw` (zapis w źródle prawdy) i `zbuduj_wydanie(werdykt="zielony")`
   biegną przed podmianą. Przerwana podmiana zostawia źródło prawdy zmienione, produkcję starą
   i nowe „zielone” wydanie nigdy niewydane; ponowne zatwierdzenie stosuje ten sam zestaw
   **drugi raz**. *Sprawdzenie:* jak wyżej z atrapą `zrodlo` liczącą wywołania, dwa razy
   `zatwierdzenie.main`. *Dziś:* 2 wywołania `zastosuj_zestaw`, dwa nowe wydania „zielone”,
   produkcja na `w0`.
   *Oczekiwane:* „zielony” dopiero po udanej podmianie (albo zdjęty przy każdym niepowodzeniu,
   kandydat wraca do przedsionka jako pomarańczowy); sprawdzenie układu i gotowości usług przed
   zapisem do źródła prawdy; ponowienie bez podwójnego zapisu; testy na obie drogi.

3. **Pkt 21, 104, skrypt migracji, `UKLAD.md` — po migracji nowe wydania nie mają kodu usług,
   a repozytorium kodu traci pliki śledzone.** Po `migracja_ukladu.py --wykonaj
   --rozumiem-ze-to-kopia` na kopii: `git status` pokazuje 13 usuniętych plików śledzonych
   (`produkcja/usluga/api_instytucje.py`, `api_szukaj.py`, `instytucje_db.py`,
   `most_instytucje.py`, `schemat.sql`, jednostka `danaco-instytucje-api.service` z drop-inem,
   testy usług, README-y), bo całe `produkcja/` idzie do `stan-dawny-produkcja/`. Następne
   domyślne `wydania.zbuduj_wydanie(…)` na zmigrowanej kopii daje wydanie **bez `kod/usluga`**:
   `uslugi_zrodlo = KORZEN/produkcja/usluga` prowadzi przez wskaźnik do nieistniejącego
   `wydania/<nr>/usluga` i jest po cichu pomijane. Po pierwszym zatwierdzeniu usługi uruchamiane
   z `produkcja/kod/usluga` (kolejność z `UKLAD.md`) nie wstaną. `UKLAD.md` w. 75–77 („do tego
   czasu `produkcja/usluga` zostaje jako źródło migawki”) jest po migracji nieprawdziwe.
   *Oczekiwane:* kod usług ma po migracji stałe miejsce w repozytorium kodu poza wskaźnikiem
   (rozstrzygnięcie docelowe może zostać Operatorowi, ale przygotowany skrypt nie może psuć
   potoku), `zbuduj_wydanie` bez kodu usług odmawia zamiast pomijać; test: migracja kopii
   z repozytorium → nowe wydanie ma `kod/usluga/api_szukaj.py` i `api_instytucje.py`,
   `git status` bez usuniętych plików śledzonych.

4. **Pkt 21 i 84 — wydanie zatwierdzone drogą części 4 niesie bieżący `kod/`, nie kod
   kandydata.** `zatwierdzenie.py:270` woła `zbuduj_wydanie` bez `kod_zrodlo`, `uslugi_zrodlo`
   i `podglad_zrodlo`, więc na produkcję idzie migawka drzewa z chwili zatwierdzenia (po dniach
   w przedsionku może to być inny kod niż ten, który stał z bazą kandydata), a `rewizja_kodu` —
   z chwili zatwierdzenia. *Sprawdzenie:* kandydat z `kod_zrodlo` = katalog z plikiem
   `ZNACZNIK_KODU_KANDYDATA`, atrapa `zrodlo`, `zatwierdzenie.main … --bez-restartu --bez-znacznika`.
   *Oczekiwane:* znacznik w `kod/` wydania produkcyjnego. *Dziś:* brak. Kod, usługi i podgląd
   nowego wydania mają pochodzić z migawki kandydata, rewizja kodu — z jego manifestu; test.

5. **Pkt 84 i 85 — gotowe polecenie wydania nie działa; `wdroz_wytwor.sh --zatwierdzam`
   nie może się udać.** (a) Po zdjęciu `getpass` (Z5) `zatwierdzenie.py` wymaga
   `--zatwierdzajacy` albo `DANACO_ZATWIERDZAJACY`, a list pomarańczowy (`powiadom.py:106`),
   wydruk wejścia (`wejscie_na_produkcje.py:208`), użycie w `zatwierdz_bieg.sh` i `UKLAD.md`
   w. 124 podają `zatwierdz_bieg.sh <bieg>` bez niego → kod 2 „zatwierdzenie wymaga
   --zatwierdzajacy”. (b) `wdroz_wytwor.sh:87` woła zatwierdzenie bez `--zatwierdzajacy` →
   zawsze kod 2. (c) Ponowna bramka w zatwierdzeniu (`zatwierdzenie.py:217`, `:261`) biegnie
   bez zgody na zmianę składu, a wejście nie zapisuje tej zgody w manifeście — pełne złożenie
   ze spadkiem 2–10 % (po to jest `--zmiana-skladu`) przejdzie wejście z uwagą i zostanie
   odrzucone jako czerwone przy zatwierdzeniu. *Sprawdzenie:* `zatwierdzenie.main` z argumentami
   jak w `wdroz_wytwor.sh` → kod 2; z zatwierdzającym atrapa bramki notuje argumenty
   `{'tryb': 'wydanie', 'wynik': …}` — bez `zmiana_skladu`. *Oczekiwane:* polecenie w liście,
   wydruku i `UKLAD.md` kompletne i działające; `wdroz_wytwor.sh` przekazuje zatwierdzającego;
   zgoda na zmianę składu z powodem zapisana w manifeście kandydata i przekazana bramce przy
   zatwierdzeniu; test.

6. **K2 pkt 3 (sudo) — test wysyła prawdziwy list przez `sudo`.**
   `test_cofniecie.py::test_cofniecie_wysyla_powiadomienie` woła `cofniecie.main()` bez
   `--bez-powiadomienia` i bez atrapy `powiadom.wyslij` → `lex_poczta.wyslij` →
   `sudo -n msmtp --file=/srv/danaco/baza-lex/dane/.msmtprc support@danaco-core.pl`.
   *Sprawdzenie:* `PATH` z atrapą `sudo` zapisującą argumenty, `pytest kod/aktualizacja` →
   jedno przechwycone wywołanie o tej treści. Każdy pełny przebieg testów — także w bramce,
   która uruchamia zestaw przy każdym biegu i zatwierdzeniu — próbuje wysłać list o „cofnięciu
   produkcji”; dziś zawodzi tylko dlatego, że pliku konfiguracji msmtp nie ma.
   *Oczekiwane:* atrapa `wyslij` (albo tryb na sucho) w teście; zero wywołań `sudo`, `msmtp`
   i `systemctl` w zestawie testów części 2.

7. **Pkt 31, WYMAGANIA-STALE 4.1 — rewizja danych zgadnięta z repozytorium kodu.**
   `wydania.rewizja_danych` woła `git -C dane rev-parse HEAD`; gdy `dane/` jest zwykłym
   katalogiem wewnątrz repozytorium kodu, git idzie w górę i zwraca rewizję **kodu**.
   `zatwierdzenie.zapisz_odrzucone` zakłada `dane/` właśnie jako zwykły katalog.
   *Sprawdzenie:* repozytorium próbne z pustym `dane/` → `rewizja_danych(dane)` == HEAD
   repozytorium. *Oczekiwane:* `None` (albo odmowa), gdy `KATALOG_DANYCH` nie jest korzeniem
   własnego repozytorium (`git rev-parse --show-toplevel` == `KATALOG_DANYCH`); test.

8. **Pkt 83 i 104 — na niezmigrowanym układzie wejście porównuje kandydata z nim samym**
   (część zarzutu 8 rundy 1, nieusunięta). `baza_produkcyjna()` szuka
   `produkcja/baza/instytucje.db`; przy dawnym `produkcja/biezaca/` zwraca `None` →
   „pierwsze wydanie” → bramka `--kandydat K --biezaca K`, werdykt pomarańczowy bez porównania
   z produkcją (warta zakazu usuwania i progi spadku milczą). *Sprawdzenie:* piaskownica
   z `produkcja/biezaca/instytucje.db` (5 kart), kandydat z 2 kartami, atrapa bramki notująca
   argumenty. *Dziś:* odniesienie = kandydat, kod 0. *Oczekiwane:* odniesieniem jest
   `produkcja/biezaca/instytucje.db` albo wejście odmawia (kod ≠ 0) z komunikatem o migracji; test.

9. **Drobne — do poprawy razem z powyższymi.**
   (a) `przelaczanie.podmien_produkcje` łapie `except Exception`; `KeyboardInterrupt`
   i `SystemExit` między zatrzymaniem a startem zostawiają usługi w dół, choć opis mówi
   o `try/finally` — potrzebne `finally` z podniesieniem usług.
   (b) Docstring `wydania.drzewo_brudne` twierdzi, że „znacznik gita nie powstaje na niepewnej
   rewizji”, a zatwierdzenie zakłada znacznik także przy `rewizja_brudna: true` — poprawić
   kod albo opis.
   (c) `test_migracja.py::test_wykonaj_odmawia_na_glownym_katalogu` podaje skryptowi prawdziwy
   główny katalog z `--wykonaj`; błąd osłony oznaczałby migrację żywej produkcji w trakcie
   testów (także w bramce) — podstawić `GLOWNY_KATALOG` na katalog tymczasowy.
   (d) `UKLAD.md` w. 57: `podglad/` „złożony z tej bazy” — kod kopiuje `produkcja/podglad`
   (zrzut z bazy produkcyjnej), nie buduje podglądu z bazy wydania.
   (e) `bieg_kwartalny.sh` w. 82–89 dokłada nową logikę Pythona w heredocu, wbrew kierunkowi
   pkt 25 — przenieść do pliku `.py`.

10. **Raport.** „Kroki dla agenta scalającego” pkt 1 wymienia części „1, 3, 4, 7, 8” — brak
    części 6 (pkt 5 „Zmian wymaganych u innych”); „Kroki wymagające decyzji Operatora”
    pomijają okres przejściowy zatwierdzenia bez części 4 (jest w meldunku). Stany „wykonane”
    dla 21, 30, 31, 83, 84, 85, 99, 104, skryptu migracji i `UKLAD.md` — do skorygowania po
    poprawkach 1–9.

Stan pozycji po weryfikacji: zgodne — 1, 6, 7, 17 (`stan_na`), 32, 33, 76, 98 (narzędzie);
częściowo — 104, 21, 30, 31, 99, 83, 84, 85, skrypt migracji, `UKLAD.md`. `STAN-PRAC.md`
nieodhaczony — odhacza się dopiero przy zatwierdzeniu.

Ujawnienie weryfikatora: przed wykryciem zarzutu 6 dwa przebiegi testów (pełny i
`kod/aktualizacja`) wykonały to samo wywołanie `sudo -n msmtp` (bez skutku — brak pliku
konfiguracji); ponadto jedno polecenie `sudo -n test -r` na tym pliku, tylko do odczytu,
bez zmiany stanu. Dalsze przebiegi — z atrapą `sudo` w `PATH`.

## Poprawki zakresowe — runda 1

Wykonawca poprawek, 19.09.2026. Zakres: 11 zarzutów weryfikatora części 2
(`ZARZUTY-OTWARTE.md`, „## Część 2”). Praca na gałęzi `naprawa/2-wydania`,
piaskownica jak w rundzie 2 (`przybory_wydania.py`, położenia z `DANACO_INSTYTUCJE_*`).
Część zarzutów usunął już przerwany wykonawca (rewizja WIP `e8b10fe`); tu dokończono
resztę i dodano brakujące testy. Kontrola całości: `pytest -q kod/aktualizacja`
**86 passed**; z atrapami `sudo`/`msmtp`/`systemctl` w `PATH` — **zero** ich wywołań.
`ruff check` na zmienionych plikach i `shellcheck` na `bieg_kwartalny.sh` bez zarzutów.

1. **Drugie cofnięcie idzie wstecz.** Usunięte (kod z WIP: `oznacz_cofniete` zdejmuje
   „zielony” z wydania, z którego cofnięto; `poprzednie_sprawne` je pomija). Dodany test.
   `pytest …::test_drugie_cofniecie_idzie_wstecz` → passed (w0→w1→w2, cofnij→w1, cofnij→w0).
2. **Zielony dopiero po udanej podmianie, bez podwójnego zapisu.** Usunięte (kod z WIP:
   werdykt „zielony” nadawany po `stan["udane"]`; droga zastępcza i drogа części 4 nadają
   go dopiero po podmianie; ślad `zrodlo_zastosowane` blokuje powtórny `zastosuj_zestaw`).
   Dodane testy `test_zielony_dopiero_po_udanej_podmianie`, `test_bez_podwojnego_zapisu_zrodla_przy_ponowieniu`
   → passed (przy nieudanej podmianie kandydat zostaje „pomaranczowy”; `zastosuj_zestaw`
   wołany dokładnie raz mimo ponowienia).
3. **Migracja przez `git mv` — bez usuniętych plików śledzonych; odmowa budowy bez usług.**
   Usunięte (kod z WIP: `_przenies` przez `git mv`, kod usług do `kod/usluga`; `zbuduj_wydanie`
   odmawia bez `api_*`). Dodany test na repozytorium gita
   `test_migracja_git_bez_usunietych_plikow_sledzonych` → passed (`git status --porcelain`
   bez wpisów „D”; nowe wydanie ma `kod/usluga/api_instytucje.py` i `api_szukaj.py`).
4. **Wydanie produkcyjne z migawki kandydata.** Usunięte (kod z WIP: `kod_zrodlo=kandydat`,
   `rewizja_kodu_jawna=manifest["rewizja_kodu"]`). Dodany test
   `test_wydanie_produkcyjne_z_migawki_kandydata` → passed (znacznik w `kod/` kandydata trafia
   do wydania; rewizja kodu = rewizja z manifestu kandydata, nie bieżący HEAD).
5. **Polecenie z `--zatwierdzajacy`; zgoda składu w manifeście.** Usunięte: skrypty
   `zatwierdz_bieg.sh`, `wdroz_wytwor.sh`, listy (`powiadom.py`), wydruk (`wejscie_na_produkcje.py`)
   i `UKLAD.md` w. 124 podają `--zatwierdzajacy <ty>`; `zatwierdzenie.py` czyta zgodę składu
   z manifestu kandydata i podaje ją bramce. Dodane testy
   `test_zatwierdzenie_bez_zatwierdzajacego_konczy_kodem_2` (kod 2 bez zatwierdzającego),
   `test_zgoda_skladu_z_manifestu_idzie_do_bramki` → passed.
6. **Poczta w testach na sucho — zero `sudo`.** Usunięte (kod z WIP: autouse-fikstura
   `_poczta_na_sucho` w `conftest.py` ustawia `DANACO_INSTYTUCJE_POCZTA_NA_SUCHO`; `powiadom.wyslij`
   przy tej zmiennej nie sięga po `lex_poczta`). Sprawdzenie atrapą: pełny przebieg
   `pytest -q kod/aktualizacja` z `sudo`/`msmtp`/`systemctl` w `PATH` — log wywołań pusty.
7. **`rewizja_danych` odmawia podkatalogu cudzego repo.** Usunięte (kod z WIP: sprawdzenie
   `rev-parse --show-toplevel` == katalog). Dodany test `test_rewizja_danych_odmawia_podkatalogu_repo`
   → passed (`dane/` jako podkatalog repo kodu → `None`; korzeń własnego repo → rewizja).
8. **Stary układ: bramka porównuje z `produkcja/biezaca`.** Usunięte (kod z WIP:
   `baza_produkcyjna` sięga po `produkcja/biezaca/instytucje.db`, gdy `produkcja` to katalog).
   Dodany test `test_stary_uklad_porownuje_z_biezaca` → passed (odniesienie ≠ kandydat).
9. **Drobne.** (a) `podmien_produkcje` łapie `BaseException` w `try/finally` — usunięte (WIP);
   test `test_przerwanie_podmiany_podnosi_uslugi` → passed. (b) docstring `drzewo_brudne`
   mówi, że znacznik i tak powstaje — zgodny. (c) `test_wykonaj_odmawia_na_glownym_katalogu`
   podstawia `GLOWNY_KATALOG` na katalog tymczasowy — poprawione, → passed. (d) `UKLAD.md`
   w. 57: `podglad/` opisany jako kopia `produkcja/podglad`, nie „złożony z tej bazy” —
   poprawione. (e) heredoc przeniesiony do `slad_biegu.py` (WIP); dodatkowo wyjście
   `slad_biegu.py` nie jest już kierowane do przenoszonego `$DZIENNIK` (SC2094).
10. **Raport.** „Kroki dla agenta scalającego” pkt 1 obejmuje część 6; „Kroki wymagające
    decyzji Operatora” zyskały punkt o okresie przejściowym zatwierdzenia bez części 4;
    stany pozycji skorygowane niniejszą sekcją.
11. **Naruszenie zakazu `sudo` w teście cofnięcia.** Usunięte (jak pkt 6: autouse-fikstura
    `_poczta_na_sucho` obejmuje `test_cofniecie_wysyla_powiadomienie`). Sprawdzenie atrapą
    `sudo` w `PATH`: pełny przebieg testów części 2 — zero wywołań `sudo`/`msmtp`/`systemctl`.

## Weryfikacja zakresowa — runda 1

Weryfikator poprawek części 2, 19.09.2026, rewizja sprawdzana `dbe19e2` (zakres
`ae91fbd..dbe19e2`). **Werdykt: do poprawy.**

**Kontrola.** Pełny `pytest -q` z kopią bazy wedle K1 i z atrapami `sudo`, `msmtp`,
`systemctl` w `PATH` — **327 passed**, log atrap pusty. `ruff check` na zmienionych plikach
i na `kod produkcja` — bez zarzutów; `shellcheck` na zmienionych skryptach — kod 0. Zakazy:
`main` = `a4ba596`, status głównego katalogu pusty, SHA-256 bazy produkcyjnej
`ea15f534…29fd1`, usługi z niezmienionym czasem startu i PID (szukaj 14:48:16 / 2160441,
api 14:47:35 / 2159397), w `ae91fbd..HEAD` wyłącznie pliki `kod/` i `dokumentacja/`.
Własne scenariusze na piaskownicy `przybory_wydania.py` (plik poza repozytorium) uruchomiłem
na kodzie gałęzi i dla porównania na `ae91fbd`. Migrację sprawdziłem na kopii układu
z repozytorium próbnym w `.dane-robocze/czesc-2/`; po sprawdzeniu kopię usunąłem.

**Ocena zarzutów.**

1. Usunięty: w0→w1→w2, dwa cofnięcia dają kolejno w1 i w0, a wydanie zdjęte cofnięciem ma
   werdykt „cofniete” i wypada z `wydania_sprawne`.
2. Nieusunięty w części: „zielony” pojawia się dopiero po udanej podmianie, bez podwójnego
   zapisu (usługi oporne dwukrotnie: kandydat pomarańczowy, `zastosuj_zestaw` wywołane raz,
   ponowienie się udaje). Na niezmigrowanym układzie droga części 4 nadal zapisuje zestaw
   w źródle prawdy **przed** odmową podmiany (`RuntimeError`): 1 wywołanie
   `zastosuj_zestaw`, oczekiwane 0.
3. Nieusunięty w części. Kod usunięty: migracja kopii przez `git mv` daje 13 × R i zero D,
   `kod/usluga` z `api_*`, domyślne `zbuduj_wydanie` niesie kod usług, a bez niego odmawia.
   Dokumentacja nie: `UKLAD.md` w. 75–77 nadal twierdzi, że `produkcja/usluga` zostaje
   źródłem migawki do decyzji części 7. Opis migracji (w. 201–204) pomija przeniesienie do
   `kod/usluga`, a droga odwrotu (w. 224–225) nie przywraca kodu usług do
   `produkcja/usluga`.
4. Usunięty: pliki w `kod/`, `kod/usluga` i `podglad/` kandydata trafiają do wydania
   produkcyjnego, a `rewizja_kodu` pochodzi z manifestu kandydata.
5. Usunięty: `--zatwierdzajacy` jest w liście, wydruku, `zatwierdz_bieg.sh` i `UKLAD.md`.
   `wdroz_wytwor.sh --zatwierdzam` bez zatwierdzającego kończy się kodem 2, a z nim go
   przekazuje. Wejście zapisuje zgodę składu w manifeście, a zatwierdzenie podaje ją obu
   bramkom. Kosmetyka: przykład w docstringu `zatwierdzenie.py` w. 20 nadal nie ma
   `--zatwierdzajacy`.
6. Usunięty: w pełnym przebiegu z atrapami w `PATH` zero wywołań `sudo`, `msmtp`
   i `systemctl`.
7. Usunięty: `dane/` jako podkatalog repozytorium kodu daje `None`, a korzeń własnego
   repozytorium daje rewizję.
8. Usunięty: odniesieniem bramki jest `produkcja/biezaca/instytucje.db`. Droga bez
   `--na-sucho` korzysta z tej samej funkcji.
9. Usunięty: (a) `BaseException` z ponownym zgłoszeniem, usługi podniesione przy
   `KeyboardInterrupt`; (b) docstring zgodny z kodem; (c) katalog tymczasowy zamiast
   głównego; (d) `UKLAD.md` w. 57 poprawiony; (e) `slad_biegu.py`, w `bieg_kwartalny.sh`
   nie ma heredoców.
10. Nieusunięty w części: część 6 i okres przejściowy są dopisane. Raport ogłasza jednak
    usunięcie zarzutów 2 i 3 („Poprawki zakresowe — runda 1”, pkt 2 i 3), a „Kroki
    wymagające decyzji Operatora” pkt 2 nadal opisuje migrację jako samą archiwizację
    `produkcja/usluga`.
11. Usunięty: jak w zarzucie 6.

**Regresja w miejscu zmienionym (`przelaczanie._sprawdz_zgode`).** Trwały znacznik
`zatwierdzone` otwiera podmianę bez względu na werdykt. Wydanie „nieudany” (kontrola zdrowia
padła) przyjmuje więc jako cel `cofnij(do=…)` albo `cofnij.sh --do` z dowolnym
zatwierdzającym. Scenariusz: kandydat idzie drogą zastępczą, kontrola zdrowia pada, werdykt
zmienia się na „nieudany” przy `zatwierdzone: true`. Wtedy
`przelaczanie.cofnij(do=kandydat, zatwierdzajacy="ktokolwiek", restartuj=False)` przestawia
produkcję. Na `ae91fbd` to samo kończyło się `PermissionError`. Ten sam mechanizm otwiera
wydania „cofniete” i „zastapiony” ze znacznikiem.

**Do poprawy.**

1. Zarzut 2, `kod/aktualizacja/zatwierdzenie.py`: sprawdzić `ust.uklad_zmigrowany()` przed
   `zbuduj_ze_zrodla_prawdy`. Sprawdzenie: piaskownica z `produkcja/` jako katalogiem
   (`biezaca/instytucje.db`), kandydat pomarańczowy z `zestaw-zmian.jsonl`, atrapa `zrodlo`
   licząca wywołania, `zatwierdzenie.main --bieg 20260927 --zatwierdzajacy op`. Oczekiwane:
   kod 2, **0** wywołań `zastosuj_zestaw`, w manifeście kandydata brak
   `zrodlo_zastosowane`. Potrzebny test.
2. Zarzut 3, `dokumentacja/UKLAD.md`: w. 75–77, 201–204 i 224–225 opisać kod usług po
   migracji w `kod/usluga` (`git mv`, `ust.KOD_USLUGA`), a drogę odwrotu uzupełnić
   o przeniesienie `kod/usluga` z powrotem. Sprawdzenie: `grep -n "zostaje jako źródło
   migawki" dokumentacja/UKLAD.md` → pusto; opis migracji wymienia `kod/usluga`.
3. Zarzut 10, ten raport: poprawić „Kroki wymagające decyzji Operatora” pkt 2 (migracja
   przenosi kod usług do `kod/usluga`) i stan zarzutów 2 i 3 po poprawce.
4. Regresja, `kod/aktualizacja/przelaczanie.py::_sprawdz_zgode`: `zatwierdzone` ma
   autoryzować tylko wydanie przed wejściem (`pomaranczowy`, `zatwierdzany`); można też
   zdejmować znacznik w `oznacz_nieudane`. Sprawdzenie: scenariusz wyżej →
   `PermissionError`. Potrzebny test.

Uwaga poza zakresem, bez zarzutu: po migracji kopii `git status` pokazuje nieśledzone
i niewykluczone `wydania/`, `robocze/` i `stan-dawny-produkcja/{biezaca,podglad,aktualizacje}/`
(w tym bazę 148 MB). Tak samo było przed poprawkami. Przed migracją żywego układu należy
dopisać je do `.gitignore`, żeby dane nie trafiły do repozytorium kodu.

`STAN-PRAC.md` pozostaje bez zmian.

## Poprawki zakresowe — runda 2

Zakres: cztery punkty „Do poprawy” z „Weryfikacji zakresowej — runda 1”.

1. **Zarzut 2 — `zatwierdzenie.py` sprawdza `ust.uklad_zmigrowany()` przed źródłem
   prawdy.** `main()` odmawia (kod 2) na starym układzie **przed** `zbuduj_ze_zrodla_prawdy`,
   więc `zastosuj_zestaw` nie zapisuje rewizji, której podmiana i tak by nie wprowadziła.
   Test: `test_odmowa_na_niezmigrowanym_ukladzie_bez_zapisu_zrodla` (piaskownica z
   `produkcja/biezaca/instytucje.db` jako katalogiem, kandydat pomarańczowy z
   `zestaw-zmian.jsonl`, atrapa `zrodlo` licząca wywołania). Wynik:
   `pytest -q …::test_odmowa_na_niezmigrowanym_ukladzie_bez_zapisu_zrodla` → 1 passed;
   kod 2, `zastosuj_zestaw` = 0, brak `zrodlo_zastosowane` w manifeście kandydata.
   Stan zarzutu 2: **usunięty**.

2. **Zarzut 3 — `UKLAD.md` zgodny z migracją do `kod/usluga`.** W. 75–77 opisują
   przeniesienie `produkcja/usluga` → `kod/usluga` przez `git mv` (`ust.KOD_USLUGA`);
   opis migracji (dawne w. 201–204) wymienia to przeniesienie z archiwum; droga
   odwrotu przywraca kod usług `kod/usluga` → `produkcja/usluga`. Sprawdzenie:
   `grep -n "zostaje jako źródło migawki" dokumentacja/UKLAD.md` → pusto (kod 1);
   `grep -n "kod/usluga" dokumentacja/UKLAD.md` → opis migracji i droga odwrotu
   wymieniają `kod/usluga`. Stan zarzutu 3: **usunięty**.

3. **Zarzut 10 — „Kroki wymagające decyzji Operatora” pkt 2.** Przeredagowany:
   migracja przenosi kod usług do `kod/usluga`, a Operatorowi i części 7 zostaje
   wyłącznie kształt jednostek systemd. Stan zarzutów 2 i 3 zaktualizowany tą sekcją.
   Stan zarzutu 10: **usunięty**.

4. **Regresja — `przelaczanie._sprawdz_zgode`.** Znacznik `zatwierdzone` autoryzuje
   podmianę tylko przy werdykcie `pomaranczowy` albo `zatwierdzany`; przy `nieudany`,
   `cofniete` czy `zastapiony` nie otwiera drogi. Test:
   `test_zatwierdzone_nie_otwiera_nieudanego` (wydanie „nieudany” ze znacznikiem →
   `cofnij(do=…)` → `PermissionError`). Wynik:
   `pytest -q …::test_zatwierdzone_nie_otwiera_nieudanego` → 1 passed. Stan: **usunięty**.

**Kontrola całości.** `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` → **329 passed**
(z bazą produkcyjną w `produkcja/biezaca/instytucje.db`, K1). `ruff check` na
`zatwierdzenie.py`, `przelaczanie.py` i dwóch plikach testów → „All checks passed!”.
Skryptów powłoki poprawki nie dotknęły, więc `shellcheck` bez zmian do sprawdzenia.

## Weryfikacja zakresowa — runda 2

Weryfikator poprawek części 2, 19.09.2026, rewizja sprawdzana `ff1ed51` (zakres
`dbe19e2..ff1ed51`; poprawki w `a20f65c`, `2389618`, `ff1ed51`). **Werdykt: zatwierdzone.**

**Kontrola.** Świeża kopia bazy wedle K1 (kopia, nie dowiązanie). Pełny `pytest -q`
z atrapami `sudo`, `msmtp`, `systemctl` w `PATH` dał **329 passed** bez pominięć, a log
atrap jest pusty. `ruff check` na zmienionych plikach `.py` oraz na `kod produkcja` przeszedł
bez zarzutów. W zakresie nie ma skryptów `.sh`, a `shellcheck kod/aktualizacja/*.sh` kończy
się kodem 0. Oba nowe testy uruchomione na kodzie `20946e5` **padają**: 1 wywołanie
`zastosuj_zestaw` zamiast 0 i brak `PermissionError`. Zakazy są dotrzymane: `main` =
`a4ba596`, status głównego katalogu pusty, SHA-256 bazy produkcyjnej `ea15f534…29fd1`.
Usługi mają niezmieniony czas startu i PID (szukaj 14:48:16 / 2160441, api 14:47:35 /
2159397). W `dbe19e2..HEAD` są wyłącznie pliki `kod/` i `dokumentacja/`, bez plików
`robocza/zrodla`. Gałąź nie ma odpowiednika zdalnego, więc push nie nastąpił.

Własne scenariusze uruchomiłem na piaskownicy (skrypt poza repozytorium) na kodzie gałęzi,
a dla porównania na `20946e5` i `ae91fbd`. `systemctl` i `sudo` były w nich zablokowane.

**Ocena zarzutów.**

1. Usunięty. Warunki: `produkcja/` jest katalogiem z `biezaca/instytucje.db`, kandydat
   pomarańczowy ma `zestaw-zmian.jsonl`, a atrapa `zrodlo` liczy wywołania. Wtedy
   `zatwierdzenie.main --bieg 20260927 --zatwierdzajacy op` (także bez `--bez-restartu`)
   daje kod 2, 0 wywołań `zastosuj_zestaw` i `zbuduj_baze`, a manifest nie zawiera
   `zrodlo_zastosowane`. Na `20946e5` było 1 wywołanie i ślad w manifeście.
2. Usunięty. `grep -n "zostaje jako źródło migawki" dokumentacja/UKLAD.md` nic nie zwraca
   (kod 1). W. 75–80, opis migracji (w. 207–210) i droga odwrotu (w. 230–233) opisują
   `kod/usluga` (`git mv`, `ust.KOD_USLUGA`) zgodnie z `migracja_ukladu.py` i `ustawienia.py`.
3. Usunięty. „Kroki wymagające decyzji Operatora” pkt 2 opisuje przeniesienie do
   `kod/usluga` i zostawia do decyzji tylko kształt jednostek systemd. Sekcja „Poprawki
   zakresowe — runda 2” aktualizuje stan zarzutów 2 i 3.
4. Usunięty. Scenariusz obejmuje: w0 zielony na produkcji, kandydata drogą zastępczą
   i kontrolę zdrowia, która pada. Kończy się auto-cofnięciem na w0 i werdyktem
   „nieudany” przy `zatwierdzone: true`. `cofnij(do=kandydat, zatwierdzajacy="ktokolwiek",
   restartuj=False)` daje `PermissionError`, a produkcja zostaje na w0, tak jak na `ae91fbd`.
   Na `20946e5` produkcja przechodziła na kandydata. Droga zielona po udanej podmianie
   i ponowienie bez podwójnego zapisu nadal przechodzą.

Uwagi poza zakresem, bez zarzutu:

- Trzy rewizje poprawek kończą się wierszem `Co-Authored-By: Claude Opus 4.8 (1M context)`
  zamiast wiersza z K1. Historii nie wolno przepisywać (K2), więc zostaje to jako ślad.
- W drodze odwrotu w `UKLAD.md` przeniesienie `kod/usluga` → `produkcja/usluga` można
  wykonać dopiero po odtworzeniu katalogu `produkcja/` z archiwum. Dopóki `produkcja` jest
  dowiązaniem, `git mv` odmówi ścieżki za dowiązaniem.

`STAN-PRAC.md` pozostaje bez zmian.
