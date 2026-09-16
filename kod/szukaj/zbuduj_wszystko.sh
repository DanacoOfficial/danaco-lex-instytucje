#!/bin/bash
# Złożenie repozytorium katalogowego: indeks, wykazy TSV, podgląd, kontrola pokrycia.
set -euo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ZRODLA="${1:?katalog źródeł, np. robocza/zrodla/2026-09-16-lex-drzewo}"
DZIEN="$(basename "$ZRODLA" | cut -d- -f1-3)"

cd "$KORZEN"
mkdir -p wytwor/szukaj
python3 kod/szukaj/zbuduj_indeks.py --zrodla "$ZRODLA" \
        --baza wytwor/szukaj/instytucje-szukaj.db --tsv wytwor/szukaj/wykazy
python3 kod/skladanie/zbuduj_podglad_katalogu.py --baza wytwor/szukaj/instytucje-szukaj.db \
        --wyjscie wytwor/podglad-katalog --pobrano "$DZIEN"
python3 kod/kontrola/porownaj_z_katalogiem.py --katalog wytwor/szukaj/instytucje-szukaj.db \
        --zastana produkcja/biezaca/instytucje.db \
        --raport wytwor/szukaj/KONTROLA-POKRYCIA.md \
        --wykaz wytwor/szukaj/bez-odpowiednika.jsonl
python3 kod/kontrola/sprawdz_katalog.py --baza wytwor/szukaj/instytucje-szukaj.db \
        --zrodla "$ZRODLA" --raport wytwor/szukaj/KONTROLA-INDEKSU.md
