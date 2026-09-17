# Raport — geokodowanie kart i „najbliższy urząd"

Klucz zlecenia: `geokodowanie`. Zadanie 2.8.
Stan na 17.09.2026. Baza robocza: `.danaco/robocze/geo.db` (kopia produkcyjnej).
Produkcji nie dotykałem zapisem.

## Co zostało zbudowane

| Warstwa | Plik | Co robi |
|---|---|---|
| schemat | `kod/scalanie/scal_bazy.py` | kolumny `szerokosc`, `dlugosc`, `dokladnosc_polozenia`, `zrodlo_polozenia` przy karcie + indeks `i_inst_polozenie` |
| geokoder | `kod/geokodowanie/geokoduj.py` | drabina zapytań do rejestru punktów adresowych, pamięć podręczna, nanoszenie z wykazu |
| silnik | `kod/szukaj/silnik.py` | `odleglosc_km`, `najblizsze`, `polozenie_gminy`, porządkowanie wyników po odległości |
| usługa | `produkcja/usluga/api_szukaj.py` | trasa `/najblizej`, parametry `szer`, `dl`, `porzadek` w `/szukaj` |
| testy | `kod/geokodowanie/testy/`, `kod/szukaj/testy/test_najblizsze.py` | 50 prób, bez sieci |
| wykaz | `robocza/zrodla/2026-09-17-geokodowanie/polozenia.csv` | współrzędne 27 158 kart — materiał do odtworzenia po przebudowie |

`pytest kod` — 158 prób zielonych. `ruff check --select F,E9,B kod produkcja` — czysto.

## Skąd współrzędne

Zbiór punktów adresowych **PRG** (GUGiK) jest osiągalny, ale nie w postaci,
którą warto ciągnąć: całość to kilkanaście gigabajtów GML-a na około 6,5 mln
punktów, z czego potrzebowaliśmy 24 tysięcy. Sięgam po te same dane **usługą
uniwersalnej geokodacji GUGiK-a** (`services.gugik.gov.pl/uug/`), która stoi
nad tym samym rejestrem i oddaje pojedynczy punkt wraz z identyfikatorem SIMC
miejscowości, identyfikatorem ULIC ulicy i kodem pocztowym. Źródło pozostaje
to samo — PRG — zmienia się tylko droga dostępu. Adres usługi siedzi
w zmiennej `DANACO_GEOKODER`, nie w kodzie na sztywno.

Odpowiedzi usługi lądują w `robocza/zrodla/2026-09-17-geokodowanie/odpowiedzi.jsonl`
(32 MB; idzie przez Git LFS, jak każde źródło w `robocza/zrodla/` — tak stanowi
`.gitattributes`), więc bieg powtórny nie dotyka sieci. Bieg całości: **148 sekund** przy ośmiu wątkach, około 33 pytań
na sekundę.

## Pokrycie

27 158 kart bazy produkcyjnej:

| Dokładność | Kart | Udział | Co znaczy |
|---|---:|---:|---|
| punkt adresowy | 21 119 | 77,8 % | trafiony numer domu przy właściwej ulicy |
| ulica | 659 | 2,4 % | ulica trafiona, numeru rejestr nie zna — mylimy się o setki metrów |
| miejscowość | 4 537 | 16,7 % | znana tylko miejscowość — w mieście mylimy się o kilka kilometrów |
| nieustalona | 843 | 3,1 % | pole puste; położenia nie zgadujemy |

**Dla rodzajów, o które w zleceniu chodzi, pokrycie jest wyraźnie lepsze niż
średnia** — bo to jednostki z porządnym adresem:

| Rodzaj | Kart | Punkt adresowy | Ulica | Miejscowość | Brak |
|---|---:|---:|---:|---:|---:|
| ZUS — jednostki terytorialne | 654 | 619 (94,6 %) | 23 | 10 | 2 |
| KRUS | 273 | 252 (92,3 %) | 9 | 12 | 0 |
| Placówki ARiMR | 330 | 317 (96,1 %) | 5 | 8 | 0 |
| Powiatowe Urzędy Pracy | 352 | 340 (96,6 %) | 7 | 4 | 1 |
| Jednostki Policji (komendy powiatowe, komisariaty) | 957 | 895 (93,5 %) | 38 | 24 | 0 |
| Straże gminne i miejskie | 393 | 362 (92,1 %) | 17 | 14 | 0 |
| Ośrodki pomocy społecznej | 2 266 | 1 793 (79,1 %) | 56 | 411 | 6 |

### Dlaczego 4 537 kart stanęło na poziomie miejscowości

- **1 967** nie ma w bazie żadnej ulicy — samą miejscowość. Miejscowość jest
  wtedy dokładnością najwyższą, jaką da się uczciwie podać. Największa grupa to
  kancelarie notarialne (1 608 kart na tym poziomie, prawie wszystkie z pustym
  polem `ulica`), dalej ośrodki pomocy społecznej, urzędy gmin i USC.
- **2 570** ma ulicę, której rejestr nie potwierdził pod tym numerem ani nawet
  jako ulicy w tej miejscowości. Zwykle to zapis odbiegający od rejestrowego
  albo numer, którego w punktach adresowych nie ma.

### Dlaczego 843 kart nie udało się umiejscowić

- **567 to placówki poza Polską** — konsulaty honorowe RP (226), ambasady RP
  (89), ambasady państw obcych (57), agencje Unii Europejskiej (39), banki
  centralne państw UE (26) i dalsze. PRG obejmuje wyłącznie terytorium Polski,
  więc to nie jest luka do załatania tym źródłem; to zakres rejestru.
- **164 kart nie ma miejscowości** w bazie. Bez miejscowości nie ma od czego
  zacząć, a środka gminy jako siedziby urzędu nie wstawiam.
- pozostałe to adresy polskie, których rejestr nie potwierdził. Zaglądając
  w nie widać przede wszystkim **usterki zapisu miejscowości w naszej bazie**:
  „Bielsko Biała" bez łącznika, „Czestochowa" i „Bielsko-Biala" bez znaków
  diakrytycznych. To materiał dla higieny pól, nie dla geokodera — poprawianie
  tego tutaj znaczyłoby domyślanie się, o którą miejscowość chodzi.

Wykaz wszystkich położeń wraz z dokładnością: `robocza/zrodla/2026-09-17-geokodowanie/polozenia.csv`.

## Na czym to stoi — reguły, które trzymają wynik

Usługa geokodująca oddaje „najbliższe co do liter", nie „to samo". Pod
`Aleja Piłsudskiego` w Warszawie wydała `Aleja Bzów` z własną miarą trafności
0,5 — gdybym tej mierze ufał, karta dostałaby współrzędną wyglądającą na pewną
i fałszywą. Dlatego zgodność sprawdzam sam:

1. **Nazwa ulicy.** Zbiór znaczących członów jednej nazwy musi zawierać się
   w zbiorze członów drugiej — w którąkolwiek stronę, bo raz dłuższa jest nasza
   („Braci Śniadeckich" wobec rejestrowego „Śniadeckich"), raz rejestrowa
   („aleja Marszałka Józefa Piłsudskiego" wobec naszej „Aleja Piłsudskiego").
   Samo „większość członów się zgadza" byłoby za słabe: pod „Wojska Polskiego"
   weszłaby „Polskiego Czerwonego Krzyża".
2. **Numer domu** musi zgadzać się dokładnie — z pełnym zapisem albo z jego
   pierwszym członem („11/13" także jako „11").
3. **Miejscowość** rozstrzyga SIMC, gdy karta go niesie (21 554 kart go ma).
   Bez SIMC ważę zgodność województwa, kodu pocztowego, powiatu i tego, czy
   miejscowość jest siedzibą swojej gminy. Miejscowości „Warszawa" jest
   w Polsce dziesięć, z czego dwie to przysiółki pod Wolbromiem — bez tej wagi
   Centrum Medyczne Kształcenia Podyplomowego wylądowało pod Zawierciem
   (przypadek z pierwszej próby, dziś objęty testem).
4. **Remis nierozstrzygalny to brak odpowiedzi.** Gdy po odsiewie zostaje kilka
   jednakowo dobrych trafień oddalonych od siebie o więcej niż 2 km, nie wybieram
   żadnego — schodzę poziom niżej albo zostawiam puste pole.
5. **Prostokąt Polski.** Współrzędna spoza 49–55 °N i 14–24,2 °E jest
   odrzucana; to wyłapuje odpowiedź w innym układzie współrzędnych.

Pole `ulica` niesie nazwę i numer razem, w zapisach, które rejestr odrzuca:
`Szamocka 3,5`, `Rynek 40 lok. 221`, `Trzy Lipy 3 (BUD. C)`,
`Schroegera 82/ pok.204`, `Ludwika Waryńskiego 32 A`,
`Piłsudskiego Józefa, aleja 66`. Rozbiór adresu obsługuje każdy z tych
kształtów i każdy ma swoją próbę.

## Odległość i „najbliższy"

`silnik.odleglosc_km` liczy po ortodromie (haversine). Rachunek płaski na
stopniach myliłby się w Polsce o kilkadziesiąt procent i niejednakowo na
północy i na południu: stopień szerokości to 111 km, stopień długości około
70 km. Elipsoidalnego Vincenty'ego nie wołam — przy tych odległościach różnica
wobec kuli nie przekracza 0,3 %, a niepewność samej współrzędnej jest o rzędy
wielkości większa.

`najblizsze(baza, szerokosc, dlugosc, rodzaj, ile)` odsiewa wstępnie
prostokątem po indeksie (10 → 30 → 80 → 200 → 900 km, rozszerzając dopóki nie
zbierze się żądana liczba), po czym liczy ortodromę. Karta bez współrzędnej do
wyniku nie wchodzi. Każdy wiersz niesie `odleglosc_km` **i**
`dokladnosc_polozenia` — odległość bez tego drugiego byłaby liczbą udającą
pewność, której nie ma.

`szukaj(...)` z `szerokosc` i `dlugosc` dokłada `odleglosc_km` do każdego
wiersza; `porzadek="odleglosc"` układa wyniki od najbliższego. Porządek po
odległości obejmuje cały dobór, nie widoczną stronę — stronicowanie dzieje się
po posortowaniu.

Trasa `/najblizej` przyjmuje `szer` i `dl` albo `teryt` gminy, do tego `rodzaj`
i `ile`. Każda odpowiedź niesie zastrzeżenie, że odległość nie rozstrzyga
właściwości: dla ZUS-u, KRUS-u, ARiMR-u, urzędów pracy i Policji „najbliższy"
jest odpowiedzią właściwą, dla sądów, prokuratur i urzędów skarbowych
właściwość wynika z rozporządzenia i rozstrzyga ją trasa `/wlasciwe`.

## Założenia, które przyjąłem — i ich granice

**TERYT gminy sprowadzam do siedziby urzędu tej gminy, nie do środka obszaru.**
Granic gmin w bazie nie ma i nie ma ich skąd wziąć uczciwie, a siedziba urzędu
jest punktem prawdziwym, wziętym z tej samej warstwy geokodowania. Dla pytania
„co mam najbliżej" jest to zwykle punkt lepszy niż środek geometryczny.
**Granica poprawności:** w gminie rozległej, gdzie urząd stoi przy jej skraju,
wynik będzie liczony od tego skraju, nie od miejsca zamieszkania pytającego.
Kto zna swoje współrzędne, powinien podać `szer` i `dl`, nie `teryt`.

**Współrzędna na poziomie miejscowości potrafi mylić o kilka kilometrów**,
w dużym mieście o kilkanaście — punkt miejscowości to jej punkt odniesienia
w rejestrze, nie siedziba urzędu. 4 537 kart jest na tym poziomie i każda niesie
to oznaczenie. Wykaz „najbliższych" oparty wyłącznie na takich kartach może
przestawić kolejność dwóch placówek położonych blisko siebie.

**Pokrycie zależy od czystości adresu w naszej bazie**, nie od rejestru.
Każda poprawka higieny pól (łącznik w „Bielsko-Biała", znaki diakrytyczne)
podnosi je bez zmiany kodu — wystarczy powtórzyć bieg, a pamięć podręczna
sprawia, że kosztuje on sekundy.

## Czego świadomie nie zrobiłem

**Mapy w podglądzie nie ma.** Zgodnie ze zleceniem. Kafle mapowe znaczyłyby
zależność od obcego dostawcy na stronie stojącej za hasłem — podgląd jest dziś
samowystarczalny i to jest jego zaleta. Krok osobny, do decyzji właściciela,
opisuję niżej.

**Nie zgadywałem położenia kart bez adresu.** 164 karty bez miejscowości i 843
nieustalone mają puste pola. Środek gminy podany jako siedziba urzędu byłby
danymi wymyślonymi.

**Nie poprawiałem zapisu miejscowości w bazie**, choć widzę, które wpisy blokują
geokodowanie. To zakres higieny pól; poprawianie tego z poziomu geokodera
oznaczałoby domyślanie się, o którą miejscowość chodzi.

**Nie ciągnąłem pełnego zbioru PRG.** Kilkanaście gigabajtów na 24 tysiące
zapytań, przy dostępnej usłudze nad tym samym rejestrem, byłoby stratą. Gdyby
usługa kiedyś przestała działać, droga odwrotu jest: pobrać PRG per województwo
i zbudować lokalny wykaz punktów adresowych — ta sama drabina dopasowania
zadziała wtedy na lokalnym zbiorze, bo cała logika siedzi w `wybierz`
i `ulica_zgodna`, a pobieranie jest wstrzykiwane (`Geokoder(pobierz=...)`).

## Uwaga o stanie repozytorium

Pracowałem równolegle z innymi agentami. Moje pliki zostały wciągnięte do ich
rewizji (`git add -A`) — na dzień raportu wszystko, co opisuję, jest już
w `HEAD` i drzewo robocze jest czyste. Współrzędne trafiły też do
`produkcja/biezaca/instytucje.db` cudzym biegiem wdrożenia; ja produkcji nie
zapisywałem, pracowałem na `.danaco/robocze/geo.db`.

## Znalezione przy okazji

W `kod/scalanie/scal_bazy.py` wstawianie karty szło zapisem pozycyjnym
(`INSERT INTO karty VALUES (...)`) z **39 znakami zapytania przy 38 wartościach
i 38 kolumnach** — scalenie przewróciłoby się na pierwszej karcie. Zamieniłem
na wykaz kolumn z nazwy (`POLA_KARTY_SCALANE`), co przy okazji odwiązuje
wstawianie od kolejności kolumn w tabeli: dopisana kolumna — dziś położenie,
jutro cokolwiek — już nie wywróci scalenia.

## Krok osobny do decyzji właściciela: mapa w podglądzie

Współrzędne są, więc mapa jest dziś kwestią decyzji, nie pracy. Trzy drogi:

1. **Kafle z obcego serwera** (OpenStreetMap, Mapa Barometr GUGiK-a). Najmniej
   pracy, ale każde otwarcie karty wysyła do cudzego serwera adres oglądanej
   instytucji — na stronie za hasłem to ujawnienie, czego pracownik szuka.
   Odradzam bez zgody właściciela wyrażonej wprost.
2. **Kafle własne**, odbite raz z warstwy WMTS GUGiK-a dla obszaru Polski
   w kilku skalach i trzymane na naszym dysku. Podgląd zostaje samowystarczalny.
   Koszt: kilka–kilkanaście GB i jeden bieg pobierania.
3. **Rysunek bez kafli** — punkty na tle konturu województw, z PRG (granice
   jednostek podziału terytorialnego), jako SVG w podglądzie. Bez żadnego ruchu
   na zewnątrz, waży kilkaset kilobajtów, wystarcza, by zobaczyć rozrzut
   placówek i ocenić, czy „najbliższy" ma sens. Najtańsza droga do wartości.

Moja rekomendacja: (3) jako krok najbliższy, (2) gdy mapa ma służyć do
odczytywania ulic.
