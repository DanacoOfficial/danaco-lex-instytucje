#!/bin/bash
# Podgląd Operatora na test.danaco-lex.pl — model na żywo (pkt 49).
#
# Podgląd nie jest już statycznym zrzutem: usługa danaco-instytucje-podglad
# (kod/podglad/serwer_podglad.py, 127.0.0.1:8774) czyta roboczą bazę bezpośrednio
# i wydaje kartę po karcie. Ten skrypt tylko otwiera/zamyka bramę i mówi o stanie
# — nie składa żadnego zrzutu. Uruchamia go Operator (dotyka bramy i /etc);
# orkiestracja go nie odpala. Wdrożenie usługi, bramy i pliku poświadczeń:
# kod/aktualizacja/systemd/PAKIET-PRZELACZENIA.md.
#
#   podglad_przedsionka.sh wlacz    otwórz witrynę (włącz konfigurację bramy)
#   podglad_przedsionka.sh wylacz   zamknij witrynę
#   podglad_przedsionka.sh stan     powiedz, czy otwarta i co pokazuje
set -uo pipefail

WITRYNA=/etc/caddy/witryny/test-danaco-lex.caddy
WYLACZONA="$WITRYNA.wylaczony"
CADDY=/danaco/programy/caddy-limit/caddy
CADDYFILE=/etc/caddy/Caddyfile
USLUGA=danaco-instytucje-podglad
PORT_PODGLADU=8774

przeladuj_brame() {
	if [ ! -x "$CADDY" ]; then
		echo "brak Caddy z modułem limitu ($CADDY) — zbuduj: produkcja/usluga/brama/zbuduj_caddy_limit.sh" >&2
		return 1
	fi
	"$CADDY" reload --config "$CADDYFILE" --force >/dev/null 2>&1 ||
		{ echo "brama odmówiła przeładowania — witryna niezmieniona" >&2; return 1; }
}

case "${1:-stan}" in
wlacz)
	if ! systemctl is-active --quiet "$USLUGA"; then
		echo "usługa $USLUGA nie działa — uruchom ją najpierw (patrz PAKIET-PRZELACZENIA.md)" >&2
		exit 1
	fi
	[ -f "$WYLACZONA" ] && mv "$WYLACZONA" "$WITRYNA"
	przeladuj_brame || exit 1
	echo "podgląd otwarty na żywo: https://test.danaco-lex.pl"
	;;
wylacz)
	[ -f "$WITRYNA" ] && mv "$WITRYNA" "$WYLACZONA"
	przeladuj_brame
	echo "podgląd zamknięty — nazwa hosta nie odpowiada"
	;;
stan)
	if [ -f "$WITRYNA" ]; then echo "witryna: otwarta"; else echo "witryna: zamknięta"; fi
	if systemctl is-active --quiet "$USLUGA"; then
		echo "usługa podglądu: działa"
		curl -s "http://127.0.0.1:$PORT_PODGLADU/api/zdrowie" 2>/dev/null &&
			echo || echo "usługa nie odpowiada na 127.0.0.1:$PORT_PODGLADU"
	else
		echo "usługa podglądu: zatrzymana"
	fi
	;;
*)
	echo "użycie: $0 {wlacz|wylacz|stan}" >&2
	exit 2
	;;
esac
