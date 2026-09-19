---
name: WYMAGANIA-STALE
description: Wymagania stałe Operatora dla Danaco LEX — instytucje, obowiązujące bezterminowo; mają pierwszeństwo przed każdym innym dokumentem projektu
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: wiążące — czytaj przed każdą zmianą
---

# Wymagania stałe Operatora

Dokument zbiera wszystkie obowiązujące wymagania Operatora. Zastępuje rozdział 10
dawnego dokumentu przekazania sesji; ten dokument i raport weryfikacji końcowej
usunięto 19.09.2026 jako nieaktualne (treść zostaje w historii gita).
Zakres prac wynikający z tych wymagań: `dokumentacja/PLAN-NAPRAWCZY.md`.

**Pierwszeństwo:** ten dokument i plan naprawczy są nadrzędne wobec wszystkich
innych dokumentów w repozytorium. Pozostała dokumentacja (`UKLAD.md`,
`WYSZUKIWARKA.md`, `ASYSTENT.md`, `INSTYTUCJE.md`) opisuje stan dotychczasowy — jak jest,
nie jak ma być. Katalog `rozbudowa/` opisuje wyłącznie rozbudowy niewykonane, poza
zakresem obecnych prac. Przy sprzeczności obowiązuje ten dokument.

---

## 1. Zasady ogólne

1. **Naprawiać, nie usuwać.** Złą wartość ustala się ze źródła publicznego i wpisuje
   poprawną. Brak wartości jest dopuszczalny wyłącznie przejściowo, do czasu jej
   ustalenia — nigdy jako wynik naprawy. Dotyczy także funkcji i modułów: naprawiać
   albo wpinać, nie zdejmować.
2. **Nie zgadywać danych.** Wartość niepotwierdzona trafia do weryfikacji.
3. **Źródła wyłącznie otwarte i publiczne, nigdy komercyjne.** Dane kontaktowe i bieg
   aktualizacji: Katalog Podmiotów Publicznych (dane.gov.pl) i strony samych instytucji.
4. **Nigdzie żadnych odnośników do cudzych serwisów konkurencyjnych** (inne bazy prawne
   i wykazy instytucji, np. wi.lex.pl), tym bardziej w warstwie indeksowej. Mapy Google
   na karcie (pkt 110) są narzędziem dla użytkownika, nie serwisem konkurencyjnym.
5. **Znak wydawcy w danych, nie w indeksie.**
6. **Bez dokumentacji licencyjnej i RODO.** Baza nie jest przygotowywana do sprzedaży.
   Na produkcji użytkownik nie widzi żadnych tekstów licencyjnych, prawnych ani opisów
   pochodzenia danych. Wyjątki: znak wydawcy i stopka źródła (pkt 5.7).
7. **Zero śmieci w katalogach**, porządek utrzymywany na bieżąco; układ katalogów
   wzorem Vercela (pkt 4).
8. **Poświadczenia** (OVH, GitHub) wyłącznie w `/etc/danaco/`, nigdy w repozytorium.
9. **Automatyka zależna.** Gdy bieg automatyczny wykryje brak programu, od którego
   zależy, sam go doinstalowuje (z wersji zamrożonej, do `/danaco/programy`) i wykonuje
   zadanie. Werdykt czerwony dopiero wtedy, gdy zawiedzie sama instalacja.

## 2. Dane, źródło prawdy, repozytoria

1. **Jedno źródło prawdy:** wersjonowane pliki danych w repozytorium danych `dane/`;
   historia zmian danych żyje wyłącznie tam (repozytorium kodu nie niesie żadnych danych
   ani ich historii). Baza produkcyjna, podgląd i obie usługi są wyłącznie pochodną, budowaną
   z tych plików. Każda zmiana danych — ręczna poprawka i podmiana z biegu — trafia
   najpierw do źródła prawdy, potem na produkcję. Przebudowa ze źródła daje dzisiejszy
   stan, nigdy cofnięcie w czasie. Bramka przy każdym wydaniu sprawdza: produkcja ==
   zbudowane ze źródła prawdy.
2. **Dane tej samej instytucji w każdej lokalizacji są identyczne** i pochodzą z tych
   samych wierszy źródła; żadna usługa nie czyta niezależnej kopii.
3. **Kod i dane osobno — dwa repozytoria, wszystko wewnątrz katalogu projektu.**
   - **Repozytorium kodu** — `/danaco/projekty/danaco-lex-instytucje/.git`, zdalne
     `DanacoGroup/danaco-lex-instytucje` na GitHubie, **prywatne**; wyłącznie kopia kodu
     źródłowego, bez żadnych danych; `.gitignore` wyklucza `dane/` i produkty.
   - **Repozytorium danych** — `/danaco/projekty/danaco-lex-instytucje/dane`, własny `.git`,
     **tylko lokalnie**: bez zdalnego i z blokadą wypchnięcia. Źródło prawdy, pobrania
     surowe i lista odrzuconych.
   - Dane, kopie i punkty cofnięcia wyłącznie na tym serwerze, docelowo także na drugim.
     Niczego nie wyprowadzać poza katalog projektu.
   - **Para rewizji.** Manifest każdego wydania zapisuje rewizję kodu i rewizję danych;
     wydanie niesie zbudowaną bazę, nie kopię plików danych. **Cofnięcie jest w parze**:
     przestawia produkcję na poprzednie wydanie — kod i bazę razem — i odnotowuje parę
     rewizji tego wydania; przebudowa ze źródła daje dzisiejszy stan, nie cofnięcie.
4. **Układ danych odwzorowuje drzewo repozytorium do klikania:** źródło prawdy i pobrania surowe
   w katalogach grupa → podgrupa → rodzaj; w źródle prawdy jedna instytucja jeden wiersz.
   Plik obejmujący wiele gałęzi — rozcięty na wyciągi według gałęzi, z oryginałem nietkniętym
   w `_calosc/` i sumą kontrolną oryginału przy każdym wyciągu.
5. **Identyfikator idzie za podmiotem karty:** karta „Urząd Gminy” niesie NIP i REGON
   urzędu, karta gminy — gminy.
6. **Jeden format zapisu każdego pola**, pilnowany wartą w bramce.

## 3. Bieg automatyczny (kwartalny)

1. **Zegar:** ostatnia niedziela marca, czerwca, września i grudnia, 04:00.
   Pierwsza prawdziwa aktualizacja: **27.12.2026**.
2. **Nigdy nie dodaje ani nie kasuje instytucji ani wydziałów.** Instytucja albo wydział
   nowy lub niezauważony na stronie trafia do wykazu do decyzji człowieka.
3. **Zakres:** dane kontaktowe, adresowe i identyfikacyjne (także NIP i REGON) instytucji
   i wydziałów oraz wszystkie osoby funkcyjne. Nie nazwy, nie struktura, nie warstwy
   prawne. *(Zastępuje dawne „odświeża adresy, kontakty i osoby kierujące”.)*
4. **Wyłącznie podmiana, nigdy usunięcie**, osobno dla każdej wartości: taka sama jak
   na stronie instytucji — zostaje; inna — zastąpiona; brak jej na stronie — zostaje ta
   z bazy. Nigdy pusta komórka w miejscu wartości.
5. **Pola wielokrotne:** liczba wartości nigdy nie maleje; nowa wartość ze strony
   najpierw zastępuje wartość przez stronę niepotwierdzoną (najbardziej podobną),
   a dopiero gdy takiej nie ma — jest dopisywana.
6. **Stop w przedsionku.** Werdykt trójstanowy: czerwony (wada), pomarańczowy — do
   weryfikacji (najwyższy, jaki może dać bieg z zegara), zielony wyłącznie po ręcznej
   weryfikacji i ręcznym wydaniu. Do tego czasu obowiązuje produkcja. Weryfikacja
   pozycja po pozycji; odrzucone podmiany pamiętane.
7. Każda zatwierdzona podmiana trafia do źródła prawdy (do tyłu) i na produkcję (do przodu).

## 4. Wydania — układ wzorem Vercela

1. **Wydanie = kod + baza + podgląd**, jedna jednostka z jednym numerem, nienaruszalna
   po zbudowaniu, z manifestem (rewizja kodu, rewizja danych, sumy) i dziennikiem.
2. `przedsionek` i `produkcja` to wskaźniki na wydania. Zatwierdzenie przestawia wskaźnik
   produkcji; **cofnięcie** przestawia go na poprzednie działające wydanie — natychmiast,
   bez kopiowania, kod i baza razem.
3. Kopią bezpieczeństwa jest poprzednie wydanie. Trzy ostatnie działające gotowe do
   przełączenia; manifest i dziennik każdego wydania zostają na zawsze.
4. Usługa przy starcie sprawdza zgodność kodu z bazą i przy niezgodności odmawia startu.

## 5. Wyszukiwarka, asystent, udostępnianie

1. **Jedna baza, własny silnik, własna indeksacja.**
2. **Okno wyszukiwania bez filtrów szuka wyłącznie po nazwie instytucji** (nazwą bywa
   imię i nazwisko — kancelaria komornicza, notarialna, adwokacka). Słowa w dowolnej
   kolejności i odmianie; każde słowo musi pasować do nazwy; słowo niepasujące daje
   „brak pozycji w bazie” ze wskazaniem tego słowa. Forma potoczna („pośredniak”) daje
   „brak pozycji w bazie”. *(Zastępuje dawne „każde słowo osobnym kluczem — `wrocław`
   daje wszystkie instytucje z Wrocławia”: miejsce wskazuje filtr obszaru.)*
3. **Filtry zaawansowane, jawne:** szukaj w — nazwa (domyślnie), NIP, REGON, telefon,
   e-mail, TERYT, imię i nazwisko; do tego obszar i rodzaj. Wzór pola wyszukiwania jest
   dokładnie formatem zapisu w bazie i jest wymuszony; wyszukiwarka niczego nie
   przekształca ani nie zgaduje; wpis niezgodny ze wzorem → komunikat o wzorze.
   *(Zastępuje dawne „nie po nazwiskach”: filtr nazwiska jest dozwolony.)*
4. **Bez słownika nazw potocznych** w silniku i w kontrakcie asystenta. Asystent na
   platformie używa wiedzy językowej do ułożenia zapytania, **fakty bierze wyłącznie
   z bazy**, a gdy nie jest pewien — dopytuje użytkownika.
5. **Ochrona przed pobieraniem maszynowym**, także powolnym: budżet różnych kart na
   użytkownika (doba, 30 dni), limity zapytań, niekolejne identyfikatory, płytkie
   stronicowanie, wykrywanie wzorca, powiadomienie Operatora i blokada. Eksport z sufitem,
   wliczany do budżetu. Normalny użytkownik nie może tego odczuć; platforma łączy się
   tokenem, limity liczone per zalogowany człowiek.
6. Adwokaci i radcowie prawni wchodzą do repozytorium jako kancelarie, tak jak komornicy
   — ręcznie, przez źródło prawdy i przedsionek.
7. **Stopka źródła:** na każdej stronie instytucji w serwisie, na dole, małym drukiem,
   „Źródło: <domena>” — źródło instytucjonalne (strona instytucji albo oficjalny rejestr),
   nigdy serwis pośredniczący; tekst, nie odnośnik; obowiązkowa od pierwszej aktualizacji.

## 6. Podgląd

**test.danaco-lex.pl — wyłącznie dla Operatora**: pokazuje stan roboczy bazy na żywo,
z widokiem zmian względem produkcji, bez udziału agenta. Dostęp samym hasłem, bez loginu;
hasło bez zmian (decyzja z 18.09.2026).

---

*Rozstrzygnięcia przyjęte 19.09.2026 wedle rekomendacji, bez odrębnej odpowiedzi
Operatora — do zmiany na jego słowo: NIP i REGON w zakresie biegu (3.3); „wrocław”
jako filtr obszaru (5.2); rezygnacja z rozpoznawania form przymiotnikowych miejscowości;
w zakresie 27.12.2026 wydziały i osoby funkcyjne sądów, pozostałe rodzaje po ustaleniu
źródeł.*
