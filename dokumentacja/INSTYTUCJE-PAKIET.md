---
name: INSTYTUCJE-PAKIET
description: Repozytorium instytucji — baza sądów, prokuratur i komorników wraz z wykazami i materiałem źródłowym
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: przygotowanie do przenosin
---

# Repozytorium instytucji

Baza sądów, prokuratur, komorników i ich właściwości. Obsługiwana przez usługę
`danaco-instytucje-api` na porcie 8772, odświeżana biegiem miesięcznym
(`danaco-instytucje.timer`, pierwszy dzień miesiąca).

**21 MB, 329 plików.**

| pozycja | zawartość |
|---|---|
| `instytucje.db` | sama baza, 9,7 MiB |
| `wykazy/*.tsv` | treść każdej tabeli w postaci czytelnej, po wierszu na rekord |
| `dane-zrodlowe/wydzialy_archiwum/` | 317 plików: wydziały sądów odczytane z Archiwum Internetu |
| `schemat.sql` | schemat bazy |
| `INSTYTUCJE.md` | opis repozytorium |

## Zawartość bazy

| tabela | wierszy |
|---|---:|
| `wlasciwosc_miejscowa` | 10 074 |
| `jednostki` | 3 293 |
| `osoby_funkcyjne` | 2 707 |
| `komornicy_dodatkowe` | 2 481 |
| `wydzialy` | 2 191 |
| `zakres_spraw_jednostki` | 377 |
| `biegi_aktualizacji` | 45 |
| `slownik_wlasciwosci_rzeczowej` | 26 |
| `izby_komornicze` | 11 |

Ostatni bieg aktualizacji: 09.09.2026 (wydziały z Archiwum Internetu, prokuratury
z gov.pl i Dz.U. 2026 poz. 351).

## Czego tu nie ma

Pobrane strony sądów i prokuratur (1 960 plików HTML, 99 MB) nie wchodzą — treść
jest rozebrana do bazy, a bieg miesięczny pobiera je ponownie.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
