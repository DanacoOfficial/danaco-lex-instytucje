---
name: INSTYTUCJE
description: Repozytorium Instytucji — co jest w bazie, skąd, jak aktualizowane, jak sprawdzić, jak cofnąć
product: Danaco Core CRS
version: 1.0.0
date: 2026-09-05
mark: wewnętrzny
---

# Repozytorium Instytucji

Druga baza obok bazy prawa Danaco LEX: sądy powszechne z wydziałami, prokuratury
wszystkich szczebli i kancelarie komornicze, z właściwością miejscową (gminy,
miejscowości, dzielnice) i rzeczową (zakres spraw jednostki, rodzaj spraw wydziału).
Katalog projektu: `/srv/danaco/45-repozytorium-instytucji`, baza:
`/srv/danaco/45-repozytorium-instytucji/instytucje.db`
(SQLite, WAL). Baza prawa `/srv/danaco/lex/lex.db` jest używana **wyłącznie do odczytu**.

## 1. Co jest w bazie

| Tabela | Treść | Stan 05.09.2026 |
|---|---|---|
| `jednostki` | sądy powszechne (11 apelacyjnych, 47 okręgowych, 319 rejonowych = **377**), Sąd Najwyższy, Naczelny Sąd Administracyjny i 16 wojewódzkich sądów administracyjnych (**18**), prokuratury (Krajowa, 11 regionalnych, 46 okręgowych, 357 rejonowych), 2 481 kancelarii komorniczych; adres rozbity, telefon, faks, e-mail, www, ePUAP, NIP/REGON, jednostka nadrzędna | 3 291 |
| `wydzialy` | wydziały sądów powszechnych (wszystkie 377 sądów) i komórki prokuratur; numer, nazwa, rodzaj spraw (słownik), kontakt własny gdy w źródle. Sądy administracyjne i Sąd Najwyższy — bez wydziałów | 2 116 |
| `osoby_funkcyjne` | kierownicy prokuratur (prokurator rejonowy/okręgowy/regionalny — 226) i komornicy (2 481) | 2 707 |
| `wlasciwosc_miejscowa` | obszary właściwości jednostka ↔ gmina/miejscowość/dzielnica; sądy okręgowe i apelacyjne zwinięte z rejonowych | ~10 000 |
| `zakres_spraw_jednostki` | właściwość rzeczowa sądu z rozporządzenia (tekst + rodzaje spraw) | 377 |
| `komornicy_dodatkowe` | izba, sąd okręgowy, sąd rejonowy (rewir) + `sad_rejonowy_id`, numer kancelarii, rachunek, zastępstwo, status | 2 481 |
| `slownik_wlasciwosci_rzeczowej` | kody rodzajów spraw (cywilny, karny, rodzinny, pracy, ubezpieczeń, gospodarczy, ksiąg wieczystych, wykonawczy…) | 19 |
| `biegi_aktualizacji` | rejestr biegów (rodzaj, start, koniec, nowe/zmienione/wygaszone, błąd) | — |

Każdy rekord merytoryczny ma `zrodlo_url` i `pobrano` (ISO 8601 UTC). Braki są `NULL`
— nic nie jest szacowane. Rekordy nieobecne w źródle są **wygaszane** (`aktywna=0`), nie kasowane.

## 2. Skąd dane

| Zakres | Źródło |
|---|---|
| sądy — teleadresowe, hierarchia | dane.gov.pl, zbiór Ministerstwa Sprawiedliwości nr 985 („Dane teleadresowe sądów", stan 31.07.2026) |
| sądy — właściwość miejscowa i rzeczowa | **Dz.U. 2026 poz. 492** (t.j. rozporządzenia MS o siedzibach i obszarach właściwości sądów) — z bazy prawa LEX, odczyt |
| Sąd Najwyższy, Naczelny Sąd Administracyjny, 16 wojewódzkich sądów administracyjnych | `www.nsa.gov.pl` (wykaz WSA i „Dane adresowe"), `www.sn.pl` („Dane teleadresowe") — pobrane 05.09.2026; telefon i e-mail 16 WSA nie występują w tych źródłach i pozostają `NULL` |
| sądy — wydziały | serwisy i BIP sądów (hosty, których `robots.txt` na to pozwala) oraz archiwum sieci (`web.archive.org`) dla pozostałych — łącznie 2 116 wydziałów w 377 sądach; odczyty archiwum zachowane w `dane/wydzialy_archiwum/*.json` (315 plików) |
| prokuratury — struktura, właściwość | **Dz.U. 2026 poz. 351** (t.j. rozporządzenia MS o utworzeniu prokuratur) — z bazy prawa LEX, odczyt |
| prokuratury — teleadresowe, kierownicy, komórki | gov.pl (serwisy Prokuratury Krajowej, regionalnych, okręgowych i podstrony rejonowych) |
| komornicy | rejestr Krajowej Rady Komorniczej — usługa JSON wyszukiwarki komornik.pl (jedno żądanie = cały rejestr) |
| rewir komornika | art. 8 ust. 2 ustawy o komornikach sądowych = obszar właściwości sądu rejonowego (złączenie po `sad_rejonowy_id`) |

Pobieranie: 1 żądanie/s, `User-Agent: DanacoInstytucje/1.0 (kontakt: dnaharnowicz@danaco-group.pl)`,
ponawianie 1/2/4/8 s, `robots.txt` każdego serwisu jest respektowany (294 hosty sądowe zabraniają — nie pobierano).

## 3. Jak aktualizowane

* **Timer** `danaco-instytucje.timer` → `danaco-instytucje.service` → `aktualizuj_instytucje.py`:
  pierwszy dzień miesiąca 02:30 UTC (+ do 1 h losowego opóźnienia), `Persistent=true`.
* Kolejność: sądy (`odswiez_sady.sh`) → prokuratury (`aktualizuj_prokuratury.sh`) → komornicy
  (`aktualizuj_komornikow.sh`) → powiązania komornik↔sąd (`powiaz_komornikow_z_sadami.py`) →
  kontrola po biegu (spadek aktywnych jednostek > 20 %, rekordy bez źródła, sieroty).
* Wznawialność: `stan-aktualizacji.json`; przerwany bieg (< 3 dni) jest kontynuowany od
  pierwszej niezakończonej grupy. Ręcznie: `sudo systemctl start danaco-instytucje.service`
  albo `venv/bin/python aktualizuj_instytucje.py [--grupa sady|prokuratury|komornicy|powiazania] [--od-nowa]`.
* Poczta (moduł `/srv/danaco/lex/lex_poczta.py`, styl uzgodniony z Operatorem):
  `[Danaco LEX] Informacja: repozytorium instytucji — bieg miesięczny zakończony`,
  `Uwaga: … — nie wykonano grup: …`, `Awaria: … — kontrola po biegu wykryła ubytek danych`.
  Adresat: `DANACO_INSTYTUCJE_POCZTA` (domyślnie dnaharnowicz@danaco-group.pl); `DANACO_INSTYTUCJE_BEZ_POCZTY=1` wyłącza.
* Dzienniki: `/srv/danaco/konsolidacja-lex/instytucje/aktualizacja.log` i `aktualizacja-<grupa>.log`.

## 4. API i sekcje w serwisach

* **API** `api_instytucje.py` — usługa `danaco-instytucje-api` na `10.66.0.2:8772` (łącze prywatne),
  token w nagłówku `X-Danaco-Instytucje-Token` (plik `/srv/danaco/45-repozytorium-instytucji/.env`), `MemoryMax=512M`.
  Trasy: `GET /zdrowie`, `/stan`, `/szukaj?q=&rodzaj=&miejscowosc=&kod=`, `/jednostka?id=`,
  `/wydzialy?jednostka_id=`, `/wlasciwosc?miejsce=` (sąd rejonowy→okręgowy→apelacyjny i prokuratura
  rejonowa→okręgowa→regionalna dla miejsca, z wydziałami wg rodzaju spraw i komornikami rewiru),
  `/komornicy?sad_id=|rewir=|miejscowosc=|izba=|nazwisko=`, `/przegladaj`, `/slowniki`,
  a dla urzędów (78 rodzajów, tabela `urzedy`): `/urzedy?q=&rodzaj=&kategoria=&szczebel=&miejscowosc=&wojewodztwo=&powiat=&gmina=&kod=&teryt=&limit=&offset=`,
  `/urzad?id=` (nadrzędne, podległe, obszar właściwości, rachunki, osoby) i
  `/wlasciwosc_urzedow?miejsce=|teryt=&rodzaj=` (urzędy właściwe dla miejsca). Te same pola przez `POST` z JSON.
  Kody: 400 (wejście), 401 (token), 404 (ścieżka/rekord), 413, 503 (sufit wątków, baza zajęta).
* **danaco-lex.pl** — sekcja w platformie lex-web (`/srv/danaco/40-witryna-lex/lex_web_instytucje.py`,
  szablony `instytucje*.html`, 2 linie w `app.py`, 2 linki w `base.html`); na danaco-web nginx kieruje
  `/instytucje`, `/api/instytucje/` i `/static/` z `danaco-lex.pl` do lex-web (10.66.0.2:8770).
  Adresy: `https://danaco-lex.pl/instytucje`, `/instytucje/wlasciwosc?miejsce=…`, `/instytucje/jednostka/<id>`.
* **e-kancelaria.app** — most `ekancelaria-most-instytucje` (danaco-web, 127.0.0.1:3400 →
  10.66.0.2:8772, biała lista czynności, bramka 6 równoległych, limit 8 s; wzór `most_przepisy.py`),
  strony Next.js `src/app/instytucje/{page,wlasciwosc/page,jednostka/[id]/page}.tsx`, klient `src/lib/instytucje.ts`,
  linki w nawigacji, stopce, mapie strony i mapie witryny. Adres: `https://e-kancelaria.app/instytucje`.

## 5. Jak sprawdzić

```bash
systemctl status danaco-instytucje-api danaco-instytucje.timer
TOK=$(grep -oP '^DANACO_INSTYTUCJE_TOKEN=\K.*' /srv/danaco/45-repozytorium-instytucji/.env)
curl -s -H "X-Danaco-Instytucje-Token: $TOK" http://10.66.0.2:8772/zdrowie
curl -s -G -H "X-Danaco-Instytucje-Token: $TOK" --data-urlencode 'miejsce=Nowy Sącz' http://10.66.0.2:8772/wlasciwosc
sqlite3 /srv/danaco/45-repozytorium-instytucji/instytucje.db "select rodzaj,szczebel,count(*) from jednostki where aktywna=1 group by 1,2"
sqlite3 /srv/danaco/45-repozytorium-instytucji/instytucje.db "select * from biegi_aktualizacji order by id desc limit 5"
python3 /srv/danaco/45-repozytorium-instytucji/testy/test_schemat.py
```

## 6. Jak cofnąć

1. Serwisy: na danaco-web przywrócić `/etc/nginx/sites-enabled/danaco-lex.bak-instytucje-20260905` (+ `nginx -t`, reload);
   e-kancelaria — przełączyć dowiązanie `/srv/e-kancelaria/current` na poprzednie wydanie i `systemctl restart e-kancelaria`,
   w źródłach przywrócić pliki `*.bak-instytucje-20260905` i usunąć `src/app/instytucje`, `src/lib/instytucje.ts`;
   `systemctl disable --now ekancelaria-most-instytucje` i usunąć `/srv/e-kancelaria/most-instytucje` oraz jednostkę.
2. lex-web: przywrócić `app.py.bak-instytucje-20260905`, `templates/base.html.bak-instytucje-20260905`,
   usunąć `lex_web_instytucje.py` i `templates/instytucj*.html`, `systemctl restart danaco-lex-web`.
3. Usługi: `systemctl disable --now danaco-instytucje-api danaco-instytucje.timer`, usunąć jednostki
   z `/etc/systemd/system/` (`danaco-instytucje-api.service{,.d}`, `danaco-instytucje.{service,timer}`), `daemon-reload`;
   `ufw delete allow from 10.66.0.3 to any port 8772 proto tcp`.
4. Dane: `rm -rf /srv/danaco/45-repozytorium-instytucji` (baza, kod, pobrane) — baza prawa nie jest dotknięta.

## 7. Znane luki (stan 05.09.2026)

* Sąd Najwyższy, Naczelny Sąd Administracyjny i 16 wojewódzkich sądów administracyjnych — **załadowane 05.09.2026**
  (szczeble `najwyzszy` i `wojewodzki`, źródła `www.nsa.gov.pl` i `www.sn.pl`). Mają adres i adres serwisu;
  telefon i e-mail 16 WSA — brak w źródle, `NULL`. Bez wydziałów i bez obszaru właściwości
  (rozporządzenie o WSA Dz.U. 2003 poz. 652 dostępne w ELI wyłącznie jako PDF).
* **Sądy wojskowe, Trybunał Konstytucyjny i Trybunał Stanu — niezaładowane.** Trybunały blokuje
  `CHECK (rodzaj IN ('sad','prokuratura','kancelaria_komornicza'))` na `jednostki.rodzaj`;
  wpisanie ich jako sądu byłoby fałszywym opisem instytucji, a rozszerzenie warunku wymaga
  przebudowy tabeli będącej celem kluczy obcych z pięciu tabel.
* Wydziały: **377 z 377 sądów powszechnych** (2 116 wydziałów i komórek). Kontakt własny wydziału
  ma 180 wydziałów (telefon) i 194 (e-mail); pusty = kontakt ogólny jednostki. Przewodniczący 0/2 116
  — brak otwartego rejestru.
* Prokuratury: kierownicy 226/415; 8 rejonowych bez strony (kontakt `NULL`); 67 prokuratur wielkomiejskich
  z właściwością opisaną ulicami (zapisana miejscowość); komórki prokuratur bez kodu rodzaju spraw (słownik sądowy).
* Komornicy: „przyjmuje sprawy z wyboru wierzyciela" 0/2481 — publikuje prezes sądu rejonowego (art. 8 ust. 9 UKom), brak źródła centralnego.
* `teryt` pusty; obszary typu `powiat` nie występują (rozporządzenia wyliczają gminy).

Danaco Core CRS v1.0.0 / © Danaco Holding Group
