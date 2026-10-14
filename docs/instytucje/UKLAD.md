---
name: UKLAD
description: Układ katalogów projektu i droga wydania na produkcję — model wydań wzorem Vercela
product: Danaco LEX — instytucje
version: 3.0.0
date: 21.09.2026
mark: obowiązujący
---

# Układ projektu i droga wydania

Układ odwzorowuje model Vercela (plan pkt 104, wymaganie stałe Operatora): kod
i dane osobno, **wydania nienaruszalne po zbudowaniu**, a baza wędruje przez trzy
katalogi i tylko w jedną stronę (układ zadany przez Operatora 21.09.2026):

```
przedsionek/<data>-<nr>/   →   produkcja/   →   wydania/<data>-<nr>/
   weryfikacja przed             baza             bazy zastąpione —
   wejściem; TU składa           najnowsza,       trzy ostatnie jako
   bieg aktualizacji             ta serwowana     droga cofnięcia
```

* **przedsionek** — bazy poddawane weryfikacji, zanim wejdą na produkcję. To
  jedyne miejsce, do którego pisze bieg aktualizacji; do `wydania/` nie zagląda
  w ogóle.
* **produkcja** — zawsze baza najnowsza. To **sam katalog wydania**, nie wskaźnik:
  `produkcja/baza/instytucje.db`, `produkcja/kod/`, `produkcja/MANIFEST.json`.
* **wydania** — bazy, które **były na produkcji i zostały zastąpione**. Nowa baza
  wjeżdża na produkcję, a dotychczasowa wypychana jest tutaj — po to, żeby przy
  awarii nowej wersji dało się cofnąć do poprzedniej.

Wejście na produkcję i cofnięcie to **przeniesienie katalogu** (`os.rename`
w obrębie jednego systemu plików), nie kopiowanie: baza nigdy nie leży w dwóch
miejscach naraz. Kopią bezpieczeństwa jest wydanie zastąpione, nie osobny plik.

Co gdzie leży w tej chwili — jedno polecenie, samo czyta, nic nie zmienia:

```bash
python3 -m kod.aktualizacja.stan          # czytelnie
python3 -m kod.aktualizacja.stan --json   # maszynowo
```

```
danaco-lex-instytucje/
  kod/  dokumentacja/  pyproject.toml  README.md      repozytorium kodu (GitHub, prywatne)
  dane/                                               repozytorium danych (tylko serwer, własny .git)
    pobrania/<grupa>/[<podgrupa>/]<rodzaj>/<źródło>/<data>/
    pobrania/_calosc/<źródło>/<data>/                 oryginały ogólnokrajowe (dowód)
    zrodlo-prawdy/<grupa>/[<podgrupa>/]<rodzaj>/instytucje.jsonl
    teryt/                                            słowniki TERYT (część 3, pkt 75)
    kpp/                                              pobrania z Katalogu Podmiotów Publicznych (pkt 75)
    odrzucone-podmiany.jsonl                          podmiany odrzucone w weryfikacji (pkt 97)
  kandydat/                                           warstwa robocza biegu (pobrania, podmiany)
  przedsionek/                                        bazy w weryfikacji — TU składa bieg
    2026-12-27-01/  kod/  baza/  podglad/  MANIFEST.json  dziennik/
  produkcja/      kod/  baza/  podglad/  MANIFEST.json  dziennik/
                                                      baza najnowsza; z niej czytają usługi
  wydania/                                            bazy zastąpione na produkcji
    2026-09-18-01/  …                                 trzy ostatnie z bazą, starsze bez
  dzienniki/                                          biegi.jsonl oraz ślad biegów BEZ wydania
```

Nikt nie wpisuje ścieżek na sztywno — wszystkie położenia bierze się
z `kod/ustawienia.py` (`KORZEN`, `KATALOG_DANYCH`, `KATALOG_POBRAN`,
`ZRODLO_PRAWDY`, `KATALOG_KANDYDATA`, `PRZEDSIONEK`, `PRODUKCJA`, `WYDANIA`,
`DZIENNIKI`, `ODRZUCONE_PODMIANY`).

**Okres przejściowy (przed podziałem kod/dane, pkt 75).** Dopóki `dane/pobrania`
nie istnieje, `KATALOG_POBRAN` wskazuje `pobrania/` w warstwie roboczej — i tam
leżą dziś pobrania surowe. `dane/teryt`, `dane/kpp` i `dane/zrodlo-prawdy` powstają wraz
z podziałem kod/dane (części 3 i 4); do tego czasu `KATALOG_DANYCH` (`dane/`) może
nie istnieć, a `rewizja_zrodla_prawdy` w manifeście bywa `null`.

## Wydanie = kod + baza + podgląd

Wydanie to jeden katalog z jednym numerem, **nienaruszalny po zbudowaniu** (baza
dostaje atrybut tylko-do-odczytu). Wnętrze jest zawsze takie samo, niezależnie od
tego, na którym przystanku wydanie akurat stoi — w `przedsionek/<data>-<nr>/`,
pod nazwą `produkcja/`, czy w `wydania/<data>-<nr>/`:

| Element | Zawartość |
|---|---|
| `kod/` | migawka drzewa `kod/` **oraz kodu usług** w `kod/usluga/` (z `kod/usluga`: `api_instytucje.py`, `api_szukaj.py`, `instytucje_db.py`, `most_instytucje.py`, schemat) — usługa wydania biegnie z tej migawki, nie z bieżącego `kod/` ani `kod/usluga` |
| `baza/instytucje.db` | baza zdjęta przez `VACUUM INTO` — zwarta, bez plików pobocznych |
| `podglad/` | podgląd do klikania — **kopia `kod/podglad/statyczne`** (część 7); nie jest budowany z bazy tego wydania, tylko przeniesiony jako migawka |
| `MANIFEST.json` | numer, rewizja kodu, `rewizja_brudna`, rewizja źródła prawdy (HEAD `dane/`), SHA-256, liczby tabel, `integrity_check`, wersja schematu, werdykt, zatwierdzający |
| `dziennik/` | wynik bramki, wykaz podmian, `zestaw-zmian.jsonl`, ślad przełączeń i cofnięć; dla biegu, który zbudował to wydanie — także jego log i list |

Działanie usługi wynika jednocześnie z kodu i z bazy, więc jedno i drugie idzie
razem: w przedsionku (bramka testuje bazę; kod usług idzie w migawce wydania), na
produkcji i przy cofnięciu.

### Gdzie leży kod usług i jednostki systemd

Gdy `produkcja/` staje się katalogiem wydania, **kod usług biegnie z
`produkcja/kod/usluga`** (jest w migawce każdego wydania), a nie z osobnego
`kod/usluga`. Jednostki systemd wskazują wtedy stałe ścieżki: `ExecStart` na
`produkcja/kod/usluga`, `DANACO_SEARCH_DB` na `produkcja/baza/instytucje.db`.
Właśnie dlatego produkcja jest katalogiem o stałej nazwie, a nie katalogiem
z numerem wydania: podmiana wjeżdża pod tę nazwę przeniesieniem, więc ścieżki
w jednostkach nigdy się nie zmieniają i żadna podmiana ich nie dotyka.
Pliki jednostek żyją poza katalogiem projektu
(`/etc/systemd/system/`), a ich wersjonowane wzorce — w `kod/aktualizacja/systemd/`
(własność części 7). Migracja przenosi kod usług `kod/usluga` → `kod/usluga`
przez `git mv` (zmiana nazwy, nie usunięcie); od tej chwili jego jedynym miejscem
w repozytorium kodu jest `kod/usluga` (`ust.KOD_USLUGA`), a każde wydanie niesie go
w migawce. Ostateczny kształt jednostek systemd (czy wskazują wydanie przez
`produkcja/kod/usluga`, czy wprost katalog wydania) rozstrzyga część 7 i Operator.

**Okres przejściowy:** dziś jednostki wskazują `kod/usluga/api_*.py` i
`produkcja/biezaca/instytucje.db` (stary układ). Przełączenie tych ścieżek na
katalog wydania jest **pierwszym** krokiem migracji żywego układu (patrz niżej),
przed samym przeniesieniem katalogów.

**Uruchamianie jako moduł (pkt 66).** Kod jest pakietem (`kod`, `kod.usluga`),
bez wstawek do `sys.path`, więc usługi startują poleceniem
`python3 -u -m kod.usluga.api_szukaj` (i `…api_instytucje`,
`kod.podglad.serwer_podglad`) z `WorkingDirectory` równym katalogowi drzewa kodu —
dziś katalogowi projektu, po migracji katalogowi `produkcja`
(wtedy `-m kod.usluga.api_szukaj`). Wzorce w `kod/aktualizacja/systemd/`
mają już tę postać.

## Trzy stany werdyktu i stop w przedsionku

Bieg z zegara pracuje w warstwie roboczej, buduje wydanie i **stawia je w
przedsionku z werdyktem pomarańczowym** — produkcji nie dotyka:

- **czerwony** — bramka znalazła wadę; kandydat zostaje w przedsionku jako wydanie
  odrzucone (manifest i dziennik na zawsze), produkcja bez zmian. Do `wydania/`
  nie trafia — nigdy nie był na produkcji;
- **pomarańczowy — do weryfikacji** — bramka nie znalazła wady; kandydat czeka
  w przedsionku; najwyższy werdykt, jaki może dać bieg z zegara;
- **zielony** — wyłącznie po ręcznej weryfikacji i ręcznym wydaniu; automat tego
  stanu nie nadaje nigdy.

Wymuszone mechanizmem, nie skryptem: kod podmiany produkcji odmawia pracy, gdy
(a) brak człowieka zatwierdzającego, (b) wydanie nie ma werdyktu zielonego z
zapisem zatwierdzenia w manifeście — sam napis `zatwierdzajacy` niczego nie
otwiera — albo (c) pod `produkcja/` nie leży wydanie, tylko stan maszyny sprzed
migracji (odmowa zapada wtedy przed zatrzymaniem usług, bo takiego katalogu nie
wolno wypchnąć do wydań). Dzięki temu przeróbka `bieg_kwartalny.sh` nie otworzy drogi
na produkcję.

## Droga wydania

```
warstwa robocza  →  bramka  →  przedsionek/<nr> (pomarańczowy)  →  ręczna weryfikacja
   →  zatwierdzenie: zapis w źródle prawdy (do tyłu) + produkcja (do przodu)
   →  dotychczasowa produkcja wypchnięta do wydania/<nr> (droga cofnięcia)
```

Bramka (część 1, K4) biegnie jako moduł pakietu z katalogu drzewa kodu:
`python3 -m kod.aktualizacja.bramka_bazy --kandydat <baza> --biezaca <baza>
--tryb bieg|wydanie --wynik <json>`. `--tryb` jest obowiązkowy; werdykty bramki to
`zielony`, `bez zmian` i `czerwony`, a pomarańczowy nadaje wejście do przedsionka.
Wejście i zatwierdzenie wołają ją przez `kod/aktualizacja/bramka.py`.

### Bieg kwartalny (automat, do przedsionka)

```
kod/aktualizacja/bieg_kwartalny.sh
```

Liczy podmiany wobec źródła prawdy (część 3), składa kandydata (część 4), stawia
go w przedsionku i wysyła list z wykazem podmian oraz gotowym poleceniem wydania.
Kod wyjścia: 0 dla „pomarańczowy” i „bez zmian”, różny od zera dla „czerwony”
i awarii.

### Ręczne wydanie na produkcję

```
kod/aktualizacja/zatwierdz_bieg.sh <numer biegu> --zatwierdzajacy <ty>
```

Ponowny bieg bramki, zapis zatwierdzonych podmian w źródle prawdy (przez interfejs
części 4 `zastosuj_zestaw`, z pominięciem podmian odrzuconych), baza zbudowana z
nowego stanu i **ostemplowana** tym samym `stan_na`/`user_version` co kandydat,
przepuszczona przez bramkę przed podmianą, werdykt zielony, wprowadzenie wydania
do `produkcja/` (dotychczasowe idzie do `wydania/`), restart usług, potwierdzenie zdrowia, znacznik na rewizji kodu z
manifestu. Zestaw zmian bierze z dziennika kandydata (kopiuje go tam bieg), więc
polecenie nie wymaga `--zestaw`. Odmawia, jeżeli: produkcja zmieniła się od
postawienia kandydata; przy dostępnym module części 4 brak jest zestawu zmian
(nie wolno wydać bazy kandydata z pominięciem źródła prawdy); ponowna bramka daje
czerwony. Po wydaniu kandydat schodzi z przedsionka (status „zatwierdzony”),
a odrzucone podmiany trafiają na listę w repozytorium danych, żeby automat nie
proponował ich co kwartał.

**Okres przejściowy (przed częścią 4):** dopóki modułu `kod/zrodlo` nie ma, zapisu
do źródła prawdy nie da się wykonać — zatwierdzenie promuje wtedy bazę kandydata
w miejscu (relabel na zielony), a przy niepustej liście odrzuconych **odmawia**
(baza kandydata nadal nosiłaby wartości odrzucone). Po scaleniu części 4 droga
przez `zastosuj_zestaw` staje się jedyną.

### Wdrożenie pełnego złożenia

```
kod/aktualizacja/wdroz_wytwor.sh --na-sucho
kod/aktualizacja/wdroz_wytwor.sh --zatwierdzam --zmiana-skladu "…"
```

Pełne złożenie zmienia skład kart, więc wchodzi tylko świadomie: staje
w przedsionku i przy `--zatwierdzam` jest wydawane ręcznym poleceniem.

### Cofnięcie

```
kod/aktualizacja/cofnij.sh --powod "…"
kod/aktualizacja/cofnij.sh --do 2026-09-18-01 --powod "…"
```

Wprowadza z `wydania/` poprzednie sprawne wydanie — kod i baza razem — sprawdza,
że usługi stanęły, restartuje je, potwierdza zdrowie, zapisuje w dzienniku i
**wysyła powiadomienie** (pkt 30). Nic nie jest kopiowane; cofnięcie trwa tyle, co
przeniesienie dwóch katalogów. Wydanie, z którego cofnięto, wjeżdża przy tym do
`wydania/` — bo właśnie zostało zastąpione. Automatyczne cofnięcie po nieudanej podmianie przywraca
tę samą parę, zdejmuje z nieudanego wydania werdykt „zielony” (nie jest już
sprawne ani celem następnego cofnięcia) i zostawia ślad w dzienniku obu wydań.

## Kopia bezpieczeństwa i przechowywanie

Kopią bezpieczeństwa jest **wydanie zastąpione** — nie ma osobnego kopiowania
bazy przed podmianą. W `wydania/` stoją zawsze trzy ostatnie zastąpione bazy,
gotowe do natychmiastowego cofnięcia; ze starszych oraz z kandydatów odrzuconych
w przedsionku na zawsze zostają `MANIFEST.json` i `dziennik/`, a ciężka baza —
odtwarzalna z rewizji kodu i źródła prawdy — schodzi. Sprawdzenie wydania wobec jego manifestu:

```
python3 -m kod.aktualizacja.kopia_bezpieczenstwa --wydanie 2026-09-18-01
python3 -m kod.aktualizacja.kopia_bezpieczenstwa --wszystkie
```

## Zgodność kodu z bazą przy starcie

Usługa przy starcie porównuje wersję schematu, z którą zbudowano jej kod
(`MANIFEST.json` wydania), z wersją bazy, którą ma serwować, i przy niezgodności
odmawia startu — kod zestawiony z niewłaściwą bazą nie podaje błędnych wyników
(`kod/aktualizacja/zgodnosc.py`).

## Podgląd Operatora

Podgląd na **test.danaco-lex.pl** pokazuje **bazę stojącą w przedsionku** — czyli
dokładnie to, co jest poddane weryfikacji przed wejściem na produkcję; gdy
przedsionek jest pusty, warstwę roboczą biegu. Kandydata odnajduje sam i sprawdza
to na bieżąco (najwyżej co pięć sekund), więc nowe wydanie w przedsionku widać
**bez restartu usługi**. Widok różnic porównuje je z bazą z `produkcja/`.
Jawna zmienna `DANACO_PODGLAD_DB` wyłącza odnajdywanie i wiąże podgląd ze wskazaną
bazą. Zabezpieczenie i witryna: część 7.

## Przejście na nowy układ

Żywy układ (dawne `produkcja/biezaca`, `produkcja/kopia-bezpieczenstwa`, luźne
pliki i podkatalogi `cofniete/` oraz `dodane/` w `produkcja/aktualizacje`,
zniesiony `wytwor/`) przenosi na ten układ skrypt
`kod/aktualizacja/migracja_ukladu.py` — **przygotowany, nieuruchomiony na
produkcji**. Buduje pierwsze wydanie z bieżącej bazy, migawki `kod/` i
`kod/usluga`, przenosi **całe** `produkcja/aktualizacje/` (z `cofniete/`
i `dodane/`) do dziennika tego wydania, zakłada warstwę roboczą, archiwizuje dawną
`produkcja/` i **przenosi** zbudowane wydanie w jej miejsce — od tej chwili
`produkcja/` jest katalogiem wydania, a `przedsionek/` i `wydania/` stoją puste. Kod usług przenosi z archiwum
`stan-dawny-kod/usluga` do `kod/usluga` przez `git mv` (zmiana nazwy, nie
usunięcie): po migracji usługi biegną z migawki wydania (`ust.KOD_USLUGA` →
`kod/usluga`), a `kod/usluga` już nie istnieje.

Tryby:

- bez `--wykonaj` — wypisuje plan, niczego nie zmienia;
- `--wykonaj --rozumiem-ze-to-kopia` — wykonuje na **kopii** (nie na głównym katalogu);
- `--wykonaj --zywy-uklad` — wykonuje na żywym głównym katalogu; **wyłącznie po
  decyzji Operatora**. Bezwarunkowa odmowa na głównym katalogu została zniesiona
  na rzecz tego jawnego przełącznika.

**Kolejność przełączenia żywego układu (wiążąca):**

1. Przestaw jednostki systemd na katalog produkcji: `WorkingDirectory` =
   `produkcja`, `ExecStart` = `python3 -u -m kod.usluga.api_*` (moduł pakietu,
   pkt 66) i `DANACO_SEARCH_DB` = `produkcja/baza/instytucje.db`, potem
   `systemctl daemon-reload`. Bez tego po restarcie usługi wskazywałyby ścieżki,
   które migracja właśnie przeniosła. Te ścieżki są **stałe na zawsze**: każda
   kolejna podmiana wjeżdża pod nazwę `produkcja` przeniesieniem, więc jednostek
   nikt już nie dotyka.
2. Uruchom migrację (`--zywy-uklad`).
3. Wystartuj usługi z nowych ścieżek i sprawdź `/zdrowie`.

Droga odwrotu: archiwum `stan-dawny-produkcja/` trzyma oryginał; przywrócenie to
przestawienie jednostek z powrotem, przeniesienie kodu usług (`git mv`, odwrotnie
do migracji), odłożenie wydania do `przedsionek/<nr>` i odtworzenie katalogu
`produkcja/` z archiwum.

## Czego w projekcie nie ma i być nie powinno

Katalogu `wytwor/` (zniesiony w całości — jego rolę przejęła warstwa robocza
biegu; nie odtwarzać). Dowiązań `przedsionek` i `produkcja` — od 21.09.2026 to
zwykłe katalogi, a wydanie między nimi się przeprowadza. Plików roboczych, skryptów jednorazowych, pamięci podręcznych
narzędzi, pokoleń zaniechanych. Praca doraźna należy do katalogu tymczasowego
sesji, nie do repozytorium.

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group
