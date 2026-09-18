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

# Korekty. Do 18.09.2026 żaden skrypt ich nie wołał: łańcuch 32 modułów stał
# obok potoku, a odtworzenie bazy ze źródeł dawało wytwór bez dróg
# odwoławczych, bez właściwości i bez słownika asystenta. Bieg jest
# powtarzalny, więc wchodzi tu bezwarunkowo.
python3 kod/korekty/nanies.py --baza wytwor/scalona/instytucje.db \
        --dziennik wytwor/scalona/KOREKTY.jsonl

# Indeks po korektach: część z nich zmienia nazwy i rodzaje, więc indeks
# zbudowany przed nimi opisywałby zasób, którego już nie ma.
python3 - wytwor/scalona/instytucje.db <<'KONIEC'
import sqlite3, sys
sys.path.insert(0, "kod/zasilanie")
sys.path.insert(0, "kod/szukaj")
sys.path.insert(0, "kod/scalanie")
from wspolne import zaindeksuj
import scal_bazy
baza = sqlite3.connect(sys.argv[1])
print("wpisów indeksu po korektach:", zaindeksuj(baza))
baza.execute("INSERT OR REPLACE INTO metryka VALUES ('indeks_wersja', ?)",
             (scal_bazy.wersja_regul(),))
baza.commit()
baza.close()
KONIEC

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
