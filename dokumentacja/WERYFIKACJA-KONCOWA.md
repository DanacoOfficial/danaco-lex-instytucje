# Weryfikacja końcowa — gotowość do publikacji

Stan na 2026-09-17, baza produkcyjna 27 460 kart. Sprawdzenie wykonane na
zasobie serwowanym, nie na kopii roboczej.

## Werdykt

**Gotowy do publikacji.** Blokerów nie ma. Otwarte pozostają trzy braki
zasobu opisane w `ZLECENIA-STAN.md`, żaden nie przeszkadza w uruchomieniu
serwisu: niepełna warstwa pomocy społecznej, niskie pokrycie identyfikatorów
i obciążenie CC BY-SA na warstwie dyplomatycznej.

## Spójność zasobu

| sprawdzenie | wynik |
|---|---|
Stan po naprawach z 17.09.2026 (audyt wykazał w poprzedniej wersji tego
dokumentu cztery wiersze niezgodne z zasobem — poprawione poniżej wraz
z przyczyną).

| `PRAGMA integrity_check` | ok |
| sieroty w `karty_katalog` | 0 |
| karty poza drzewem katalogowym | 0 |
| liczniki gałęzi wobec zawartości | zgodne |
| ścieżki wskazujące nieistniejącą kartę | 0 |
| ścieżki wskazujące nieistniejący organ | 0 |
| kroki bez wskazanego `organ_id` | 179 — organu nie ustalono z przepisu, pole `pewnosc` mówi „nieustalona" |
| kroki bez podstawy prawnej | 0 |
| kroki wskazujące urząd zamiast organu | 0 |
| luki w numeracji kroków wariantu | 0 |
| właściwość i podstawy prawne wskazujące widmo | 0 |
| adresy poczty bez znaku @ | 0 |
| adresy witryn bez schematu | 0 |
| adresy witryn z podwójnym przedrostkiem `www.https://` | 0 (był 1, zdjęty korektą) |
| wartości `pewnosc` poza słownikiem | 0 (było 2 668 w zapisie „zależna", ujednolicone) |

Kroków bez wskazanego organu jest 179 — to sprawy, dla których organu nie dało
się ustalić z przepisu; niosą to wprost w polu `pewnosc` („nieustalona"),
a nie udają wiedzy, której nie ma. Podstawę prawną ma każdy krok bez wyjątku.

## Pokrycie pól

| pole | % kart | pole | % kart |
|---|---:|---|---:|
| miejscowość | 99,4 | witryna | 68,5 |
| kod pocztowy | 93,8 | e-mail | 66,9 |
| ulica | 93,0 | ePUAP | 53,2 |
| telefon | 92,2 | e-doręczenia | 44,5 |
| współrzędne | 95,8 | REGON | 42,5 |
| TERYT siedziby | 81,7 | NIP | 37,0 |

Warstwa odwoławcza obejmuje 21 363 karty (77,8 %), 66 393 kroki. Rodzaje bez
ścieżki są wyliczone w `ZLECENIA-STAN.md` wraz z powodem — w każdym wypadku
jednostka sama nie rozstrzyga.

## Silnik wyszukiwania

Próby brzegowe na usłudze czynnej (`127.0.0.1:8773`):

| zapytanie | odpowiedź |
|---|---|
| puste, same spacje | 400 z komunikatem, bez śladu stosu |
| `%%%`, `'`, `NEAR(x`, `a OR b` | 200, zero trafień — składnia pełnotekstowa użytkownika nie przecieka |
| 500 znaków | 200 w 0,6 ms — obcięcie zapytania działa |
| `sądy;DROP TABLE karty--` | 200, 31 trafień; po próbie 27 460 kart bez zmian |
| `limit=999999` | 400 — sufit parametru trzyma |
| `id=abc` | 400 z komunikatem, bez wyjątku |

Trafność wobec 95 zapytań odniesienia: MRR 96,6 %, trafienie w piątce 98,8 %,
czystość czołówki 100 %, milczenie na szumie 100 %. Czas: mediana 4,4 ms.
Nagłówki odpowiedzi: `nosniff`, `DENY`, `no-referrer`.

## Silnik aktualizacji

Warunek Operatora — bieg kwartalny nigdy nie dodaje ani nie kasuje instytucji
— jest w kodzie niezmiennikiem (`_sklad`, przerwanie biegu i wycofanie przy
zmianie składu) i ma pokrycie w testach: `test_odswiezenie_nie_zaklada_i_nie
_kasuje_kart`, `test_nowa_jednostka_u_wydawcy_nie_zaklada_karty`,
`test_brak_karty_w_pobraniu_nie_kasuje_jej_z_bazy`, `test_bieg_nie_ma_prawa
_zmienic_skladu`.

Bramka wejścia odrzuca: ubytek rekordów ponad próg, zmianę schematu, zmianę
treści pól (znamię `odcisk_tresci`), regres indeksu pełnotekstowego, rozjazd
dokumentacji z bazą, podstawy prawne spoza wykazu i czerwone testy. W trakcie
tych prac bramka zatrzymała wejście trzykrotnie i za każdym razem słusznie:
raz na rozjeździe dokumentacji, raz na nowych podstawach prawnych, raz na
biegu odczytanym jako pusty — co doprowadziło do zamknięcia luki w samej
bramce.

## Kod i testy

Testy zielone, `ruff` wedle wzorca zapisanego w `pyproject.toml` bez
zastrzeżeń. Łańcuch korekt (26 modułów) daje się nanieść ponownie na bazę,
która już je ma — sprawdzone biegiem powtórzonym.
