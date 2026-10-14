---
name: WYSZUKIWARKA
description: Silnik wyszukiwarki instytucji — okno po nazwie, jawne filtry zaawansowane, ochrona przed pobieraniem, identyfikatory publiczne, trasy usługi 8773
product: Danaco LEX — instytucje
version: 2.0.0
date: 19.09.2026
mark: okno szuka wyłącznie po nazwie; reszta wyłącznie jawnym filtrem
---

# Wyszukiwarka instytucji

Dokument opisuje silnik wyszukiwania (`kod/szukaj/`) i usługę `api_szukaj.py`
(port 8773) po ustaleniach Operatora z 19.09.2026 (`WYMAGANIA-STALE.md` pkt 5).
Zasady nadrzędne: `dokumentacja/WYMAGANIA-STALE.md`.

Silnik jest odrębny od API repozytorium (`api_instytucje.py`, port 8772): ma
własny indeks, własne trasy i własny port. Obie usługi czytają tę samą bazę
z katalogu produkcji — dziś `produkcja/biezaca/instytucje.db`, po migracji układu
`produkcja/baza/instytucje.db` — jedno źródło, żadna usługa nie trzyma niezależnej
kopii danych.

## 1. Okno wyszukiwania — wyłącznie po nazwie instytucji

Okno bez filtrów szuka **wyłącznie po nazwie instytucji**. Nazwą bywa imię
i nazwisko — kancelaria komornicza, notarialna, adwokacka.

- **Słowa w dowolnej kolejności i odmianie.** Słowo sprowadzamy do postaci bez
  znaków diakrytycznych i do rdzenia (jedna polska końcówka fleksyjna), więc
  „sądy", „sąd" i „sądowi" trafiają w ten sam wpis. Rdzeń liczymy też w wariancie
  obocznym (ą/ę, o/ó oraz oboczność spółgłoski rdzenia), więc „urzędu" trafia
  w „urząd", „Białegostoku" w „Białystok", a „Wrocławiu" w „Wrocław". Głębokie
  wymiany („urzędzie" → „urząd") potrafią jeszcze umknąć.
- **Każde słowo musi pasować do nazwy.** Słowo, które nie pada w żadnej nazwie,
  daje odpowiedź „brak pozycji w bazie" ze wskazaniem tego słowa
  (`slowa_niepasujace`) — nigdy ciche pominięcie. Dawne `sad rejonowy xyzqwerty`
  → 3 223 trafienia już nie występuje.
- **Forma potoczna daje „brak pozycji".** „skarbówka", „pośredniak", „ratusz",
  „magistrat" nie znajdują niczego — słownik nazw potocznych został wyjęty
  z silnika. Skróty oficjalne rodzajów (SR, US, ZUS, NSA, PUP…) zostają:
  to nazwy własne, rozwijane wyłącznie tam, gdzie człony rozwinięcia stoją
  w nazwie obok siebie.
- **Miejsce wskazuje filtr obszaru, nie okno.** Okno na „wrocław" daje instytucje
  z Wrocławiem **w nazwie**; wszystkie instytucje miasta zwraca filtr obszaru
  (`miejscowosc`, `powiat`, `wojewodztwo`). Gdy nazwa powtarza się w wielu
  miejscowościach, odpowiedź niesie `podpowiedz_obszar` — podpowiedź zawężenia.

Dobór po nazwie idzie osobnym indeksem (`NazwaIndeks`), budowanym w usłudze
z pól `nazwa_norm` i `nazwa_skrocona`. Wspólny indeks `slowa` obejmuje też
miejscowość, rodzaj, adres i nazwiska osób funkcyjnych — okno go nie używa, żeby
nie trafiać w kartę przez słowo spoza nazwy (nazwisko urzędnika, ulicę).

Ocena trafności łączy odwrotną częstość członu, premię za dosłowne wystąpienie
w nazwie i premię za kolejność słów liczoną na rdzeniach. Fraza w cudzysłowie
(`"sąd okręgowy"`) wymusza dopasowanie dosłowne — rdzenie muszą paść w nazwie
w tej samej kolejności.

## 2. Filtry zaawansowane, jawne

Każde kryterium inne niż nazwa jest jawnym filtrem: użytkownik wskazuje, w którym
polu szukać. Parametr `pole=` w API, panel „Filtry zaawansowane" w podglądzie.

| `pole=` | wzór (format zapisu w bazie) | uwagi |
|---|---|---|
| `nazwa` (domyślnie) | słowa nazwy | dobór po nazwie (rozdz. 1) |
| `nip` | 10 cyfr bez odstępów, cyfra kontrolna | `5213199092` |
| `regon` | 9 albo 14 cyfr z zerami, cyfra kontrolna | |
| `teryt` | 7 cyfr z zerem na początku | siedziba, jednostka albo miejscowość |
| `telefon` | `+48 22 270 70 69` / `+48 660 558 097` | trafienie w którykolwiek z numerów karty |
| `email` | adres z @ i domeną | |
| `imie_nazwisko` | imię i nazwisko albo samo nazwisko | osoby funkcyjne i kancelarie |

**Wzór pola jest dokładnie formatem zapisu w bazie i jest wymuszony.**
Wyszukiwarka niczego nie przekształca ani nie zgaduje. Wpis niezgodny ze wzorem
albo z cyfrą kontrolną kończy się komunikatem o wzorze (kod 400), **nie**
odpowiedzią „brak pozycji". Warunkiem jest jeden format każdego pola w źródle
prawdy, pilnowany wartą w bramce (`WYMAGANIA-STALE.md` 2.6, pkt 101). Filtr
`imie_nazwisko` jest dozwolony (np. komornik o danym nazwisku); to jawny filtr,
nie wyszukiwanie po nazwisku w oknie.

**Wartość filtru spoza słownika** (`rodzaj`, `grupa`, `podgrupa`, `wojewodztwo`,
`powiat`; np. „Urzędy Skarbowe” zamiast „Urzędy skarbowe”) daje w `/szukaj`
i `/najblizej` pole `komunikat` („Nieznany rodzaj … — poprawna nazwa: …”) oraz
`nieznane_wartosci` z podpowiedzią, nie cichą pustkę (pkt 39).

## 3. Ochrona przed pobieraniem maszynowym

Warstwa części 6 (reszta — budżet kart, limity zapytań, wykrywanie wzorca,
powiadomienia — należy do części 7, `kod/usluga/ochrona.py`):

- **Identyfikatory publiczne, niekolejne.** Karta ma w API identyfikator wyliczany
  z numeru wewnętrznego siecią Feistela (24 bity, zapis base32). Kolejne numery
  wewnętrzne dają identyfikatory rozrzucone po całej przestrzeni, więc skrypt nie
  przejdzie `id=1…30000`. Odwzorowanie jest odwracalne (odnośnik jest stały)
  i trzyma je część 6 (`kod/szukaj/identyfikatory.py`). To zaciemnienie, nie
  szyfr — właściwą obroną są budżet kart i wykrywanie wzorca (część 7).
- **Płytkie stronicowanie.** `offset` sięga płytko; głębiej wynik ciągnie się
  wyłącznie po zawężeniu filtrem obszaru albo rodzaju, nie stroną po stronie.
- **Karty wliczane do budżetu.** Do budżetu wchodzi każda trasa niosąca dane
  kontaktowe kart: `/instytucja`, `/eksport` (blok, vCard, wykaz CSV) oraz karty
  w wynikach `/szukaj` i `/najblizej`. Bez wliczania `/szukaj` i `/najblizej`
  zasób dałoby się pobrać filtrami rodzaj × obszar, a eksportem — stroną po
  stronie, bez dotknięcia limitu. Podpowiedzi (`/podpowiedz`) do budżetu nie
  liczą się (nazwa, miejscowość, rodzaj, id — bez kontaktów). Do `odnotuj_karte`
  trafia zawsze **kanoniczny** identyfikator publiczny
  (`identyfikatory.publiczny(wewnetrzny)`), więc warianty zapisu parametru `id`
  (małe litery, wiodące zero base32) liczą się jako jeden wpis.
- **Import warunkowy ochrony.** `api_szukaj.py` woła `ochrona.sprawdz(zadanie)`
  na wejściu każdego żądania i `ochrona.odnotuj_karte(uzytkownik, id)` po wydaniu
  karty; dopóki moduł części 7 nie istnieje, usługa działa bez ochrony (nasłuch
  na pętli zwrotnej). Tożsamość użytkownika bierze się z nagłówka
  `X-Danaco-Uzytkownik` **wyłącznie przy ustawionym `DANACO_SZUKAJ_TOKEN`**
  (żądanie dociera tu dopiero po sprawdzeniu tokenu, więc nagłówek jest
  wiarygodny); bez tokenu tożsamością jest adres klienta, bo inaczej dowolny
  klient podmieniałby identyfikator przy każdym żądaniu i zerował budżet.

## 4. Biała lista pól i stopka źródła

Usługa wydaje użytkownikowi **wyłącznie pola użytkowe** (`kod/szukaj/wydawane.py`).
Na produkcji nie widać pól wewnętrznych (`nazwa_norm`, `id_zastany`, `tekst`…)
ani żadnych opisów pochodzenia danych i tekstów licencyjnych (`zrodla`,
`zrodlo_polozenia`, `zrodlo_url`, `telefon_zrodlowy`). Znak wydawcy (`wydawca`,
`prawa`, `witryna`) zostaje. Numery telefonu i faksu wychodzą w formacie kanonicznym,
a to, co przy numerze było dopiskiem (numer wewnętrzny, objaśnienie), w polach
`telefon_dopisek` i `faks_dopisek` (pkt 101). Zakres spraw sądu (właściwość rzeczowa,
w bazie ze źródła prawdy osobna tabela — pkt 13, 14) stoi w wykazie `wlasciwosc`
jako `rodzaj_obszaru: "zakres spraw"`: opis w `zakres`, lista rodzajów spraw w `zakres_dane`.

Jedyny wyjątek od zakazu pochodzenia: pole `zrodlo_domena` — domena **źródła
instytucjonalnego** danych kontaktowych karty (strona instytucji albo oficjalny
rejestr), do stopki „Źródło: <domena>" na stronie instytucji. Nigdy serwis
pośredniczący. Dopóki bieg (część 3) nie zapisze źródła instytucjonalnego przy
wartościach, pole jest puste; stopka staje się obowiązkowa od pierwszej
aktualizacji (27.12.2026).

## 5. Trasy usługi (port 8773)

Nasłuch domyślnie na `127.0.0.1`; token w nagłówku `X-Danaco-Szukaj-Token`
(pusty token dopuszczalny wyłącznie przy nasłuchu na pętli zwrotnej).

| Trasa | Parametry | Zwraca |
|---|---|---|
| `/zdrowie` | — | stan procesu; dotyka bazy i sprawdza zgodność reguł indeksu |
| `/stan` | — | liczby kart, rodzajów, wpisów indeksu, pokrycie warstw, rozkład grup |
| `/katalog` | — | drzewo katalogowe z liczbą kart w rodzaju |
| `/szukaj` | `q`, `pole`, `tree`, `grupa`, `podgrupa`, `rodzaj`, `wojewodztwo`, `powiat`, `miejscowosc`, `limit`, `offset`, `szer`, `dl`, `porzadek` | wyniki, fasety, `podpowiedz_obszar`, przy zerze `komunikat`/`slowa_niepasujace`/`przyczyna` |
| `/podpowiedz` | `q`, `limit` | podpowiedzi nazw do pola wyszukiwania |
| `/instytucja` | `id` | pełna karta: komórki, osoby, kierownictwo, nadrzędna, podległe, właściwość, rachunki, podstawy prawne, ścieżka odwoławcza z terminami |
| `/wlasciwe` | `teryt`, `gmina`, `kod` | komplet organów właściwych dla miejsca, z podstawą i pewnością |
| `/najblizej` | `szer`+`dl` albo `teryt`, `rodzaj`, `ile` | karty wedle odległości, z zastrzeżeniem właściwości |
| `/eksport` | `postac` (blok/vcard/csv), `id` albo `q`/`tree`/`pole`, `limit` | plik do pobrania ze znakiem wydawcy; wliczany do budżetu kart |
| `/narzedzia` | — | manifest narzędzi dla asystenta na platformie (`dokumentacja/ASYSTENT.md`) |
| `/otwarcia` | — | powitanie i propozycje na start rozmowy |

Nieznany parametr kończy się odpowiedzią 400 z jego nazwą. `/szukaj` bez `q`
i bez filtru odmawia wydania całego wykazu. Identyfikatory w odpowiedziach są
publiczne; `/instytucja` i `/eksport` przyjmują identyfikator publiczny.

**Mapa Google na karcie (pkt 110).** `/instytucja` niesie pole `mapa`:
`zapytanie` (nazwa z adresem), `szerokosc`, `dlugosc` — bez adresów Google w danych.
Serwis platformy składa z niego sam: ramkę Maps Embed API w trybie miejsca
(`https://www.google.com/maps/embed/v1/place?key=…&q=<zapytanie>`, przy
współrzędnych `center` i `zoom`), ładowaną dopiero po kliknięciu „Pokaż na mapie
Google”, oraz „Wyznacz trasę” (`https://www.google.com/maps/dir/?api=1&destination=<zapytanie>`,
bez klucza, w tym samym oknie). Klucz: zmienna `GOOGLE_MAPS_EMBED_KEY` z pliku
`/etc/danaco/mapy-google.env`; bez klucza przycisk mapy się nie pokazuje, trasa działa.
Podgląd Operatora robi to samo przez `/api/mapa?id=` (`kod/szukaj/mapa.py`).

**Trasa `/slownik` została wycofana** (Operator 19.09.2026, pkt 42): fakty bierze
się z bazy, a przekład słów potocznych na oficjalny rodzaj prowadzi model na
platformie, sięgając do `/katalog`.

Warstwa HTTP: HTTP/1.1 z podtrzymaniem połączenia, gzip przy `Accept-Encoding`,
`ETag`/`Cache-Control` dla odpowiedzi niezmiennych, nagłówki ochronne na każdej
ścieżce (także 304 i wydanie pliku).

## 6. Ścieżka odwoławcza i terminy

Karta niesie `sciezka_odwolawcza` (warianty, w każdym kroki: organ, tryb,
podstawa prawna, pewność). Każdy krok niesie `termin_zaskarzenia` dobrany po
trybie z tablicy `terminy_zaskarzenia` — usługa wystawia termin wprost przy
kroku, żeby asystent nie składał go z osobnego wykazu ani nie zgadywał (pkt 15).
Krok o trybie, dla którego termin nie jest jeszcze wpisany, dostaje `null` —
luka jest widoczna, nie zmyślana (część 5 uzupełnia brakujące tryby).

## 7. Odległość

Karty niosą współrzędne z punktów adresowych PRG oraz `dokladnosc_polozenia`.
`/najblizej` przyjmuje punkt (`szer`, `dl`) albo TERYT gminy (punkt odniesienia:
siedziba urzędu gminy). Odległość nie rozstrzyga właściwości: dla ZUS-u, KRUS-u,
ARiMR-u, urzędów pracy i Policji „najbliższy" bywa odpowiedzią właściwą, dla
sądów, prokuratur i urzędów skarbowych właściwość wynika z rozporządzenia
i rozstrzyga ją `/wlasciwe`.

## 8. Miernik trafności

`kod/szukaj/kontrola_trafnosci.py` uruchamia zapytania kontrolne
(`zapytania_kontrolne.jsonl`) i liczy MRR, trafienie w piątce, czystość czołówki
i milczenie na szumie; porównuje z odniesieniem (`odniesienie-trafnosci.json`).
Oczekiwania przepisano wedle zasad z 19.09.2026 (pkt 48): formy potoczne
i literówki niepasujące dają „brak pozycji"; rodzina „miejscowosc" oczekuje w oknie
kart z miastem **w nazwie**, a komplet instytucji miasta sprawdza osobna rodzina
„miejscowosc-filtr" przez filtr obszaru (`filtry: {"miejscowosc": …}`); rodziny
„nazwisko" oczekują wyłącznie kart z nazwiskiem w nazwie, a karty, w których
nazwisko nosi tylko urzędnik, stoją w `zakazane`. Miernik obejmuje też filtry jawne
i `/podpowiedz`. Odniesienie po przebudowie: MRR 95,9 %, trafienie w piątce 98,9 %,
czystość i milczenie 100 %.

Pomiar wydajności: `kod/szukaj/bieg_wydajnosci.sh [adres]` — wynik do
`<warstwa robocza>/szukaj/WYDAJNOSC.md` (ścieżka z `kod/ustawienia.py`,
`KATALOG_KANDYDATA`; katalog `wytwor/` zniknął).

---

Danaco Core CRS v2.0.0 / © Danaco Holding Group
