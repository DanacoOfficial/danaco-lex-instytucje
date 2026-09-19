#!/bin/bash
# Złożenie bazy wydania — jeden tor potoku (pkt 90). Baza powstaje WYŁĄCZNIE ze
# źródła prawdy (`dane/zrodlo-prawdy`), nie z produkcji ani z drzewa wi.lex.pl:
# 8772 i 8773 czytają dane z tych samych wierszy źródła (WYMAGANIA 2.1–2.2).
#
# Warstwa robocza to `robocze/` (dawny `wytwor/` usunięty — pkt 104). Ścieżki
# bierzemy z położeń potoku, nie wpisujemy ich tu (K4). Bez zaszytej daty (pkt 26)
# i bez heredoców (pkt 25). Korekty i kontrole rozjazdu drzewo/produkcja nie są
# tu potrzebne — ich wynik jest już w źródle prawdy; wydanie sprawdza bramka (pkt 91).
set -euo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN"

ROBOCZE="$(python3 kod/scalanie/polozenia.py robocze)"
ZRODLO_PRAWDY="${1:-$(python3 kod/scalanie/polozenia.py zrodlo_prawdy)}"
REWIZJA="${2:-}"
DZIEN="$(date -u +%Y-%m-%d)"

mkdir -p "$ROBOCZE/scalona"

# Budowa bazy ze źródła prawdy (jeden plik DDL: produkcja/usluga/schemat.sql).
python3 kod/zrodlo/buduj.py --korzen "$ZRODLO_PRAWDY" \
        --baza "$ROBOCZE/scalona/instytucje.db" --rewizja "$REWIZJA"

# Podgląd roboczy z tej samej bazy (pkt 49 — podgląd pokazuje stan roboczy).
python3 kod/podglad/zbuduj_podglad.py --baza "$ROBOCZE/scalona/instytucje.db" \
        --wyjscie "$ROBOCZE/podglad" --pobrano "$DZIEN"
