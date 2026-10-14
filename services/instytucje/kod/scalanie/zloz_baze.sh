#!/bin/bash
# Złożenie bazy wydania — jeden tor potoku (pkt 90). Baza powstaje WYŁĄCZNIE ze
# źródła prawdy (`dane/zrodlo-prawdy`), nie z produkcji ani z drzewa wi.lex.pl:
# 8772 i 8773 czytają dane z tych samych wierszy źródła (WYMAGANIA 2.1–2.2).
#
# Warstwa robocza to `kandydat/` (dawny `wytwor/` usunięty — pkt 104). Ścieżki
# bierzemy z położeń potoku, nie wpisujemy ich tu (K4). Bez zaszytej daty (pkt 26)
# i bez heredoców (pkt 25). Korekty i kontrole rozjazdu drzewo/produkcja nie są
# tu potrzebne — ich wynik jest już w źródle prawdy; wydanie sprawdza bramka (pkt 91).
set -euo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN"

KATALOG_KANDYDATA="$(python3 -m kod.scalanie.polozenia kandydat)"
ZRODLO_PRAWDY="${1:-$(python3 -m kod.scalanie.polozenia zrodlo_prawdy)}"
REWIZJA="${2:-}"
BAZA="$KATALOG_KANDYDATA/baza/instytucje.db"

mkdir -p "$KATALOG_KANDYDATA/baza"

# Budowa bazy ze źródła prawdy (jeden plik DDL: kod/usluga/schemat.sql) obok
# bazy roboczej i podmiana jednym `mv`: podgląd na żywo (pkt 49) czyta `$BAZA` przy
# każdym żądaniu, więc nie może zobaczyć bazy w połowie budowy. Statycznego zrzutu
# podglądu już nie składamy — podgląd jest usługą (8774), nie plikami.
python3 -m kod.zrodlo.buduj --korzen "$ZRODLO_PRAWDY" \
        --baza "$BAZA.budowa" --rewizja "$REWIZJA"
mv -f "$BAZA.budowa" "$BAZA"
echo "baza robocza: $BAZA"
