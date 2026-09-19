#!/bin/bash
# Złożenie bazy instytucji: warstwa katalogowa, scalenie z warstwą zastaną,
# indeks, wykazy TSV, podgląd do klikania i kontrole.
#
# Warstwa robocza to `robocze/` (dawny `wytwor/` usunięty — pkt 104). Ścieżkę
# bierzemy z położeń potoku, nie wpisujemy jej tu (K4). Logika kroków po
# korektach mieszka w `po_korektach.py`, nie w heredocach (pkt 25). Katalog
# kierownictwa wybiera się po nazwie, bez zaszytej daty (pkt 26).
set -euo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN"

ROBOCZE="$(python3 kod/scalanie/polozenia.py robocze)"
ZRODLA="${1:?katalog źródeł, np. robocza/zrodla/2026-09-16-lex-drzewo}"
ZASTANA="${2:-produkcja/biezaca/instytucje.db}"
KIEROWNICTWO="${3:-$(python3 kod/scalanie/polozenia.py najnowsze_kierownictwo)}"
DZIEN="$(basename "$ZRODLA" | cut -d- -f1-3)"

mkdir -p "$ROBOCZE/szukaj" "$ROBOCZE/scalona"

python3 kod/szukaj/zbuduj_indeks.py --zrodla "$ZRODLA" \
        --baza "$ROBOCZE/szukaj/instytucje-szukaj.db" --tsv "$ROBOCZE/szukaj/wykazy"
python3 kod/kontrola/sprawdz_katalog.py --baza "$ROBOCZE/szukaj/instytucje-szukaj.db" \
        --zrodla "$ZRODLA" --raport "$ROBOCZE/szukaj/KONTROLA-INDEKSU.md"
python3 kod/kontrola/porownaj_z_katalogiem.py --katalog "$ROBOCZE/szukaj/instytucje-szukaj.db" \
        --zastana "$ZASTANA" --raport "$ROBOCZE/szukaj/KONTROLA-POKRYCIA.md" \
        --wykaz "$ROBOCZE/szukaj/bez-odpowiednika.jsonl"

python3 kod/scalanie/scal_bazy.py --katalogowa "$ROBOCZE/szukaj/instytucje-szukaj.db" \
        --zastana "$ZASTANA" --baza "$ROBOCZE/scalona/instytucje.db" \
        --kierownictwo "$KIEROWNICTWO" --zrodla "$ZRODLA"
python3 kod/kontrola/sprawdz_scalenie.py --scalona "$ROBOCZE/scalona/instytucje.db" \
        --zastana "$ZASTANA" --katalogowa "$ROBOCZE/szukaj/instytucje-szukaj.db" \
        --raport "$ROBOCZE/scalona/KONTROLA-SCALENIA.md"

# Korekty. Do 18.09.2026 żaden skrypt ich nie wołał: łańcuch modułów stał obok
# potoku, a odtworzenie bazy ze źródeł dawało wytwór bez dróg odwoławczych, bez
# właściwości i bez słownika asystenta. Bieg jest powtarzalny, więc wchodzi tu
# bezwarunkowo.
python3 kod/korekty/nanies.py --baza "$ROBOCZE/scalona/instytucje.db" \
        --dziennik "$ROBOCZE/scalona/KOREKTY.jsonl"

# Indeks, przedrostki i statystyki planisty po korektach (część z nich zmienia
# nazwy i rodzaje, więc indeks sprzed nich opisywałby zasób, którego już nie ma).
python3 kod/scalanie/po_korektach.py "$ROBOCZE/scalona/instytucje.db"

python3 kod/podglad/zbuduj_podglad.py --baza "$ROBOCZE/scalona/instytucje.db" \
        --wyjscie "$ROBOCZE/podglad" --pobrano "$DZIEN"
