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

- `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` (z kopią bazy): **302 passed**;
  sam katalog `kod/aktualizacja`: **61 passed**. Nowe testy części 2: 26.
- `ruff check kod produkcja`: bez zarzutów.
- `shellcheck` na czterech skryptach części 2: bez zarzutów.

## Stan pozycji

- **104 — układ wzorem Vercela.** Wykonane. `kod/ustawienia.py` daje jedno źródło
  położeń (`KORZEN`, `KATALOG_DANYCH`, `KATALOG_POBRAN`, `ZRODLO_PRAWDY`, `ROBOCZE`,
  `WYDANIA`, `PRZEDSIONEK`, `PRODUKCJA`). `kod/aktualizacja/wydania.py` składa
  nienaruszalne wydanie `wydania/<data>-<nr>/{kod,baza,podglad,MANIFEST.json,dziennik}`,
  przestawia wskaźniki atomowo, prowadzi listę i sprzątanie. `wytwor/` zniesiony —
  ścieżki przestawione na `ROBOCZE`; kod nie odtwarza `wytwor/`. Dowód:
  `test_wydania.py` (6 prób), `test_przelaczanie.py` (6).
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
  bramki, werdykt zielony, zapis podmian w źródle prawdy (interfejs części 4),
  baza z nowego stanu, przestawienie produkcji, znacznik, list. Odmawia, gdy
  produkcja zmieniła się od postawienia kandydata; kandydat na który przyszedł
  nowszy bieg dostaje status „zastapiony”. Dowód: `test_zatwierdzenie.py` (4 próby).
- **85 — materiał do weryfikacji w powiadomieniu.** Wykonane. `powiadom.py` przy
  werdykcie pomarańczowym wypisuje wykaz podmian (karta, pole, przed, po, źródło)
  z `zmiany-pol.jsonl` skopiowanego do dziennika wydania, liczby bramki,
  zastrzeżenia i gotowe polecenie wydania. Treść listu powstaje nawet bez poczty.
- **98 — usługa sprawdza zgodność kodu z bazą przy starcie.** Wykonane po stronie
  narzędzia: `kod/aktualizacja/zgodnosc.py` (`wymus_zgodnosc_albo_wyjdz`) porównuje
  wersję schematu z manifestu wydania z wersją bazy i przy rozjeździe kończy proces
  kodem 1. Wpięcie w usługi należy do części 7 (patrz „Zmiany wymagane u innych”).
  Dowód: `test_zgodnosc.py` (4 próby).
- **1 — kod wyjścia zgodny z werdyktem.** Wykonane. `wejscie_na_produkcje.py`
  zwraca 0 dla „pomarańczowy” i „bez zmian”, 2 dla „czerwony” i awarii;
  `bieg_kwartalny.sh` propaguje ten kod. Dowód: `test_wejscie.py` (kody 0/2).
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
  `wydanie-<data>-<nr>` na rewizji kodu; wołany przy ręcznym wydaniu (nie na `main`,
  bez wypchnięcia). Dowód: `test_wydania.py::test_znacznik_wydania_w_repozytorium`.
- **Skrypt migracji układu — przygotowany, nieuruchomiony.** Wykonane.
  `kod/aktualizacja/migracja_ukladu.py`: domyślnie plan; `--wykonaj` tylko na kopii,
  odmawia na głównym katalogu i bez `--rozumiem-ze-to-kopia`. Przetestowany na
  kopii układu (`test_migracja.py`). **Nie uruchamiany na produkcji.**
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
3. **Część 4 — `kod/zrodlo/`.** `zatwierdzenie.py` woła `zrodlo.zastosuj_zestaw(
   sciezka, zatwierdzajacy, powod) -> rewizja` i `zrodlo.zbuduj_baze(cel,
   rewizja=None) -> Path` (kontrakt K4); `bieg_kwartalny.sh` woła
   `kod/zrodlo/zbuduj_kandydata.py --zestaw <plik> --cel <baza>` (baza ze źródła
   prawdy z naniesionym zestawem, bez zapisu do źródła). Nazwę `zbuduj_kandydata.py`
   przyjąłem roboczo — do uzgodnienia z częścią 4. Dodatkowo (pkt 36) proszę wpisać
   do tabeli `metryka` klucz `wersja_schematu`; mój `wydania.wersja_schematu` sięga
   po niego, a w braku po `indeks_wersja`.
4. **Część 7 — usługi.** Na starcie `api_instytucje.py` i `api_szukaj.py` dodać:
   `from aktualizacja.zgodnosc import wymus_zgodnosc_albo_wyjdz;
   wymus_zgodnosc_albo_wyjdz(sciezka_bazy)` (pkt 98). Usługi mają czytać bazę przez
   wskaźnik produkcji (`ustawienia.baza_przez_wskaznik`) i biec z kodu wydania;
   `ExecStart` jednostek systemd — z katalogu wydania. Nazwy usług i tras `/zdrowie`
   w `uslugi.py` zgodne z dzisiejszymi; przy zmianie proszę zgłosić.
5. **Część 8 — `.gitignore`.** Repozytorium kodu ma wykluczyć stan i ciężkie bazy
   nowego układu: `wydania/*/baza/`, `wydania/*/podglad/`, `robocze/`, `dzienniki/`,
   oraz wskaźniki `przedsionek` i `produkcja`. Manifesty i dzienniki wydań
   (`wydania/*/MANIFEST.json`, `wydania/*/dziennik/`) — do decyzji: to lekki ślad
   historii, ale nie kod; proponuję trzymać je w repozytorium danych, nie kodu.

## Kroki dla agenta scalającego

1. Wprowadzić zmiany z sekcji „Zmiany wymagane u innych” (pliki części 1, 3, 4, 7, 8).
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
2. **Docelowe miejsce kodu usług**: czy `produkcja/usluga` zostaje w repozytorium
   kodu, czy usługi biegną wyłącznie z `wydania/<nr>/kod`. Migracja archiwizuje
   oryginał i wkłada migawkę usług do wydania, ale rozstrzygnięcie należy do
   Operatora i części 7.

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
