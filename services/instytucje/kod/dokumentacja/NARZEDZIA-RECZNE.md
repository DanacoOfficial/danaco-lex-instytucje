# Narzędzia ręczne i moduły poza potokiem (pkt 23)

Audyt wskazał moduły, które mają `main`, ale nie woła ich ani `zloz_baze.sh`,
ani `nanies.py`, ani jednostka biegu — „moduły osierocone". Każdy trafia do
jednej z trzech grup: **narzędzie ręczne** (uruchamiane świadomie z ręki poza
potokiem), **do wpięcia w potok**, albo **martwy kod do usunięcia po scaleniu**.

Rozstrzygnięcie „naprawiać, nie usuwać" dotyczy **wartości danych instytucji, nie
martwego kodu** (decyzja Operatora 19.09.2026). Kod porzuconej koncepcji (drzewo
wi.lex.pl, jednorazowe pobieracze i ładowacze rozbudowy, kontrole warstwy
katalogowej, budowniczy statycznego podglądu) **usunięto** (pkt 106, tor 2
domknięcia); historię zachowuje git.

## Usunięte — martwy kod (lista C, pkt 106)

Przed usunięciem sprawdzono, że nie woła ich żaden import, skrypt `.sh`,
jednostka systemd (w repozytorium i w `/etc/systemd/system`), test ani
dokument wskazujący polecenie.

| Moduł | Dlaczego martwy |
|---|---|
| `kod/pobieranie/pobierz_drzewo.py`, `karta_drzewa.py`, `scal_czesci.py` | pobieranie i rozbiór drzewa wi.lex.pl (źródło porzucone — pkt 103) |
| `kod/pobieranie/oczysc_zrodla.py` (z testem) | czyszczenie materiału z drzewa wi.lex.pl; nie wołał go żaden krok potoku |
| `kod/pobieranie/nauka.py`, `pobierz_wlodarzy.py`, `word_drogi_kultura.py` | jednorazowe pobieracze dawnej rozbudowy |
| `kod/zasilanie/*` poza `wspolne.py` (z `przetwarzanie/`) | jednorazowe ładowacze rozbudowy; dane są w źródle prawdy |
| `kod/kontrola/porownaj_z_katalogiem.py`, `sprawdz_katalog.py`, `sprawdz_scalenie.py` | kontrole warstwy katalogowej wi.lex.pl i dawnego scalania |
| `kod/podglad/zbuduj_podglad.py` (z testem), `kod/aktualizacja/podglad_przedsionka.sh` | statyczny zrzut podglądu — zastąpiony podglądem na żywo (pkt 49) |
| `kod/korekty/pochodzenie.py` (z testem) | podmieniał adres źródła na frazę opisową; pkt 54 zabrania opisów pochodzenia, pkt 102 wymaga w tym polu domeny |
| `kod/poprawki/gen_*.py` (13 modułów z `kpp.py`, `rejestry.py`, `uruchom.py`) i ich testy | generatory zestawów części 5; zestawy naniesione, wykazy wejściowe zdjęte — uruchomić się nie da |
| `kod/aktualizacja/odswiez_pola.py` (z testem) | dawne odświeżanie pól; bieg woła dziś `przygotuj_podmiany` i `zbuduj_kandydata` |
| `kod/scalanie/po_korektach.py` | kroki wyniesione z heredoców `zloz_baze.sh`; budowa idzie przez `kod/zrodlo/buduj.py` |
| `kod/dokumentacja/uklad_drzewa.py` | jednorazowa migracja pobrań do układu drzewa, wykonana 19.09.2026 |

`kod/zasilanie/wspolne.py` **zostaje** — to biblioteka wspólna, nie ładowacz.

## Narzędzia ręczne — uruchamiane spoza potoku

Uruchamiane świadomie z ręki, przy pozyskaniu nowego materiału albo do kontroli.
Katalog wyjścia po podziale kod/dane to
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
| `kod/pobieranie/oczysc_zrodla.py` | **usunięty** (pkt 106): czyścił materiał z drzewa wi.lex.pl (źródło porzucone, pkt 103), którego bieg nie pobiera; nie wołał go nic poza własnym testem |

`kod/aktualizacja/kopia_bezpieczenstwa.py` **zostaje** w nowej postaci (część 2):
sprawdza wydanie wobec jego `MANIFEST.json`; woła go bieg kwartalny (sprawdzenie
kopii, pkt 24), a podmiana produkcji sprawdza tak wydanie produkcyjne przed
przełączeniem (R12 części 1).
