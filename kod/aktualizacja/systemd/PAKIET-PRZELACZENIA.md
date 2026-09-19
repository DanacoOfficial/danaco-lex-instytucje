---
name: PAKIET-PRZELACZENIA
description: Kroki przełączenia produkcji dla części 7 (bezpieczeństwo, usługi, brama, podgląd) — wykonuje Operator ręcznie
product: Danaco LEX — instytucje
version: 1.0.0
date: 19.09.2026
mark: do wykonania ręcznie przez Operatora — nie uruchamia orkiestracja
---

# Pakiet przełączenia — część 7

Orkiestracja **nic nie zmienia** w `/etc`, w działających usługach ani w
`produkcja/`. Poniższe kroki wykonuje Operator po decyzji o wdrożeniu. Każdy krok
ma drogę odwrotu. Sprawdzenie rozjazdu jednostek: `python3 sprawdz_jednostki.py`
w tym katalogu.

## 1. Caddy z modułem limitu żądań (pkt 58)

Zbudowany obok działającego, bez podmiany. Bieg orkiestracji zbudował go już do
`.dane-robocze/czesc-7/caddy-limit/caddy` i sprawdził moduł; poniżej budowa od zera.

```bash
cd /danaco/projekty/danaco-lex-instytucje
produkcja/usluga/brama/zbuduj_caddy_limit.sh          # → /danaco/programy/caddy-limit/caddy
/danaco/programy/caddy-limit/caddy list-modules | grep http.handlers.rate_limit
```

Wpis do rejestru narzędzi — dopisz zawartość `produkcja/usluga/brama/rejestr-caddy-limit.yaml`
do sekcji `narzedzia` w `/context/rejestr/uzupelnienia.yaml` (dopiero po wdrożeniu binarium).

Odwrót: usuń `/danaco/programy/caddy-limit/` i wpis z rejestru.

## 2. Chroniony plik poświadczeń podglądu (pkt 62)

Hasło **bez zmian** — przenieś obecną wartość z dotychczasowej jawnej konfiguracji bramy.

```bash
sudo install -m 600 -o caddy -g caddy \
  produkcja/usluga/brama/podglad-instytucje.env.wzor /etc/danaco/podglad-instytucje.env
sudo "$EDITOR" /etc/danaco/podglad-instytucje.env    # wpisz PODGLAD_HASLO (bez zmian),
                                                     # PODGLAD_ZETON i DANACO_PODGLAD_ZETON (równe, losowe)
```

Odwrót: przywróć poprzednią konfigurację bramy z sekretami (kopia sprzed zmiany).

## 3. Konfiguracja bramy (pkt 49, 58, 62)

```bash
sudo cp produkcja/usluga/brama/test-danaco-lex.caddy /etc/caddy/witryny/
# Usługa Caddy musi mieć EnvironmentFile=/etc/danaco/podglad-instytucje.env i używać
# binarium /danaco/programy/caddy-limit/caddy (moduł rate_limit).
/danaco/programy/caddy-limit/caddy validate --config /etc/caddy/Caddyfile
```

Odwrót: `mv test-danaco-lex.caddy{,.wylaczony}` i przeładowanie bramy.

## 4. Jednostki systemd (pkt 57, 59, 60, 61)

```bash
S=/danaco/projekty/danaco-lex-instytucje/kod/aktualizacja/systemd
sudo cp "$S/danaco-instytucje-api.service" /etc/systemd/system/
sudo mkdir -p /etc/systemd/system/danaco-instytucje-api.service.d
sudo cp "$S/danaco-instytucje-api.service.d/pamiec.conf" /etc/systemd/system/danaco-instytucje-api.service.d/
sudo cp "$S/danaco-instytucje-szukaj.service.wzor" /etc/systemd/system/danaco-instytucje-szukaj.service
sudo mkdir -p /etc/systemd/system/danaco-instytucje-szukaj.service.d
sudo cp "$S/danaco-instytucje-szukaj.service.d/pamiec.conf" /etc/systemd/system/danaco-instytucje-szukaj.service.d/
sudo cp "$S/danaco-instytucje-podglad.service.wzor" /etc/systemd/system/danaco-instytucje-podglad.service
sudo systemctl daemon-reload
```

`StateDirectory=danaco-instytucje` tworzy `/var/lib/danaco-instytucje` (stan ochrony)
automatycznie przy starcie usług; nie trzeba go zakładać ręcznie.

Sprawdzenie po wdrożeniu: `python3 sprawdz_jednostki.py` — ma nie pokazać różnic.

## 5. Pozostałość jednostki (pkt 61)

```bash
sudo rm -f /etc/systemd/system/danaco-instytucje-szukaj.service.przed-procesami
sudo systemctl daemon-reload
```

## 6. Zbłąkany proces Caddy z poprzedniej sesji (pkt 64)

Osobny proces `caddy` z dawnej sesji nasłuchuje na `*:8899` (podgląd za hasłem),
poza jednostką systemd — nie jest zarządzany i trzyma port. Zidentyfikuj i zatrzymaj:

```bash
ss -ltnp 'sport = :8899'                 # potwierdź, że to caddy spoza systemd
pid=$(ss -ltnHp 'sport = :8899' | grep -oP 'pid=\K[0-9]+' | head -1)
[ -n "$pid" ] && sudo kill "$pid"        # nie jest to usługa systemd — bezpiecznie
```

Uwaga: to nie jednostka systemd, więc `systemctl` go nie zna. Po zatrzymaniu ruch
na test.danaco-lex.pl prowadzi wyłącznie brama z kroku 3.

## 7. Prawo zapisu do bazy serwowanej (pkt 63)

Grupa `danaco-user` (a w niej konto usługowe `danaco-serwis`) ma dziś prawo zapisu
do `produkcja/biezaca/`. Usługi i tak otwierają bazę tylko do odczytu, ale prawo
zapisu grupie jest zbędne i niebezpieczne — odbierz je:

```bash
chmod g-w /danaco/projekty/danaco-lex-instytucje/produkcja/biezaca
# podmianę bazy robi właściciel (danaco-root) przez przedsionek, nie grupa
```

Odwrót: `chmod g+w …/produkcja/biezaca`.

## 8. Restart usług i sprawdzenie

```bash
sudo systemctl restart danaco-instytucje-api danaco-instytucje-szukaj danaco-instytucje-podglad
systemctl is-active danaco-instytucje-api danaco-instytucje-szukaj danaco-instytucje-podglad
TOK=$(sudo grep -oP '^DANACO_INSTYTUCJE_TOKEN=\K.*' /etc/danaco/instytucje-api.env)
curl -s -H "X-Danaco-Instytucje-Token: $TOK" http://127.0.0.1:8772/zdrowie | grep 429   # licznik 429 obecny
curl -s http://127.0.0.1:8774/api/zdrowie                                                # podgląd żyje
```

## Uwaga o katalogu bazy podglądu

Jednostka `danaco-instytucje-podglad` wskazuje `robocze/baza/instytucje.db` (układ
wydań, część 2). Dopóki `robocze/` nie istnieje, ustaw w niej tymczasowo
`DANACO_PODGLAD_DB=/danaco/projekty/danaco-lex-instytucje/produkcja/biezaca/instytucje.db`.
