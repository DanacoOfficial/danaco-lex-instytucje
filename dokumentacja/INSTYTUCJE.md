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
Katalog projektu: `/danaco/projekty/danaco-lex-instytucje`, baza serwowana:
`produkcja/biezaca/instytucje.db` (SQLite, WAL). Ścieżkę bazy usługa czyta
ze zmiennej `DANACO_INSTYTUCJE_DB`, a token z `/etc/danaco/instytucje-api.env`
— dawne ścieżki `/srv/danaco/...` w tym opisie były stanem sprzed przenosin
i już nie istnieją.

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

Bieg miesięczny starej usługi został wycofany 17.09.2026 wraz ze swoimi
skryptami: wskazywał katalog `/srv/danaco/danaco-instytucje`, którego na
serwerze nie ma, a jednostki `danaco-instytucje.timer` nie ma w systemie.

Zastąpił go **bieg kwartalny tego projektu**: jednostka
`danaco-instytucje-aktualizacja.timer` (ostatnia niedziela marca, czerwca,
września i grudnia, 04:00, `Persistent=true`) uruchamia
`kod/aktualizacja/bieg_kwartalny.sh`. Bieg odświeża wyłącznie adresy fizyczne,
adresy elektroniczne, adresy do e-doręczeń, pocztę, telefony i osoby kierujące
— nigdy nie dodaje ani nie kasuje instytucji. Opis: `README.md` i
`dokumentacja/UKLAD.md`.

## 4. API i sekcje w serwisach

* **API** `api_instytucje.py` — usługa `danaco-instytucje-api` na `10.66.0.2:8772` (łącze prywatne),
  token w nagłówku `X-Danaco-Instytucje-Token` (plik `/etc/danaco/instytucje-api.env`), `MemoryMax=512M`.
  Trasy: `GET /zdrowie`, `/stan`, `/szukaj?q=&rodzaj=&miejscowosc=&kod=`, `/jednostka?id=`,
  `/wydzialy?jednostka_id=`, `/wlasciwosc?miejsce=` (sąd rejonowy→okręgowy→apelacyjny i prokuratura
  rejonowa→okręgowa→regionalna dla miejsca, z wydziałami wg rodzaju spraw i komornikami rewiru),
  `/komornicy?sad_id=|rewir=|miejscowosc=|izba=|nazwisko=`, `/przegladaj`, `/slowniki`,
  a dla urzędów (78 rodzajów, tabela `urzedy`): `/urzedy?q=&rodzaj=&kategoria=&szczebel=&miejscowosc=&wojewodztwo=&powiat=&gmina=&kod=&teryt=&limit=&offset=`,
  `/urzad?id=` (nadrzędne, podległe, obszar właściwości, rachunki, osoby) i
  `/wlasciwosc_urzedow?miejsce=|teryt=&rodzaj=` (urzędy właściwe dla miejsca). Te same pola przez `POST` z JSON.
  Kody: 400 (wejście), 401 (token), 404 (ścieżka/rekord), 413, 503 (sufit wątków, baza zajęta).
* **danaco-lex.pl** — sekcja w platformie lex-web (moduł `lex_web_instytucje.py`
  w repozytorium witryny, poza tym projektem;
  szablony `instytucje*.html`, 2 linie w `app.py`, 2 linki w `base.html`); na danaco-web nginx kieruje
  `/instytucje`, `/api/instytucje/` i `/static/` z `danaco-lex.pl` do lex-web (10.66.0.2:8770).
  Adresy: `https://danaco-lex.pl/instytucje`, `/instytucje/wlasciwosc?miejsce=…`, `/instytucje/jednostka/<id>`.
* **e-kancelaria.app** — most `ekancelaria-most-instytucje` (danaco-web, 127.0.0.1:3400 →
  10.66.0.2:8772, biała lista czynności, bramka 6 równoległych, limit 8 s; wzór `most_przepisy.py`),
  strony Next.js `src/app/instytucje/{page,wlasciwosc/page,jednostka/[id]/page}.tsx`, klient `src/lib/instytucje.ts`
  (ścieżki w repozytorium e-kancelarii, nie w tym projekcie),
  linki w nawigacji, stopce, mapie strony i mapie witryny. Adres: `https://e-kancelaria.app/instytucje`.

## 5. Jak sprawdzić

```bash
systemctl status danaco-instytucje-api danaco-instytucje.timer
TOK=$(sudo grep -oP '^DANACO_INSTYTUCJE_TOKEN=\K.*' /etc/danaco/instytucje-api.env)
curl -s -H "X-Danaco-Instytucje-Token: $TOK" http://10.66.0.2:8772/zdrowie
curl -s -G -H "X-Danaco-Instytucje-Token: $TOK" --data-urlencode 'miejsce=Nowy Sącz' http://10.66.0.2:8772/wlasciwosc
sqlite3 produkcja/biezaca/instytucje.db "select rodzaj,szczebel,count(*) from jednostki where aktywna=1 group by 1,2"
sqlite3 produkcja/biezaca/instytucje.db "select * from biegi_aktualizacji order by id desc limit 5"
```

## 6. Stan tego opisu

Rozdziały o cofnięciu wdrożenia z 05.09.2026 i o lukach zasobu z tamtej daty
zostały zdjęte 17.09.2026: dotyczyły katalogu `/srv/danaco/45-repozytorium-
instytucji` i jednostek, których na serwerze nie ma, a luki opisane wtedy
domknęła warstwa scalona tego projektu. Aktualny stan zasobu i zleceń:
`dokumentacja/ZLECENIA-STAN.md`, sprawdzenie gotowości:
`dokumentacja/WERYFIKACJA-KONCOWA.md`.
