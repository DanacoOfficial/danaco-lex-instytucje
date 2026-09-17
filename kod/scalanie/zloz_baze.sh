#!/bin/bash
# Złożenie bazy instytucji: warstwa katalogowa, scalenie z warstwą zastaną,
# indeks, wykazy TSV, podgląd do klikania i kontrole.
set -euo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ZRODLA="${1:?katalog źródeł, np. robocza/zrodla/2026-09-16-lex-drzewo}"
ZASTANA="${2:-produkcja/biezaca/instytucje.db}"
KIEROWNICTWO="${3:-robocza/zrodla/2026-09-16-kierownictwo}"
DZIEN="$(basename "$ZRODLA" | cut -d- -f1-3)"

cd "$KORZEN"
mkdir -p wytwor/szukaj wytwor/scalona

python3 kod/szukaj/zbuduj_indeks.py --zrodla "$ZRODLA" \
        --baza wytwor/szukaj/instytucje-szukaj.db --tsv wytwor/szukaj/wykazy
python3 kod/kontrola/sprawdz_katalog.py --baza wytwor/szukaj/instytucje-szukaj.db \
        --zrodla "$ZRODLA" --raport wytwor/szukaj/KONTROLA-INDEKSU.md
python3 kod/kontrola/porownaj_z_katalogiem.py --katalog wytwor/szukaj/instytucje-szukaj.db \
        --zastana "$ZASTANA" --raport wytwor/szukaj/KONTROLA-POKRYCIA.md \
        --wykaz wytwor/szukaj/bez-odpowiednika.jsonl

python3 kod/scalanie/scal_bazy.py --katalogowa wytwor/szukaj/instytucje-szukaj.db \
        --zastana "$ZASTANA" --baza wytwor/scalona/instytucje.db \
        --kierownictwo "$KIEROWNICTWO"
python3 kod/kontrola/sprawdz_scalenie.py --scalona wytwor/scalona/instytucje.db \
        --zastana "$ZASTANA" --katalogowa wytwor/szukaj/instytucje-szukaj.db \
        --raport wytwor/scalona/KONTROLA-SCALENIA.md
python3 kod/podglad/zbuduj_podglad.py --baza wytwor/scalona/instytucje.db \
        --wyjscie wytwor/podglad --pobrano "$DZIEN"

# Statystyki planisty. Bez nich SQLite dobiera plan po omacku na tabelach
# `WITHOUT ROWID` (`slowa`, `slowa_pelne`) i na złączeniach karty.
python3 - wytwor/scalona/instytucje.db <<'KONIEC'
import sqlite3, sys
baza = sqlite3.connect(sys.argv[1] if len(sys.argv) > 1 else "wytwor/scalona/instytucje.db")
baza.execute("ANALYZE")
baza.commit()
baza.close()
print("statystyki planisty przeliczone")
KONIEC
