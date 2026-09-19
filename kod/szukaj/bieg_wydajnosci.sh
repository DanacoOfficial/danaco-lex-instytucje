#!/bin/bash
# Zmierzony bieg wydajności zapisywany do warstwy roboczej.
#
# Liczby „88 żądań/s, p95 388 ms" siedziały w komentarzu kodu, a nowsze pomiary
# nigdzie — dryf wydajności był przez to niewykrywalny. Ten bieg zapisuje wynik
# do katalogu roboczego (ROBOCZE), więc następny pomiar da się porównać
# z poprzednim. Katalog wytwor/ zniknął (Operator 19.09.2026), a ścieżkę
# roboczą bierzemy z kod/ustawienia.py (część 2); dopóki go nie ma — robocze/.
#
#   kod/szukaj/bieg_wydajnosci.sh [adres-usługi]
set -uo pipefail
export PATH="/danaco/programy/narzedzia:$PATH"
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1
USLUGA="${1:-http://127.0.0.1:8773}"
ROBOCZE="$(python3 -c 'from kod import ustawienia; print(ustawienia.ROBOCZE)' 2>/dev/null)"
ROBOCZE="${ROBOCZE:-robocze}"
RAPORT="$ROBOCZE/szukaj/WYDAJNOSC.md"
mkdir -p "$(dirname "$RAPORT")"

python3 -m kod.szukaj.bieg_wydajnosci "$USLUGA" "$RAPORT"
