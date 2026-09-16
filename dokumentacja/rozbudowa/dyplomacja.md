# Raport — zadanie 1.9: placówki dyplomatyczne i konsularne

Klucz: `dyplomacja` · data: 2026-09-16 · autor: agent rozbudowy zasobu

## 1. Co oddaję

| Wytwór | Ścieżka |
| --- | --- |
| Zbiór danych | `robocza/zrodla/2026-09-17-rozbudowa/dyplomacja.jsonl` — 814 rekordów |
| Moduł wczytujący | `kod/zasilanie/wczytaj_zbiory.py`, funkcja `wczytaj(baza, sciezka_jsonl)` |
| Wykaz źródeł | cztery nowe wiersze w `kod/aktualizacja/zrodla.tsv` |

Produkcji ani wytworu nie ruszałem. Bazę `produkcja/biezaca/instytucje.db` czytałem
wyłącznie w trybie `mode=ro`; próbę wczytania przeprowadziłem na kopii w katalogu
roboczym sesji, po czym kopię usunąłem.

## 2. Zbiór w liczbach

### 2.1. Placówki Rzeczypospolitej Polskiej za granicą — 422 karty

| Rodzaj | Liczba |
| --- | ---: |
| Ambasady RP | 95 |
| Stałe przedstawicielstwa RP | 9 |
| Konsulaty generalne RP | 34 |
| Konsulaty RP | 1 |
| Wydziały konsularne placówek RP | 26 |
| Konsulaty honorowe RP | 228 |
| Instytuty Polskie | 26 |
| Inne placówki RP za granicą | 3 |

### 2.2. Przedstawicielstwa państw obcych w Polsce — 392 karty

| Rodzaj | Liczba |
| --- | ---: |
| Ambasady państw obcych w Polsce | 152 |
| Konsulaty zawodowe państw obcych w Polsce | 26 |
| Konsulaty honorowe państw obcych w Polsce | 214 |

Zlecenie zakładało około 320 kart polskich i około 180 obcych. Wyszło więcej, bo wykazy
MSZ obejmują także konsulaty honorowe po obu stronach (228 polskich i 214 obcych).
Nie odrzucałem ich: konsul honorowy wykonuje część czynności konsularnych, a dla
pełnomocnika liczy się to, do kogo w danym mieście skierować mocodawcę. Bez konsulatów
honorowych zbiór polski liczy 194 karty, obcy — 178, czyli tyle, ile zakładało zlecenie.

### 2.3. Pokrycie pól

| Pole | Placówki RP (422) | Placówki obce (392) |
| --- | ---: | ---: |
| ulica | 403 | 379 |
| kod pocztowy | 351 | 325 |
| miejscowość | 418 | 325 |
| telefon | 400 | 374 |
| e-mail | 402 | 370 |
| strona internetowa | 215 | 0 |
| obszar (państwo / właściwość) | 422 | 390 |
| województwo | 0 (z założenia) | 316 |

Pól `nip`, `regon`, `epuap`, `edoreczenia` nie wypełniłem ani w jednej karcie i nie
da się ich wypełnić z tych źródeł. Placówka RP za granicą nie ma odrębnego NIP-u ani
REGON-u — działa w ramach osobowości Skarbu Państwa reprezentowanego przez MSZ (NIP
526-213-15-56, REGON 000177916); wpisanie identyfikatorów ministerstwa do kart placówek
byłoby fałszem, więc pola zostają puste. Placówka obca jest podmiotem prawa obcego
i polskich identyfikatorów nie posiada. Skrytek ePUAP i adresów do e-doręczeń wykazy MSZ
nie podają, a placówki nie są podmiotami publicznymi w rozumieniu ustawy o doręczeniach
elektronicznych.

Strony internetowe są tylko po stronie polskiej — wykazy protokołu dyplomatycznego
w ogóle nie mają kolumny z adresem strony. Nie dobierałem ich z wyszukiwarki.

## 3. Źródła

1. **Rejestr „Polskie przedstawicielstwa na świecie”** w serwisie gov.pl, w części
   dyplomatycznej. Strona osadza pełny plik źródłowy rejestru (522 wiersze, format
   z rozdzielnikiem średnikowym) z kolumnami: państwo lub terytorium, nazwa placówki,
   kierownik i jego stanowisko, adres, kod pocztowy, miasto, telefon, telefon dyżurny,
   e-mail, strona internetowa, informacje dodatkowe oraz dodatkowe państwa podlegające
   kompetencji terytorialnej. 97 wierszy to adnotacje „brak polskiej placówki
   dyplomatycznej” — pominąłem je, bo nie opisują instytucji.
2. **Lista Misji Dyplomatycznych** protokołu dyplomatycznego ministra właściwego do
   spraw zagranicznych, stan na 15.09.2026, plik PDF (41 stron).
3. **Lista Urzędów Konsularnych** tego samego protokołu, stan na 15.09.2026, PDF (48 stron).
4. **Lista Organizacji Międzynarodowych i innych podmiotów**, stan na 15.09.2026 —
   pobrana, ale **niewykorzystana**: organizacje międzynarodowe (Frontex, ODIHR, biura
   agend ONZ) nie są placówkami dyplomatycznymi i wykraczają poza zakres zadania 1.9.
   Wiersz o niej jest w `zrodla.tsv`, gdyby ktoś chciał ją dołożyć osobnym zadaniem.

Adresy sieciowe wszystkich czterech źródeł są w `kod/aktualizacja/zrodla.tsv`; w kodzie
nie ma żadnego adresu na stałe. Treści gov.pl są na licencji CC BY-SA 4.0.

## 4. Rozstrzygnięcie pierwsze: gałąź katalogu dla placówek poza terytorium RP

**Proponowana nazwa grupy: „Służba zagraniczna i placówki dyplomatyczne”.**

Uzasadnienie doboru nazwy: ustawa o służbie zagranicznej posługuje się pojęciem
„placówka zagraniczna” na oznaczenie przedstawicielstwa dyplomatycznego, urzędu
konsularnego, instytutu polskiego i stałego przedstawicielstwa przy organizacji
międzynarodowej. Nazwa grupy nazywa więc funkcję, a nie metaforę, i obejmuje jednym
mianem obie strony zbioru. Nie nazwałem grupy „Placówki RP za granicą”, bo wtedy
przedstawicielstwa obce nie miałyby gdzie trafić.

Wewnątrz grupy są dwie podgrupy:

- **„Placówki Rzeczypospolitej Polskiej za granicą”** — osiem gałęzi (`dyp_amb_rp`,
  `dyp_stale_rp`, `dyp_kg_rp`, `dyp_kons_rp`, `dyp_wk_rp`, `dyp_kh_rp`, `dyp_ip_rp`,
  `dyp_inne_rp`);
- **„Przedstawicielstwa państw obcych w Polsce”** — trzy gałęzie (`dyp_amb_obce`,
  `dyp_kz_obce`, `dyp_kh_obce`).

Podział na dwie podgrupy zamiast jednej jest potrzebny nie dla porządku, tylko dlatego,
że karty w obu podgrupach mają inny status prawny i inne wypełnienie pól: polskie są
organami RP, obce są podmiotami prawa obcego akredytowanymi w RP.

Zgodnie ze zleceniem pola `wojewodztwo`, `powiat`, `gmina` i `teryt_siedziby` są puste
we wszystkich 422 kartach polskich; kraj zapisałem w polu `obszar`, razem z dodatkowymi
państwami kompetencji terytorialnej, gdy rejestr je wskazuje (na przykład „Arabia Saudyjska; także:
Sułtanat Omanu, Republika Jemeńska” — takich kart jest 45). Moduł wczytujący przenosi
`obszar` również do tabeli `wlasciwosc` z rodzajem obszaru „państwo urzędowania”, dzięki
czemu wyszukiwarka odnajdzie placówkę po nazwie kraju.

Odwrotnie po stronie obcej: te placówki **leżą** w Polsce, więc województwo wypełniłem —
ale nie z domysłu, tylko przez odczytanie województwa z kart już opisanych w bazie dla
tej samej miejscowości. Powiat, gminy i TERYT-u nie wypełniałem, bo w źródle ich nie ma.
Zabezpieczenie w module budującym zbiór: pytanie o województwo zadaję wyłącznie dla
rekordów z wykazów protokołu i wyłącznie przy polskim formacie kodu pocztowego. Bez tego
warunku trzy polskie placówki dostały województwo przez zbieżność nazw miast —
Konsulat Generalny RP **w Winnicy** (Ukraina) dostawał „mazowieckie” po polskiej Winnicy,
Konsulat Honorowy **w Lipsku** (Niemcy) — „podlaskie”, Konsulat Honorowy **w Koszycach**
(Słowacja) — „małopolskie”. Warto o tej pułapce pamiętać przy każdym zbiorze zagranicznym.

## 5. Rozstrzygnięcie drugie: dublet z 36 rekordami „Konsul”

Sprawdziłem zapytaniem do `produkcja/biezaca/instytucje.db` w trybie tylko do odczytu.

**Wniosku o konsulach honorowych nie potwierdzam — jest błędny.** Wszystkie 36 trafień
to fałszywe trafienia na rdzeniu „konsul”: są to **punkty informacyjno-konsultacyjne
powiatowych urzędów pracy**, gałąź `259_73` („Powiatowe Urzędy Pracy - filie”). Żaden
z tych rekordów nie opisuje konsula, konsulatu ani placówki dyplomatycznej.

Pełny wykaz 36 rekordów:

| id | Nazwa | Miejscowość |
| ---: | --- | --- |
| 1269 | Powiatowy Urząd Pracy w Bartoszycach – Punkt Informacyjno-Konsultacyjny w Bisztynku | Bisztynek |
| 1270 | Powiatowy Urząd Pracy w Bartoszycach – Punkt Informacyjno-Konsultacyjny w Górowie Iławeckim | Górowo Iławeckie |
| 1271 | Powiatowy Urząd Pracy w Bartoszycach – Punkt Informacyjno-Konsultacyjny w Sępopolu | Sępopol |
| 1278 | Powiatowy Urząd Pracy w Bydgoszczy – Punkt Informacyjno Konsultacyjny w Koronowie | Koronowo |
| 1300 | Powiatowy Urząd Pracy w Jaworze – Lokalny Punkt Informacyjno-Konsultacyjny w Bolkowie | Bolków |
| 1302 | Powiatowy Urząd Pracy w Kielcach – Lokalny Punkt Informacyjno-Konsultacyjny w Bodzentynie | Bodzentyn |
| 1303 | Powiatowy Urząd Pracy w Kielcach – Lokalny Punkt Informacyjno-Konsultacyjny w Chmielniku | Chmielnik |
| 1304 | Powiatowy Urząd Pracy w Kielcach – Lokalny Punkt Informacyjno-Konsultacyjny w Daleszycach | Daleszyce |
| 1305 | Powiatowy Urząd Pracy w Kielcach – Lokalny Punkt Informacyjno-Konsultacyjny w Łagowie | Łagów |
| 1306 | Powiatowy Urząd Pracy w Kielcach – Lokalny Punkt Informacyjno-Konsultacyjny w Łopusznie | Łopuszno |
| 1307 | Powiatowy Urząd Pracy w Kielcach – Lokalny Punkt Informacyjno-Konsultacyjny w Mniowie | Mniów |
| 1308 | Powiatowy Urząd Pracy w Kielcach – Lokalny Punkt Informacyjno-Konsultacyjny w Nowej Słupi | Nowa Słupia |
| 1309 | Powiatowy Urząd Pracy w Kielcach – Lokalny Punkt Informacyjno-Konsultacyjny w Rakowie | Raków |
| 1312 | Powiatowy Urząd Pracy w Końskich – Lokalny Punkt Informacyjno Konsultacyjny w Stąporkowie | Stąporków |
| 1320 | Powiatowy Urząd Pracy w Kwidzynie – Lokalny Punkt Informacyjno-Konsultacyjny w Prabutach | Prabuty |
| 1323 | Powiatowy Urząd Pracy w Limanowej – Lokalny Punkt Informacyjno-Konsultacyjny w Mszanie Dolnej | Mszana Dolna |
| 1345 | Powiatowy Urząd Pracy w Opatowie – Punkt Informacyjno-Konsultacyjny w Ożarowie | Ożarów |
| 1347 | Powiatowy Urząd Pracy w Opolu – Lokalny Punkt Informacyjno-Konsultacyjny w Popielowie | Popielów |
| 1352 | Powiatowy Urząd Pracy w Piszu – Lokalny Punkt Informacyjno-Konsultacyjny w Orzyszu | Orzysz |
| 1353 | Powiatowy Urząd Pracy w Piszu – Lokalny Punkt Informacyjno-Konsultacyjny w Rucianem-Nidzie | Ruciane-Nida |
| 1365 | Powiatowy Urząd Pracy w Rybniku – Lokalny Punkt Informacyjno-Konsultacyjny w Czerwionce-Leszczynach | Czerwionka-Leszczyny |
| 1369 | Powiatowy Urząd Pracy w Skarżysku-Kamiennej – Lokalny Punkt Informacyjno-Konsultacyjny w Bliżynie | Bliżyn |
| 1370 | Powiatowy Urząd Pracy w Skarżysku-Kamiennej – Lokalny Punkt Informacyjno-Konsultacyjny w Skarżysku Kościelnym | Skarżysko Kościelne |
| 1371 | Powiatowy Urząd Pracy w Skarżysku-Kamiennej – Lokalny Punkt Informacyjno-Konsultacyjny w Suchedniowie | Suchedniów |
| 1384 | Powiatowy Urząd Pracy w Tarnowie – Lokalny Punkt Informacyjno-Konsultacyjny w Ryglicach | Ryglice |
| 1385 | Powiatowy Urząd Pracy w Tarnowie – Lokalny Punkt Informacyjno-Konsultacyjny w Wojniczu | Wojnicz |
| 1386 | Powiatowy Urząd Pracy w Tarnowie – Lokalny Punkt Informacyjno-Konsultacyjny w Zakliczynie | Zakliczyn |
| 1398 | Powiatowy Urząd Pracy w Zgierzu – Punkt Informacyjno-Konsultacyjny w Aleksandrowie Łódzkim | Aleksandrów Łódzki |
| 1399 | Powiatowy Urząd Pracy w Zgierzu – Punkt Informacyjno-Konsultacyjny w Głownie | Głowno |
| 1400 | Powiatowy Urząd Pracy w Zgierzu – Punkt Informacyjno-Konsultacyjny w Ozorkowie | Ozorków |
| 1401 | Powiatowy Urząd Pracy w Zgierzu – Punkt Informacyjno-Konsultacyjny w Strykowie | Stryków |
| 1406 | Powiatowy Urząd Pracy w Żywcu – Lokalny Punkt Informacyjno-Konsultacyjny w Jeleśni | Jeleśnia |
| 1407 | Powiatowy Urząd Pracy w Żywcu – Lokalny Punkt Informacyjno-Konsultacyjny w Milówce | Milówka |
| 1408 | Powiatowy Urząd Pracy w Żywcu – Lokalny Punkt Informacyjno-Konsultacyjny w Ślemieniu | Ślemień |
| 1409 | Powiatowy Urząd Pracy w Żywcu – Lokalny Punkt Informacyjno-Konsultacyjny w Ujsołach | Ujsoły |
| 1410 | Powiatowy Urząd Pracy w Żywcu – Lokalny Punkt Informacyjno-Konsultacyjny w Węgierskiej Górce | Węgierska Górka |

**Pokrycie z moim zbiorem: zero.** Sprawdziłem to nie tylko wobec tych 36 rekordów, ale
wobec wszystkich 23 900 kart w bazie: porównanie nazw sprowadzonych do postaci
uproszczonej (bez znaków diakrytycznych, bez interpunkcji, małymi literami) nie dało ani
jednego trafienia. W bazie nie ma dziś **żadnej** ambasady, żadnego konsulatu i żadnego
instytutu polskiego. 355 kart pasujących do wzorca „placówka” to placówki terenowe KRUS
(256) i placówki Straży Granicznej (99).

Mimo to moduł wczytujący nie polega na tym ustaleniu: przed dopisaniem karty sprawdza
klucz „nazwa + miejscowość w postaci uproszczonej” wobec **całej** tabeli `karty`, nie
tylko wobec własnych gałęzi. Drugie uruchomienie na tym samym pliku dopisuje zero kart
(sprawdzone na kopii bazy: bieg pierwszy 814 dopisanych, bieg drugi 0 dopisanych,
814 pominiętych).

Uwaga na przyszłość dla wyszukiwarki: zapytanie „Konsul” zwraca dziś punkty PUP, bo
mechanizm rdzeni skraca „konsultacyjny” do „konsul”. Po wczytaniu tego zbioru trafień
będzie 36 starych i 565 nowych, a te stare zaczną przeszkadzać. To nie jest problem
danych, tylko reguł skracania — zgłaszam do rozważenia osobno, bo poprawka w
`kod/szukaj/normalizacja.py` wykracza poza mój zakres.

## 6. Czego nie udało się zdobyć i dlaczego

- **Nazwy placówek obcych są w języku angielskim** („EMBASSY OF THE REPUBLIC OF ALBANIA”),
  bo wykazy protokołu dyplomatycznego są wydawane po angielsku i to jest ich brzmienie
  urzędowe. Nie tłumaczyłem ich — tłumaczenie 392 nazw własnych bez źródła byłoby
  zmyśleniem. Gdyby polskie brzmienie było potrzebne, trzeba je wziąć z osobnego wykazu,
  a nie z przekładu maszynowego.
- **55 ambasad państw obcych nie ma siedziby w Polsce** — są to misje nierezydentne,
  akredytowane w RP, ale urzędujące w Berlinie, Wiedniu czy Sztokholmie. Zapisałem ich
  adres zagraniczny w polu `ulica` w brzmieniu źródłowym i zostawiłem puste
  `kod_pocztowy`, `miejscowosc` i `wojewodztwo`, bo polskiego adresu nie mają. Dla
  pełnomocnika to informacja istotna: pod taką ambasadę nie pojedzie się w Warszawie.
- **Okręgów konsularnych nie mam** — ani po stronie polskiej (rejestr podaje tylko
  państwo i ewentualne państwa dodatkowe, nie zaś podział okręgów między konsulatem
  generalnym a wydziałem konsularnym ambasady), ani po stronie obcej (wykaz nie podaje
  okręgu konsula w Polsce). Okręgi konsularne placówek RP określają rozporządzenia
  ministra właściwego do spraw zagranicznych; ich zebranie to osobne zadanie i osobne
  źródło (ELI API Sejmu), na które tu nie było miejsca.
- **Kierowników placówek nie wczytałem do tabeli `osoby`**, choć rejestr MSZ i wykazy
  protokołu je podają. Zlecenie wskazuje zestaw pól karty i nie obejmuje osób; dane
  są w źródłach i można je dobrać osobnym przebiegiem.

## 7. Co doradzam w sprawie placówek obcych

**Doradzam dołożyć je** — 392 karty, w osobnej podgrupie. Powody:

1. Źródło jest pewne i urzędowe: wykazy protokołu dyplomatycznego prowadzone przez
   ministra właściwego do spraw zagranicznych, datowane na 15.09.2026, czyli sprzed
   dwóch dni. To ten sam wydawca co po stronie polskiej.
2. Jakości zbioru nie obniżają: pokrycie adresem, telefonem i e-mailem jest w nich
   niemal takie samo jak w kartach polskich (adres 97%, telefon 95%, e-mail 94%).
3. Są potrzebne z tego samego powodu, dla którego zadanie w ogóle powstało. Sprawa
   spadkowa transgraniczna, uznanie zagranicznego aktu stanu cywilnego, legalizacja
   dokumentu, wniosek o apostille — w każdej z nich pełnomocnik kieruje pismo albo do
   polskiej placówki za granicą, albo do obcej placówki w Polsce. Zbiór z jedną stroną
   tej relacji byłby połową narzędzia.

Zastrzeżenie, które trzeba postawić wprost i którego nie wolno zatrzeć: **to nie są
instytucje publiczne RP**. Dlatego siedzą w odrębnej podgrupie, mają odrębne rodzaje
i puste pola identyfikatorów polskich. Jeżeli repozytorium ma pozostać zbiorem wyłącznie
polskich instytucji publicznych, wystarczy nie wczytywać trzech gałęzi `dyp_*_obce` —
moduł jest tak zbudowany, że pominięcie ich nie narusza reszty zbioru. Decyzja jest
kierunkowa, nie techniczna, więc zostawiam ją właścicielowi repozytorium.

Osobno: **odradzam** dokładanie listy organizacji międzynarodowych (Frontex, ODIHR,
biura agend ONZ). Nie są placówkami dyplomatycznymi, ich kierownicy nie są konsulami
i dla pełnomocnika w sprawie stanu cywilnego czy spadkowej są bez znaczenia. Plik
pobrałem i opisałem w `zrodla.tsv`, ale do zbioru go nie włączyłem.

## 8. Przyjęte założenia

1. Rekordy „brak polskiej placówki dyplomatycznej” pominąłem — opisują stan rzeczy,
   nie instytucję.
2. Wydział konsularny ambasady dostał własną kartę, a nie wpis w komórkach ambasady.
   Uzasadnienie: wydział konsularny ma własny adres, własny telefon i własny e-mail,
   często pod innym adresem niż kancelaria ambasady, a pełnomocnik pisze właśnie do
   niego. W polu `jednostka_nadrzedna` wskazuje ambasadę tego samego państwa.
3. Konsulat honorowy RP ma w polu `jednostka_nadrzedna` ambasadę RP w państwie
   urzędowania, gdy ta istnieje; w pozostałych przypadkach — Ministerstwo Spraw
   Zagranicznych.
4. Konsulaty państw obcych w Polsce rozdzieliłem na zawodowe (26) i honorowe (214) na
   podstawie tytułu kierownika podanego w wykazie („Honorary Consul”). Rozróżnienie jest
   istotne praktycznie: zakres czynności konsula honorowego jest węższy.
5. Telefon dyżurny placówki RP dopisałem do pola `telefon` po średniku, zamiast go
   gubić — dla pełnomocnika w sprawie pilnej jest to numer najważniejszy.
6. Numeracja kart i gałęzi: gałęzie `dyp_*` zakładam raz, liczniki odświeżam przy
   każdym uruchomieniu; identyfikatory kart biorę powyżej najwyższego zajętego, żeby
   nie kolidować z równolegle prowadzonymi zadaniami rozbudowy.

## 9. Sprawdzenia wykonane

- `ruff check --select F,E9,B kod/zasilanie/wczytaj_zbiory.py` — bez uwag.
- Wczytanie na kopii bazy: 814 kart dopisanych, 11 gałęzi katalogu założonych,
  422 karty z dowiązaną jednostką nadrzędną, 812 wpisów właściwości.
- Powtórne wczytanie tego samego pliku: 0 dopisanych, 814 pominiętych.
- Wyszukiwarka pełnotekstowa: karty trafiają do indeksu `karty_szukaj` (sprawdzone
  zapytaniem o „Melbourne”).
- Kontrola dubletów wobec całej tabeli `karty` (23 900 rekordów): 0 kolizji nazw.
- Kontrola dubletów wewnątrz zbioru po kluczu nazwa + miejscowość: 0.
