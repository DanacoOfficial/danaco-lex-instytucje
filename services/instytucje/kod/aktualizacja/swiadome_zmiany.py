"""Wykaz świadomych zmian wydania — jawna zgoda na różnice wobec produkcji (pkt 83, 85).

Wydanie w trybie ``wydanie`` może różnić się od produkcji świadomie: nowy schemat
(część 4), deduplikacja pod UNIQUE (pkt 18), rozdział właściwości (pkt 13, 14),
naniesione zestawy zmian (część 5), jednostki systemd wdrażane dopiero pakietem
przełączenia. Bramka nie zgaduje, która różnica jest świadoma — czyta plik
deklaracji (``--swiadome-zmiany``) i porównuje go ze stanem **dokładnie**:

* tabela: liczba wierszy produkcji i kandydata równa zadeklarowanej; każda tabela
  z ``zmiany_tabel`` musi mieć deklarację, inaczej zarzut;
* schemat: odcisk schematu obu baz równy zadeklarowanemu;
* jednostka systemd: odcisk treści z repozytorium i działającej równy zadeklarowanemu —
  każda inna zmiana którejkolwiek strony wraca jako zarzut;
* pozostałość w ``/etc``: ścieżka i suma SHA-256 pliku.

Każda deklaracja niesie klasę i powód; rozliczone trafiają do wyniku bramki
(klucz ``swiadome``) i do wykazu weryfikacji Operatora. Deklaracja, która nie
wystąpiła, jest uwagą. Plik jest dopuszczalny wyłącznie w trybie ``wydanie`` —
bieg z zegara nie ma świadomych zmian poza zakresem pól.

Postać pliku (JSON)::

    {"tabele": [{"tabela", "biezaca", "kandydat", "klasa", "powod"}],
     "schemat": {"biezaca", "kandydat", "klasa", "powod"},
     "jednostki": [{"nazwa", "odcisk_repo", "odcisk_dzialajacej", "klasa", "powod"}],
     "pozostalosci": [{"plik", "sha256", "klasa", "powod"}]}
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

POLA_WYMAGANE = ("klasa", "powod")
RE_JEDNOSTKA = re.compile(r"^jednostka systemd rozjechana z działającą: (?P<nazwa>\S+)$")
RE_POZOSTALOSC = re.compile(r"^pozostałość jednostki w /etc do usunięcia \(pkt 61\): (?P<plik>\S+)$")


def wczytaj(sciezka: Path) -> tuple[dict, list[str]]:
    """Deklaracje z pliku i błędy postaci (każdy błąd to zarzut bramki)."""
    try:
        dane = json.loads(Path(sciezka).read_text(encoding="utf-8"))
    except (OSError, ValueError) as blad:
        return {}, ["wykaz świadomych zmian nieczytelny (%s): %s" % (sciezka, blad)]
    if not isinstance(dane, dict):
        return {}, ["wykaz świadomych zmian (%s) nie jest obiektem JSON" % sciezka]
    bledy = []
    wpisy = list(dane.get("tabele", [])) + list(dane.get("jednostki", [])) \
        + list(dane.get("pozostalosci", [])) + ([dane["schemat"]] if dane.get("schemat") else [])
    for wpis in wpisy:
        brak = [p for p in POLA_WYMAGANE if not str(wpis.get(p, "")).strip()]
        if brak:
            bledy.append("wpis wykazu świadomych zmian bez %s: %s"
                         % (", ".join(brak), json.dumps(wpis, ensure_ascii=False)[:120]))
    return dane, bledy


def odcisk_tekstu(wiersze: list[str]) -> str:
    """Odcisk wierszy znaczących jednostki (bez komentarzy i pustych) — 16 znaków SHA-256."""
    return hashlib.sha256("\n".join(wiersze).encode("utf-8")).hexdigest()[:16]


def sha256_pliku(sciezka: str) -> str | None:
    try:
        return hashlib.sha256(Path(sciezka).read_bytes()).hexdigest()
    except OSError:
        return None


def _liczba(wartosc) -> int | None:
    """Liczba wierszy do porównania: tabela nieobecna (−1) i brak (None) znaczą to samo."""
    if wartosc is None or (isinstance(wartosc, int) and wartosc < 0):
        return None
    return int(wartosc)


def rozlicz_tabele(deklaracje: list[dict], zmiany_tabel: dict) -> tuple[list[str], list[str], list[dict]]:
    """Zmiany tabel wobec deklaracji — (zarzuty, uwagi, rozliczone)."""
    zarzuty, uwagi, rozliczone = [], [], []
    # Deklaracja bez nazwy tabeli jest bezużyteczna — i wpuszczałaby klucz ``None``,
    # którego nie da się posortować razem z nazwami przy rozliczaniu na końcu.
    wg_tabeli = {d["tabela"]: d for d in deklaracje if d.get("tabela")}
    for tabela, zmiana in sorted(zmiany_tabel.items()):
        biez, kand = _liczba(zmiana.get("biezaca")), _liczba(zmiana.get("kandydat"))
        dekl = wg_tabeli.get(tabela)
        if dekl is None:
            zarzuty.append("zmiana tabeli %s (%s → %s) spoza wykazu świadomych zmian"
                           % (tabela, biez, kand))
            continue
        if (_liczba(dekl.get("biezaca")), _liczba(dekl.get("kandydat"))) != (biez, kand):
            zarzuty.append("zmiana tabeli %s (%s → %s) niezgodna z wykazem świadomych zmian"
                           " (zadeklarowano %s → %s)" % (tabela, biez, kand,
                                                          dekl.get("biezaca"), dekl.get("kandydat")))
            continue
        rozliczone.append({"rodzaj": "tabela", "tabela": tabela, "biezaca": biez,
                           "kandydat": kand, "roznica": (kand or 0) - (biez or 0),
                           "tresc_zmieniona": bool(zmiana.get("tresc_zmieniona")),
                           "klasa": dekl["klasa"], "powod": dekl["powod"]})
    for tabela in sorted(set(wg_tabeli) - set(zmiany_tabel)):
        uwagi.append("zadeklarowana zmiana tabeli %s nie wystąpiła" % tabela)
    return zarzuty, uwagi, rozliczone


def rozlicz_schemat(deklaracja: dict | None, odcisk_biezacej: str | None,
                    odcisk_kandydata: str) -> tuple[list[str], list[str], list[dict]]:
    """Zmiana schematu wobec deklaracji — (zarzuty, uwagi, rozliczone)."""
    if odcisk_biezacej is None or odcisk_biezacej == odcisk_kandydata:
        return [], (["zadeklarowana zmiana schematu nie wystąpiła"] if deklaracja else []), []
    if not deklaracja:
        return ["zmiana schematu (%s → %s) spoza wykazu świadomych zmian"
                % (odcisk_biezacej, odcisk_kandydata)], [], []
    if (deklaracja.get("biezaca"), deklaracja.get("kandydat")) != (odcisk_biezacej, odcisk_kandydata):
        return ["zmiana schematu (%s → %s) niezgodna z wykazem świadomych zmian (zadeklarowano"
                " %s → %s)" % (odcisk_biezacej, odcisk_kandydata, deklaracja.get("biezaca"),
                               deklaracja.get("kandydat"))], [], []
    return [], [], [{"rodzaj": "schemat", "biezaca": odcisk_biezacej,
                     "kandydat": odcisk_kandydata, "klasa": deklaracja["klasa"],
                     "powod": deklaracja["powod"]}]


def rozlicz_zarzuty_uslug(zarzuty: list[str], deklaracje: dict,
                          odciski_jednostek: dict) -> tuple[list[str], list[str], list[dict]]:
    """Zarzuty jednostek systemd i pozostałości w /etc wobec deklaracji.

    ``odciski_jednostek``: nazwa → (odcisk repozytorium, odcisk działającej). Zarzut
    znika z listy wyłącznie przy zgodności obu odcisków (jednostka) albo ścieżki
    i sumy pliku (pozostałość); każdy inny zostaje nietknięty.
    """
    jednostki = {d.get("nazwa"): d for d in deklaracje.get("jednostki", [])}
    pozostalosci = {d.get("plik"): d for d in deklaracje.get("pozostalosci", [])}
    zostaja, rozliczone = [], []
    widziane_j, widziane_p = set(), set()
    for zarzut in zarzuty:
        trafienie = RE_JEDNOSTKA.match(zarzut)
        if trafienie and trafienie["nazwa"] in jednostki:
            nazwa = trafienie["nazwa"]
            dekl = jednostki[nazwa]
            odcisk_repo, odcisk_dzialajacej = odciski_jednostek.get(nazwa, (None, None))
            widziane_j.add(nazwa)
            if (dekl.get("odcisk_repo"), dekl.get("odcisk_dzialajacej")) == (odcisk_repo, odcisk_dzialajacej):
                rozliczone.append({"rodzaj": "jednostka", "nazwa": nazwa,
                                   "odcisk_repo": odcisk_repo,
                                   "odcisk_dzialajacej": odcisk_dzialajacej,
                                   "klasa": dekl["klasa"], "powod": dekl["powod"]})
                continue
            zostaja.append("%s (odciski repo %s, działającej %s niezgodne z wykazem świadomych zmian)"
                           % (zarzut, odcisk_repo, odcisk_dzialajacej))
            continue
        trafienie = RE_POZOSTALOSC.match(zarzut)
        if trafienie and trafienie["plik"] in pozostalosci:
            plik = trafienie["plik"]
            dekl = pozostalosci[plik]
            suma = sha256_pliku(plik)
            widziane_p.add(plik)
            if dekl.get("sha256") == suma:
                rozliczone.append({"rodzaj": "pozostalosc", "plik": plik, "sha256": suma,
                                   "klasa": dekl["klasa"], "powod": dekl["powod"]})
                continue
            zostaja.append("%s (suma %s niezgodna z wykazem świadomych zmian)" % (zarzut, suma))
            continue
        zostaja.append(zarzut)
    uwagi = ["zadeklarowany rozjazd jednostki %s nie wystąpił" % n
             for n in sorted(set(jednostki) - widziane_j)]
    uwagi += ["zadeklarowana pozostałość %s nie wystąpiła" % p
              for p in sorted(set(pozostalosci) - widziane_p)]
    return zostaja, uwagi, rozliczone
