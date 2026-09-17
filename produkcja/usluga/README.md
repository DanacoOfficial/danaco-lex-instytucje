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
baza serwowana leży w `produkcja/biezaca/instytucje.db`.

| plik | rola |
|---|---|
| `api_szukaj.py` | wyszukiwarka katalogowa, jednostka `danaco-instytucje-szukaj`, port 8773 |
| `api_instytucje.py` | API warstwy zastanej (sądy, prokuratury, komornicy), jednostka `danaco-instytucje-api`, 10.66.0.2:8772, token w `/etc/danaco/instytucje-api.env` |
| `instytucje_db.py` | wspólny dostęp do bazy i normalizacja nazw; przywożony przez `api_instytucje.py` |
| `schemat.sql` | schemat warstwy zastanej — czyta go `instytucje_db.py` przy zakładaniu bazy |
| `most_instytucje.py` | most po stronie e-kancelaria.app; kopia wersjonowana tutaj, działa na danaco-web |
| `danaco-instytucje-api.service`, `danaco-instytucje-api.service.d/pamiec.conf` | kopie jednostek systemowych usługi 8772; plik czynny leży w `/etc/systemd/system` |

Jednostka wyszukiwarki ma **jedną** wersjonowaną kopię —
`kod/aktualizacja/systemd/danaco-instytucje-szukaj.service.wzor`, z
`DANACO_SZUKAJ_PROCESOW=4`. Druga kopia leżała tutaj bez tej zmiennej i
odtworzenie z niej cofało wieloprocesowość bez żadnego sygnału; zdjęta
17.09.2026. Na miejsce przenosi wzorzec `kod/warty/wlacz_procesy.sh`.

Bieg odświeżania danych **nie jest tutaj**: prowadzi go `kod/aktualizacja/`
kwartalnie, a produkcja zmienia się wyłącznie przez przedsionek
(`dokumentacja/UKLAD.md`).

Danaco Core CRS / © Danaco Holding Group
