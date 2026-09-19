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
