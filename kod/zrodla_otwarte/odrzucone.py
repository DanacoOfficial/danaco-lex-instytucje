"""Lista odrzuconych podmian (pkt 97).

Weryfikacja pozycja po pozycji może odrzucić podmianę. Odrzucona wartość trafia
na tę listę, żeby bieg nie proponował tej samej złej wartości co kwartał.
Klucz odrzucenia: tabela, klucz wiersza, pole i proponowana wartość „po".
Nie kasujemy wpisów odrzucenia — lista tylko rośnie (pamięć decyzji człowieka).
"""

import json
import os
import sys
from pathlib import Path


def polozenie_domyslne():
    """Domyślne położenie listy odrzuconych podmian.

    Bieg czyta ją i bez jawnego `--odrzucone`, żeby raz odrzucona wartość nie
    wracała co kwartał (pkt 97, zarzut Z9). Lista jest pamięcią decyzji człowieka
    i **ma przetrwać wydania**, więc leży w repozytorium danych
    (`polozenia.katalog_danych()`), nie w warstwie roboczej, z której powstaje
    pojedyncze wydanie (zarzut R9). Zmienna `DANACO_INSTYTUCJE_ODRZUCONE`
    wskazuje listę wprost — do izolacji w testach.
    """
    z_srodowiska = os.environ.get("DANACO_INSTYTUCJE_ODRZUCONE")
    if z_srodowiska:
        return Path(z_srodowiska)
    _tu = os.path.dirname(os.path.abspath(__file__))
    if _tu not in sys.path:
        sys.path.insert(0, _tu)
    import polozenia
    return polozenia.katalog_danych() / "aktualizacja" / "odrzucone-podmian.jsonl"


def _klucz(tabela, klucz, pole, po):
    return "\t".join((str(tabela), str(klucz), str(pole), (po or "").strip().lower()))


def wczytaj(sciezka):
    """Zbiór kluczy odrzuconych podmian z pliku jsonl (pusty, gdy pliku brak)."""
    plik = Path(sciezka)
    if not plik.exists():
        return set()
    odrzucone = set()
    with plik.open(encoding="utf-8") as strumien:
        for wiersz in strumien:
            wiersz = wiersz.strip()
            if not wiersz:
                continue
            wpis = json.loads(wiersz)
            odrzucone.add(_klucz(wpis.get("tabela", ""), wpis.get("klucz", ""),
                                 wpis.get("pole", ""), wpis.get("po", "")))
    return odrzucone


def czy_odrzucona(odrzucone, tabela, klucz, pole, po):
    """Czy podmiana o tej wartości „po" była już odrzucona przy weryfikacji."""
    return _klucz(tabela, klucz, pole, po) in odrzucone


def dopisz(sciezka, wpisy):
    """Dokłada odrzucone podmiany do listy (tworzy plik, gdy go nie ma).

    `wpisy` — iterowalne słowniki z polami tabela, klucz, pole, przed, po,
    powod, kto, kiedy. Zwraca liczbę dopisanych wierszy.
    """
    plik = Path(sciezka)
    plik.parent.mkdir(parents=True, exist_ok=True)
    dopisanych = 0
    with plik.open("a", encoding="utf-8") as strumien:
        for wpis in wpisy:
            strumien.write(json.dumps(wpis, ensure_ascii=False) + "\n")
            dopisanych += 1
    return dopisanych
