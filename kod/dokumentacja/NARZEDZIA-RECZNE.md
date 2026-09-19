# Narzędzia ręczne i moduły poza potokiem (pkt 23)

Audyt wskazał moduły, które mają `main`, ale nie woła ich ani `zloz_baze.sh`,
ani `nanies.py`, ani jednostka biegu — „moduły osierocone". Każdy trafia do
jednej z trzech grup: **narzędzie ręczne** (uruchamiane świadomie z ręki poza
potokiem), **do wpięcia w potok**, albo **martwy kod do usunięcia po scaleniu**.

Rozstrzygnięcie „naprawiać, nie usuwać" dotyczy **wartości danych instytucji, nie
martwego kodu** (decyzja Operatora 19.09.2026,
`[[usuwac-artefakty-starej-koncepcji]]`, `[[zadania-po-orkiestracji]]` — lista C).
Kod porzuconej koncepcji (drzewo wi.lex.pl, jednorazowe pobieracze i ładowacze
rozbudowy, kontrole warstwy katalogowej, budowniczy statycznego podglądu) ma
zostać usunięty po scaleniu, a historię zachowuje git. Tych modułów **nie wpinać**.

Wpięcie modułu spoza listy C dotyka plików potoku (części 3 i 4), więc wykonuje
je agent scalający wedle przepisu poniżej; sam wykaz i klasyfikacja należą do
części 8. Usunięcie modułów listy C wykonuje agent domykający po scaleniu
(gałąź `naprawa/9-domkniecie`), gdy potwierdzi, że nic ich już nie woła.

## Do usunięcia po scaleniu — martwy kod (lista C)

**Nie wpinać. Nie ujednolicać. Nie opisywać jako narzędzia.** Po scaleniu, gdy
nic ich nie woła, usuwa je agent domykający wraz z pełnymi testami.

| Moduł | Dlaczego martwy |
|---|---|
| `kod/pobieranie/pobierz_drzewo.py` | pobieranie drzewa wi.lex.pl (źródło komercyjne, porzucone — pkt 103) |
| `kod/pobieranie/karta_drzewa.py` | rozbiór karty z drzewa wi.lex.pl |
| `kod/pobieranie/scal_czesci.py` | scalenie części liścia drzewa wi.lex.pl |
| `kod/pobieranie/nauka.py` | jednorazowy pobieracz zbioru rozbudowy (uczelnie, PAN, OKE) |
| `kod/pobieranie/pobierz_wlodarzy.py` | jednorazowy pobieracz organów wykonawczych gmin |
| `kod/pobieranie/word_drogi_kultura.py` | jednorazowy ładowacz rozbudowy |
| `kod/zasilanie/word_drogi_kultura.py` | druga kopia tego samego ładowacza rozbudowy |
| `kod/zasilanie/*` poza `wspolne.py` | ładowacze rozbudowy (`wczytaj_zbiory`, `samorzady_zawodowe`, `edoreczenia`, `edoreczenia_dopasowanie`, `panstwa`, `przetwarzanie/*` z `przetwarzanie/README.md`) |
| `kod/kontrola/porownaj_z_katalogiem.py` | kontrola warstwy katalogowej wi.lex.pl |
| `kod/kontrola/sprawdz_katalog.py` | kontrola warstwy katalogowej wi.lex.pl |
| `kod/kontrola/sprawdz_scalenie.py` | kontrola scalenia części drzewa wi.lex.pl |
| `kod/podglad/zbuduj_podglad.py` | budowniczy statycznego zrzutu podglądu (zastąpiony podglądem na żywo, pkt 49) |
| `kod/aktualizacja/podglad_przedsionka.sh` | budowa statycznego podglądu przedsionka |

Uwaga: `kod/zasilanie/wspolne.py` **zostaje** — to biblioteka wspólna, nie
ładowacz. Dwa pliki `word_drogi_kultura.py` (pkt 66) **nie są ujednolicane** —
oba są na liście C i znikają; ujednolicenie martwego kodu nie ma sensu.

## Narzędzia ręczne — uruchamiane spoza potoku

Uruchamiane świadomie z ręki, przy pozyskaniu nowego materiału albo do kontroli.
Żaden z nich nie jest na liście C. Katalog wyjścia po podziale kod/dane to
`dane/` (pkt 75); do czasu podziału — `robocza/zrodla`.

| Moduł | Do czego | Uruchomienie |
|---|---|---|
| `kod/pobieranie/pobierz_prezesow.py` | kierownictwo sądów ze stron i BIP (źródło dla korekty `kierownictwo_sadow`) | `python3 -m kod.pobieranie.pobierz_prezesow` |
| `kod/geokodowanie/geokoduj.py` | współrzędne kart po adresie (PRG GUGiK) | `python3 -m kod.geokodowanie.geokoduj --baza <db>` |
| `kod/kontrola/dublety.py` | wskazanie par kart o tym samym podmiocie | `python3 -m kod.kontrola.dublety --baza <db>` |

## Wpięcie w potok — rozstrzygnięcie scalenia (pkt 23 → pkt 106)

Pkt 23 zastąpił pkt 106 (usunięcie martwego kodu zamiast opisywania). Po scaleniu
potok wydania buduje bazę **wyłącznie ze źródła prawdy** (pkt 90), więc żaden krok
nie pisze już do bazy obok źródła — tak rozstrzygnięto trzy moduły z przepisu części 8:

| Moduł | Rozstrzygnięcie |
|---|---|
| `kod/aktualizacja/sprawdz_swiezosc.py` | **wpięty** w bieg kwartalny, krok 0 (pkt 24) — wynik w katalogu biegu, bez wpływu na kod wyjścia |
| `kod/podstawy/przypisz_podstawy.py` (z `eli.py`, `wypis.py`) | **narzędzie ręczne**: warstwa ELI leży w źródle prawdy (`podstawy_prawne` w wierszu instytucji); nowy przebieg ELI ma wejść zestawem zmian, nie zapisem do bazy — `python3 -m kod.podstawy.przypisz_podstawy` |
| `kod/pobieranie/oczysc_zrodla.py` | **niewpięty**: czyści materiał z drzewa wi.lex.pl (źródło porzucone, pkt 103), którego bieg na Katalogu Podmiotów Publicznych nie pobiera — do oceny w pkt 106 |

`kod/aktualizacja/kopia_bezpieczenstwa.py` **zostaje** w nowej postaci (część 2):
sprawdza wydanie wobec jego `MANIFEST.json`; woła go bieg kwartalny (sprawdzenie
kopii, pkt 24), a podmiana produkcji sprawdza tak wydanie produkcyjne przed
przełączeniem (R12 części 1).
