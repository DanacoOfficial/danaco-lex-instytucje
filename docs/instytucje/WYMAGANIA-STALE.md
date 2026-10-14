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
Plan naprawczy i stan prac usunięto 21.09.2026 — prace z planu wykonane, a ten
dokument jest odtąd jedynym dokumentem zakresu (treść planu zostaje w historii gita).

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
   Dotyczy to także **pól odpowiedzi usług**: ani wyszukiwarka, ani API warstwy zastanej
   nie zwracają pól pochodzenia (`zrodl*`, `pobrano`) ani pól wewnętrznych (`*_norm`);
   jedynym dozwolonym polem pochodzenia jest `zrodlo_domena` do stopki karty.
7. **Zero śmieci w katalogach**, porządek utrzymywany na bieżąco; układ katalogów
   wzorem Vercela (pkt 4).
8. **Poświadczenia** (OVH, GitHub) wyłącznie w `/etc/danaco/secrets/`, nigdy w repozytorium.
9. **Automatyka zależna.** Gdy bieg automatyczny wykryje brak programu, od którego
   zależy, sam go doinstalowuje (z wersji zamrożonej, do `/danaco-nexus/danaco-programs` na danaco-nexus) i wykonuje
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
   - **Repozytorium kodu** — `/danaco-server/danaco-projects/danaco-lex-instytucje/.git`, zdalne
     `DanacoGroup/danaco-lex-instytucje` na GitHubie, **prywatne**; wyłącznie kopia kodu
     źródłowego, bez żadnych danych; `.gitignore` wyklucza `dane/` i produkty.
   - **Repozytorium danych** — `/danaco-server/danaco-projects/danaco-lex-instytucje/dane`, własny `.git`,
     **tylko lokalnie**: bez zdalnego i z blokadą wypchnięcia. Źródło prawdy, pobrania
     surowe i lista odrzuconych.
   - Dane, kopie i punkty cofnięcia wyłącznie na tym serwerze, docelowo także na drugim.
     Niczego nie wyprowadzać poza katalog projektu.
   - **Para rewizji.** Manifest każdego wydania zapisuje rewizję kodu i rewizję danych;
     wydanie niesie zbudowaną bazę, nie kopię plików danych. **Cofnięcie jest w parze**:
     wprowadza z `wydania/` poprzednie wydanie — kod i bazę razem — i odnotowuje parę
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
2. **Trzy katalogi, jedna droga** (Operator, 21.09.2026):
   `przedsionek/<data>-<nr>/` → `produkcja/` → `wydania/<data>-<nr>/`.
   * **przedsionek** — bazy poddawane weryfikacji przed wejściem na produkcję.
     **Bieg aktualizacji składa swoją bazę tutaj i tylko tutaj**; do katalogu wydań
     nie ma prawa w ogóle zaglądać.
   * **produkcja** — zawsze baza najnowsza, ta serwowana. To sam katalog wydania
     (`produkcja/baza/instytucje.db`), nie wskaźnik i nie zbiornik.
   * **wydania** — bazy, które **były na produkcji i zostały zastąpione**. W chwili
     podmiany dotychczasowa produkcja wypychana jest tutaj; stąd i tylko stąd cofa
     się na wersję poprzednią, gdy nowa się posypie.
3. Wejście na produkcję i cofnięcie to **przeniesienie katalogu**, nie kopiowanie —
   kod i baza razem, natychmiast, baza nigdy nie leży w dwóch miejscach naraz.
4. W `wydania/` stoją **zawsze trzy ostatnie zastąpione bazy** (droga cofnięcia);
   ze starszych zostaje manifest i dziennik — na zawsze, tak samo jak z kandydatów
   odrzuconych w przedsionku.
5. Usługa przy starcie sprawdza zgodność kodu z bazą i przy niezgodności odmawia startu.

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

**test.danaco-lex.pl — wyłącznie dla Operatora**: pokazuje na żywo bazę stojącą
w przedsionku, czyli tę poddaną weryfikacji przed wejściem na produkcję (gdy przedsionek
jest pusty — warstwę roboczą biegu), z widokiem zmian względem produkcji i bez udziału
agenta. Nowy kandydat w przedsionku pojawia się w podglądzie bez restartu usługi.
Dostęp samym hasłem, bez loginu; hasło bez zmian (decyzja z 18.09.2026).

---

*Rozstrzygnięcia przyjęte 19.09.2026 wedle rekomendacji, bez odrębnej odpowiedzi
Operatora — do zmiany na jego słowo: NIP i REGON w zakresie biegu (3.3); „wrocław”
jako filtr obszaru (5.2); rezygnacja z rozpoznawania form przymiotnikowych miejscowości;
w zakresie 27.12.2026 wydziały i osoby funkcyjne sądów, pozostałe rodzaje po ustaleniu
źródeł.*

## 7. Interfejsy wiążące — położenia, źródło prawdy, formaty pól, zestaw zmian

**Położenia (część 2, `kod/ustawienia.py`).** Nikt nie wpisuje ścieżek na sztywno.
Nazwy: `KORZEN`, `KATALOG_DANYCH` (`dane/`, zmienna `DANACO_INSTYTUCJE_DANE`),
`KATALOG_POBRAN` (pobrania — materiał roboczy biegu), `ZRODLO_PRAWDY`
(`dane/zrodlo-prawdy`), `KATALOG_KANDYDATA` (warstwa robocza biegu), `PRZEDSIONEK`
(`przedsionek/` — katalogi kandydatów), `PRODUKCJA` (`produkcja/` — sam katalog
wydania bieżącego), `WYDANIA` (`wydania/` — katalogi wydań zastąpionych).
Katalog wydania ma zawsze to samo wnętrze: `kod/`, `baza/instytucje.db`, `podglad/`,
`MANIFEST.json`, `dziennik/` — niezależnie od tego, w którym z trzech katalogów leży.

**Dwa repozytoria (pkt 75, 107).** Kod: `/danaco-server/danaco-projects/danaco-lex-instytucje/.git`
→ GitHub `DanacoGroup/danaco-lex-instytucje`, prywatne, bez danych (`.gitignore` wyklucza `dane/`).
Dane: `/danaco-server/danaco-projects/danaco-lex-instytucje/dane` (`KATALOG_DANYCH`), własny `.git`, tylko
lokalnie — bez zdalnego, z blokadą wypchnięcia. Manifest wydania: `rewizja_kodu` i `rewizja_danych`;
wydanie niesie zbudowaną bazę, nie kopię plików danych. Zatwierdzenie zapisuje rewizję w
repozytorium danych, potem wydaje parę; cofnięcie wprowadza z `wydania/` poprzednie wydanie
(kod i baza razem) i odnotowuje jego parę rewizji.

**Źródło prawdy (część 4, `kod/zrodlo/`).** Układ odwzorowuje drzewo repozytorium do klikania:
`dane/zrodlo-prawdy/<grupa>/[<podgrupa>/]<rodzaj>/instytucje.jsonl` — jedna instytucja jeden
wiersz (z wydziałami, osobami, właściwością, drogą odwoławczą), porządek po stałym identyfikatorze
instytucji; `katalog.json` z grupami i gałęziami; nazwy katalogów bez polskich znaków i spacji;
karta z kilku gałęzi zapisana raz, w gałęzi głównej, w pozostałych odesłanie. Pobrania surowe —
też w układzie drzewa: `dane/pobrania/<grupa>/[<podgrupa>/]<rodzaj>/<źródło>/<data>/`; plik
obejmujący wiele gałęzi rozcinany na wyciągi według gałęzi, oryginał nietknięty raz w
`dane/pobrania/_calosc/<źródło>/<data>/`, każdy wyciąg z sumą kontrolną oryginału i numerami wierszy. Funkcje: `wczytaj(tabela)`, `zbuduj_baze(cel, rewizja=None)
-> Path`, `zastosuj_zestaw(sciezka_zestawu, zatwierdzajacy, powod) -> rewizja`,
`odcisk(tabela)`. Formaty kanoniczne pól (pkt 101): telefon `+48 22 270 70 69` (stacjonarny)
albo `+48 660 558 097` (komórkowy), kilka wartości rozdzielonych `; `, NIP 10 cyfr, REGON
9 albo 14 cyfr z zerami, TERYT 7 cyfr z zerem, skrytka ePUAP jako ścieżka od ukośnika
(`/nazwa`, `/nazwa/SkrytkaESP`, `/nazwa/Skrytka/Domy`), adres e-Doręczeń w postaci
`AE:PL-NNNNN-NNNNN-LLLLL-NN`. Tabele i widoki czytane dziś przez 8772
zachowują nazwy i kolumny — budowane z tych samych wierszy źródła co karty.

**Zestaw zmian (tworzą części 3 i 5; stosuje część 4; pokazuje część 2).** JSONL, wiersz:
`{"id_zmiany","tabela","klucz","pole","przed","po","zrodlo_domena","dowod","ustalono","autor","uwagi"}`.
`dowod` to adres strony albo rejestru i cytat, z którego wartość ustalono.

**Bieg (część 3).** `python3 -m kod.aktualizacja.przygotuj_podmiany --bieg <nr> --wyjscie <katalog>`
— pobiera źródła (automatyka zależna), liczy podmiany wobec źródła prawdy wedle
`WYMAGANIA-STALE.md` 3.3–3.5, pomija odrzucone, zapisuje zestaw zmian i wykaz. Kod 0 —
wykonano, inny — awaria. `bieg_kwartalny.sh` (część 2) woła wyłącznie to.

**Bramka (część 1).** `python3 -m kod.aktualizacja.bramka_bazy --kandydat <baza> --biezaca <baza> --tryb bieg|wydanie --wynik <json>`
→ `{"werdykt": "zielony"|"czerwony"|"bez zmian", "zarzuty": [...], "liczby": {...}, "testy": {"srodowisko": "obecne"|"odtworzone", "przebieglo": N}}`.
Werdykt pomarańczowy nadaje część 2 (wydanie z biegu automatycznego), zielony — tylko
ręczne zatwierdzenie.

**Ochrona (część 7, `produkcja/usluga/ochrona.py`).** `sprawdz(zadanie) -> None | (kod, naglowki, tresc)`
na wejściu każdego żądania; `odnotuj_karte(uzytkownik, id_publiczny)` po wydaniu karty.
Część 6 wstawia oba wywołania w `api_szukaj.py` (import warunkowy), część 7 — w `api_instytucje.py`.

**Identyfikatory publiczne (część 6).** Karta ma w API identyfikator niekolejny; odwzorowanie
na identyfikator wewnętrzny trzyma część 6.

*Sekcja przeniesiona 21.09.2026 z `dokumentacja/naprawa/KONTRAKTY.md` (K4) przy
usuwaniu katalogu orkiestracji planu naprawczego. Treść bez zmian — powołują się na nią
`kod/usluga/ochrona.py`, `kod/aktualizacja/bramka_bazy.py`, `kod/poprawki/zestaw.py`
i `kod/poprawki/telefon.py`.*
