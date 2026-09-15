#!/usr/bin/env bash
# Miesieczne odswiezenie watku SADY w Repozytorium Instytucji.
# Idempotentne: silnik robi upsert po kluczu naturalnym, rekordow nie kasuje (wygasza).
set -euo pipefail
K=/srv/danaco/danaco-instytucje
P=$K/venv/bin/python
LOG=/srv/danaco/konsolidacja-lex/instytucje/sady-pobieranie.log
UA='DanacoInstytucje/1.0 (kontakt: dnaharnowicz@danaco-group.pl)'
echo "=== $(date -u '+%Y-%m-%d %H:%M:%S') odswiezenie sadow"

# 1) zbiory Ministerstwa Sprawiedliwosci — biezace adresy zasobow z API dane.gov.pl (dataset 985)
$P - <<'PY'
import requests,os,time,urllib.parse
UA={'User-Agent':'DanacoInstytucje/1.0 (kontakt: dnaharnowicz@danaco-group.pl)','Accept':'application/json'}
NAZWY={'Dane teleadresowe':'dane_teleadresowe_sadow','Struktura':'struktura_sadow_powszechnych',
       'Lista':'lista_sadow_powszechnych','Właściwość':'wlasciwosc_sadow_powszechnych'}
d='/srv/danaco/danaco-instytucje/pobrane/sady/'
r=requests.get('https://api.dane.gov.pl/1.4/datasets/985/resources',params={'per_page':50},headers=UA,timeout=60)
for it in r.json()['data']:
    a=it['attributes']; t=a['title']
    for klucz,plik in NAZWY.items():
        if t.startswith(klucz):
            url=a.get('file_url') or a.get('link')
            ext='.'+(a.get('format') or 'xlsx')
            open(d+plik+ext,'wb').write(requests.get(url,headers=UA,timeout=180).content)
            print('  pobrano',plik+ext,a.get('data_date'),url)
            time.sleep(1)
PY

# 2) parsowanie zbiorow MS i rozporzadzenia z wlasnej bazy prawa (tylko odczyt lex.db)
$P $K/parsuj_rejestry.py
$P $K/parsuj_rozporzadzenie.py

# 3) strony sadow (wydzialy) — wznawialne; usuwamy znaczniki, by pobrac na nowo
find $K/pobrane/sady/www -name _gotowe.json -delete 2>/dev/null || true
$P -u $K/pobierz_wydzialy.py >> "$LOG" 2>&1
$P $K/wyluskaj_wydzialy.py

# 4) zaladowanie do bazy
$P $K/zaladuj_sady.py
$P $K/zaladuj_wydzialy.py
echo "=== $(date -u '+%Y-%m-%d %H:%M:%S') koniec"
