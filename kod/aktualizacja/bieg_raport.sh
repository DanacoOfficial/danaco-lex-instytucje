#!/bin/bash
# Kwartalny raport o powstaniu i zniknięciu jednostek.
#
# Bieg wyłącznie czyta i opisuje: zestawia wykaz jednostek ze źródła otwartego
# z kartami w bazie i wypisuje, co przybyło, a czego już nie ma. Do bazy nie pisze
# ani jednego wiersza — zakładanie i wykreślanie kart należy do człowieka.
#
# Wynik trafia do warstwy roboczej (ROBOCZE), następcy katalogu `wytwor/`
# (Operator 19.09.2026, plan pkt 104). Położenie pochodzi z `kod/ustawienia.py`
# (część 2) przez `polozenia.robocze()` — nie z samej zmiennej środowiskowej
# (zarzut Z16); zmienna DANACO_INSTYTUCJE_ROBOCZE nadal ma pierwszeństwo, bo tak
# działa `polozenia.robocze()`.
#
# UWAGA (zarzut Z16): domyślnym źródłem wykazu jednostek jest drzewo `lex-drzewo`
# pobrane z serwisu wi.lex.pl (komercyjnego, porzuconego — plan lista C, pamięć
# „usuwac-artefakty-starej-koncepcji"). Docelowo wykaz jednostek do porównania
# pochodzi z Katalogu Podmiotów Publicznych; do czasu przełączenia wskaż katalog
# źródeł jako pierwszy argument. Przełączenie i usunięcie ścieżki lex-drzewo
# opisano w raporcie CZESC-3.md, „Kroki dla agenta scalającego".
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

DZIEN="$(date -u +%Y-%m-%d)"
ZRODLA="${1:-robocza/zrodla/$DZIEN-lex-drzewo}"
# ROBOCZE z kod/ustawienia.py (K4), nie wprost ze zmiennej — jedno źródło ścieżek.
ROBOCZE="$(python3 -c 'import sys; sys.path.insert(0, "kod/zrodla_otwarte"); import polozenia; print(polozenia.robocze())')"
RAPORTY="$ROBOCZE/raporty"
mkdir -p "$RAPORTY"

if [ ! -d "$ZRODLA" ]; then
  echo "brak pobrania $ZRODLA — uruchom najpierw bieg kwartalny albo wskaż katalog źródeł" >&2
  exit 1
fi

python3 kod/aktualizacja/raport_zmian.py \
  --baza produkcja/biezaca/instytucje.db \
  --zrodla "$ZRODLA" \
  --raport "$RAPORTY/RAPORT-ZMIAN-$DZIEN.md" \
  --wykaz "$RAPORTY/zmiany-wykazu-$DZIEN.jsonl"
