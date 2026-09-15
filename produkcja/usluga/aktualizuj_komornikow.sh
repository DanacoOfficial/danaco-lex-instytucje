#!/bin/bash
# Miesieczna aktualizacja wykazu komornikow sadowych — Repozytorium Instytucji.
# Uruchamiac z timera systemd danaco-instytucje-aktualizacja (raz w miesiacu).
# Pobranie jest idempotentne: powtorzony bieg nie duplikuje rekordow,
# a kancelarie znikniete z rejestru sa wygaszane (aktywna=0), nie kasowane.
set -euo pipefail

BAZA=/srv/danaco/danaco-instytucje
LOG=/srv/danaco/konsolidacja-lex/instytucje/komornicy-pobieranie.log

echo "=== $(date -u +'%Y-%m-%d %H:%M:%S UTC') start aktualizacji komornikow" >> "$LOG"
python3 "$BAZA/pobierz_komornikow.py"       >> "$LOG" 2>&1
python3 "$BAZA/pobierz_izby_komornicze.py"  >> "$LOG" 2>&1
python3 "$BAZA/zaladuj_komornikow.py"       >> "$LOG" 2>&1
echo "=== $(date -u +'%Y-%m-%d %H:%M:%S UTC') koniec aktualizacji komornikow" >> "$LOG"
