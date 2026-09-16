#!/bin/bash
# Podgląd przedsionka na test.danaco-lex.pl — włączany wyłącznie na polecenie Operatora.
#
# Poza pracami witryna jest wyłączona: plik witryny nosi rozszerzenie `.caddy.wylaczony`,
# którego brama nie wciąga, więc nazwa hosta nie ma certyfikatu i nie odpowiada.
#
#   podglad_przedsionka.sh wlacz    złóż podgląd z kandydata i otwórz witrynę
#   podglad_przedsionka.sh wylacz   zamknij witrynę
#   podglad_przedsionka.sh stan     powiedz, czy otwarta i z czego złożona
set -uo pipefail
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1

WITRYNA=/etc/caddy/witryny/test-danaco-lex.caddy
WYLACZONA="$WITRYNA.wylaczony"
KANDYDAT=produkcja/przedsionek/instytucje.db
PODGLAD=produkcja/podglad

zloz_podglad() {
  if [ ! -f "$KANDYDAT" ]; then
    echo "brak kandydata w przedsionku ($KANDYDAT) — nie ma czego pokazywać" >&2
    return 1
  fi
  echo "składanie podglądu z kandydata przedsionka"
  python3 kod/podglad/zbuduj_podglad.py --baza "$KANDYDAT" --wyjscie "$PODGLAD" \
    --pobrano "$(date -u +%Y-%m-%d)" || return 1
  # Znacznik, żeby z przeglądarki było widać, że to materiał przed przyjęciem.
  python3 - "$KANDYDAT" "$PODGLAD" <<'PY'
import json, sqlite3, sys
from datetime import datetime, timezone
kandydat, podglad = sys.argv[1], sys.argv[2]
baza = sqlite3.connect("file:%s?mode=ro" % kandydat, uri=True)
metryka = {
    "warstwa": "przedsionek — materiał przed wejściem na produkcję",
    "zlozony": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "kart": baza.execute("SELECT COUNT(*) FROM karty").fetchone()[0],
    "wersja_danych": baza.execute("PRAGMA user_version").fetchone()[0],
}
baza.close()
with open("%s/PRZEDSIONEK.json" % podglad, "w", encoding="utf-8") as plik:
    json.dump(metryka, plik, ensure_ascii=False, indent=1)
print(json.dumps(metryka, ensure_ascii=False))
PY
}

case "${1:-stan}" in
wlacz)
  zloz_podglad || exit 1
  [ -f "$WYLACZONA" ] && mv "$WYLACZONA" "$WITRYNA"
  /danaco/programy/caddy/caddy reload --config /etc/caddy/Caddyfile --force >/dev/null 2>&1 \
    || { echo "brama odmówiła przeładowania — witryna niezmieniona" >&2; exit 1; }
  echo "podgląd otwarty: https://test.danaco-lex.pl"
  ;;
wylacz)
  [ -f "$WITRYNA" ] && mv "$WITRYNA" "$WYLACZONA"
  /danaco/programy/caddy/caddy reload --config /etc/caddy/Caddyfile --force >/dev/null 2>&1
  echo "podgląd zamknięty — nazwa hosta nie odpowiada"
  ;;
stan)
  if [ -f "$WITRYNA" ]; then echo "witryna: otwarta"; else echo "witryna: zamknięta"; fi
  if [ -f "$PODGLAD/PRZEDSIONEK.json" ]; then
    echo -n "podgląd: "; cat "$PODGLAD/PRZEDSIONEK.json"
  else
    echo "podgląd: nie złożony"
  fi
  ;;
*)
  echo "użycie: $0 {wlacz|wylacz|stan}" >&2
  exit 2
  ;;
esac
