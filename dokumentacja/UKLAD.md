---
name: UKLAD
description: Układ katalogów projektu i standard przenoszenia danych z warstwy roboczej na produkcję
product: Danaco LEX — instytucje
version: 1.0.0
date: 16.09.2026
mark: obowiązujący
---

# Układ projektu i standard przenoszenia

Każdy katalog ma jedno zadanie. Nic nie leży „na wszelki wypadek": materiał
wejściowy w `robocza/`, wytwór w `wytwor/`, stan maszyny w `produkcja/`,
programy w `kod/`, opis w `dokumentacja/`.

## Cztery warstwy i droga między nimi

```
robocza/  →  wytwor/  →  produkcja/przedsionek/  →  produkcja/biezaca/
 materiał    złożony       kandydat pod testem        baza serwowana
 źródłowy    produkt                                          │
                                                              ↓
                                            produkcja/kopia-bezpieczenstwa/
                                              ostatni stan sprawdzony
```

**Zasada nadrzędna: produkcja zmienia się wyłącznie przez przedsionek.** Żaden
program nie zapisuje wprost do `produkcja/biezaca/`. Kandydat najpierw staje
w przedsionku, tam przechodzi test, i dopiero zielony werdykt otwiera podmianę.

### 1. `robocza/` — materiał źródłowy, nietykalny

| Katalog | Zawartość |
|---|---|
| `zrodla/<dzień>-<zbiór>/` | to, co pobrano od wydawcy danego dnia; katalog na dzień pobrania |

Materiał źródłowy idzie przez Git LFS i **nigdy nie jest nadpisywany** — nowe
pobranie zakłada nowy katalog z nową datą. Dzięki temu każdy wytwór da się
odtworzyć z materiału, z którego powstał.

### 2. `wytwor/` — produkt, w całości odtwarzalny

| Katalog | Zawartość |
|---|---|
| `szukaj/` | warstwa katalogowa, wykazy TSV, kontrola indeksu i pokrycia |
| `scalona/` | baza scalona i kontrola scalenia |
| `podglad/` | podgląd do klikania |
| `raporty/` | kwartalny raport o powstaniu i zniknięciu jednostek |

Poza repozytorium (`.gitignore`), bo powstaje jednym poleceniem:
`kod/scalanie/zloz_baze.sh`. Kasowanie `wytwor/` jest bezpieczne.

### 3. `produkcja/` — stan maszyny

| Katalog | Zawartość | W repozytorium |
|---|---|---|
| `usluga/` | programy usług i jednostki systemd | tak |
| `biezaca/` | `instytucje.db` serwowana przez obie usługi | nie — stan |
| `przedsionek/` | kandydat i werdykt testu, przed wejściem | nie — stan |
| `kopia-bezpieczenstwa/` | ostatni stan sprawdzony wraz z manifestem | nie — stan |
| `podglad/` | podgląd kandydata wystawiany na test.danaco-lex.pl | nie — stan |
| `aktualizacje/` | dziennik biegów, listy, źródła przyjęte i cofnięte | nie — stan |

### 4. `kod/` — programy, katalog na zadanie

| Katalog | Zadanie |
|---|---|
| `pobieranie/` | pozyskanie materiału od wydawców |
| `zasilanie/` | wczytanie pobranych zbiorów do bazy; wspólne przybory dopisywania kart |
| `scalanie/` | złożenie bazy z warstwy katalogowej i zastanej |
| `korekty/` | korekty nanoszone po scaleniu — 32 moduły, wołane przez `nanies.py` |
| `geokodowanie/` | współrzędne kart z punktów adresowych |
| `podstawy/` | podstawy prawne ELI — pobranie, przypisanie, wypis |
| `szukaj/` | silnik wyszukiwania, kontrola trafności, powierzchnia asystenta |
| `podglad/` | budowa podglądu do klikania |
| `eksport/` | postacie kancelaryjne: blok adresowy, vCard, wykaz CSV |
| `kontrola/` | kontrole wytworu — indeks, pokrycie, scalenie, dublety |
| `aktualizacja/` | bieg kwartalny, bramka, przedsionek, wejście na produkcję, cofanie |
| `dokumentacja/` | odświeżanie liczb w README i w opisie wyszukiwarki |
| `warty/` | haczyk przedwysyłkowy, sprzątanie LFS, włączenie wieloprocesowości |

### Droga od źródeł do wytworu

`kod/scalanie/zloz_baze.sh` przechodzi ją w całości, jednym poleceniem:

```
indeks warstwy katalogowej  →  kontrola indeksu i pokrycia
      →  scalenie z warstwą zastaną  →  kontrola scalenia
      →  korekty (kod/korekty/nanies.py, 32 moduły)
      →  przebudowa indeksu po korektach
      →  podgląd  →  statystyki planisty
```

Korekty stoją **wewnątrz** potoku, nie obok niego: do 18.09.2026 nie wołał ich
żaden skrypt i baza złożona ze źródeł wychodziła bez dróg odwoławczych, bez
właściwości i bez słownika asystenta. Indeks przebudowuje się **po** korektach,
bo część z nich zmienia nazwy i rodzaje.

## Standard przedsionka

1. **Kandydat** powstaje z kopii bazy serwowanej, nie z pustego miejsca — bieg
   nie może zgubić tego, czego nie dotknął.
2. **Test** (`kod/aktualizacja/test_bazy.py`) sprawdza sprawność pliku, komplet
   tabel obu warstw, brak bytów osieroconych, spadek liczebności poniżej progu
   oraz czasy zapytań odpowiadających trasom API. Werdykt: **zielony**,
   **pusty** albo **czerwony**.
3. **Kopia bezpieczeństwa** zdejmowana jest **tylko przy zielonym**, tuż przed
   podmianą — nigdy z bazy niesprawdzonej.
4. **Podmiana** pod zatrzymanymi usługami, potwierdzenie na bazie już
   serwowanej; niepowodzenie cofa z kopii.
5. **Ślad**: źródło do `aktualizacje/dodane/<bieg>` albo `cofniete/<bieg>`,
   wiersz w `aktualizacje/dziennik.jsonl`, list w `aktualizacje/poczta-<bieg>.txt`.

Bieg, który nic nie wniósł (werdykt **pusty**), nie zdejmuje kopii i nie rusza
produkcji.

## Podgląd przedsionka w przeglądarce

Kandydat przed wejściem na produkcję jest do obejrzenia pod
**https://test.danaco-lex.pl** — ten sam podgląd do klikania, co na produkcji,
tyle że złożony z bazy stojącej w przedsionku, a nie z serwowanej.

Witryna jest **zamknięta domyślnie**. Otwiera ją wyłącznie polecenie Operatora:

```
kod/aktualizacja/podglad_przedsionka.sh wlacz    # złóż podgląd i otwórz witrynę
kod/aktualizacja/podglad_przedsionka.sh wylacz   # zamknij
kod/aktualizacja/podglad_przedsionka.sh stan     # co jest otwarte i z czego złożone
```

Zamknięcie polega na tym, że plik witryny nosi rozszerzenie `.caddy.wylaczony`,
którego brama nie wciąga — poza pracami nazwa hosta nie ma certyfikatu i nie
odpowiada. Witryna stoi za hasłem i nagłówkiem `X-Robots-Tag: noindex`;
podgląd niesie plik `PRZEDSIONEK.json` ze znacznikiem warstwy, datą złożenia,
liczbą kart i wersją danych, żeby z przeglądarki było widać, że to materiał
przed przyjęciem, a nie produkcja.

## Cofnięcie do stanu sprawdzonego

`produkcja/kopia-bezpieczenstwa/` niesie ostatni stan, który przeszedł test
i działał na produkcji, wraz z `KOPIA.json`: data zdjęcia, powód, rozmiar,
skrót SHA-256, wynik `integrity_check` i liczebność dziesięciu tabel obu warstw.

Cofnięcie jest jednym poleceniem i trwa tyle, co skopiowanie pliku:

```
kod/aktualizacja/wejscie_na_produkcje.py --cofnij
```

Kopia jest **jedna i nadpisywana** — trzymamy ostatni stan sprawdzony, nie
archiwum. Sprawdzenie kopii odtworzeniem jest częścią biegu: kopia, której
nikt nie otworzył, nie jest kopią, tylko plikiem tej samej wielkości.

Punkt odtworzenia zakłada się z **gotowej wersji produkcyjnej**, po tym jak
przejdzie test — nie z dowolnego stanu pośredniego. Cofnięcie ma prowadzić do
wersji wydanej i działającej, a nie do stanu sprzed bieżącej pracy.

## Czego w projekcie nie ma i być nie powinno

Plików roboczych, skryptów jednorazowych, wydruków pomocniczych, pamięci
podręcznych narzędzi (`__pycache__`, `.ruff_cache`), pokoleń zaniechanych.
Praca doraźna należy do katalogu tymczasowego sesji, nie do repozytorium.

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group
