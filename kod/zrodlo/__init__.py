"""Źródło prawdy Danaco LEX — instytucje (pkt 89, 90, 96).

Jedyne źródło prawdy to wersjonowane pliki danych ułożone wedle drzewa
katalogowego. Baza produkcyjna, podgląd i obie usługi są wyłącznie pochodną
budowaną z tych plików (WYMAGANIA-STALE.md 2.1). Ten pakiet daje interfejs K4:

    wczytaj(tabela)                        -> list[dict]
    zbuduj_baze(cel, rewizja=None)         -> Path
    zastosuj_zestaw(sciezka, kto, powod)   -> rewizja
    odcisk(tabela)                         -> str

Wszystkie działają na katalogu źródła prawdy. Katalog bierze się z ustawień
(kod/ustawienia.ZRODLO_PRAWDY, część 2), a gdy ich jeszcze nie ma — ze zmiennej
środowiskowej DANACO_ZRODLO_PRAWDY albo z `dane/zrodlo-prawdy` w katalogu
projektu. Ścieżek nie wpisujemy na sztywno (K4).
"""

import os
import sys

_KATALOG = os.path.dirname(os.path.abspath(__file__))
if _KATALOG not in sys.path:
    sys.path.insert(0, _KATALOG)

from buduj import zbuduj_baze as _zbuduj_baze  # noqa: E402
from odcisk import odcisk as _odcisk  # noqa: E402
from odcisk import odcisk_tabeli, odcisk_wierszy  # noqa: E402
from wczytaj import wczytaj as _wczytaj  # noqa: E402
from wypis_zrodla import wypisz  # noqa: E402
from zestaw import zastosuj_zestaw as _zastosuj_zestaw  # noqa: E402

__all__ = [
    "korzen", "wczytaj", "zbuduj_baze", "zastosuj_zestaw", "odcisk",
    "wypisz", "odcisk_tabeli", "odcisk_wierszy",
]


def korzen():
    """Katalog źródła prawdy wedle ustawień, zmiennej środowiskowej lub domyślny."""
    try:
        sys.path.insert(0, os.path.dirname(_KATALOG))
        from ustawienia import ZRODLO_PRAWDY  # noqa: PLC0415
        return str(ZRODLO_PRAWDY)
    except Exception:
        pass
    ze_srodowiska = os.environ.get("DANACO_ZRODLO_PRAWDY")
    if ze_srodowiska:
        return ze_srodowiska
    projekt = os.path.dirname(os.path.dirname(_KATALOG))
    return os.path.join(projekt, "dane", "zrodlo-prawdy")


def wczytaj(tabela):
    return _wczytaj(korzen(), tabela)


def zbuduj_baze(cel, rewizja=None):
    return _zbuduj_baze(korzen(), cel, rewizja)


def zastosuj_zestaw(sciezka_zestawu, zatwierdzajacy, powod):
    rewizja, _ = _zastosuj_zestaw(korzen(), sciezka_zestawu, zatwierdzajacy, powod)
    return rewizja


def odcisk(tabela):
    return _odcisk(korzen(), tabela)
