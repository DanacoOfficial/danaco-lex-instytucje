#!/usr/bin/env bash
# Wydzialy sadow z Archiwum Internetu - krok biegu miesiecznego.
# Odswieza tylko wpisy starsze niz 25 dni; nowsze pomija (pobieranie jest wznawialne).
# Cofniecie: usunac ten plik i wpis "wydzialy" w aktualizuj_instytucje.py (kopia .bak-szturm-20260905).
set -u
KAT=/srv/danaco/danaco-instytucje
echo "=== $(date -u +%FT%TZ) start"
find "$KAT/dane/wydzialy_archiwum" -name '*.json' -mtime +25 -delete 2>/dev/null
"$KAT/venv/bin/python" "$KAT/wydzialy_z_archiwum.py" pobierz || exit 1
"$KAT/venv/bin/python" "$KAT/wydzialy_z_archiwum.py" zapisz || exit 1
echo "=== $(date -u +%FT%TZ) koniec"
