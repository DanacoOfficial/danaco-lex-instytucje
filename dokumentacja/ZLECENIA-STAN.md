# Stan wykonania zleceń

## A. Zasób (grupa 1)
- [x] 1.3 e-Doręczenia — 137 uzupełnień; 12 718 bez odpowiednika w wykazie (strukturalnie)
- [x] 1.4 lasy i przyroda — 516 kart (429 nadleśnictw)
- [x] 1.5 samorządy zawodowe — 136 kart
- [x] 1.6 nauka — 304 karty
- [~] 1.7 pomoc społeczna — 1 312 z ~3 000 (3 województwa: serwery nieosiągalne)
- [x] 1.8 WORD, drogi, kultura — 483 karty + 83 komórki
- [x] 1.9 dyplomacja — 811 kart
- [ ] 1.2 identyfikatory — NIP 37 %, REGON 42 % (reszta strukturalnie poza wykazem)

## B. Funkcje (grupa 2)
- [x] 2.1 właściwość po adresie — trasa /wlasciwe
- [x] 2.2 ścieżki odwoławcze — 66 393 kroki na 21 363 kartach (77,8 % zasobu);
      liczba 46 858 w poprzedniej wersji tego wykazu opisywała stan sprzed
      rozszerzeń z 17.09.2026
- [x] 2.3 podstawy prawne ELI — 1 197
- [x] 2.8 geokodowanie — 26 315 kart
- [x] 2.9 eksport kancelaryjny — /eksport (blok, vCard, CSV)
- [x] 2.10 kontrola dubletów — 173 pary; świeżość przy karcie
- [n] 2.4 wyszukiwanie po nazwisku — ODRZUCONE przez Operatora
- [n] 2.7 wersjonowanie historyczne — ODRZUCONE przez Operatora

## C. Ulepszenia silnika (17 z przeglądu)
- [x] 1 karty doboru w pamięci
- [x] 2 kolejka nasłuchu 128
- [x] 3 kompresja poziomu 1
- [x] 4 ANALYZE w potoku składania
- [x] 5 dziennik zapytań z czasem i torem
- [x] 6 materializowany indeks podpowiedzi — 11–20 ms → 0,4 ms
- [x] 7 tor pełnotekstowy jako stały sygnał
- [x] 8 odmiana nieregularna miejscowości
- [x] 9 skróty z katalogu rodzajów — 111
- [x] 10 sufit fasety
- [x] 11 wieloprocesowość usługi — wdrożona i włączona w jednostce (4 procesy)
- [x] 12 jedna reguła normalizacji
- [x] 13 trafność wobec odniesienia
- [x] 14 zapisywany bieg wydajności
- [x] 15 testy jednostkowe silnika
- [x] 16 znamię reguł indeksu
- [x] 17 zastrzeżenia korekt w bramce
- [odrzucone po pomiarze] premia za pokrycie nazwy

## D. Wymagania stałe Operatora
- [x] jedna baza, własny silnik, indeksacja, słowa kluczowe
- [x] każde słowo kluczem; „sądy" i „wrocław" działają
- [x] aktualizacja kwartalna, ostatnia niedziela, 04:00, tylko pola
- [x] nigdy nie dodaje ani nie kasuje kart — twardy warunek + test
- [x] przedsionek, wersjonowanie, punkt odtworzeniowy
- [x] podgląd na test.danaco-lex.pl, hasło bez loginu, port zamknięty poza pracami
- [x] zero śmieci, katalogi celowe
- [x] znak wydawcy w danych, nie w indeksie
- [x] brak odnośników do cudzych serwisów
- [x] skróty z dwukropkiem, linki mailto/www, wydziały rozwijane, drzewo zwinięte

## E. Usterki zgłoszone przez weryfikatora — domknięcie
- [x] adres wklejony w nazwę (rejestry wojewódzkie) — 135 kart rozdzielonych, nazwa
      źródłowa zachowana w `nazwa_glowna`
- [x] adresy witryn bez schematu — 243 uzupełnione o `https://`
- [x] REGON-y zapisane notacją wykładniczą arkusza — 4 pola wyczyszczone
      (liczba w takim zapisie identyfikatorem nie jest)
- [x] placówki akredytowane dla Polski z siedzibą za granicą — 54 karty w osobnej
      gałęzi katalogu zamiast w rodzaju krajowym
- [x] w ścieżce odwoławczej organ zamiast urzędu obsługującego — 6 233 kroki,
      65 nazw (wojewoda, dyrektor IAS, inspektorzy)
- [x] ścieżka odwoławcza wydawana na karcie i w podglądzie — dotąd leżała
      w bazie i liczył ją wyłącznie miernik strony głównej
- [x] `/wlasciwe?kod=` schodzi do sektora pocztowego, gdy pod kodem nie siedzi
      żadna instytucja (81-701 → Sopot, 28 organów)
- [x] bramka widzi poprawkę wartości, nie tylko liczby wierszy — znamię treści
      kart (`odcisk_tresci`); bez niego korekta 135 kart czytała się jako bieg pusty

## G. Rozszerzenie warstwy odwoławczej
- [x] zaskarżenie czynności notariusza i komornika — 8 903 kroki na 6 235 kartach;
      pokrycie warstwy 36,6 % → 59,3 % kart zasobu. Droga sądowa, nie
      administracyjna: zażalenie na odmowę czynności notarialnej do sądu
      okręgowego (art. 83 § 1 Prawa o notariacie) i skarga na czynność
      komornika do sądu rejonowego (art. 767 § 1 k.p.c.), a zażalenie do okręgu
      tylko tam, gdzie ustawa je przewiduje. Bez ścieżki zostaje 11 kancelarii
      notarialnych i 68 komorniczych — nie mają ani kodu TERYT, ani sądu
      w nazwie własnej.

- [x] ubezpieczenia społeczne, orzekanie o niepełnosprawności i drogi —
      2 669 kroków na 1 440 kartach; pokrycie warstwy 59,3 % → 64,5 %.
      Odwołanie od decyzji ZUS i KRUS do sądu okręgowego — sądu pracy
      i ubezpieczeń społecznych, dalej apelacja; zespół powiatowy do spraw
      orzekania → zespół wojewódzki, a od jego orzeczenia sąd; decyzje
      zarządcy drogi → samorządowe kolegium odwoławcze. Zarządy dróg nie mają
      w bazie ani jednego kodu TERYT, więc kolegium dobiera się po kodzie
      odczytanym z przewagi wystąpień w miejscowości.

- [x] służby, inspekcje i jednostki szczebla wojewódzkiego — 6 631 kroków na
      2 667 kartach; pokrycie warstwy 64,5 % → 74,2 %. Organem wyższego stopnia
      jest odpowiednik wojewódzki (art. 127 § 2 k.p.a.), a dalej biegnie droga
      sądowoadministracyjna. Pola jednostki nadrzędnej nie dało się użyć: niesie
      organ prowadzący albo krajowy (komenda powiatowa PSP ma tam starostwo),
      więc odpowiednik wojewódzki dobiera się po kodzie województwa. Straż
      gminna osobno: nie wydaje decyzji, więc wpisana jest wyłącznie droga
      z odmowy przyjęcia mandatu do sądu rejonowego (art. 99 k.p.w.).
- [x] organ zamiast urzędu także w nowych warstwach — 8 474 kroki, 128 nazw
      (wojewódzki lekarz weterynarii, komendant wojewódzki, dyrektor RDLP).

- [x] Wody Polskie, prokuratury rejonowe, oddziały ARiMR, zakłady karne —
      886 kroków na 535 kartach; pokrycie warstwy 74,2 % → 76,2 %. Prokuratura
      ma dwie drogi w dwóch wariantach: zażalenie do prokuratora nadrzędnego
      (art. 302 § 3 k.p.k.) i zażalenie do sądu na odmowę wszczęcia albo
      umorzenie (art. 306 § 1 k.p.k.). Zakład karny — sąd penitencjarny,
      którym jest sąd okręgowy (art. 7 § 1 i 2 k.k.w.).

- [x] biura powiatowe ARiMR i oddziały celne — pokrycie 76,2 % → 77,8 %.
      Kierownik biura powiatowego wydaje decyzje z upoważnienia dyrektora
      oddziału, więc odwołanie i tak trafia do Prezesa Agencji; oddział celny
      działa w izbie administracji skarbowej, a organem odwoławczym jest
      dyrektor izby właściwej dla województwa (art. 221 Ordynacji podatkowej).

### Rodzaje świadomie bez ścieżki
Ścieżki nie dostaje jednostka, która sama nie rozstrzyga. Dom pomocy
społecznej, placówka opiekuńczo-wychowawcza i środowiskowy dom samopomocy
przyjmują na podstawie decyzji starosty albo ośrodka pomocy społecznej —
zaskarża się tamtą decyzję, nie placówkę. Muzeum, uczelnia, konsulat honorowy
i zespół kuratorskiej służby sądowej nie wydają rozstrzygnięć w rozumieniu
k.p.a. Nadzór wodny pominięto z innego powodu: przypisania nadzór → zarząd
zlewni baza nie ma, a zlewnie biegną wzdłuż rzek, nie granic województw.

## H. Naprawy po audycie z 17.09.2026
- [x] zgoda na zmianę składu zdjęta ze sztywna z `wdroz_wytwor.sh` — jest
      argumentem wymagającym powodu, powód idzie do dziennika biegów; ponad
      `PROG_SPADKU_BEZWZGLEDNY = 0.10` zgoda niczego już nie znosi. Cztery
      testy, w tym regresyjny na treść skryptu.
- [x] uwagi korekt przestały ginąć — przy zgodzie na zmianę składu były
      nadpisywane wykazem spadków, więc 39 zastrzeżeń nie docierało do wyniku.
- [x] sierota w `karty_katalog` (karta 1056) zdjęta; bramka liczy takie
      wiersze i traktuje jako zarzut.
- [x] `pewnosc` w jednym zapisie — 2 668 kroków „zależna" → „zależne";
      klient filtrujący po tej wartości gubił je bez śladu.
- [x] adres witryny z podwójnym przedrostkiem `www.https://` — 1 karta.
- [x] kolumna `potwierdzono` założona w bazie; świeżość przy karcie działa,
      a nie schodzi po cichu do daty całej bazy.
- [x] indeksy pod trasę właściwości: `wlasciwosc(teryt)`, `wlasciwosc(obszar)`
      oraz indeks na wyrażeniu `karty(substr(teryt,1,4), rodzaj)` — trasa
      `/wlasciwe` z 21 ms na 10,7 ms mierzone przez usługę (7,5 ms w samym
      silniku).
- [x] bramka widzi zmianę indeksów — `odcisk_schematu` obejmuje teraz
      `sqlite_master`; dołożenie indeksu czytało się jako bieg pusty.
- [x] sufit wiersza dostępowego w dzienniku usługi (400 znaków) — zapytanie
      na pięć tysięcy znaków dawało wpis tej samej długości.
- [x] nagłówki ochronne w API 8772 (`nosniff`, `DENY`, `no-referrer`) —
      wcześniej miała je tylko wyszukiwarka.
- [x] zdjęty dublet jednostki systemowej wyszukiwarki; została jedna kopia,
      ta z `DANACO_SZUKAJ_PROCESOW=4`.
- [x] sprzeczność `.gitignore` z `.gitattributes` na `*.xml` i `*.zip`;
      katalog KPP ignorowany wzorcem `*-kpp/`, nie nazwą z datą.
- [x] cztery nieprawdziwe wiersze w `WERYFIKACJA-KONCOWA.md` i liczba kroków
      w tym wykazie doprowadzone do stanu zasobu.

## I. Naprawy po drugim audycie (17.09.2026, wieczór)
- [x] wymóg powodu zgody przeniesiony ze skryptu do mechanizmu — `test_bazy.py`
      i `wejscie_na_produkcje.py` odmawiają biegu bez `--powod-skladu`
      (kod 2); dotąd warunek stał tylko w powłoce i wywołanie bramki wprost
      omijało go w całości.
- [x] wyłącznik `produkcja/STOP` kończy kodem 3, nie 0 — automat odczytywał
      wstrzymanie jako powodzenie.
- [x] nagłówki ochronne w jednym miejscu i na **każdej** ścieżce odpowiedzi:
      także przy 304 i przy wydaniu pliku z `/eksport` (jedyna trasa oddająca
      plik do pobrania).
- [x] `potwierdzono` wypełnione wstecz z dat pobrania warstwy zastanej —
      22 310 kart z własną datą; 5 150 bez rodowodu czeka na bieg kwartalny
      i jest zgłaszane jako zastrzeżenie, a nie przemilczane.
- [x] 1 525 jednostek lokalnych (REGON czternastoznakowy) powiązanych z kartą
      macierzystą rolami „jednostka lokalna" i „jednostka macierzysta" —
      3 050 powiązań. Audyt odczytał je jako dublety; zwinięcie zabrałoby
      prawdziwe adresy oddziałów.
- [x] telefony: 400 → 226 wartości poza postacią kanoniczną. Numer, który da
      się rozebrać, jest rozbierany, a człon nierozpoznany (infolinia
      pięciocyfrowa, zakres „do 53") idzie na koniec jako tekst, zamiast
      przepadać razem z całym polem. Rozpoznawany jest też zapis sprzed 2005
      roku z zerem przed kierunkowym.
- [x] kontrola wartości `pewnosc` pilnuje całego słownika, nie samych znanych
      błędów — czwarta, nowa wartość przeszłaby dotąd w milczeniu.
- [x] zwinięcie karty zabiera ze sobą warstwy prawne (`sciezki_odwolawcze`,
      `podstawy_prawne`) i zeruje wskazania na nią jako organ — dotąd zostawały
      kroki wskazujące kartę, której nie ma.
- [x] kolizja skrótu „US" w słowniku asystenta (urząd skarbowy wobec urzędu
      statystycznego).

### Ustalenie wbrew audytowi
Audyt zgłosił „16 realnych dubletów (ta sama nazwa, rodzaj i TERYT)".
Sprawdzone karta po karcie: **to nie są dublety**. Ośrodek pomocy gminy
miejskiej i gminy wiejskiej o tej samej nazwie mają różne NIP-y i różne adresy
(Dzierżoniów: Szkolna 24 i Piastowska 1), a Miejski Ośrodek Pomocy Społecznej
w Pile występuje trzy razy, bo dwie karty to jego jednostki lokalne z REGON-em
czternastoznakowym. Zwinięcie któregokolwiek z tych zestawów usunęłoby
prawdziwy adres. Zamiast zwijania — wiązanie.

## J. Domknięcie braków (18.09.2026)
- [x] testy warstw dotąd niepokrytych: usługa HTTP (20 prób — trasy, kody,
      biała lista parametrów, nagłówki na każdej ścieżce, 304, wydanie pliku,
      HEAD, wstrzyknięcia, brak śladu stosu), zasilanie (7), podgląd (5),
      kontrola dubletów (3), scalanie (7), pobieranie (6). Testy 209 → **235**.
- [x] `teryt_jednostki` dopisane do schematu scalenia — kolumna, na której stoi
      trasa właściwości i osiem korekt, nie była w nim zadeklarowana; baza
      złożona samym schematem wywracała `/wlasciwe` na „no such column".
      Wyszło z prób warstwy usług, nie z audytu.
- [x] właściwość miejscowa **33,1 % → 55,6 %** (15 276 kart): jednostki gminne
      i powiatowe dostały obszar własny, bo ich właściwość wynika z ustroju,
      a nie z rozporządzenia. Notariuszy i komorników świadomie pominięto —
      notariusz obszaru nie ma, a rewir komornika wyznacza sąd rejonowy, nie
      gmina kancelarii.
- [x] telefony **400 → 222**; numer wewnętrzny rozpoznawany we wszystkich
      czterech zapisach („wew.", „wewn.", „w.", „w"), zapis sprzed 2005 roku
      z zerem przed kierunkowym, człon nierozpoznany zachowany jako tekst.

### Czego nie da się naprawić bez zgadywania
Pozostałe **222 telefony** to usterki źródła, nie zapisu: numer urwany
(`(41) 368-24-4`), kierunkowy, którego nie ma (`(39) 324-70-25`), numer
siedmiocyfrowy sprzed reformy numeracji, sama infolinia. Dopisanie brakującej
cyfry byłoby wpisaniem numeru, pod którym nikt nie odbiera. Pole zostaje
w brzmieniu źródła i jest liczone przez bramkę.

**5 150 kart bez własnej daty potwierdzenia** nie ma rodowodu w warstwie
zastanej, z której daty się bierze. Dostaną ją przy pierwszym biegu kwartalnym,
który je dotknie; do tego czasu bramka je zgłasza.

**Podstawy prawne ELI (4,4 %)** zostają jak są. Podniesienie ich wymaga
wykładni akt po akcie — przypisania konkretnej jednostki redakcyjnej do
konkretnego rodzaju instytucji. Wygenerowanie tego z reguły dałoby cytaty
prawdopodobne zamiast prawdziwych, a w warstwie prawnej to gorsze niż brak.

## K. Naprawy po odbiorze (18.09.2026)
- [x] **błąd prawny wprowadzony poprzedniego dnia**: 2 598 wpisów właściwości
      opisywało powiatową administrację zespoloną (Policja, PSP, nadzór
      budowlany, sanepid, weterynaria) jako „zadania własne jednostki
      samorządu". To administracja rządowa pod zwierzchnictwem starosty
      (art. 33b ustawy o samorządzie powiatowym), nie samorząd. Wpisy zdjęte
      i wprowadzone na nowo z właściwą podstawą; zadania zlecone (zespoły
      orzekania) mają trzeci, własny zakres.
- [x] **512 komisariatów i 7 komend rejonowych straciło obszar całego
      powiatu** — komisariat obejmuje część powiatu, a jego obszar wyznacza
      zarządzenie komendanta wojewódzkiego, którego w zasobie nie ma. Lepszy
      brak niż wskazanie nieprawdziwe. Pokrycie właściwości 55,6 % → **53,4 %**
      i to jest liczba prawdziwa.
- [x] bramka pilnowała **jednej relacji z dwunastu**: baza z krokami
      odwoławczymi wskazującymi nieistniejący organ przechodziła na zielono.
      `zarzuty_odsylaczy` sprawdza teraz dwanaście kolumn wskazujących kartę;
      dwa testy, w tym z bazą o zerwanym odsyłaczu.
- [x] 10 sierot w `przedrostki_nazw` zdjętych; korekta sprząta wszystkie
      relacje, nie sam katalog.
- [x] `testpaths` i `KATALOGI_TESTOW` obejmują `produkcja/` — 20 prób warstwy
      HTTP leżało poza biegiem, którym bramka potwierdza jakość. Testy
      **255 → 266**.
- [x] **korekty wpięte w potok**: `zloz_baze.sh` woła `nanies.py` i przebudowuje
      indeks po korektach. Dotąd nie wołał ich żaden skrypt i baza złożona ze
      źródeł wychodziła bez dróg odwoławczych i bez właściwości.
- [x] manifest asystenta 1.0.0 → **1.1.0**: dopisane `tree`, `podgrupa`,
      `porzadek`, rozbite klucze zbiorcze, sufity liczbowe (`q` 200 znaków,
      `limit` 200, `offset` 10 000, `ile` 100), kody błędów i opis
      stronicowania. Test pilnuje zgodności parametrów z białą listą usługi.
- [x] wyjaśnienie pustego wyniku obejmuje **wszystkie siedem filtrów** —
      dotąd cztery dawały diagnozę nieprawdziwą („żadne słowo nie trafiło
      w indeks" przy nieistniejącym województwie).
- [x] `UKLAD.md` opisuje wszystkie 13 katalogów `kod/` i całą drogę od źródeł
      do wytworu; zdjęta martwa ścieżka w `INSTYTUCJE.md`; adres nasłuchu API
      opisany zgodnie ze stanem; `ASYSTENT.md` podaje 53,4 %, wersję 1.1.0,
      brak tokenu i różnicę 188 rodzajów wobec 189 gałęzi.

## F. Otwarte — z podaniem przyczyny
- 1.7 pomoc społeczna: 1 312 z ~3 000. Trzy rejestry wojewódzkie pozostają
  poza zasięgiem, każdy z innego powodu, sprawdzone ponownie 2026-09-17:
  * śląski — `katowice.uw.gov.pl` odpowiada, ale kodem 404 na każdą ścieżkę
    wraz z własną stroną główną; przy okazji certyfikat wystawia prywatny
    urząd (cyber_Folks S.A.), więc połączenie i tak nie daje się zweryfikować;
  * wielkopolski i świętokrzyski — `poznan.uw.gov.pl` i `kielce.uw.gov.pl`
    zrywają uzgodnienie TLS; port 443 otwarty, odpowiedzi brak.
  Dokończenie wymaga albo naprawy po stronie urzędów, albo pobrania z innej
  sieci. Reszta zbioru pochodzi z czternastu rejestrów, które odpowiadają.
- 1.2 identyfikatory: NIP 37 %, REGON 42 %. Reszta nie występuje w wykazach
  otwartych do pobrania hurtem. Droga bez źródła komercyjnego istnieje:
  API BIR GUS (`wyszukiwarkaregon.stat.gov.pl/wsBIR`) wydaje REGON i NIP
  bezpłatnie, ale po klucz użytkownika trzeba wystąpić do GUS — środowisko
  próbne zwraca dane fikcyjne, więc bez klucza produkcyjnego biegu nie ma sensu
  uruchamiać. Po otrzymaniu klucza: bieg po ~17 tys. kart bez identyfikatora,
  dowiązanie po nazwie i adresie, wynik przez bramkę jak każda korekta.
- Licencje źródeł: trzy wykazy MSZ, z których pochodzi warstwa dyplomatyczna
  (811 kart), są na CC BY-SA 4.0 — klauzula „na tych samych warunkach". Przy
  użytku własnym bez znaczenia; przy udostępnieniu zasobu dalej wymaga
  oznaczenia albo odtworzenia tej warstwy ze stron samych placówek. Licencja
  każdego źródła stoi w `kod/aktualizacja/zrodla.tsv`.
- ~~Wieloprocesowość usługi~~ — **włączona 17.09.2026**. Jednostka czynna
  niesie `DANACO_SZUKAJ_PROCESOW=4`; usługa pracuje rodzicem i trzema
  potomkami, rozdziału połączeń pilnuje jądro przez `SO_REUSEPORT`. Pomiar po
  przełączeniu: 8 wątków 79 → 156 zad./s, mediana pod tłokiem 100 → 46 ms.
  Poprzednia jednostka zachowana jako
  `/etc/systemd/system/danaco-instytucje-szukaj.service.przed-procesami`.
