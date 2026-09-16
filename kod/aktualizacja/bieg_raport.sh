#!/bin/bash
# Kwartalny raport o powstaniu i zniknięciu jednostek.
#
# Bieg wyłącznie czyta i opisuje: zestawia wykaz wydawcy z kartami w bazie
# i wypisuje, co u wydawcy przybyło, a czego już nie ma. Do bazy nie pisze
# ani jednego wiersza — zakładanie i wykreślanie kart należy do człowieka.
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

DZIEN="$(date -u +%Y-%m-%d)"
ZRODLA="${1:-robocza/zrodla/$DZIEN-lex-drzewo}"
mkdir -p wytwor/raporty

if [ ! -d "$ZRODLA" ]; then
  echo "brak pobrania $ZRODLA — uruchom najpierw bieg kwartalny albo wskaż katalog źródeł" >&2
  exit 1
fi

python3 kod/aktualizacja/raport_zmian.py \
  --baza produkcja/biezaca/instytucje.db \
  --zrodla "$ZRODLA" \
  --raport "wytwor/raporty/RAPORT-ZMIAN-$DZIEN.md" \
  --wykaz "wytwor/raporty/zmiany-wykazu-$DZIEN.jsonl"
