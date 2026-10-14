---
name: README
description: Katalog usług — wyszukiwarka na 8773, API warstwy zastanej na 8772, most e-kancelarii
product: Danaco LEX — instytucje
version: 2.0.0
date: 17.09.2026
mark: obowiązujący
---

# Usługi repozytorium instytucji

Katalog trzyma **programy usług i ich jednostki systemowe**. Danych tu nie ma —
baza serwowana leży w katalogu produkcji: dziś `produkcja/biezaca/instytucje.db`,
po migracji układu `produkcja/baza/instytucje.db` (`dokumentacja/UKLAD.md`).

| plik | rola |
|---|---|
| `api_szukaj.py` | wyszukiwarka katalogowa, jednostka `danaco-instytucje-szukaj`, port 8773 |
| `api_instytucje.py` | API warstwy zastanej (sądy, prokuratury, komornicy), jednostka `danaco-instytucje-api`, 127.0.0.1:8772, token w `/etc/danaco/instytucje-api.env` |
| `normy.py` | wspólny normalizator nazw i czasu (`norm`, `teraz`); przywożony przez `api_instytucje.py` i `instytucje_db.py` |
| `ochrona.py` | ochrona przed pobieraniem maszynowym (budżet kart, limity, wzorzec); stan w osobnej bazie, nigdy w serwowanej |
| `instytucje_db.py` | dostęp zapisujący do bazy (zasilanie); odmawia wykonania schematu na bazie już zasilonej |
| `schemat.sql` | schemat warstwy zastanej — czyta go `instytucje_db.py` przy zakładaniu **nowej** bazy |
| `most_instytucje.py` | most po stronie e-kancelaria.app; kopia wersjonowana tutaj, działa na danaco-web |

**Czego usługi nie wydają (pkt 54).** Ani 8772, ani 8773 nie zwracają pól
pochodzenia danych (`zrodl*`, `pobrano`) ani pól wewnętrznych (`*_norm`).
Wyszukiwarka pilnuje tego białą listą (`kod/szukaj/wydawane.py`), API warstwy
zastanej — odsiewem w `wiersz()`, przez które idzie każdy wiersz odpowiedzi.
Jedyny dozwolony wyjątek to `zrodlo_domena`: domena do stopki karty (pkt 102).

Wszystkie jednostki systemd leżą w jednym katalogu —
`kod/aktualizacja/systemd/` (mapa wdrożenia i warta porównania z `/etc`:
`JEDNOSTKI.md`, `sprawdz_jednostki.py`). Jednostka API 8772 i jej drop-in pamięci
przeniesione tam z tego katalogu (pkt 61). Jednostka wyszukiwarki ma **jedną**
wersjonowaną kopię — `danaco-instytucje-szukaj.service.wzor`, z
`DANACO_PROCESS_SEARCH=4`. Na miejsce przenosi ją wzorzec
`kod/warty/wlacz_procesy.sh`.

Bieg odświeżania danych **nie jest tutaj**: prowadzi go `kod/aktualizacja/`
kwartalnie, a produkcja zmienia się wyłącznie przez przedsionek — baza wchodzi
z `przedsionek/<nr>`, a zastąpiona schodzi do `wydania/` (`dokumentacja/UKLAD.md`).

Danaco Core CRS / © Danaco Holding Group
