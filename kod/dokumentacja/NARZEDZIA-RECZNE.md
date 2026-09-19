# Narzędzia ręczne i moduły poza potokiem (pkt 23)

Audyt wskazał moduły, które mają `main`, ale nie woła ich ani `zloz_baze.sh`,
ani `nanies.py`, ani jednostka biegu — „moduły osierocone". Każdy jest albo
**narzędziem ręcznym** (uruchamianym z ręki, świadomie poza potokiem), albo
**czeka na wpięcie w potok**. Ten wykaz rozstrzyga, który jest który, i podaje
polecenie uruchomienia. Rozstrzygnięcie „naprawiać, nie usuwać": żaden moduł nie
znika, każdy ma jawne miejsce.

Wpięcie modułu w potok dotyka plików potoku (części 3 i 4), więc wykonuje je
agent scalający wedle przepisu poniżej; sam wykaz i klasyfikacja należą do
części 8.

## Narzędzia ręczne — uruchamiane spoza potoku

Uruchamiane świadomie z ręki, przy pozyskaniu nowego materiału albo do kontroli.
Katalog wyjścia po podziale kod/dane to `dane/` (pkt 75); do czasu podziału —
`robocza/zrodla`.

| Moduł | Do czego | Uruchomienie |
|---|---|---|
| `kod/pobieranie/pobierz_prezesow.py` | kierownictwo sądów ze stron i BIP | `python3 kod/pobieranie/pobierz_prezesow.py` |
| `kod/pobieranie/pobierz_wlodarzy.py` | organy wykonawcze gmin (wybory 2024) | `python3 kod/pobieranie/pobierz_wlodarzy.py` |
| `kod/pobieranie/nauka.py` | zbiór: uczelnie, instytuty PAN i badawcze, OKE | `python3 kod/pobieranie/nauka.py` |
| `kod/pobieranie/scal_czesci.py` | scalenie części liścia pobranych równolegle | `python3 kod/pobieranie/scal_czesci.py <część…>` |
| `kod/geokodowanie/geokoduj.py` | współrzędne kart po adresie (PRG GUGiK) | `python3 kod/geokodowanie/geokoduj.py --baza <db>` |
| `kod/kontrola/dublety.py` | wskazanie par kart o tym samym podmiocie | `python3 kod/kontrola/dublety.py --baza <db>` |

## Czekają na wpięcie w potok — przepis dla agenta scalającego

Moduły z jasnym miejscem w łańcuchu składania albo biegu. Wpięcie należy do
właściciela pliku potoku (K3), nie do części 8.

| Moduł | Miejsce w potoku | Właściciel (K3) |
|---|---|---|
| `kod/pobieranie/oczysc_zrodla.py` | krok czyszczenia po pobraniu, przed scaleniem | część 3 (`kod/pobieranie/*`) |
| `kod/zasilanie/wczytaj_zbiory.py` | wejście zbiorów zewnętrznych do składania | część 3 |
| `kod/zasilanie/samorzady_zawodowe.py` | wczytanie kart samorządów zawodowych | część 3 |
| `kod/zasilanie/edoreczenia.py`, `edoreczenia_dopasowanie.py` | zasilenie kart adresami ADE | część 3 |
| `kod/zasilanie/przetwarzanie/przetworz.py`, `ujednolic.py` | sprowadzenie rejestrów do wspólnej postaci | część 3 |
| `kod/podstawy/przypisz_podstawy.py` (z `eli.py`, `wypis.py`) | warstwa ELI: powiązanie kart z aktami właściwości | część 4 (`kod/zrodlo/*`, potok) |
| `kod/aktualizacja/sprawdz_swiezosc.py` | kontrola świeżości źródeł w biegu (pkt 24) | część 1 (bramka/bieg) |

Uwaga: `kod/aktualizacja/kopia_bezpieczenstwa.py` **odpada** w układzie wzorem
Vercela (pkt 104, 32) — kopią jest poprzednie wydanie. Nie wpinać; usuwa go
część 2 przy przebudowie układu. Moduły danych pomocniczych bez `main`
(`kod/zasilanie/panstwa.py` — nazwy państw) są bibliotekami, nie sierotami:
importuje je kod zasilania, gdy zostanie wpięty.

## Dwa pliki `word_drogi_kultura.py`

`kod/pobieranie/word_drogi_kultura.py` i `kod/zasilanie/word_drogi_kultura.py`
to dwie kopie (pkt 66). Ujednolicenie — jeden moduł, drugie miejsce importuje —
należy do właścicieli plików (części 3), przepis w `dokumentacja/naprawa/CZESC-8.md`.
