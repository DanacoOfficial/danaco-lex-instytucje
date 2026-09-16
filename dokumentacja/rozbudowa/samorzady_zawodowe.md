# Raport — samorządy zawodowe medyczne i techniczne

Klucz zlecenia: `samorzady_zawodowe` · zadanie 1.5 · sporządzono 16 września 2026 r.

## Co oddaję

| plik | zawartość |
|---|---|
| `robocza/zrodla/2026-09-17-rozbudowa/samorzady_zawodowe.jsonl` | 136 kart izb okręgowych |
| `kod/zasilanie/samorzady_zawodowe.py` | `wczytaj(baza, sciezka_jsonl)` — dopisanie kart i gałęzi katalogu |
| `dokumentacja/rozbudowa/samorzady_zawodowe.md` | niniejsze sprawozdanie |

## Ile kart i jakich

| rodzaj | kart | oczekiwano w zleceniu |
|---|---|---|
| Okręgowe izby lekarskie | 23 | 24 (razem z Wojskową Izbą Lekarską) |
| Okręgowe izby pielęgniarek i położnych | 45 | 45 |
| Okręgowe izby aptekarskie | 20 | 20 |
| Okręgowe izby lekarsko-weterynaryjne | 16 | 16 |
| Okręgowe izby architektów | 16 | 16 |
| Okręgowe izby inżynierów budownictwa | 16 | 16 |
| **razem** | **136** | ~120 |

## Dublety — co już było w bazie

Sprawdzenie bazy (wyłącznie odczyt) pokazało, że **wszystkie izby naczelne
i krajowe już w niej są** — jako karty rodzaju „Urzędy centralne” w grupie
„Administracja”: Naczelna Izba Lekarska, Naczelna Izba Pielęgniarek i Położnych,
Naczelna Izba Aptekarska, Krajowa Izba Lekarsko-Weterynaryjna, Krajowa Izba
Diagnostów Laboratoryjnych, Krajowa Izba Fizjoterapeutów, Izba Architektów
Rzeczypospolitej Polskiej, Polska Izba Inżynierów Budownictwa. Nie dopisuję
ich powtórnie — zbiór obejmuje wyłącznie izby okręgowe, a każda z nich wskazuje
swoją izbę naczelną albo krajową polem `jednostka_nadrzedna`.

Z tego samego powodu nie ma w zbiorze **Wojskowej Izby Lekarskiej w Warszawie**
— ma status izby okręgowej, ale w bazie już figuruje (karta 13606). Stąd 23,
a nie 24 izby lekarskie.

Krajowa Izba Diagnostów Laboratoryjnych i Krajowa Izba Fizjoterapeutów nie mają
izb okręgowych — działają jako samorządy jednoszczeblowe. Obie są w bazie; nic
do dopisania.

Kontrola kolizji po REGON i NIP wobec całej bazy: **zero trafień**. Kontrola
powtórzeń nazw po wczytaniu do kopii roboczej: **zero**.

## Grupa i rodzaj

Korporacje prawnicze siedzą w bazie w grupie „Organy prawniczych korporacji
zawodowych”, w rodzajach nazwanych liczbą mnogą i przymiotnikiem szczebla
(„Okręgowe izby radców prawnych”, „Izby notarialne”). Ta grupa pochodzi
z drzewa katalogowego i obejmuje wyłącznie zawody prawnicze — izby medyczne
i techniczne do niej nie należą, a wstawienie ich tam podrobiłoby drzewo.

Przyjąłem więc rozwiązanie, którego baza już używa dla bytów poza drzewem:
grupa **„Instytucje spoza drzewa katalogowego”** (tak samo jak kancelarie
notarialne czy inspektoraty weterynarii), a nazewnictwo rodzajów żywcem
z korporacji prawniczych — „Okręgowe izby lekarskie”, „Okręgowe izby
aptekarskie” i tak dalej. Gałęzie katalogu zakłada moduł wczytujący:
`poza_izby_lekarskie`, `poza_izby_pielegniarek_i_poloznych`,
`poza_izby_aptekarskie`, `poza_izby_lekarsko_weterynaryjne`,
`poza_izby_architektow`, `poza_izby_inzynierow_budownictwa`, kolejność 155–160.

## Źródła

1. **Katalog Podmiotów Publicznych** (Centralny Ośrodek Informatyki, zestawienie
   z 13 sierpnia 2026 r., portal otwartych danych, CC0) — podstawa kart: nazwa
   rejestrowa, adres siedziby z województwem, powiatem i gminą, NIP, REGON,
   telefon, strona, skrytka ePUAP, adres do e-doręczeń. Ze 165 wpisów
   pasujących do wzorca izby wybrano 136 izb okręgowych; wszystkie mają status
   `ACTIVE`.
2. **Wykazy izb naczelnych i krajowych** (odczyt 16 września 2026 r.) — poczta
   elektroniczna, której katalog publiczny w ogóle nie zawiera, oraz kontrola
   adresów: Naczelna Izba Lekarska (wykaz izb okręgowych), Naczelna Izba
   Aptekarska, Krajowa Izba Lekarsko-Weterynaryjna, Polska Izba Inżynierów
   Budownictwa, Izba Architektów RP, Biuletyn Informacji Publicznej
   Nowosądeckiej Okręgowej Izby Pielęgniarek i Położnych (wykaz wszystkich
   45 izb wraz z obszarem właściwości).
3. **Strony własne izb** — tam, gdzie wykazu nie było albo niósł adres martwy:
   poczta 23 izb lekarskich (wykaz NIL podaje tylko nazwy i strony) oraz
   odświeżenie poczty 15 izb pielęgniarek i położnych, których BIP podawał
   adresy na wygasłych domenach pocztowych.

Adres sieciowy każdego z tych źródeł jest poza kodem i poza zbiorem, zgodnie
z zasadą zlecenia; w polu `zrodlo` każdej karty jest słowny opis pochodzenia.

## Pokrycie pól

| pole | wypełnionych ze 136 |
|---|---|
| ulica, kod pocztowy, miejscowość, województwo, powiat, gmina | 136 |
| REGON | 136 |
| www | 134 |
| e-mail | 133 |
| telefon | 130 |
| ePUAP | 124 |
| NIP | 120 |
| obszar właściwości | 45 |
| e-doręczenia | 15 |
| TERYT siedziby | 0 |

Braki imiennie:

* **e-mail (3)** — Świętokrzyska Izba Lekarska w Kielcach, Śląska Izba Lekarska
  w Katowicach, Okręgowa Izba Lekarska w Gdańsku. Ich serwisy odrzucają odczyt
  automatyczny (403) albo nie podają poczty w treści strony.
* **www (2)** — Okręgowa Izba Pielęgniarek i Położnych w Nowym Sączu
  i Małopolska Izba Lekarsko-Weterynaryjna w Tarnowie: ani rejestr, ani wykaz
  izby krajowej nie podaje strony.
* **telefon (6)** — katalog publiczny ma dla nich numer siedmiocyfrowy albo
  z doklejonym numerem wewnętrznym, czyli postać, której nie da się sprowadzić
  do kanonicznej bez zgadywania kierunkowego. Wolałem zostawić pusto.
* **NIP (16)** — wszystkie okręgowe izby architektów. W rejestrze figurują jako
  jednostki lokalne Izby Architektów RP, z REGON-em czternastocyfrowym
  i bez własnego NIP-u. To stan rejestrowy, nie brak danych.
* **TERYT siedziby (0)** — zbiór plików TERC/SIMC, na których opiera się korekta
  `teryt_i_dublety`, nie leży w repozytorium (katalog
  `robocza/zrodla/2026-09-17-teryt` jest pusty). Pola nie wypełniam domysłem;
  uzupełni je ta sama korekta, która robi to dla reszty bazy.
* **obszar właściwości (45)** — mają go wyłącznie izby pielęgniarek i położnych,
  bo tylko dla nich znalazłem urzędowy wykaz powiatów (BIP izby nowosądeckiej).
  Dla pozostałych rodzajów obszar bywa zbieżny z województwem, ale nie zawsze
  (Beskidzka, Kaszubsko-Pomorska, Północno-Wschodnia), więc go nie dopisuję.

## Przyjęte rozstrzygnięcia

* **Nazwa** pochodzi z rejestru publicznego, zapisana zdaniowo zamiast
  wersalikami. Dwa wyjątki, gdzie zapis rejestrowy jest ułomny: „OPOLSKA IZBA
  LEKARSKA OPOLU” (brak przyimka) i „OKRĘGOWA IZBA PIELĘGNIAREK I POŁOŻNYCH”
  bez miasta — w obu wypadkach wzięta nazwa z wykazu izby naczelnej
  („Okręgowa Izba Lekarska w Opolu”, „Okręgowa Izba Pielęgniarek i Położnych
  w Ostrołęce”).
* **Adres** z rejestru, bo podaje pełniejsze nazwy ulic i zgadza się z zapisanym
  obok powiatem i gminą. Wyjątkiem są cztery wykazy prowadzone na bieżąco przez
  izbę naczelną albo krajową (aptekarski, lekarsko-weterynaryjny, architektów,
  inżynierów budownictwa): gdy taki wykaz podaje inną ulicę albo inny kod
  pocztowy, pierwszeństwo ma on, bo przeprowadzki rejestr odnotowuje
  z opóźnieniem. Dotyczy to siedmiu izb: aptekarskiej we Wrocławiu, w Zielonej
  Górze i w Łodzi, lekarsko-weterynaryjnej w Zielonej Górze i w Szczecinie,
  architektów w Białymstoku oraz inżynierów budownictwa w Olsztynie.
  Reguła **nie obejmuje** izb pielęgniarek i położnych — ich wykaz pochodzi
  z BIP izby okręgowej i jest starszy od rejestru, więc adresy dla wszystkich
  45 kart biorę z rejestru.
* **Uszkodzenia w źródle.** W dwóch wierszach rejestru numer budynku jest
  zepsuty na godzinę („11:00 AM” zamiast „11A”) — skutek przejścia danych przez
  arkusz kalkulacyjny. W takim wypadku numer bierze się z wykazu izby,
  a dla Okręgowej Izby Lekarskiej w Krakowie — z jej własnej strony
  (ul. Krupnicza 11A), bo wykaz NIL adresów nie podaje.
* **Telefon** sprowadzony do postaci `+48 XX XXX XX XX` tą samą funkcją, której
  używa korekta `pola_tekstowe` w repozytorium; rejestrowy zapis z zerem
  wiodącym w kierunkowym obcinany przed normalizacją.
* **Gmina.** W miastach na prawach powiatu rejestr wpisuje w pole gminy nazwę
  dzielnicy (np. Mokotów). Podstawiam wtedy nazwę miasta, tak jak ma to reszta
  bazy.
* **E-mail ze stron izb** przyjmowany wyłącznie wtedy, gdy domena adresu zgadza
  się z domeną strony izby albo jest wspólną domeną samorządu lekarskiego
  (`hipokrates.org`); pierwszeństwo mają skrzynki `sekretariat`, `biuro`,
  `kontakt`, `izba`. Adresu spoza tych domen nie biorę — nie da się sprawdzić,
  czyj jest.

## Zastrzeżenia do jakości

* **Poczta izb pielęgniarek i położnych.** Wykaz BIP, jedyne urzędowe źródło
  obejmujące wszystkie 45 izb, jest wyraźnie stary (numery telefonów w zapisie
  sprzed zmiany numeracji, adresy na domenach `wp.pl`, `onet.pl`, `neostrada`).
  Dla 15 izb zastąpiłem go adresem z ich własnej, działającej strony. Dla
  pozostałych adres z BIP zostawiam — działa albo nie da się tego sprawdzić bez
  wysyłania poczty. **Do przeglądu przy najbliższym odświeżeniu.**
* **Obszar właściwości izb pielęgniarek i położnych** pochodzi z tego samego
  wykazu BIP i dzieli jego wiek: opisuje podział na powiaty, który mógł się od
  tego czasu zmienić. Jest to jednak jedyny urzędowy wykaz właściwości tych izb,
  jaki znalazłem; wolę go podać z tą uwagą niż zostawić puste pole.
* **Adresy do e-doręczeń** ma 15 kart ze 136. Rejestr podaje je dla samorządów
  zawodowych rzadko; osobny zbiór e-doręczeń przygotowuje inny agent tej
  rozbudowy i jego wynik prawdopodobnie uzupełni te pola.

## Ostrzeżenie dla wspólnej drogi wczytywania

Wspólna reguła tożsamości `wspolne.juz_jest` porównuje REGON po dziewięciu
pierwszych cyfrach. REGON okręgowej izby architektów ma cyfr czternaście
i zaczyna się od dziewięciocyfrowego REGON-u Izby Architektów RP — ta sama
zasada obowiązuje każdą jednostkę lokalną. Skutek: uruchomiona na tym zbiorze
reguła uznaje **wszystkie 16 okręgowych izb architektów** za już istniejącą
Izbę Architektów RP i żadnej z nich nie dopisuje (sprawdzone na bazie
bieżącej — 16 fałszywych trafień). Mój moduł ma z tego powodu własną regułę
tożsamości. Jeżeli ten zbiór ma iść przez `kod/zasilanie/wczytaj_zbiory.py`,
wspólną regułę trzeba wpierw poprawić: REGON czternastocyfrowy porównywać
w całości albo wymagać zgodności nazwy.

## Dwie drogi wczytania — proszę wybrać jedną

W trakcie tej pracy powstała w projekcie wspólna droga wczytywania zbiorów
(`kod/zasilanie/wczytaj_zbiory.py`), która czyta wszystkie zbiory z katalogu
`robocza/zrodla/2026-09-17-rozbudowa/`, a więc i ten. Moduł
`kod/zasilanie/samorzady_zawodowe.py` zostawiam mimo to, dopóki wspólna reguła
tożsamości nie zostanie poprawiona (patrz ostrzeżenie wyżej) — przez wspólną
drogę ten zbiór wchodzi dziś okrojony o 16 izb architektów.

Obu dróg nie wolno uruchamiać na tej samej bazie: różnią się kluczem gałęzi
(`poza_izby_*` wobec `zew_*`), więc karty trafiłyby do drzewa dwa razy.
Po poprawieniu `wspolne.juz_jest` ten moduł można usunąć bez straty.

## Wczytanie

```
python3 kod/zasilanie/samorzady_zawodowe.py \
    --baza wytwor/scalona/instytucje.db \
    --zbior robocza/zrodla/2026-09-17-rozbudowa/samorzady_zawodowe.jsonl
```

Sprawdzone na kopii bazy scalonej: pierwszy bieg dopisuje 136 kart, 136 wpisów
przynależności katalogowej i 6 gałęzi katalogu; drugi bieg nie dopisuje nic
i odświeża te same 136 kart. Tożsamością karty jest REGON (a gdy go brak —
znormalizowana nazwa), zapisany w `tabela_zastana`/`id_zastany`. Wszystkie 136
kart mają ustawione `jednostka_nadrzedna_id` na kartę swojej izby naczelnej
albo krajowej.

Moduł korzysta ze wspólnych przyborów `kod/zasilanie/wspolne.py` (czytanie
zbioru, sprowadzenie zapisu do postaci bazy, przeliczenie liczników) i z tego
samego normalizatora nazw co wyszukiwarka (`kod/szukaj/normalizacja.py`),
żeby `nazwa_norm` zgadzała się z resztą kart.

Moduł nie dotyka indeksu wyszukiwarki — po wczytaniu trzeba przebudować
`slowa`, `slowa_pelne` i `karty_szukaj` zwykłą drogą (`kod/szukaj`).
