# Raport zadania 1.8 — WORD, zarządy dróg, instytucje kultury rejestrowe

Klucz zbioru: `word_drogi_kultura`
Zbiór: `robocza/zrodla/2026-09-17-rozbudowa/word_drogi_kultura.jsonl`
Źródła: `robocza/zrodla/2026-09-17-rozbudowa/word_drogi_kultura-zrodla.tsv`
Moduł zbierający: `kod/pobieranie/word_drogi_kultura.py`
Moduł wczytujący: `kod/zasilanie/word_drogi_kultura.py`
Data zebrania: 2026-09-16

## 1. Ile zebrano

Zbiór ma **566 rekordów**: 483 karty jednostek i 83 komórki organizacyjne
(rekordy z polem `komorka_w`, które moduł wczytujący kieruje do tabeli `komorki`,
a nie do `karty`).

| Rodzaj | Karty | Komórki |
| --- | ---: | ---: |
| Zarządy dróg powiatowych | 232 | 41 |
| Muzea wpisane do Państwowego Rejestru Muzeów | 130 | — |
| Państwowe instytucje kultury | 62 | — |
| Wojewódzkie ośrodki ruchu drogowego | 43 | 42 |
| Zarządy dróg wojewódzkich | 16 | — |

Wszystkie pięć rodzajów jest w bazie nowych — w tabeli `katalog` nie ma dziś ani
jednego wpisu o ośrodku ruchu drogowego, zarządzie dróg czy muzeum. Rodzaje trafiają
do grupy **Instytucje spoza drzewa katalogowego**, tak jak wszystkie pozycje dopisane
po przeniesieniu bazy zastanej (kuratoria oświaty, straże gminne, archiwa państwowe).
Klucze `tree` moduł wczytujący buduje regułą tej grupy, np.
`poza_wojewodzkie_osrodki_ruchu_drogowego`.

## 2. Rozstrzygnięcie: karta czy komórka

Zlecenie kazało rozstrzygnąć to przed pracą i wedle stanu faktycznego. Przyjęte
znamię: **jednostka z własnym REGON-em i własnym wpisem w Katalogu Podmiotów
Publicznych to karta; komórka wewnątrz urzędu to rekord z `komorka_w`**.

- **Zarządy dróg powiatowych.** 232 powiatowe jednostki drogowe mają własny wpis
  w Katalogu Podmiotów Publicznych z własnym REGON-em i NIP-em — to karty.
  Dla 95 powiatów, których Katalog nie zna z żadną jednostką drogową, sonda odczytała
  strony podmiotowe powiatu i szukała dosłownego brzmienia nazwy. Rozstrzygnęła
  45 przypadków: 4 jednostki (m.in. Zarząd Drogowy w Sępólnie Krajeńskim, Powiatowy
  Zarząd Dróg w Koszalinie) i 41 komórek starostwa (Wydział Dróg, Wydział Zarządzania
  Drogami, Referat Dróg Powiatowych i podobne). Komórki dostały `komorka_w` z nazwą
  starostwa i nie zakładają kart.
- **Oddziały ośrodków ruchu drogowego.** 42 oddziały terenowe i regionalne figurują
  w Katalogu, ale tylko 2 z 42 mają własny REGON, żaden nie ma NIP-u ani odrębnej
  osobowości. To komórki ośrodka wojewódzkiego, nie jednostki — dostały `komorka_w`
  z nazwą ośrodka macierzystego.

Po wczytaniu do kopii bazy produkcyjnej: 230 starostw ma powiatową jednostkę drogową
jako kartę, 41 ma komórkę drogową, 46 pozostaje nierozstrzygniętych (punkt 5).

## 3. Jakość pokrycia pól

Liczby dotyczą 483 kart.

| Pole | Wypełnione | Uwaga |
| --- | ---: | --- |
| ulica, kod pocztowy, miejscowość | 479 | brak wyłącznie tam, gdzie rekord pochodzi z sondy, a nie z Katalogu |
| województwo, powiat | 482 | |
| gmina | 478 | |
| REGON | 468 | |
| NIP | 464 | |
| adres do e-doręczeń | 460 | |
| skrytka ESP (ePUAP) | 452 | |
| telefon | 457 | w tym 30 numerów w postaci, której nie da się rozłożyć (za krótkie albo sklejone) — zostawione dosłownie, do korekty `pola_tekstowe` |
| www | 296 | Katalog nie podaje strony dla większości zarządów dróg powiatowych |
| jednostka nadrzędna | 320 | wszystkie zarządy dróg i ośrodki ruchu drogowego; muzea samorządowe bez dopasowania |
| **e-mail** | **0** | Katalog Podmiotów Publicznych nie ma kolumny e-mail, a rejestry muzeów też jej nie prowadzą — patrz punkt 5 |
| **TERYT siedziby** | **0** | patrz punkt 5 |

Wedle rodzaju: ośrodki ruchu drogowego mają komplet adresu, telefonu, www, NIP-u
i REGON-u dla wszystkich 43 kart; zarządy dróg wojewódzkich — dla 16; muzea rejestrowe
mają identyfikatory dla 119 ze 130.

## 4. Przyjęte założenia

1. **Zapis nazw.** Katalog Podmiotów Publicznych prowadzi nazwy wersalikami. Zbiór
   sprowadza je do zapisu, jaki nosi karta w bazie („Wojewódzki Ośrodek Ruchu Drogowego
   w Kaliszu”), z wykazem spójników i przyimków pisanych małą literą oraz z liczebnikami
   rzymskimi w wersalikach. Nazwy z rejestru muzeów zostają dosłownie — są już
   w prawidłowym zapisie.
2. **Telefon.** Ciąg cyfr rozkładany wedle wykazu numerów kierunkowych stref
   numeracyjnych; bez tego numer stacjonarny zaczynający się cyfrą 6 albo 7 byłby
   rozłożony jak komórkowy.
3. **`obszar`** jest opisem właściwości, nie nazwą obszaru: „drogi powiatowe — powiat
   miński”, „sprawy uprawnień do kierowania pojazdami — obszar wyznaczony przez sejmik
   województwa”. Moduł wczytujący odkłada go w `uwagi` z przedrostkiem „Właściwość:”,
   bo `karty` nie mają kolumny na opis, a tabela `wlasciwosc` trzyma nazwy obszarów
   terytorialnych, nie opisy.
4. **`organizator`** (pole dodatkowe, tylko przy muzeach) niesie organizatora z rejestru.
   Moduł wczytujący zapisuje go w `uwagi` z przedrostkiem „Organizator:”. Tam, gdzie
   organizatorem jest minister właściwy do spraw kultury, `jednostka_nadrzedna`
   wskazuje Ministerstwo Kultury i Dziedzictwa Narodowego (29 muzeów). Muzeom
   samorządowym nadrzędnej nie przypisano — organizatorem jest województwo, powiat
   albo gmina, a nie urząd, który ma w bazie kartę.
5. **Państwowa instytucja kultury** to instytucja kultury, którą Katalog opisuje
   własnością Skarbu Państwa (111) albo państwowych osób prawnych (112). Muzea
   rejestrowe wyłączono z tego rodzaju, żeby nie powstały dwie karty na jeden podmiot —
   rozpoznaje je REGON, bo Katalog zapisuje ich nazwy inaczej niż rejestr.
6. **Zarządy dróg wojewódzkich.** W podtypie „wojewódzkie” Katalog trzyma też Zakład
   Obsługi Przejść Granicznych w Korczowej, który zarządem dróg nie jest — odrzucony
   po braku członu „dróg” w nazwie. Zostaje 16 jednostek, po jednej na województwo;
   na Dolnym Śląsku jest to Dolnośląska Służba Dróg i Kolei, na Podkarpaciu Podkarpacki
   Zarząd Dróg Wojewódzkich.
7. **Zarządy dróg miejskich** (43 wpisy Katalogu) nie weszły do zbioru — zarządzają
   drogami gminnymi miasta, a zlecenie dotyczy szczebla wojewódzkiego i powiatowego.

## 5. Czego nie udało się zdobyć i dlaczego

1. **49 ośrodków ruchu drogowego — jest 43.** Liczba 49 pochodzi z czasu, gdy ośrodek
   działał w każdym z dawnych 49 miast wojewódzkich. Dziś sześć z tych miast obsługują
   oddziały ośrodków scalonych: Jelenia Góra, Legnica i Wałbrzych to oddziały
   Dolnośląskiego Ośrodka Ruchu Drogowego we Wrocławiu, a Piotrków Trybunalski, Sieradz
   i Skierniewice — oddziały Wojewódzkiego Ośrodka Ruchu Drogowego w Łodzi. Zbiór oddaje
   43 ośrodki jako karty i 42 oddziały jako komórki; razem pokrywa wszystkie miejsca,
   w których zdaje się egzamin.
2. **314 zarządów dróg powiatowych — jest 232 karty i 41 komórek.** 46 powiatów
   pozostało nierozstrzygniętych: sonda nie dotarła do wykazu jednostek albo komórek
   (strona odmawiała połączenia, BIP wymagał JavaScriptu, wykaz siedział głębiej niż
   sonda sięgała). Nie wpisano dla nich nic — ani karty, ani komórki — bo nie ma dowodu,
   która postać jest prawdziwa. Wykaz starostw do dobrania ręcznego albo drugą sondą:
   Chełm, Człuchów, Goleniów, Gostyń, Grodzisk Mazowiecki, Góra, Głogów, Głubczyce,
   Jarocin, Kalisz, Krapkowice, Kutno, Kwidzyn, Lipno, Lubin, Lubliniec, Malbork,
   Mikołów, Milicz, Międzychód, Nowy Dwór Gdański, Ostrzeszów, Oświęcim, Piaseczno,
   Poddębice, Pruszków, Radomsko, Rawa Mazowiecka, Skierniewice, Sokółka, Strzelce
   Krajeńskie, Sulęcin, Sztum, Tczew, Wałbrzych, Wyszków, Zakopane, Zambrów, Łódź
   (powiat łódzki wschodni), Łowicz, Środa Śląska, Świdnik, Świebodzin, Żagań, Żary,
   powiat warszawski zachodni.
3. **E-mail: zero.** Katalog Podmiotów Publicznych, mimo 49 kolumn, nie prowadzi adresu
   e-mail, a rejestry muzeów podają wyłącznie adres pocztowy i organizatora. Adresy
   pocztowe elektroniczne zbiór oddaje w postaci, którą źródła znają: skrytka ESP i adres
   do e-doręczeń (452 i 460 kart). E-mail wymagałby odczytu stron podmiotowych każdej
   jednostki z osobna — to osobne zadanie, nie mieści się w tym.
4. **TERYT siedziby: zero.** Katalog podaje nazwy województwa, powiatu i gminy, nie ich
   kody. Zbiór 58 dane.gov.pl (rejestr TERYT) udostępnia dziś tylko usługę INSPIRE dla
   jednostek statystycznych, bez plików TERC i SIMC, a pobieranie z eTERYT wymaga
   przejścia przez formularz. Pola nie wypełniono — zgadywać kodu nie wolno. Nazwy
   terytorialne w rekordach wystarczają, żeby kod dopiąć później, gdy pliki TERC i SIMC
   będą pod ręką.
5. **11 muzeów rejestrowych bez wpisu w Katalogu Podmiotów Publicznych** — mają adres
   z rejestru, nie mają REGON-u, NIP-u ani skrytki: Zamek Królewski w Warszawie, Muzeum
   Fryderyka Chopina w Warszawie, Muzeum Uniwersytetu Jagiellońskiego, Muzeum Lubelskie
   w Lublinie, Muzeum Wsi Kieleckiej, Muzeum Archeologiczne Środkowego Nadodrza, Muzeum
   Ziemi Międzyrzeckiej, Muzeum — Zamek Górków w Szamotułach, Muzeum — Kaszubski Park
   Etnograficzny we Wdzydzach, Muzeum Historyczne Miasta Tarnobrzega, Prywatne Muzeum
   Motoryzacji i Techniki w Otrębusach. Dla 12 dalszych dopasowanie poszło po nazwie
   przybliżonej (próg podobieństwa 0,86 i ta sama miejscowość) — rejestr i Katalog
   zapisują je różnie, raz z miastem w nazwie, raz bez, bywa z literówką wydawcy.
6. **Rejestr instytucji kultury ministra** (BIP MKiDN) nie odpowiadał przez cały czas
   pracy — połączenie kończyło się przekroczeniem czasu. Rodzaj „Państwowe instytucje
   kultury” oparto dlatego na formie własności z Katalogu Podmiotów Publicznych. To
   przybliżenie po stronie ostrożnej: daje 62 karty, obejmuje instytucje Skarbu Państwa
   i państwowych osób prawnych, ale nie jest urzędowym wykazem instytucji, dla których
   organizatorem jest minister.

## 6. Sprawdzenia

- `ruff check --select F,E9,B` — czysto dla obu modułów.
- Wczytanie do kopii bazy produkcyjnej (kopia w katalogu roboczym, produkcji nie
  tknięto): 483 karty, 83 komórki, 320 powiązań nadrzędnych, 0 komórek bez jednostki.
- Powtórne wczytanie tego samego pliku: 0 nowych kart, 0 nowych komórek — 483 karty
  i 83 komórki rozpoznane jako już obecne.
