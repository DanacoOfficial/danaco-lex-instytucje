# Stan prac — plan naprawczy

`[x]` wykonane i zatwierdzone przez weryfikatora · `[~]` częściowo · `[ ]` niewykonane ·
`[n]` odpada. Numery — pozycje `dokumentacja/PLAN-NAPRAWCZY.md`. Sekcje części 1–8
odświeżane samoczynnie z werdyktów weryfikatorów; sekcję scalenia — agent scalający.

## Przebieg poprawek zakresowych (poprawki zakresowe) — stan na 19.09.2026 11:00

Odświeżane samoczynnie z dziennika przebiegu. Zarzuty: `.dane-robocze/naprawa/ZARZUTY-OTWARTE.md`.

| Część | Stan | Otwarte zarzuty (z początkowych) | Teraz pracuje |
|---|---|---|---|
| 1 bramka | **zatwierdzona** | 0 / 15 | — |
| 2 wydania | **zatwierdzona** | 0 / 11 | — |
| 3 zrodla | w toku | 8 / 11 | wykonawca poprawek, runda 4 |
| 4 zrodlo-prawdy | **zatwierdzona** — ostatni zarzut (redakcja wiersza 36 w CZESC-4.md) domknięty przez orkiestratora, rewizja 46a5fec; sprawdzenie z zarzutu przechodzi | 0 / 10 | — |
| 5 dane | **zatwierdzona** | 0 / 16 | — |
| 6 wyszukiwarka | **zatwierdzona** | 0 / 9 | — |
| 7 bezpieczenstwo | **zatwierdzona** | 0 / 18 | — |
| 8 jakosc | **zatwierdzona** | 0 / 12 | — |

## 0. Przygotowanie (19.09.2026)
- [x] 88 wymagania stałe zebrane w `WYMAGANIA-STALE.md`
- [x] plan naprawczy uzgodniony i podzielony na 8 części; kontrakty agentów
- [x] usunięte dokumenty nieaktualne: raport audytu, przekazanie sesji, weryfikacja końcowa, stan zleceń
- [x] usunięty katalog `wytwor/` w całości — kopia produkcji, raporty i pośredni indeks z 16.09; baza budowana ze źródła prawdy
- [x] katalog `rozbudowa/` przebudowany — wyłącznie rozbudowy niewykonane (7 dokumentów i wykaz)
- [n] 20, 27, 28, 92 — wchłonięte przez inne pozycje

## 1. Bramka i warty
- [x] 2 próg spadku i podłogi dla tabel warstwy prawnej
- [x] 3 odcisk treści osobno dla każdej tabeli; co wolno zmieniać w biegu
- [x] 4 automatyka zależna testów — brak pytest → instalacja i testy
- [x] 5 ciche warty zgłaszają zarzut
- [x] 24 kontrola świeżości źródeł w biegu
- [x] 35 odcisk schematu z pełnej treści tabel
- [x] 69 warta: wykaz korekt zgodny z plikami
- [x] 72 `test_bazy.py` → `bramka_bazy.py`
- [x] 86 warta zakazu usuwania w biegu automatycznym
- [x] 91 warta: produkcja równa zbudowanej ze źródła prawdy
- [x] 29 warta TERYT
- [x] 61 warta: jednostki systemd w repozytorium zgodne z działającymi
- [x] 101 warta jednego formatu każdego pola
- [x] testy bramki

## 2. Wydania, przedsionek, zatwierdzanie, cofanie — wzorem Vercela
- [x] 104 układ katalogów: wydania, wskaźniki przedsionek i produkcja
- [x] 21 wydanie = kod + baza + podgląd
- [x] 30 cofnięcie jednym poleceniem — kod i baza razem
- [x] 31 manifest wydania
- [n] 32 kopiowanie żywej bazy — odpada, kopią jest poprzednie wydanie
- [x] 33 manifest i dziennik odrzuconych kandydatów zostają na zawsze
- [x] 99 trzy ostatnie wydania gotowe do przełączenia
- [x] 83 werdykt trójstanowy; bieg z zegara najwyżej pomarańczowy
- [x] 84 ręczne zatwierdzenie jednym poleceniem
- [x] 85 wykaz podmian w powiadomieniu
- [x] 98 usługa sprawdza przy starcie zgodność kodu z bazą
- [x] 1 kod wyjścia biegu zgodny z werdyktem
- [x] 6 wyłącznik STOP w programie wejścia na produkcję
- [x] 7 sprawdzenie zatrzymania usług przed przełączeniem
- [x] 17 `stan_na` razem z `user_version`
- [x] 76 znaczniki wydań
- [x] skrypt migracji na nowy układ — przygotowany, nieuruchomiony
- [x] `UKLAD.md` przebudowany

## 3. Źródła otwarte i bieg aktualizacji
- [~] 103 Katalog Podmiotów Publicznych źródłem kontaktów i biegu
- [x] 28 dopasowanie wszystkich kart, także 18 008 bez tożsamości pobrania
- [~] 29 rejestr TERYT (TERC, SIMC) jako CSV, pobierany automatycznie
- [~] 87 pola wielokrotne — podmiana według reguły Operatora
- [~] 93 wydziały sądów w biegu
- [~] 94 osoby funkcyjne sądów w biegu
- [~] 95 bieg liczy podmiany wobec źródła prawdy
- [~] 97 lista odrzuconych podmian
- [x] 8 liczba pominiętych kart w dzienniku biegów
- [~] 38 adwokaci i radcowie prawni jako kancelarie

## 4. Źródło prawdy, potok, schemat
- [x] 89 założenie źródła prawdy — pliki danych z historią
- [x] 90 baza budowana wyłącznie ze źródła; 8772 z tych samych wierszy
- [x] 96 zapis zatwierdzonych zmian w źródle prawdy
- [x] 36 schemat w jednym pliku, wersja schematu · uwaga: tor wydania domknięty; tor importu scal_bazy.main niedomknięty — decyzja Operatora nr 1
- [x] 34 klucze obce, NOT NULL, CHECK
- [x] 14 właściwość miejscowa i rzeczowa osobno
- [x] 18 ograniczenia UNIQUE
- [x] 13 pole ustrukturyzowane zamiast doklejonej tablicy JSON
- [x] 19 `--zrodla` w `scal_bazy.py`
- [x] 22 `zbuduj_przedrostki()` w potoku
- [x] 25 logika z heredoców do plików `.py`
- [x] 26 zaszyta data w `zloz_baze.sh`
- [x] 101 formaty kanoniczne pól
- [x] testy potoku

## 5. Poprawki danych
- [x] 9 NIP i REGON 27 kart gmin — numery urzędów ze stron BIP
- [x] 10 wiązanie gmin o tej samej nazwie; 9 kart z cudzym TERYT; 11 urzędów bez karty
- [x] 11 adres e-Doręczeń karty 15122
- [x] 12 7 kodów TERYT przypisanych sądom z kilku województw
- [x] 13 zakres właściwości — 377 urwanych zdań, 2 608 pustych · uwaga: brzmienie 377 zdań z t.j. Dz.U. 2026 poz. 492; 2 608 wierszy terytorialnych bez zakresu z założenia
- [x] 15 11 brakujących trybów w terminach zaskarżenia
- [x] 16 rozjazdy warstw — 655 telefonów, 464 e-maile, osoby, właściwość, rachunki · uwaga: 728 rozjazdów e-mail w wykazie do przedsionka — decyzja Operatora 19.09.2026
- [x] 17 2 błędne REGON-y · uwaga: REGON karty 14334 nieustalony — w wykazie do przedsionka
- [x] 18 duplikaty logiczne scalone; `urzedy.klucz`
- [x] 100 uzupełnienia z rejestru TERYT
- [x] 101 telefony — separator, dopiski, 222 zapisy niekanoniczne

## 6. Wyszukiwarka i kontrakt asystenta
- [x] 39 filtry zaawansowane; wzór wpisu = format zapisu w bazie
- [x] 40 każde słowo musi pasować; „brak pozycji” ze wskazaniem słowa
- [x] 41 `/wlasciwe` — pewność zgodna ze stanem
- [x] 42 słownik asystenta wycofany; fakty wyłącznie z bazy
- [x] 43 okno szuka tylko po nazwie; formy potoczne → „brak pozycji”
- [x] 44 `/podpowiedz`
- [x] 45 premia za kolejność słów na rdzeniach
- [n] 46 formy przymiotnikowe miejscowości — odpada
- [x] 47 podpowiedź filtru obszaru przy nazwach powtarzających się
- [x] 48 miernik trafności według nowych zasad
- [x] 15 terminy zaskarżenia w odpowiedzi usługi
- [x] 37 indeksy pod filtry
- [x] 50 eksport CSV
- [x] 52 `/otwarcia`
- [n] 53 odpada razem ze słownikiem
- [x] 54 biała lista pól; bez opisów pochodzenia
- [x] 55 dokumentacja tras
- [x] 56 `/komornicy` — opis zgodny z zasadami
- [x] 102 pole źródła dla stopki
- [x] 58 niekolejne identyfikatory, płytkie stronicowanie
- [x] `WYSZUKIWARKA.md` przebudowany
- [x] `ASYSTENT.md` przebudowany

## 7. Bezpieczeństwo, usługi, ochrona przed pobieraniem, podgląd
- [x] 57 zahartowanie 8773, token
- [x] 58 budżet kart, limity, wykrywanie wzorca, powiadomienia
- [x] 51 kody 429, 503, 404
- [x] 59 jednostka API zgodna z działającą; drop-in pamięci
- [x] 60 `MemoryMax` dla 8773
- [x] 61 jednostki systemd w jednym katalogu
- [x] 62 hasło i żeton podglądu w pliku poświadczeń
- [x] 63 prawo zapisu do produkcji
- [x] 64 zbłąkany proces Caddy — w pakiecie przełączenia
- [x] 65 most e-kancelarii — rodzaje błędów
- [x] 73 `instytucje_db.py`
- [x] 49 podgląd — stan roboczy na żywo, zmiany względem produkcji
- [x] Caddy z modułem limitu żądań — obok działającego
- [x] testy 8772 i uwierzytelnienia 8773
- [x] `INSTYTUCJE.md` przebudowany

## 8. Jakość kodu, repozytorium, dokumentacja
- [x] 68 pomiar pokrycia całości
- [x] 70 mypy
- [x] 71 ruff — nowe reguły
- [x] 75 procedura podziału kod/dane — próba na kopii
- [x] 77 `.gitignore`, `.gitleaksignore`, `typos.toml`
- [x] 78 surowy XML z historii do LFS
- [x] 79 dokumentacja według `WYMAGANIA-STALE.md`
- [x] 80 `kod/korekty/README.md`
- [x] 81 liczby wyliczane automatycznie
- [x] 82 `sprzatanie.sh` — zabezpieczony, niewpięty
- [x] 23 moduły osierocone — wpięte albo opisane
- [x] 74 rejestr rodzajów w jednym miejscu
- [x] 66 układ pakietowy — przygotowanie
- [x] testy modułów korekt

## S. Scalanie
- [~] scalenie ośmiu gałęzi · uwaga: etap 1 — gałęzie 9, 8, 4, 2, 1, 6, 7, 5 scalone z końcówek, część 3 przypięta do `88ac743` (runda 4 pobieracza rejestrów do dociągnięcia); `dokumentacja/naprawa/SCALENIE.md`
- [x] zmiany wymagane między częściami · uwaga: wykaz z rozstrzygnięciem każdej pozycji w `SCALENIE.md`; pozycje danych (zestawy) — w etapie zestawów
- [x] 66 układ pakietowy na całości · uwaga: `kod` i `produkcja.usluga` jako pakiety, zero `sys.path.insert`, programy i usługi jako moduły (`python3 -m`)
- [x] 70, 71 mypy i ruff na całości · uwaga: lista C poza kontrolą do usunięcia w pkt 106
- [ ] zestawy zmian zastosowane w źródle prawdy
- [ ] 75 podział kod/dane; kod w prywatnym repozytorium GitHub
- [ ] pierwsze wydanie w nowym układzie — kandydat w przedsionku, werdykt pomarańczowy
- [ ] pakiet przełączenia produkcji przygotowany

## D. Domknięcie (agent domykający, po scaleniu)
- [ ] 105 pakiet przełączenia: przepięcie `biezaca/` i `aktualizacje/` do wydań; kopia bezpieczeństwa, zrzut podglądu i stare README — usunięte w warunkach bezpieczeństwa
- [ ] 106 martwy kod usunięty; pkt 23 zastąpiony
- [ ] 107 dwa repozytoria: `dane/` z własnym gitem, tylko serwer, blokada wypchnięcia; cofnięcie i zatwierdzenie w parze z danymi; warta spójności
- [~] 108 dokumenty wiążące zgodne z 105–107 · tor 4: WYMAGANIA-STALE 2.1/2.3, plan 75/89/96/30, KONTRAKTY K4; pkt 23 — tor 2; czeka na weryfikatora
- [~] 109 weryfikacja przedsionka na dowodach: dowód przy każdej zmianie, sygnały ostrzegawcze, procedura `WERYFIKACJA-PRZEDSIONKA.md` · tor 4: procedura napisana; pola dowodu i sygnały w biegu — niewykonane
- [ ] 29 droga pobierania TERYT wpięta w moduł rejestru
- [~] 111 jedno polecenie roota dla Operatora: katalogi środowiska testowego, klucz Map Google do /etc/danaco · tor 4: `kod/instalacja/przygotuj_serwer.sh` (+ git-filter-repo, pakiet przez --z-pakietem); czeka na uruchomienie przez Operatora
- [ ] 110 mapa Google na karcie: pole `mapa` w usłudze, mapa w podglądzie, „Wyznacz trasę”, ładowanie po kliknięciu

## Decyzja Operatora
- [ ] przełączenie produkcji na nowe wydanie — ręcznie, po weryfikacji
