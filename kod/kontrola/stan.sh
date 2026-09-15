#!/bin/bash
# Stan dziewięciu sekcji weryfikacji — jedna linia na sekcję, bez hałasu o brakujących plikach.
# Narzędzia leżą w repozytorium, dane poza nim — stąd skok do katalogu sekcji.
SEKCJE=${SEKCJE:-/danaco/projekty/danaco-lex-instytucje/robocza/etapy}
cd "$SEKCJE" || exit 1
ile() { [ -f "$1" ] && wc -l < "$1" || echo 0; }
printf "%-4s %7s %7s %6s %7s %7s  %s\n" sekcja popr uzup nowe osoby watp raport
for d in S1 S2 S3 S4 S5 S6 S7 S8 S9; do
  printf "%-4s %7s %7s %6s %7s %7s  %s\n" "$d" \
    "$(ile $d/poprawki.jsonl)" "$(ile $d/uzupelnienia.jsonl)" "$(ile $d/nowe.jsonl)" \
    "$(ile $d/osoby.jsonl)" "$(ile $d/watpliwe.jsonl)" \
    "$([ -f $d/RAPORT.md ] && echo gotowy || echo –)"
done
echo "adwokaci (karty): $(ile ../zrodla/2026-09-14-uzupelnienia/adwokaci.jsonl) z 23928"
