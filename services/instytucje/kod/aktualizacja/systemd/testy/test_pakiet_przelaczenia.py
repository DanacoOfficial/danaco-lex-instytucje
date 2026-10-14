"""Próba pakietu przełączenia na piaskownicy (pkt 105): przełączenie, cofnięcie,
samoczynne cofnięcie po nieudanej kontroli zdrowia, tryb próbny i odmowa bez
zatwierdzenia. Piaskownica: repozytorium git w starym układzie (produkcja/usluga,
robocza/), gałąź scalenia w nowym (kod/usluga), wydanie, atrapy /etc i systemctl."""

import json
import os
import subprocess
from pathlib import Path

import pytest

PAKIET = Path(__file__).resolve().parents[1] / "pakiet_przelaczenia.sh"
WYDANIE = "2026-09-19-02"


def _git(k, *argumenty):
    return subprocess.run(["git", "-C", str(k), *argumenty], check=True, capture_output=True,
                          text=True).stdout.strip()


def _zapisz(sciezka, tresc):
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    sciezka.write_text(tresc, encoding="utf-8")


@pytest.fixture
def piaskownica(tmp_path):
    k = tmp_path / "projekt"
    k.mkdir()
    _git(k, "init", "-q", "-b", "main")
    _git(k, "config", "user.email", "test@example.invalid")
    _git(k, "config", "user.name", "test")
    _zapisz(k / ".gitignore", "produkcja/biezaca/\nrobocza/**/*.zip\nwydania/\n/przedsionek\n.dane-kandydat/\n")
    _zapisz(k / "produkcja/usluga/api_instytucje.py", "stary\n")
    _zapisz(k / "produkcja/podglad/index.html", "zrzut\n")
    # Atrapa starego układu: pakiet ma zdjąć katalog `robocza/` przy przełączeniu.
    _zapisz(k / "robocza/zrodla/wykaz.json", "{}\n")
    _git(k, "add", "-A")
    _git(k, "commit", "-q", "-m", "stary układ")
    stary = _git(k, "rev-parse", "HEAD")

    _git(k, "checkout", "-q", "-b", "naprawa/scalenie")
    (k / "kod").mkdir()
    _git(k, "mv", "produkcja/usluga", "kod/usluga")
    _git(k, "rm", "-q", "-r", "robocza", "produkcja/podglad")
    s = "kod/aktualizacja/systemd"
    _zapisz(k / s / "danaco-instytucje-api.service", "[Service]\nExecStart=nowe-api\n")
    _zapisz(k / s / "danaco-instytucje-szukaj.service.wzor", "[Service]\nExecStart=nowe-szukaj\n")
    _zapisz(k / s / "danaco-instytucje-api.service.d/pamiec.conf", "[Service]\nMemoryMax=512M\n")
    _zapisz(k / s / "danaco-instytucje-szukaj.service.d/pamiec.conf", "[Service]\nMemoryMax=1G\n")
    _zapisz(k / s / "danaco-instytucje-podglad.service.wzor", "[Service]\nExecStart=podglad\n")
    _zapisz(k / s / "danaco-caddy.service.d/limit.conf", "[Service]\nExecStart=\nExecStart=caddy-limit\n")
    _zapisz(k / "kod/usluga/brama/test-danaco-lex.caddy", "test.danaco-lex.pl { {$PODGLAD_HASLO} }\n")
    _zapisz(k / ".gitignore", "/produkcja\n/stan-dawny-produkcja*/\n/robocza/\nwydania/\n/przedsionek\n.dane-kandydat/\n")
    _git(k, "add", "-A")
    _git(k, "commit", "-q", "-m", "nowy układ")
    nowy = _git(k, "rev-parse", "HEAD")
    _git(k, "checkout", "-q", "main")

    # Repozytorium danych (źródło prawdy) — osobny git, ignorowany przez kod.
    d = k / "dane"
    d.mkdir()
    _git(d, "init", "-q", "-b", "main")
    _git(d, "config", "user.email", "test@example.invalid")
    _git(d, "config", "user.name", "test")
    _zapisz(d / "zrodlo-prawdy/instytucje.jsonl", '{"id": 1}\n')
    _git(d, "add", "-A")
    _git(d, "commit", "-q", "-m", "źródło prawdy")
    dane_przed = _git(d, "rev-parse", "HEAD")

    # Stan maszyny: baza w dawnym układzie, pobrany ZIP (ignorowany), kandydat
    # czekający W PRZEDSIONKU — bo tam i tylko tam składa bieg aktualizacji.
    _zapisz(k / "produkcja/biezaca/instytucje.db", "baza-dawna")
    _zapisz(k / "kandydat/pobrania/duzy.zip", "zip")
    w = k / "przedsionek" / WYDANIE
    _zapisz(w / "MANIFEST.json", json.dumps({"werdykt": "pomaranczowy", "zatwierdzone": True,
                                              "rewizja_kodu": nowy,
                                              "rewizja_zrodla_prawdy": dane_przed}))
    _zapisz(w / "dziennik/zestaw-zmian.jsonl", '{"id_zmiany": "p1"}\n')
    _zapisz(w / "baza/instytucje.db", "baza-wydania")
    _zapisz(w / "kod/usluga/api_instytucje.py", "x\n")
    _zapisz(w / "kod/usluga/api_szukaj.py", "y\n")

    etc_s = tmp_path / "etc-systemd"
    _zapisz(etc_s / "danaco-instytucje-api.service", "[Service]\nExecStart=stare-api\n")
    _zapisz(etc_s / "danaco-instytucje-szukaj.service", "[Service]\nExecStart=stare-szukaj\n")
    _zapisz(etc_s / "danaco-instytucje-szukaj.service.przed-procesami", "pozostałość\n")
    etc_d = tmp_path / "etc-danaco"
    _zapisz(etc_d / "instytucje-api.env",
            "DANACO_INSTYTUCJE_DB=%s/produkcja/biezaca/instytucje.db\nDANACO_INSTYTUCJE_TOKEN=t\n" % k)

    etc_c = tmp_path / "etc-caddy"
    _zapisz(etc_c / "Caddyfile", "import witryny/*.caddy\n")
    _zapisz(etc_c / "witryny/test-danaco-lex.caddy",
            'test.danaco-lex.pl {\n @haslo query haslo=SEKRET\n'
            ' header Set-Cookie "podglad=ZETON; Path=/"\n root * produkcja/podglad\n}\n')
    caddy = tmp_path / "caddy-limit"
    _zapisz(caddy, "#!/bin/sh\nexit 0\n")
    caddy.chmod(0o755)
    dziennik = tmp_path / "systemctl.log"
    atrapa = tmp_path / "systemctl"
    _zapisz(atrapa, '#!/bin/sh\necho "$*" >> %s\nexit 0\n' % dziennik)
    atrapa.chmod(0o755)
    zapis = tmp_path / "zapis-zrodla"
    _zapisz(zapis, '#!/bin/sh\n[ -n "$ZAPIS_PADA" ] && exit 1\n'
            'echo "{\\"id\\": 2}" >> %s/zrodlo-prawdy/instytucje.jsonl\n'
            'git -C %s commit -q -am "zestaw: $2" && exit 0\n' % (d, d))
    zapis.chmod(0o755)
    zdrowie = tmp_path / "zdrowie"
    _zapisz(zdrowie, "#!/bin/sh\nexit 0\n")
    zdrowie.chmod(0o755)

    srodowisko = dict(os.environ, KORZEN=str(k), ETC_SYSTEMD=str(etc_s), ETC_DANACO=str(etc_d),
                      SYSTEMCTL=str(atrapa), JAKO_WLASCICIEL="-", WYMAGAJ_ROOTA="0",
                      CZAS="T1", KONTROLA_ZDROWIA=str(zdrowie), USUN="rm", Z_BRAMA="0",
                      ETC_CADDY=str(etc_c), CADDY_LIMIT=str(caddy), KONTROLA_BRAMY=str(zdrowie),
                      SPRZATAJ_ZBLAKANY="0", ZAPIS_ZRODLA=str(zapis))
    return {"k": k, "etc_s": etc_s, "etc_d": etc_d, "etc_c": etc_c, "stary": stary, "nowy": nowy,
            "dane_przed": dane_przed,
            "srodowisko": srodowisko, "zdrowie": zdrowie, "dziennik": dziennik, "caddy": caddy}


def _uruchom(p, *argumenty):
    # Piaskownica trzyma nowy kod na osobnej gałęzi, żeby sprawdzić także
    # fast-forward; w projekcie domyślną gałęzią jest `main` (jedno repozytorium).
    if argumenty and argumenty[0] != "--cofnij":
        argumenty = (*argumenty, "--galaz", "naprawa/scalenie")
    return subprocess.run(["bash", str(PAKIET), *argumenty], env=p["srodowisko"],
                          capture_output=True, text=True)


def _stan_poczatkowy(p):
    k = p["k"]
    assert _git(k, "rev-parse", "main") == p["stary"]
    assert (k / "produkcja").is_dir() and not (k / "produkcja").is_symlink()
    assert (k / "produkcja/usluga/api_instytucje.py").read_text() == "stary\n"
    assert (k / "produkcja/biezaca/instytucje.db").read_text() == "baza-dawna"
    # Cofnięcie odkłada wydanie tam, skąd je wzięło — do przedsionka, nie do wydań.
    assert (k / "przedsionek" / WYDANIE / "baza/instytucje.db").read_text() == "baza-wydania"
    assert not (k / "wydania").exists() or list((k / "wydania").iterdir()) == []
    assert (k / "robocza/zrodla/wykaz.json").exists()
    assert (p["etc_s"] / "danaco-instytucje-api.service").read_text().endswith("stare-api\n")
    assert not (p["etc_s"] / "danaco-instytucje-api.service.d").exists()
    assert (p["etc_s"] / "danaco-instytucje-szukaj.service.przed-procesami").exists()
    assert "produkcja/biezaca" in (p["etc_d"] / "instytucje-api.env").read_text()
    assert not (p["etc_d"] / "instytucje-szukaj.env").exists()
    assert _git(k / "dane", "rev-parse", "HEAD") == p["dane_przed"]


def test_przelaczenie_i_cofniecie(piaskownica):
    p, k = piaskownica, piaskownica["k"]
    wynik = _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator")
    assert wynik.returncode == 0, wynik.stdout + wynik.stderr

    assert _git(k, "rev-parse", "main") == p["nowy"]
    # Wydanie WYPROWADZIŁO SIĘ z przedsionka pod nazwę produkcja — przeniesieniem,
    # nie dowiązaniem i nie kopią. Katalog wydań zostaje pusty: nic jeszcze nie
    # zeszło z produkcji (to pierwsze przełączenie).
    assert (k / "produkcja").is_dir() and not (k / "produkcja").is_symlink()
    assert not (k / "przedsionek" / WYDANIE).exists()
    assert (k / "produkcja/baza/instytucje.db").read_text() == "baza-wydania"
    assert (k / "stan-dawny-produkcja-T1/biezaca/instytucje.db").read_text() == "baza-dawna"
    assert not (k / "robocza").exists()
    env = (p["etc_d"] / "instytucje-api.env").read_text()
    assert "DANACO_INSTYTUCJE_DB=%s/produkcja/baza/instytucje.db" % k in env
    assert "DANACO_INSTYTUCJE_TOKEN=t" in env
    assert (p["etc_s"] / "danaco-instytucje-api.service").read_text().endswith("nowe-api\n")
    assert (p["etc_s"] / "danaco-instytucje-szukaj.service.d/pamiec.conf").exists()
    assert not (p["etc_s"] / "danaco-instytucje-szukaj.service.przed-procesami").exists()
    assert (p["etc_d"] / "instytucje-szukaj.env").exists()
    assert "DANACO_SZUKAJ_TOKEN" not in (p["etc_d"] / "instytucje-szukaj.env").read_text()
    kopia = k / "dzienniki/przelaczenia/T1"
    assert (kopia / "przelaczenie.jsonl").exists()
    assert _git(k / "dane", "rev-parse", "HEAD") != p["dane_przed"]
    manifest = json.loads((k / "produkcja" / "MANIFEST.json").read_text())
    assert manifest["werdykt"] == "zielony" and manifest["zatwierdzajacy"] == "operator"
    assert manifest["zrodlo_zastosowane"]["rewizja"] == _git(k / "dane", "rev-parse", "HEAD")
    systemctl = p["dziennik"].read_text()
    assert "stop danaco-instytucje-szukaj danaco-instytucje-api" in systemctl
    assert "daemon-reload" in systemctl and "start danaco-instytucje-szukaj" in systemctl

    wynik = _uruchom(p, "--cofnij", str(kopia))
    assert wynik.returncode == 0, wynik.stdout + wynik.stderr
    _stan_poczatkowy(p)


def test_nieudana_kontrola_zdrowia_cofa_sama(piaskownica):
    p = piaskownica
    p["zdrowie"].write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    wynik = _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator")
    assert wynik.returncode == 1
    assert "cofam z kopii" in wynik.stderr
    _stan_poczatkowy(p)


def test_proba_nic_nie_zmienia(piaskownica):
    p = piaskownica
    wynik = _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator", "--proba")
    assert wynik.returncode == 0, wynik.stderr
    assert "[proba]" in wynik.stdout and "nic nie zmieniono" in wynik.stdout
    _stan_poczatkowy(p)
    assert not (p["k"] / "dzienniki/przelaczenia/T1").exists()


def test_odmowa_bez_zatwierdzenia(piaskownica):
    p = piaskownica
    manifest = p["k"] / "przedsionek" / WYDANIE / "MANIFEST.json"
    manifest.write_text(json.dumps({"werdykt": "pomaranczowy", "zatwierdzone": False}),
                        encoding="utf-8")
    wynik = _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator")
    assert wynik.returncode == 1
    assert "niezatwierdzone" in wynik.stderr
    _stan_poczatkowy(p)


def test_odmowa_gdy_produkcja_juz_katalogiem_wydania(piaskownica):
    p, k = piaskownica, piaskownica["k"]
    assert _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator").returncode == 0
    wynik = _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator")
    assert wynik.returncode == 1
    assert "już katalogiem wydania" in wynik.stderr
    assert _git(k, "rev-parse", "main") == p["nowy"]


def _z_brama(p):
    p["srodowisko"]["Z_BRAMA"] = "1"


def test_brama_wdrozona_i_cofnieta(piaskownica):
    p, k = piaskownica, piaskownica["k"]
    _z_brama(p)
    witryna = p["etc_c"] / "witryny/test-danaco-lex.caddy"
    stara = witryna.read_text()
    wynik = _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator")
    assert wynik.returncode == 0, wynik.stdout + wynik.stderr
    assert "Brama: wdrożona" in wynik.stdout
    env = (p["etc_d"] / "podglad-instytucje.env").read_text()
    assert "PODGLAD_HASLO=SEKRET" in env and "PODGLAD_ZETON=ZETON" in env
    assert "DANACO_PREVIEW_TOKEN=ZETON" in env
    assert "SEKRET" not in wynik.stdout + wynik.stderr
    assert "{$PODGLAD_HASLO}" in witryna.read_text()
    assert (p["etc_s"] / "danaco-caddy.service.d/limit.conf").exists()
    assert (p["etc_s"] / "danaco-instytucje-podglad.service").exists()
    log = p["dziennik"].read_text()
    assert "restart danaco-caddy" in log and "enable --now danaco-instytucje-podglad" in log

    wynik = _uruchom(p, "--cofnij", str(k / "dzienniki/przelaczenia/T1"))
    assert wynik.returncode == 0, wynik.stdout + wynik.stderr
    _stan_poczatkowy(p)
    assert witryna.read_text() == stara
    assert not (p["etc_s"] / "danaco-caddy.service.d").exists()
    assert not (p["etc_s"] / "danaco-instytucje-podglad.service").exists()
    assert not (p["etc_d"] / "podglad-instytucje.env").exists()


def test_nieudana_walidacja_bramy_przywraca_brame_bez_cofania_uslug(piaskownica):
    p, k = piaskownica, piaskownica["k"]
    _z_brama(p)
    p["caddy"].write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    witryna = p["etc_c"] / "witryny/test-danaco-lex.caddy"
    stara = witryna.read_text()
    wynik = _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator")
    assert wynik.returncode == 0, wynik.stdout + wynik.stderr
    assert "NIEWDROŻONA" in wynik.stdout
    assert witryna.read_text() == stara
    assert not (p["etc_s"] / "danaco-caddy.service.d/limit.conf").exists()
    assert _git(k, "rev-parse", "main") == p["nowy"]
    assert (k / "produkcja").is_dir() and not (k / "produkcja").is_symlink()


def test_zatwierdzam_zatwierdza_i_cofniecie_przywraca_manifest(piaskownica):
    p, k = piaskownica, piaskownica["k"]
    mpath = k / "przedsionek" / WYDANIE / "MANIFEST.json"
    m = json.loads(mpath.read_text())
    m["zatwierdzone"] = False
    mpath.write_text(json.dumps(m), encoding="utf-8")
    przed = mpath.read_text()
    wynik = _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator", "--zatwierdzam")
    assert wynik.returncode == 0, wynik.stdout + wynik.stderr
    # Po przełączeniu manifest jest już pod nazwą produkcja; cofnięcie odkłada go
    # z powrotem do przedsionka, w postaci sprzed przełączenia.
    assert json.loads((k / "produkcja" / "MANIFEST.json").read_text())["zatwierdzone"] is True
    wynik = _uruchom(p, "--cofnij", str(k / "dzienniki/przelaczenia/T1"))
    assert wynik.returncode == 0, wynik.stdout + wynik.stderr
    _stan_poczatkowy(p)
    assert mpath.read_text() == przed


def test_nieudany_zapis_zrodla_nic_nie_zmienia(piaskownica):
    p = piaskownica
    p["srodowisko"]["ZAPIS_PADA"] = "1"
    wynik = _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator")
    assert wynik.returncode == 1
    assert "produkcja nietknięta" in wynik.stderr
    _stan_poczatkowy(p)
    assert "stop" not in (p["dziennik"].read_text() if p["dziennik"].exists() else "")


def test_odmowa_gdy_kandydat_z_innej_rewizji_zrodla(piaskownica):
    p, k = piaskownica, piaskownica["k"]
    mpath = k / "przedsionek" / WYDANIE / "MANIFEST.json"
    m = json.loads(mpath.read_text())
    m["rewizja_zrodla_prawdy"] = "0" * 40
    mpath.write_text(json.dumps(m), encoding="utf-8")
    wynik = _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator")
    assert wynik.returncode == 1
    assert "zbuduj kandydata ponownie" in wynik.stderr
    _stan_poczatkowy(p)


def test_plik_ukryty_przed_gitem_nie_blokuje_przelaczenia(piaskownica):
    p, k = piaskownica, piaskownica["k"]
    (k / "README.md").write_text("stan\n", encoding="utf-8")
    _git(k, "add", "README.md")
    _git(k, "commit", "-q", "-m", "stan prac")
    p["stary"] = _git(k, "rev-parse", "HEAD")
    _git(k, "checkout", "-q", "naprawa/scalenie")
    _git(k, "merge", "-q", "--no-edit", "main")
    (k / "README.md").write_text("stan aktualny\n", encoding="utf-8")
    _git(k, "commit", "-q", "-am", "stan prac aktualny")
    p["nowy"] = _git(k, "rev-parse", "HEAD")
    _git(k, "checkout", "-q", "main")
    (k / "README.md").write_text("stan aktualny\n", encoding="utf-8")
    _git(k, "update-index", "--skip-worktree", "README.md")
    wynik = _uruchom(p, "--wydanie", WYDANIE, "--zatwierdzajacy", "operator")
    assert wynik.returncode == 0, wynik.stdout + wynik.stderr
    assert _git(k, "rev-parse", "main") == p["nowy"]
    assert (k / "README.md").read_text() == "stan aktualny\n"
