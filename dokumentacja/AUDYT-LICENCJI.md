# Audyt licencyjny źródeł

Stan na 2026-09-17. Podstawą jest `kod/aktualizacja/zrodla.tsv` — 91 źródeł,
z których zbudowano zasób. Audyt odpowiada na jedno pytanie: czy zasób wolno
zbyć i pod jakimi warunkami.

## Rozkład

- informacja publiczna — 51
- CC0 1.0 — 13
- CC BY-SA 4.0 — 4
- warunki dane.gov.pl — 3
- CC BY 4.0 — 2
- akt normatywny — art. 4 pkt 1 ustawy o prawie autorskim — 2
- akt normatywny — 2
- wewnętrzne — 2
- CC BY 4.0 (zbiór 58 dane.gov.pl) — 1
- rejestr jawny samorządu zawodowego; brak robots.txt — 1
- warunki gov.pl; robots.txt: Allow / — 1
- CC0 1.0 / CC BY 4.0 — 1
- warunki serwisu gov.pl — 1
- strony publiczne jednostek; brak zakazu w robots.txt — 1
- strony publiczne jednostek — 1
- Dziennik Urzędowy Województwa Lubelskiego 2024 poz. 3449 — 1
- Dziennik Urzędowy Województwa Łódzkiego 2026 poz. 4651 — 1
- Dziennik Urzędowy Województwa Małopolskiego 2026 poz. 3376 — 1
- Dziennik Urzędowy Województwa Pomorskiego 2026 poz. 2668 — 1
- dane otwarte (warunki RAD-on) — 1

## 1. Informacja publiczna i akty normatywne (59 źródeł)

Materiały urzędowe, dokumenty i znaki nie są przedmiotem prawa autorskiego
(art. 4 ustawy o prawie autorskim i prawach pokrewnych). Ponowne wykorzystanie
informacji sektora publicznego reguluje ustawa z 11 sierpnia 2021 r. — zasadą
jest swoboda, także w celach zarobkowych. Dla tej grupy zbycie nie napotyka
ograniczenia licencyjnego; obowiązek sprowadza się do wskazania źródła i daty
pozyskania, co karta niesie w polu `stan_na` i w metryce.

## 2. CC0 1.0 (14 źródeł)

Zrzeczenie się praw. Bez warunków — wolno kopiować, przetwarzać i zbywać,
także bez podania źródła. Wskazanie wydawcy zostaje jako rzetelność redakcyjna,
nie obowiązek.

## 3. CC BY 4.0 (4 źródła)

Wolno zbywać pod warunkiem podania autorstwa. Warunek spełnia wykaz źródeł
w dokumentacji i nota w stopce podglądu. Nie zaraża reszty zasobu.

| źródło | wydawca | licencja | użycie |
|---|---|---|---|
| Dane teleadresowe USC (zbiór 149) | Ministerstwo Spraw Wewnętrznych i Administracji | CC BY 4.0 | E2: uzupełnienie e-mail/telefon USC z KPP |
| Dane teleadresowe ARiMR (zbiór 166) | Agencja Restrukturyzacji i Modernizacji Rolnictwa | CC BY 4.0 | E2: oddziały i biura ARiMR |
| TERC i SIMC — rejestr TERYT | Główny Urząd Statystyczny (eTERYT) | CC BY 4.0 (zbiór 58 dane.gov.pl) | E1/E2: TERYT obszarów właściwości i siedzib, województwo siedziby |
| Pobrane, niewykorzystane jako źródło główne: UDT (2738, 2025-06-05), Straż Graniczna (404, 2026-05-25), PIS (2036, 2020-12-17), WIIH (6, 2015-10-08), URE (101, 2017-10-23) | różni | CC0 1.0 / CC BY 4.0 | zachowane w dane-zrodlowe-20260914 do wglądu |

## 4. CC BY-SA 4.0 — jedyne obciążenie zasobu (4 źródła)

| źródło | wydawca | licencja | użycie |
|---|---|---|---|
| Polskie przedstawicielstwa na świecie (rejestr MSZ w serwisie gov.pl) | Ministerstwo Spraw Zagranicznych | CC BY-SA 4.0 | 1.9: ambasady, stałe przedstawicielstwa, konsulaty generalne i honorowe, wydziały konsular |
| Lista Misji Dyplomatycznych (Protokół Dyplomatyczny MSZ) | Ministerstwo Spraw Zagranicznych | CC BY-SA 4.0 | 1.9: ambasady państw obcych akredytowane w RP |
| Lista Urzędów Konsularnych (Protokół Dyplomatyczny MSZ) | Ministerstwo Spraw Zagranicznych | CC BY-SA 4.0 | 1.9: konsulaty zawodowe i honorowe państw obcych w Polsce |
| Lista Organizacji Międzynarodowych i innych podmiotów (Protokół Dyplomatyczny MSZ) | Ministerstwo Spraw Zagranicznych | CC BY-SA 4.0 | pobrane, niewykorzystane w 1.9 — poza zakresem zlecenia (nie są placówkami dyplomatycznymi |

Czwarty wykaz (organizacje międzynarodowe) pobrano, ale do zasobu nie wszedł
— nie są placówkami dyplomatycznymi. Obciążenie dotyczy więc trzech wykazów.

**Na czym polega ryzyko.** Klauzula „na tych samych warunkach" nakazuje wydać
utwór zależny na tej samej licencji. Gdyby karty dyplomatyczne były utworem
zależnym wobec wykazów MSZ, nabywca musiałby udostępnić tę część zasobu na
CC BY-SA 4.0 — a więc pozwolić każdemu na dalsze kopiowanie.

**Dlaczego ryzyko jest ograniczone.** Przedmiotem ochrony nie są fakty: nazwa
placówki, adres, telefon i adres elektroniczny to informacje, a nie twórczość
(art. 1 ust. 2^1 pr. aut.). Twórczy bywa dobór i układ zbioru — nasz dobór jest
własny (inny podział rodzajów, własna gałąź katalogu, własne pola), a układ
wynika z naszego schematu. Odrębnie chroni zbiory prawo sui generis do baz
danych, ale przysługuje ono producentowi bazy, którego nakład był istotny —
tu to MSZ wobec swojego wykazu, nie wobec naszej bazy.

**Rekomendacja przed zbyciem.** Do wyboru trzy drogi, w kolejności kosztu:

1. Zostawić i oznaczyć — 811 kart z 1.9 opisać w umowie jako pochodzące
   z wykazów MSZ na CC BY-SA 4.0, z notą atrybucyjną. Koszt zerowy, ryzyko
   sporu niskie i dotyczące wyłącznie tego wycinka (3 % zasobu).
2. Odtworzyć niezależnie — te same fakty zebrać ze stron samych placówek,
   które wydają je jako informację publiczną. Koszt: jeden bieg pobrania.
3. Wyłączyć z przedmiotu sprzedaży — usunąć 811 kart z wydania zbywanego.
   Najprostsze prawnie, najdroższe merytorycznie.

## 5. Pozostałe warunki serwisów (11 źródeł)

Warunki dane.gov.pl i gov.pl powtarzają ustawę o ponownym wykorzystywaniu:
wolno wykorzystywać także zarobkowo, przy wskazaniu źródła i daty. Rejestry
jawne samorządów zawodowych i witryny jednostek publicznych wydają te same
dane jako informację publiczną; pobranie odbywało się wyłącznie tam, gdzie
`robots.txt` tego nie zabrania, co odnotowano przy każdym źródle. Dwa wpisy
„wewnętrzne" to własna baza produkcyjna — bez obciążenia.

| źródło | wydawca | licencja | użycie |
|---|---|---|---|
| Rejestr kancelarii komorniczych Krajowej Rady Komorniczej | Krajowa Rada Komornicza | rejestr jawny samorządu zawodowego; brak robots.txt | E1: odświeżenie kancelarii, telefonów, ePUAP, statusu, osób |
| Serwisy prokuratur w gov.pl | Prokuratura Krajowa i jednostki | warunki gov.pl; robots.txt: Allow / | E1: prokuratury — adresy, kontakt, kierownicy |
| Wykaz podmiotów publicznych z adresem do e-Doręczeń (baza adresów elektronicznych) | Ministerstwo Cyfryzacji | warunki serwisu gov.pl | E1.3: uzupełnienie pustego pola edoreczenia na kartach |
| Witryny jednostek Lasów Państwowych (stopka KONTAKT i podstrona /polozenie) | Państwowe Gospodarstwo Leśne Lasy Państwowe | strony publiczne jednostek; brak zakazu w robots.txt | 1.4: e-mail i zasięg nadleśnictw; serwer nie wysyła certyfikatu pośredniego Certum OV TLS  |
| Witryny parków narodowych, krajobrazowych i komend Państwowej Straży Rybackiej | poszczególne jednostki | strony publiczne jednostek | 1.4: uzupełnienie e-mail parków i straży rybackiej |
| Państwowy Rejestr Muzeów (dane.gov.pl, zbiór 4345) | Ministerstwo Kultury i Dziedzictwa Narodowego | warunki dane.gov.pl | wykaz muzeów rejestrowych — podstawa rodzaju „Muzea wpisane do Państwowego Rejestru Muzeów |
| Wykaz muzeów (dane.gov.pl, zbiór 4306) | Ministerstwo Kultury i Dziedzictwa Narodowego | warunki dane.gov.pl | przynależność terytorialna muzeów rejestrowych (gmina, powiat, województwo) |
| Baza produkcyjna danaco-lex-instytucje (tylko odczyt) | Danaco | wewnętrzne | ustalenie nazwy starostwa i urzędu marszałkowskiego dla pola `jednostka_nadrzedna` |
| Wykaz instytucji POL-on (RAD-on, dane otwarte) | Ministerstwo Nauki i Szkolnictwa Wyższego — Ośrodek Przetwarzania Informacji | dane otwarte (warunki RAD-on) | kręgosłup zbioru „nauka” — kwalifikacja urzędowa i dane teleadresowe uczelni publicznych,  |
| Katalog Podmiotów Publicznych — wydanie sierpniowe 2026 | Ministerstwo Cyfryzacji | warunki dane.gov.pl | powiat i gmina siedziby oraz adres do e-doręczeń dla rekordów POL-on (dowiązanie po REGON) |
| Baza produkcyjna danaco-lex-instytucje (tylko odczyt) | Danaco | wewnętrzne | ustalenie brzmienia pola jednostka_nadrzedna oraz wykrycie powtórzeń z kartami już w bazie |

## Wniosek

Zbycie całości jest dopuszczalne. Jedynym obciążeniem są trzy wykazy MSZ na
CC BY-SA 4.0, z których pochodzi warstwa dyplomatyczna (811 kart, 3 % zasobu).
Przy drodze 1 albo 2 zasób jest wolny od roszczeń licencyjnych; przy drodze 3
znika wraz z warstwą. Reszta — 84 źródła — nie stawia warunku innego niż
wskazanie pochodzenia, które zasób i tak niesie.
