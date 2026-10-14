# -*- coding: utf-8 -*-
"""Brama podglądu adaptuje się w strukturze /etc/caddy/Caddyfile (pkt 49, 58, 62).

Zarzut rundy 1: plik witryny miał własny blok opcji globalnych
(`{ order rate_limit … }`), a po imporcie do /etc/caddy/Caddyfile (który ma swój
blok globalny pierwszy) `caddy adapt` zwracał „server block without any key is
global configuration, and if used, it must be first". Ta próba odtwarza dokładnie
tę strukturę: blok globalny + serwer zdrowia + `import` pliku witryny z repozytorium,
i sprawdza, że `caddy adapt` przechodzi oraz że w wyniku są: rate_limit, X-Robots-Tag,
ciasteczko dobowe (Max-Age=86400), pole hasła 401 i proxy do usługi podglądu (8774).

Wymaga Caddy z modułem limitu — /danaco-server/danaco-services/caddy/app/caddy-limit. Bez binarium
próba się pomija (jawny skip, nie zielony wynik).
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

KORZEN = Path(__file__).resolve().parents[3]
PLIK_WITRYNY = KORZEN / "kod" / "usluga" / "brama" / "test-danaco-lex.caddy"
CADDY = os.environ.get("DANACO_CADDY_LIMIT", "/danaco-server/danaco-services/caddy/app/caddy-limit")

pytestmark = pytest.mark.skipif(
    not (Path(CADDY).exists() or shutil.which(CADDY)),
    reason=f"brak Caddy z modułem limitu ({CADDY}) — zbuduj wg zbuduj_caddy_limit.sh")

# Struktura jak /etc/caddy/Caddyfile: blok globalny pierwszy, potem import witryn.
CADDYFILE_WZOR = """{{
	admin off
	auto_https off
}}

http://127.0.0.1:8079 {{
	respond /zdrowie "ok" 200
}}

import {witryny}/*.caddy
"""


def test_brama_adaptuje_sie_w_strukturze_etc(tmp_path):
    witryny = tmp_path / "witryny"
    witryny.mkdir()
    shutil.copy(PLIK_WITRYNY, witryny / "test-danaco-lex.caddy")
    caddyfile = tmp_path / "Caddyfile"
    caddyfile.write_text(CADDYFILE_WZOR.format(witryny=witryny), encoding="utf-8")

    srodowisko = dict(os.environ, PODGLAD_HASLO="sekret-proby", PODGLAD_ZETON="zeton-proby")
    bieg = subprocess.run(
        [CADDY, "adapt", "--config", str(caddyfile), "--adapter", "caddyfile"],
        capture_output=True, text=True, env=srodowisko, timeout=60)
    assert bieg.returncode == 0, f"caddy adapt nie przeszedł: {bieg.stderr}"
    wynik = bieg.stdout
    for fragment in ("rate_limit", "X-Robots-Tag", "Max-Age=86400", "8774"):
        assert fragment in wynik, f"brak {fragment} w skonfigurowanej bramie"
    assert '"status_code":401' in wynik, "pole hasła powinno zwracać 401"


def test_plik_witryny_nie_ma_bloku_globalnego():
    # Blok bez klucza w pliku witryny (linia zaczynająca się od „{") psułby import.
    tresc = PLIK_WITRYNY.read_text(encoding="utf-8")
    linie = [w.strip() for w in tresc.splitlines() if w.strip() and not w.strip().startswith("#")]
    assert linie[0].startswith("test.danaco-lex.pl"), \
        "pierwszą niekomentarzową linią musi być blok witryny, nie blok globalny"
