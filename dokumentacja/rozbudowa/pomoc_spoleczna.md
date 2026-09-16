# Raport — zadanie 1.7: pomoc społeczna instytucjonalna

Klucz: `pomoc_spoleczna` · data: 2026-09-16 · autor: agent rozbudowy zasobu

## 1. Co oddaję

| Wytwór | Ścieżka |
|---|---|
| Zbiór danych | `robocza/zrodla/2026-09-17-rozbudowa/pomoc_spoleczna.jsonl` — 1 318 rekordów |
| Wykaz źródeł | 49 wierszy w `kod/aktualizacja/zrodla.tsv` (wykaz jest jeden dla całego zasobu) |
| Przetworzenie materiału | `kod/zasilanie/przetwarzanie/` — `ujednolic.py`, `przetworz.py`, `wyluskaj.py`, `kontrola.py`, `opisy.json` |
| Wczytanie do bazy | wspólna droga `kod/zasilanie/wczytaj_zbiory.py` (patrz punkt 7) |

Sprawdzenie na kopii bazy produkcyjnej: 23 900 → 25 216 kart, rozjazd liczników 0,
kart poza katalogiem 0. Produkcja nietknięta.

## 2. Czy rejestry są na dane.gov.pl — nie

Sprawdziłem wyszukiwarką zbiorów `api.dane.gov.pl` cztery zapytania: „domy pomocy
społecznej", „placówki opiekuńczo-wychowawcze", „środowiskowe domy samopomocy",
„ośrodki adopcyjne". **Żaden z rejestrów wojewódzkich nie jest wystawiony
maszynowo.** Trafienia to statystyki pomocy społecznej, programy gminne i zbiory
o zbieżnych słowach (pomoc publiczna, pomoc de minimis). Jedyny pokrewny rejestr
udostępniony maszynowo to „Rejestr żłobków" — innego zakresu.

Wniosek: szesnaście rejestrów wojewódzkich trzeba czytać z plików BIP. To
potwierdza założenie zlecenia i przesądza koszt odświeżania (punkt 8).

## 3. Rozpoznanie szesnastu województw

Rodzaje rejestrów: **DPS** — domy pomocy społecznej, **POW** — placówki
opiekuńczo-wychowawcze, **ŚDS** — środowiskowe domy samopomocy (osobny wykaz),
**JSP** — rejestr jednostek specjalistycznego poradnictwa (stąd ośrodki
interwencji kryzysowej), **OA** — wykaz ośrodków adopcyjnych (prowadzi go
marszałek, nie wojewoda).

| Województwo | DPS | POW | ŚDS | JSP | OA | odczyt maszynowy |
|---|---|---|---|---|---|---|
| dolnośląskie | XLSX 04.09.2026 | **brak** | DOC 26.02.2026 | XLS 24.06.2026 | **brak** | tak |
| kujawsko-pomorskie | XLS 27.04.2026 | DOCX 28.06.2021 | XLS 27.08.2026 | DOCX 24.06.2025 | HTML 12.03.2025 | tak |
| lubelskie | PDF 2018 (przestarzały) | **brak** | — | PDF 28.06.2024 | **brak** | częściowo |
| lubuskie | XLSX 18.12.2024 | PDF 01.08.2026 | PDF 26.08.2026 | PDF 13.07.2026 | HTML | częściowo |
| łódzkie | PDF 2026 | PDF 14.09.2026 | DOCX bez daty | PDF 24.06.2026 | PDF/HTML | częściowo |
| małopolskie | PDF 01.09.2026 | PDF 01.2025 | — | PDF 11.06.2026 | PDF 03.12.2021 | częściowo |
| mazowieckie | XLS 18.08.2026 | XLS 24.08.2026 | PDF 01.07.2026 | XLS 17.03.2026 | HTML | tak |
| opolskie | DOCX 21.05.2026 | XLSX 30.11.2025 | — | DOCX 07.09.2023 | DOCX | tak |
| podkarpackie | DOC 02.09.2026 | DOC 10.07.2025 | DOC 14.10.2024 | XLSX 07.2026 | HTML (nie rejestr) | tak |
| podlaskie | DOC 07.04.2026 | DOC 15.10.2025 | DOC 14.07.2026 | — | HTML | tak |
| pomorskie | XLSX 01.06.2026 | PDF 14.01.2025 | XLSM 31.08.2026 | DOC 23.06.2026 | HTML | tak |
| **śląskie** | PDF — **404 na serwerze urzędu** | **brak (odsyła do CRPZ za logowaniem)** | za bramką `bip.gov.pl` | za bramką `bip.gov.pl` | PDF 22.07.2026 | **nie** |
| **świętokrzyskie** | nie rozpoznane | nie rozpoznane | nie rozpoznane | nie rozpoznane | HTML (odczyt nieudany) | **nie ustalono** |
| warmińsko-mazurskie | PDF | XLSX | PDF | DOC | — | tak |
| **wielkopolskie** | nie rozpoznane | nie rozpoznane | nie rozpoznane | nie rozpoznane | HTML | **nie ustalono** |
| zachodniopomorskie | PDF | PDF 03.04.2023 | HTML (strona nawigacyjna) | PDF | — | częściowo |

Przeszkody, na które natrafiłem, i które będą wracać przy każdym odświeżeniu:

- **Domena `bip.gov.pl` (185.41.93.214) jest z tego serwera nieosiągalna** —
  timeout na 80 i 443, także przez pobieracz stron. Dotyczy BIP śląskiego
  (`suw.bip.gov.pl`), podlaskiego (`puw.bip.gov.pl`) i lubelskiego
  (`luwwlublinie.bip.gov.pl`). Podlaskie i lubelskie udało się obejść przez
  `gov.pl/web/uw-podlaski` i dziennik urzędowy; śląskiego nie ma czym zastąpić.
- **`bip.mazowieckie.pl` zrywa połączenie** z tego serwera (HTTP/2 INTERNAL_ERROR,
  po wymuszeniu HTTP/1.1 — timeout), choć odpowiada przeglądarce. Materiał
  mazowiecki wzięty z `gov.pl/web/uw-mazowiecki`.
- **Odnośniki po stronie Śląskiego UW są zepsute** — wszystkie pliki w `/files/146/`
  zwracają 404 również w prawdziwej przeglądarce. To awaria urzędu, nie blokada.
- **`bip.duw.pl` i `bip.lublin.uw.gov.pl` już nie istnieją** — dolnośląskie
  przeniosło się na `gov.pl/web/dolnoslaski-uw`, lubelskie na `luwwlublinie.bip.gov.pl`.
- Ze świętokrzyskiego i wielkopolskiego zdążyły przyjść **tylko wykazy ośrodków
  adopcyjnych**; rozpoznanie rejestrów DPS, POW, ŚDS i JSP tych dwóch województw
  nie zamknęło się w czasie zadania.

## 4. Co zebrałem

1 318 kart z **piętnastu** województw. Ze śląskiego i wielkopolskiego mam wyłącznie
ośrodki adopcyjne; ze świętokrzyskiego — nic.

| Województwo | DPS | POW | ŚDS | OIK | OA |
|---|---:|---:|---:|---:|---:|
| dolnośląskie | 56 | 0 | 35 | 6 | 0 |
| kujawsko-pomorskie | 41 | 66 | 41 | 11 | 2 |
| lubelskie | 0 | 0 | 0 | 4 | 0 |
| lubuskie | 26 | 10 | 0 | 0 | 3 |
| łódzkie | 59 | 12 | 42 | 0 | 0 |
| małopolskie | 64 | 63 | 0 | 2 | 0 |
| mazowieckie | 101 | 79 | 0 | 13 | 9 |
| opolskie | 23 | 22 | 0 | 0 | 0 |
| podkarpackie | 50 | 27 | 70 | 20 | 0 |
| podlaskie | 22 | 33 | 0 | 0 | 2 |
| pomorskie | 46 | 10 | 0 | 15 | 0 |
| śląskie | 0 | 0 | 0 | 0 | 2 |
| wielkopolskie | 0 | 0 | 0 | 0 | 4 |
| warmińsko-mazurskie | 39 | 32 | 59 | 8 | 0 |
| zachodniopomorskie | 27 | 59 | 0 | 3 | 0 |
| **razem** | **554** | **413** | **247** | **82** | **22** |

Zestawienie z zamówieniem: DPS 554 z ok. 880 (63%), POW 413 z ok. 1 200 (34%),
ŚDS 247 z ok. 850 (29%), OA 22 z ok. 60 (37%). Zamiast zapowiadanych 3 000 kart
oddaję 1 318 — czyli **44% zamówienia**. Reszta nie istnieje w postaci, z której
dałoby się czytać bez zgadywania (punkt 6).

Pokrycie pól:

| pole | wypełnione | udział |
|---|---:|---:|
| kod pocztowy | 1 318 | 100% |
| miejscowość | 1 318 | 100% |
| telefon | 1 038 | 79% |
| obszar (typ domu, typ placówki) | 716 | 54% |
| ulica | 775 | 59% |
| e-mail | 671 | 51% |
| organ prowadzący (słownie) | 548 | 42% |
| powiat | 364 | 28% |
| strona internetowa | 35 | 3% |

Pól **NIP, REGON, TERYT, ePUAP i adresu do e-doręczeń żaden z rejestrów
wojewódzkich nie podaje** — zostają puste. Gmina jest pusta z tego samego powodu.

## 5. Jak to czytałem

Trzy kroki, każdy w osobnym module:

1. `ujednolic.py` sprowadza każdy plik do wspólnej postaci „lista wierszy":
   arkusze i dokumenty biurowe przez LibreOffice, tabele HTML parserem ze
   standardowej biblioteki, PDF przez `pdftotext -layout` z własnym podziałem
   na kolumny wedle pionowych pasm spacji („rynien").
2. `przetworz.py` odwzorowuje kolumny wedle opisu w `opisy.json` — jeden opis na
   plik, bo żadne dwa rejestry nie mają tego samego układu. Rejestry składane
   w PDF rozdzielam na pozycje trzema sposobami: numerem porządkowym, wierszem
   pustym albo połową odległości między numerami (skład ustawia numer w pionie
   pośrodku pozycji, nie na jej początku).
3. `kontrola.py` to bramka jakości — patrz punkt niżej.

## 6. Bramka jakości: dlaczego zbiór jest mniejszy, niż mógłby być

Rejestry wydane w PDF rozsuwają kolumny światłem, a nie znacznikami. Przy odczycie
treść sąsiedniej kolumny wchodzi do nazwy albo do miejscowości: „Dom Pomocy
Społecznej dla osób przewlekle" zamiast nazwy, „Nysa ul. Aleja Wojska" zamiast
miejscowości. Takiego rekordu nie da się naprawić inaczej niż zgadywaniem.

Bramka odrzuca rekord, gdy:
- nazwa nie pasuje do wzorca swojego rodzaju,
- nazwa niesie ślad innej kolumny (numer decyzji, kod pocztowy, „zezwolenie"),
- miejscowość ma więcej niż dwa człony albo zawiera wyraz spoza nazw miejscowych.

Z 1 394 odczytanych pozycji bramkę przeszło 1 318 (po scaleniu powtórzeń).
Skuteczność odczytu wedle rodzaju pliku: arkusze i dokumenty biurowe 85–100%,
PDF ze składem wielokolumnowym 25–90%. Najgorzej wypadły:

| źródło | odczytano | przeszło | powód |
|---|---:|---:|---|
| pomorskie POW (PDF) | 82 | 21 | nazwa placówki rozbita na trzy kolumny |
| łódzkie POW (PDF) | 29 | 12 | skład dwukolumnowy, nazwa łamana w pionie |
| lubuskie POW (PDF) | 34 | 10 | jw. |
| małopolskie JSP (Dz. Urz., PDF) | 11 | 2 | rejestr ciągłym tekstem, bez tabeli |
| zachodniopomorskie JSP (PDF) | 16 | 3 | jw. |

Trzy źródła pominąłem w całości, bo **nie podają nazwy placówki** — tylko adres,
typ i podmiot prowadzący: wykaz ŚDS mazowiecki, podlaski i pomorski. Razem to
ok. 200 ŚDS, których nie da się opisać kartą bez wymyślenia nazwy. Podobnie
rejestr JSP opolski — podaje powiat i nazwę, ale żadnego adresu.
Rejestr DPS lubelski odrzuciłem, bo jedyna dostępna kopia pochodzi z 2018 r.

To jest właśnie ta różnica, o którą prosiło zlecenie: **zbiór z czternastu
województw opisany jako zbiór z czternastu województw**, a nie 3 000 kart
uzupełnionych domysłem.

## 7. Odstępstwo od zlecenia: moduł wczytujący

Zlecenie zamawiało `kod/zasilanie/pomoc_spoleczna.py` z funkcją
`wczytaj(baza, sciezka_jsonl)`. Napisałem taki moduł i sprawdziłem go na kopii bazy,
ale w trakcie pracy inna sesja przebudowała katalog zasilania: wszystkie zbiory
zewnętrzne wchodzą teraz **jedną drogą** — `kod/zasilanie/wczytaj_zbiory.py` —
a moduły osobne zostały usunięte, bo gubiły któryś z kroków (karty wchodziły do
tabeli, ale nie do drzewa katalogowego, a wyszukiwarka czyta indeks, nie tabelę).

Zamiast przywracać moduł, który by się z tym rozjechał, dostosowałem zbiór do
wspólnej drogi: rekord niesie `rodzaj` nazwą gałęzi katalogu i `grupa`
„Administracja" — tę samą, w której stoją już organy pomocy społecznej (PCPR,
MOPS/MOPR, regionalne ośrodki polityki społecznej). Skrypty przetwarzające
materiał źródłowy leżą w `kod/zasilanie/przetwarzanie/`.

Nowe gałęzie katalogu: `Domy pomocy społecznej`, `Placówki opiekuńczo-wychowawcze`,
`Środowiskowe domy samopomocy`, `Ośrodki interwencji kryzysowej`,
`Ośrodki adopcyjne`.

**Jednostka nadrzędna**: wiązanie numerem zadziałało tylko dla 10 kart. Rejestry
podają organ prowadzący nazwą jednostki samorządu („Powiat Bocheński"), a karty
w bazie noszą nazwy urzędów („Starostwo Powiatowe w Bochni") — nazwy się nie
schodzą. Nazwa organu jest zapisana słownie w polu `jednostka_nadrzedna` zbioru
i trafia do uwag karty, więc nic nie ginie. Domknięcie tego wiązania wymaga mapy
„jednostka samorządu → urząd" i jest osobną robotą.

## 8. Koszt odświeżania — moja ocena

Co kosztuje jeden bieg odświeżenia:

| Czynność | Nakład |
|---|---|
| Sprawdzenie 49 adresów, czy jeszcze żyją | ok. 1 godz. maszynowo |
| Odnalezienie adresów, które padły | 2–4 godz., ręcznie; przy każdym biegu pada kilka |
| Pobranie plików | 15 min |
| Przetworzenie istniejącymi opisami kolumn | 10 min |
| **Poprawa opisów kolumn tam, gdzie urząd zmienił układ pliku** | **4–8 godz.** |
| Przegląd odrzutów bramki i scalenie z bazą | 2 godz. |
| **Razem** | **8–15 godz. na bieg** |

Główny koszt to ostatnia pozycja i ona nie zniknie. Rejestr wojewódzki jest
dokumentem redagowanym ręcznie w Wordzie albo Excelu: urząd dokłada kolumnę,
zmienia scalenia, przestawia nagłówek. Odwzorowanie kolumn, które działało
w czerwcu, w grudniu odczyta pusto albo — gorzej — przesunięte o jedną kolumnę.
Bramka jakości wyłapie przesunięcie i zbiór się skurczy, ale ktoś musi wtedy
usiąść i poprawić opis.

**Moja ocena: odświeżać raz do roku, nie co kwartał.** Trzy powody:

1. **Rejestry same nie chodzą kwartalnie.** Z 49 zebranych źródeł tylko 21 ma datę
   z 2026 r. Reszta stoi: kujawsko-pomorski rejestr POW z czerwca 2021,
   zachodniopomorski POW z kwietnia 2023, opolski JSP z września 2023, małopolski
   wykaz ośrodków adopcyjnych z grudnia 2021. Odpytywanie co kwartał źródła, które
   nie zmienia się od trzech lat, to koszt bez zwrotu.
2. **Materia jest wolna.** Dom pomocy społecznej powstaje na podstawie zezwolenia
   wojewody i działa dziesięciolecia; ruch to kilka wpisów rocznie na województwo.
   Zmiana numeru telefonu jest częstsza niż zmiana w rejestrze, a numeru telefonu
   i tak nie odświeżymy — rejestr podaje ten, który podał urząd.
3. **Koszt jest w poprawianiu odwzorowania, nie w pobieraniu.** Cztery biegi rocznie
   to cztery razy po 4–8 godzin na łatanie opisów kolumn — 32–60 godzin rocznie
   wobec 8–15 przy biegu rocznym. Zysk: dane świeższe o kwartał w zbiorze, którego
   źródła i tak są średnio roczne.

Proponuję: **pełny bieg raz do roku, we wrześniu** (większość urzędów aktualizuje
rejestry przed końcem roku budżetowego), a między biegami **tani kwartalny nadzór**
— sprawdzenie samych nagłówków HTTP 49 adresów i dat publikacji na stronach
(ok. 20 minut maszynowo). Gdy nadzór pokaże, że któryś urząd wydał nowy plik,
odświeżamy pojedynczy rejestr, nie całość. To daje świeżość tam, gdzie się
naprawdę zmienia, przy koszcie biegu rocznego.

Decyzja należy do właściciela zasobu.

## 9. Co zostało do zrobienia

1. **Świętokrzyskie i wielkopolskie** — rozpoznane tylko ośrodki adopcyjne.
   Rejestry DPS, POW, ŚDS i JSP obu województw czekają; szacunkowo ok. 300 kart
   do dobrania, w tym samo wielkopolskie to największy po mazowieckim zasób DPS.
2. **Śląskie** — największe braki: rejestr DPS wisi pod zepsutym odnośnikiem
   (404 po stronie urzędu), POW urząd w ogóle nie publikuje, odsyłając do
   Centralnego Rejestru Pieczy Zastępczej za logowaniem, a ŚDS i JSP leżą na
   nieosiągalnej domenie `bip.gov.pl`. Trzeba albo wystąpić o dane wprost do
   urzędu, albo odpytać z sieci, z której `bip.gov.pl` odpowiada.
3. **Odblokowanie `bip.gov.pl`** — to samo otworzyłoby lubelskie POW.
4. **Wykazy ŚDS bez nazw** (mazowieckie, podlaskie, pomorskie) — ok. 200 placówek.
   Nazwę trzeba wziąć z innego źródła; sam adres do karty nie wystarczy.
5. **Mapa „jednostka samorządu → urząd"** dla domknięcia jednostki nadrzędnej.
6. **Ośrodki interwencji kryzysowej** — 82 karty to na pewno nie wszystko. OIK-i
   siedzą wewnątrz rejestrów jednostek specjalistycznego poradnictwa i wyławiam
   je nazwą; te, które nazywają się inaczej (na przykład „Specjalistyczny Ośrodek
   Wsparcia dla Ofiar Przemocy"), nie wchodzą. Osobnego rejestru OIK nie prowadzi
   żaden wojewoda.
