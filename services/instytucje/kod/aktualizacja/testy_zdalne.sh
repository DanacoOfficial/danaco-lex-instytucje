#!/bin/bash
# Testy jednostkowe bramki uruchamiane na maszynie z narzędziami (danaco-nexus).
#
# Na danaco-server nie ma pytest ani uv — programy narzędziowe stoją wyłącznie na
# danaco-nexus (zasada serwera po przeprowadzce katalogów, 10.2026). Bramka woła
# ten skrypt, gdy nie znajdzie u siebie ani gotowego pytest, ani uv:
#
#   testy_zdalne.sh <host> [katalogi i przełączniki pytest...]
#
# Skrypt przenosi na host wyłącznie pliki śledzone przez git (stan roboczy, ok.
# 4 MB — bez danych, baz i warstwy roboczej), zakłada tam z nich jednorazowe
# repozytorium (testy pytają `git ls-files`), uruchamia
# `uv run --frozen --group test pytest` z położeniami projektu przestawionymi do
# piaskownicy i sprząta katalog. Ścieżki bezwzględne pod katalogiem projektu
# przelicza na względne. Kod wyjścia i wyjście — wprost z pytest; 3 oznacza
# awarię przenosin (ssh, rsync), nie wynik testów.
set -uo pipefail
HOST="${1:?podaj host z narzędziami, np. danaco-nexus}"
shift
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 3

ARGUMENTY=()
for a in "$@"; do
  case "$a" in
    "$KORZEN"/*) ARGUMENTY+=("${a#"$KORZEN"/}") ;;
    "$KORZEN")   ARGUMENTY+=(".") ;;
    *)           ARGUMENTY+=("$a") ;;
  esac
done

SSH=(ssh -o BatchMode=yes -o ConnectTimeout=20 "$HOST")
# shellcheck disable=SC2016  # ${TMPDIR} rozwija powłoka hosta, nie ta
ZD="$("${SSH[@]}" 'mktemp -d "${TMPDIR:-/tmp}/bramka-instytucje.XXXXXX"')" \
  || { echo "testy zdalne: brak połączenia z $HOST" >&2; exit 3; }
sprzatnij() { "${SSH[@]}" "rm -rf -- '$ZD'" >/dev/null 2>&1 || true; }
trap sprzatnij EXIT

git ls-files -z | rsync -a --from0 --files-from=- ./ "$HOST:$ZD/" \
  || { echo "testy zdalne: przenosiny plików na $HOST nieudane" >&2; exit 3; }

printf -v ARGS ' %q' "${ARGUMENTY[@]}"
"${SSH[@]}" "cd '$ZD' && git init -q && git add -A \
  && git -c user.name=bramka -c user.email=bramka@localhost commit -qm migawka >/dev/null \
  && mkdir -p .piaskownica/odrzucone \
  && for n in dane pobrania katalog_kandydata wydania przedsionek produkcja dzienniki; do \
       export DANACO_INSTYTUCJE_\$(echo \$n | tr a-z A-Z)=\"\$PWD/.piaskownica/\$n\"; done \
  && export DANACO_INSTYTUCJE_ODRZUCONE=\"\$PWD/.piaskownica/odrzucone/odrzucone.jsonl\" \
  && unset DANACO_INSTYTUCJE_USLUGA \
  && uv run --frozen --group test pytest -p no:cacheprovider$ARGS"
