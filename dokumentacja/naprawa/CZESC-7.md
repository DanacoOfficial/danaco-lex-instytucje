---
name: CZESC-7
description: Raport wykonania części 7 — bezpieczeństwo, usługi, ochrona przed pobieraniem, podgląd
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: raport wykonawcy — weryfikator dopisuje sekcję „Weryfikacja"
---

# Część 7 — bezpieczeństwo, usługi, ochrona przed pobieraniem, podgląd

Gałąź `naprawa/7-bezpieczenstwo`, katalog `.galezie/czesc-7`. Rewizje:
`a82227e` (ochrona, most, norm, bramka schematu), `a57bcf8` (podgląd na żywo,
brama, jednostki, pakiet przełączenia, INSTYTUCJE.md), `f11dfb0` (test 8773).

**Testy:** `/danaco/programy/srodowiska/narzedzia/bin/pytest -q` → **322 passed**
(319 przed testem 8773 + 3). `ruff check kod produkcja` → czysto.
`shellcheck` na zmienionych skryptach → czysto. Kopia bazy do prób wykonana wg K1
(`produkcja/biezaca/instytucje.db`, w `.gitignore`); bez niej próby warstwy 8772
i część różnic się pomijają.

## Pozycje planu

### 73 — `instytucje_db.py`: wydzielić `norm()`, zabezpieczyć schemat na bazie serwowanej
**Wykonane.** `norm()` i `teraz()` w module wspólnym `produkcja/usluga/normy.py`;
`instytucje_db` i `api_instytucje` przywożą je stąd — usługa serwująca nie ładuje
już kodu zdolnego do zapisu schematu. `BazaInstytucji.utworz_schemat` odmawia
(`BazaSerwowanaError`) na bazie już zasilonej (tabela `jednostki` niepusta), furtka
`wymus=True` dla świadomej migracji. Dowód: `test_instytucje_db.py` (4 próby).

### 57 — Zahartować 8773: konto bez zapisu, dyrektywy systemd, token
**Wykonane.** `danaco-instytucje-szukaj.service.wzor`: `User=danaco-serwis`
(dawniej `danaco-root`, właściciel produkcji), piaskownica (`ProtectSystem=strict`,
`NoNewPrivileges`, `SystemCallFilter`, `ReadOnlyPaths`), token wymagany poza pętlą
zwrotną. Dowód: `test_uwierzytelnienie_szukaj.py` (usługa w osobnym procesie:
`/zdrowie` bez tokenu 200, `/stan` bez/zły token 401, z tokenem 200).

### 58 — Ochrona przed pobieraniem maszynowym
**Wykonane** (zakres części 7: budżet, limity, wzorzec, powiadomienia).
`produkcja/usluga/ochrona.py` — liczone na człowieka: budżet różnych kart (doba
300, 30 dni 2 000), limity zapytań (sekunda/godzina/doba → 429 z Retry-After,
doba dodatkowo blokuje), wykrywanie wzorca (karty bez szukania, równe odstępy),
powiadomienie przy zbliżeniu do budżetu i blokada po przekroczeniu. Stan w osobnej
bazie (`/var/lib/danaco-instytucje/ochrona.db`, `StateDirectory`), nigdy w
serwowanej; wspólny dla 8772 i 8773. Sufity w `ochrona.Nastawy` (nadpisywalne
`DANACO_OCHRONA_*`). Ruch usługowy platformy bez identyfikatora człowieka
nieograniczany. Limit żądań na adres w bramie podglądu — moduł `rate_limit` Caddy
(niżej). Dowód: `test_ochrona.py` (11 prób), `test_api_instytucje.py` (limit,
budżet, ruch usługowy). Niekolejne id i płytkie stronicowanie — część 6 (K4).

### 51 — Kody 429, 503, 404; ujednolicić sufit limitu
**Wykonane.** 429 wdrożony w `api_instytucje` przez warstwę ochrony (razem z
limitem żądań), dołożony do liczników i `/stan`; 503/404/413/401/400 były.
Sufit limitu ujednolicony w jednym miejscu (`ochrona.Nastawy`), a nie rozsypany.
Dowód: `test_api_instytucje.py::test_429_zliczane_w_stanie`.

### 59 — Jednostka API zgodna z czynną; drop-in pamięci
**Wykonane** (repo); wdrożenie do `/etc` — Operator. Repo `danaco-instytucje-api.service`
uzgodnione ze stanem czynnym z `/etc` (konto `danaco-serwis`, piaskownica,
`network-online`) i wzbogacone o `StateDirectory` na stan ochrony. Drop-in pamięci
`pamiec.conf` (512M) w repo; w `/etc` katalog drop-in był pusty — wdrożenie w
pakiecie przełączenia. Warta `sprawdz_jednostki.py` pokazuje rozjazd repo↔/etc.

### 60 — `MemoryMax` dla 8773
**Wykonane.** `danaco-instytucje-szukaj.service.d/pamiec.conf` (`MemoryMax=1G`,
`MemoryHigh=768M`, `OOMScoreAdjust=300`).

### 61 — Jednostki w jednym katalogu, porównanie z /etc, pozostałość
**Wykonane.** Wszystkie jednostki w `kod/aktualizacja/systemd/` (API 8772 i drop-in
przeniesione tam z `produkcja/usluga`). `sprawdz_jednostki.py` porównuje repo z
`/etc` i wskazuje pozostałości `*.przed-procesami`; `JEDNOSTKI.md` — mapa wdrożenia.
Pozostałość `/etc/systemd/system/danaco-instytucje-szukaj.service.przed-procesami`
istnieje — usunięcie w pakiecie przełączenia (nie dotykam `/etc`). Dowód:
`test_sprawdz_jednostki.py` (3 próby); `python3 sprawdz_jednostki.py` wykrywa
rozjazd i pozostałość.

### 62 — Hasło i żeton sesji do chronionego pliku poświadczeń
**Wykonane** (repo). Brama `produkcja/usluga/brama/test-danaco-lex.caddy` czyta
sekrety wyłącznie przez `{$PODGLAD_HASLO}`/`{$PODGLAD_ZETON}` — żadnej wartości
sekretnej w konfiguracji. Wzór chronionego pliku `podglad-instytucje.env.wzor`
(mode 600, `/etc/danaco`). Hasło bez loginu bez zmian; żeton pełni rolę ciasteczka
sesji i nagłówka `X-Podglad-Zeton` (druga zapora po stronie usługi). Serwer podglądu
egzekwuje żeton — `test_serwer_podglad.py::test_zeton_wymagany`.

### 63 — Odebrać grupie prawo zapisu do `produkcja/biezaca/`
**Wykonane jako krok Operatora** (nie wolno mi pisać do produkcji ani zmieniać
uprawnień poza katalogiem pracy). `produkcja/biezaca` ma dziś `drwxrwsr-x` (grupa
`danaco-user`, w niej `danaco-serwis`, ma zapis). Komenda `chmod g-w …/produkcja/biezaca`
i droga odwrotu w `PAKIET-PRZELACZENIA.md` krok 7.

### 64 — Zatrzymać zbłąkany proces Caddy z poprzedniej sesji
**Ustalone; zatrzymanie — krok Operatora** (K2: bez zabijania procesów usług).
Zbłąkany `caddy` spoza systemd nasłuchuje na `*:8899` (potwierdzone `ss` w trakcie
prac). Identyfikacja i `kill` w `PAKIET-PRZELACZENIA.md` krok 6.

### 65 — Most e-kancelarii: rozróżniać rodzaje błędów
**Wykonane.** `most_instytucje.py` rozróżnia: `przekroczony_czas` (504, timeout),
`api_niedostepne` (502, odmowa połączenia), `blad_sieci` (502), `zla_odpowiedz_api`
(502, niepoprawny JSON), `limit_przekroczony` (429), kody przenoszone z API,
`blad_mostu` (500). Dowód: `test_most_instytucje.py` (8 prób).

### 49 — Podgląd = okno Operatora na pracę w toku
**Wykonane.** `kod/podglad/serwer_podglad.py` (jednostka
`danaco-instytucje-podglad`, 127.0.0.1:8774) czyta roboczą bazę bezpośrednio przy
każdym żądaniu, wydaje kartę po karcie (bez zrzutu 93 MB), pokazuje czas zbudowania
i rewizję, widok różnic względem produkcji (`kod/podglad/roznice.py`) i kartę jak
zobaczy ją użytkownik; wyszukiwarka na silniku usługi. Klient:
`produkcja/podglad/{index.html,podglad.js,styl.css}`. Sprawdzone na własnym porcie
127.0.0.1 (`test_serwer_podglad.py`, `test_roznice.py`); ręczny bieg na
127.0.0.1:8791 potwierdził stan, kartę, różnice i nagłówki.

## Caddy z modułem limitu (pkt 58, wytwór)

Zbudowany obok działającego: `.dane-robocze/czesc-7/caddy-limit/caddy` (v2.11.4 +
`github.com/mholt/caddy-ratelimit`, moduł `http.handlers.rate_limit` potwierdzony;
sha256 `b43a9303…`). Recepta `produkcja/usluga/brama/zbuduj_caddy_limit.sh`, wpis
do rejestru `produkcja/usluga/brama/rejestr-caddy-limit.yaml`. **Nie instalowałem
do `/danaco/programy`** — katalog jest własnością root, a `sudo` jest zakazane;
instalacja i wpis do `/context/rejestr` w pakiecie przełączenia. Konfiguracja bramy
zweryfikowana `caddy adapt` (limit, ciasteczko żetonu, proxy do 8774).

## Wytworzone dane robocze (`.dane-robocze/czesc-7/`, poza gitem kodu)
- `caddy-limit/caddy` + `budowa.log` — zbudowane binarium i log budowy;
- `produkcja-stara.db` — kopia z ręcznie wprowadzoną różnicą, do prób podglądu;
- `bin/xcaddy` — narzędzie budowy (jednorazowe).

## Zmiany wymagane u innych
1. **Część 8 (`.gitignore`).** Dodać negacje, aby śledzić pliki klienta podglądu
   mimo reguły `produkcja/podglad/`: `!produkcja/podglad/index.html`,
   `!produkcja/podglad/podglad.js`, `!produkcja/podglad/styl.css`. Dodałem je
   `git add -f`; bez negacji przyszłe `git add -A` ich nie obejmie.
2. **Część 4 (`kod/scalanie/zloz_baze.sh:53`).** Przestać budować statyczny podgląd
   do `produkcja/podglad` — podgląd jest teraz na żywo, a `produkcja/podglad` trzyma
   pliki klienta. Wywołanie `zbuduj_podglad.py --wyjscie produkcja/podglad` robi
   `rmtree` i skasowałoby pliki klienta. Usunąć ten krok albo skierować gdzie indziej.
   (`kod/podglad/zbuduj_podglad.py` zostawiłem — używa go jeszcze `zloz_baze.sh`.)
3. **Część 6 (`api_szukaj.py`).** Wpiąć `ochrona.sprawdz` (na wejściu) i
   `ochrona.odnotuj_karte` (po wydaniu karty) importem warunkowym (K4); przekazywać
   `X-Danaco-Uzytkownik` i identyfikatory publiczne. Moduł ochrony gotowy i przetestowany.
4. **Część 1 (bramka).** Wywołać `kod/aktualizacja/systemd/sprawdz_jednostki.roznice()`
   w bramce wydania — porównanie jednostek repo z `/etc` (pkt 61).
5. **Część 2 (`kod/ustawienia.py`).** Jednostka `danaco-instytucje-podglad` ma dziś
   ścieżki `robocze/baza` i `produkcja/biezaca` w `Environment=`; docelowo z
   `ROBOCZE`/`PRODUKCJA`. Do uzgodnienia po powstaniu układu wydań.

## Kroki dla agenta scalającego
- Scalić gałąź; zachować pliki klienta podglądu jako śledzone (patrz zmiana 1).
- Nie odtwarzać statycznego zrzutu podglądu (zmiana 2).
- Pozostawić `produkcja/biezaca/instytucje.db` poza scaleniem (kopia do prób, `.gitignore`).

## Kroki wymagające decyzji Operatora
- Wykonać `kod/aktualizacja/systemd/PAKIET-PRZELACZENIA.md`: budowa i wdrożenie
  Caddy z limitem do `/danaco/programy` + wpis do `/context/rejestr`; chroniony plik
  poświadczeń (hasło bez zmian, żeton); wdrożenie jednostek i drop-inów +
  `StateDirectory`; usunięcie pozostałości `*.przed-procesami` (64) i zbłąkanego
  Caddy na 8899 (64); `chmod g-w produkcja/biezaca` (63); restart usług.
- Zaakceptować progi ochrony (budżet 300/2 000, limity 8/s, 600/h, 5 000/dobę) albo
  podać własne (`DANACO_OCHRONA_*`).
