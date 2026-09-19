# Stan prac — plan naprawczy

`[x]` wykonane i zatwierdzone przez weryfikatora · `[~]` częściowo · `[ ]` niewykonane ·
`[n]` odpada. Numery — pozycje `dokumentacja/PLAN-NAPRAWCZY.md`. Sekcję każdej części
odhacza jej weryfikator w chwili zatwierdzenia; sekcję scalenia — agent scalający.

## 0. Przygotowanie (19.09.2026)
- [x] 88 wymagania stałe zebrane w `WYMAGANIA-STALE.md`
- [x] plan naprawczy uzgodniony i podzielony na 8 części; kontrakty agentów
- [x] usunięte dokumenty nieaktualne: raport audytu, przekazanie sesji, weryfikacja końcowa, stan zleceń
- [x] usunięty katalog `wytwor/` w całości — kopia produkcji, raporty i pośredni indeks z 16.09; baza budowana ze źródła prawdy
- [x] katalog `rozbudowa/` przebudowany — wyłącznie rozbudowy niewykonane (7 dokumentów i wykaz)
- [n] 20, 27, 28, 92 — wchłonięte przez inne pozycje

## 1. Bramka i warty
- [ ] 2 próg spadku i podłogi dla tabel warstwy prawnej
- [ ] 3 odcisk treści osobno dla każdej tabeli; co wolno zmieniać w biegu
- [ ] 4 automatyka zależna testów — brak pytest → instalacja i testy
- [ ] 5 ciche warty zgłaszają zarzut
- [ ] 24 kontrola świeżości źródeł w biegu
- [ ] 35 odcisk schematu z pełnej treści tabel
- [ ] 69 warta: wykaz korekt zgodny z plikami
- [ ] 72 `test_bazy.py` → `bramka_bazy.py`
- [ ] 86 warta zakazu usuwania w biegu automatycznym
- [ ] 91 warta: produkcja równa zbudowanej ze źródła prawdy
- [ ] 29 warta TERYT
- [ ] 61 warta: jednostki systemd w repozytorium zgodne z działającymi
- [ ] 101 warta jednego formatu każdego pola
- [ ] testy bramki

## 2. Wydania, przedsionek, zatwierdzanie, cofanie — wzorem Vercela
- [ ] 104 układ katalogów: wydania, wskaźniki przedsionek i produkcja
- [ ] 21 wydanie = kod + baza + podgląd
- [ ] 30 cofnięcie jednym poleceniem — kod i baza razem
- [ ] 31 manifest wydania
- [n] 32 kopiowanie żywej bazy — odpada, kopią jest poprzednie wydanie
- [ ] 33 manifest i dziennik odrzuconych kandydatów zostają na zawsze
- [ ] 99 trzy ostatnie wydania gotowe do przełączenia
- [ ] 83 werdykt trójstanowy; bieg z zegara najwyżej pomarańczowy
- [ ] 84 ręczne zatwierdzenie jednym poleceniem
- [ ] 85 wykaz podmian w powiadomieniu
- [ ] 98 usługa sprawdza przy starcie zgodność kodu z bazą
- [ ] 1 kod wyjścia biegu zgodny z werdyktem
- [ ] 6 wyłącznik STOP w programie wejścia na produkcję
- [ ] 7 sprawdzenie zatrzymania usług przed przełączeniem
- [ ] 17 `stan_na` razem z `user_version`
- [ ] 76 znaczniki wydań
- [ ] skrypt migracji na nowy układ — przygotowany, nieuruchomiony
- [ ] `UKLAD.md` przebudowany

## 3. Źródła otwarte i bieg aktualizacji
- [ ] 103 Katalog Podmiotów Publicznych źródłem kontaktów i biegu
- [ ] 28 dopasowanie wszystkich kart, także 18 008 bez tożsamości pobrania
- [ ] 29 rejestr TERYT (TERC, SIMC) jako CSV, pobierany automatycznie
- [ ] 87 pola wielokrotne — podmiana według reguły Operatora
- [ ] 93 wydziały sądów w biegu
- [ ] 94 osoby funkcyjne sądów w biegu
- [ ] 95 bieg liczy podmiany wobec źródła prawdy
- [ ] 97 lista odrzuconych podmian
- [ ] 8 liczba pominiętych kart w dzienniku biegów
- [ ] 38 adwokaci i radcowie prawni jako kancelarie

## 4. Źródło prawdy, potok, schemat
- [ ] 89 założenie źródła prawdy — pliki danych z historią
- [ ] 90 baza budowana wyłącznie ze źródła; 8772 z tych samych wierszy
- [ ] 96 zapis zatwierdzonych zmian w źródle prawdy
- [ ] 36 schemat w jednym pliku, wersja schematu
- [ ] 34 klucze obce, NOT NULL, CHECK
- [ ] 14 właściwość miejscowa i rzeczowa osobno
- [ ] 18 ograniczenia UNIQUE
- [ ] 13 pole ustrukturyzowane zamiast doklejonej tablicy JSON
- [ ] 19 `--zrodla` w `scal_bazy.py`
- [ ] 22 `zbuduj_przedrostki()` w potoku
- [ ] 25 logika z heredoców do plików `.py`
- [ ] 26 zaszyta data w `zloz_baze.sh`
- [ ] 101 formaty kanoniczne pól
- [ ] testy potoku

## 5. Poprawki danych
- [ ] 9 NIP i REGON 27 kart gmin — numery urzędów ze stron BIP
- [ ] 10 wiązanie gmin o tej samej nazwie; 9 kart z cudzym TERYT; 11 urzędów bez karty
- [ ] 11 adres e-Doręczeń karty 15122
- [ ] 12 7 kodów TERYT przypisanych sądom z kilku województw
- [ ] 13 zakres właściwości — 377 urwanych zdań, 2 608 pustych
- [ ] 15 11 brakujących trybów w terminach zaskarżenia
- [ ] 16 rozjazdy warstw — 655 telefonów, 464 e-maile, osoby, właściwość, rachunki
- [ ] 17 2 błędne REGON-y
- [ ] 18 duplikaty logiczne scalone; `urzedy.klucz`
- [ ] 100 uzupełnienia z rejestru TERYT
- [ ] 101 telefony — separator, dopiski, 222 zapisy niekanoniczne

## 6. Wyszukiwarka i kontrakt asystenta
- [ ] 39 filtry zaawansowane; wzór wpisu = format zapisu w bazie
- [ ] 40 każde słowo musi pasować; „brak pozycji” ze wskazaniem słowa
- [ ] 41 `/wlasciwe` — pewność zgodna ze stanem
- [ ] 42 słownik asystenta wycofany; fakty wyłącznie z bazy
- [ ] 43 okno szuka tylko po nazwie; formy potoczne → „brak pozycji”
- [ ] 44 `/podpowiedz`
- [ ] 45 premia za kolejność słów na rdzeniach
- [n] 46 formy przymiotnikowe miejscowości — odpada
- [ ] 47 podpowiedź filtru obszaru przy nazwach powtarzających się
- [ ] 48 miernik trafności według nowych zasad
- [ ] 15 terminy zaskarżenia w odpowiedzi usługi
- [ ] 37 indeksy pod filtry
- [ ] 50 eksport CSV
- [ ] 52 `/otwarcia`
- [n] 53 odpada razem ze słownikiem
- [ ] 54 biała lista pól; bez opisów pochodzenia
- [ ] 55 dokumentacja tras
- [ ] 56 `/komornicy` — opis zgodny z zasadami
- [ ] 102 pole źródła dla stopki
- [ ] 58 niekolejne identyfikatory, płytkie stronicowanie
- [ ] `WYSZUKIWARKA.md` przebudowany
- [ ] `ASYSTENT.md` przebudowany

## 7. Bezpieczeństwo, usługi, ochrona przed pobieraniem, podgląd
- [ ] 57 zahartowanie 8773, token
- [ ] 58 budżet kart, limity, wykrywanie wzorca, powiadomienia
- [ ] 51 kody 429, 503, 404
- [ ] 59 jednostka API zgodna z działającą; drop-in pamięci
- [ ] 60 `MemoryMax` dla 8773
- [ ] 61 jednostki systemd w jednym katalogu
- [ ] 62 hasło i żeton podglądu w pliku poświadczeń
- [ ] 63 prawo zapisu do produkcji
- [ ] 64 zbłąkany proces Caddy — w pakiecie przełączenia
- [ ] 65 most e-kancelarii — rodzaje błędów
- [ ] 73 `instytucje_db.py`
- [ ] 49 podgląd — stan roboczy na żywo, zmiany względem produkcji
- [ ] Caddy z modułem limitu żądań — obok działającego
- [ ] testy 8772 i uwierzytelnienia 8773
- [ ] `INSTYTUCJE.md` przebudowany

## 8. Jakość kodu, repozytorium, dokumentacja
- [ ] 68 pomiar pokrycia całości
- [ ] 70 mypy
- [ ] 71 ruff — nowe reguły
- [ ] 75 procedura podziału kod/dane — próba na kopii
- [ ] 77 `.gitignore`, `.gitleaksignore`, `typos.toml`
- [ ] 78 surowy XML z historii do LFS
- [ ] 79 dokumentacja według `WYMAGANIA-STALE.md`
- [ ] 80 `kod/korekty/README.md`
- [ ] 81 liczby wyliczane automatycznie
- [ ] 82 `sprzatanie.sh` — zabezpieczony, niewpięty
- [ ] 23 moduły osierocone — wpięte albo opisane
- [ ] 74 rejestr rodzajów w jednym miejscu
- [ ] 66 układ pakietowy — przygotowanie
- [ ] testy modułów korekt

## S. Scalanie
- [ ] scalenie ośmiu gałęzi
- [ ] zmiany wymagane między częściami
- [ ] 66 układ pakietowy na całości
- [ ] 70, 71 mypy i ruff na całości
- [ ] zestawy zmian zastosowane w źródle prawdy
- [ ] 75 podział kod/dane; kod w prywatnym repozytorium GitHub
- [ ] pierwsze wydanie w nowym układzie — kandydat w przedsionku, werdykt pomarańczowy
- [ ] pakiet przełączenia produkcji przygotowany

## D. Domknięcie (agent domykający, po scaleniu)
- [ ] 105 pakiet przełączenia: przepięcie `biezaca/` i `aktualizacje/` do wydań; kopia bezpieczeństwa, zrzut podglądu i stare README — usunięte w warunkach bezpieczeństwa
- [ ] 106 martwy kod usunięty; pkt 23 zastąpiony
- [ ] 107 dwa repozytoria: `dane/` z własnym gitem, tylko serwer, blokada wypchnięcia; cofnięcie i zatwierdzenie w parze z danymi; warta spójności
- [ ] 108 dokumenty wiążące zgodne z 105–107
- [ ] 109 weryfikacja przedsionka na dowodach: dowód przy każdej zmianie, sygnały ostrzegawcze, procedura `WERYFIKACJA-PRZEDSIONKA.md`
- [ ] 29 droga pobierania TERYT wpięta w moduł rejestru
- [ ] 111 jedno polecenie roota dla Operatora: katalogi środowiska testowego, klucz Map Google do /etc/danaco
- [ ] 110 mapa Google na karcie: pole `mapa` w usłudze, mapa w podglądzie, „Wyznacz trasę”, ładowanie po kliknięciu

## Decyzja Operatora
- [ ] przełączenie produkcji na nowe wydanie — ręcznie, po weryfikacji
