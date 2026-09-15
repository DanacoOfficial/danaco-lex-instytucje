#!/bin/bash
# Miesieczne odswiezenie galezi "prokuratury" w Repozytorium Instytucji.
# Kolejnosc jest istotna: struktura z rozporzadzenia -> pobrania -> wyluskanie -> wpis.
# Kazdy krok jest wznawialny; nic nie jest kasowane (nieobecne w zrodle sie wygasza).
set -euo pipefail
K=/srv/danaco/danaco-instytucje
L=/srv/danaco/konsolidacja-lex/instytucje/prokuratury-pobieranie.log

cd "$K"
{
  echo "=== bieg $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  # 1. odswiez tekst jednolity rozporzadzenia z bazy prawa (TYLKO ODCZYT)
  sqlite3 -readonly "file:/srv/danaco/baza-lex/dane/lex.db?mode=ro" \
    "SELECT numer||' | '||coalesce(oznaczenie,'')||' | '||coalesce(tytul,'')||char(10)||tekst||char(10)||'====='
     FROM artykuly WHERE akt_skrot='DU/2026/351' ORDER BY pozycja;" \
    > pobrane/prokuratury/rozporzadzenie/DU-2026-351.txt
  python3 parser_rozporzadzenie_prok.py \
    pobrane/prokuratury/rozporzadzenie/DU-2026-351.txt \
    pobrane/prokuratury/struktura-rozporzadzenie.json

  # 2. pobranie ze zrodel (1 zadanie/s, wznawialne przez pliki stanu)
  rm -f pobrane/prokuratury/stan-pobierania.json      # dane teleadresowe zawsze na nowo
  python3 -u pobieracz_prokuratury.py
  python3 -u pobieracz_rejonowe.py
  python3 -u pobieracz_rejonowe2.py

  # 3. wyluskanie pol i wpis do bazy
  python3 -u wyluskiwacz_prokuratury.py
  python3 -u zaladuj_prokuratury.py
  echo "=== koniec $(date -u +%Y-%m-%dT%H:%M:%SZ)"
} >> "$L" 2>&1
