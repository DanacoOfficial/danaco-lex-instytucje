"""Położenia potoku — jedno źródło ścieżek, bez wpisywania na sztywno (K4).

Docelowo ścieżki bierze się z `kod/ustawienia.py` (część 2). Dopóki jej nie ma,
działa rozsądny domyślny układ w katalogu projektu. Skrypty powłoki pytają ten
moduł zamiast trzymać ścieżkę u siebie (por. pkt 104: `wytwor/` znika na rzecz
`robocze/`).
"""

import argparse
import os

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _z_ustawien(nazwa):
    import sys
    sciezka = os.path.join(KORZEN, "kod")
    if sciezka not in sys.path:
        sys.path.insert(0, sciezka)
    try:
        import ustawienia  # noqa: PLC0415
        wartosc = getattr(ustawienia, nazwa, None)
        return str(wartosc) if wartosc else None
    except Exception:
        return None


def robocze():
    """Warstwa robocza — tu powstaje nowe wydanie (dawny `wytwor/`)."""
    return _z_ustawien("ROBOCZE") or os.environ.get("DANACO_ROBOCZE") or os.path.join(KORZEN, "robocze")


def katalog_pobran():
    """Pobrania surowe (dopóki `dane/pobrania` nie istnieje — `robocza/zrodla`)."""
    return (_z_ustawien("KATALOG_POBRAN") or os.environ.get("DANACO_POBRANIA")
            or os.path.join(KORZEN, "robocza", "zrodla"))


def zrodlo_prawdy():
    """Katalog źródła prawdy — jedyne wejście potoku wydania (pkt 90, K4)."""
    return (_z_ustawien("ZRODLO_PRAWDY") or os.environ.get("DANACO_ZRODLO_PRAWDY")
            or os.path.join(KORZEN, "dane", "zrodlo-prawdy"))


def najnowsze_kierownictwo():
    """Najnowszy katalog `*-kierownictwo` w pobraniach; pusty, gdy brak.

    Zdejmuje zaszytą datę z `zloz_baze.sh` (pkt 26): katalog wybiera się po
    nazwie, nie po wpisanym dniu.
    """
    baza = katalog_pobran()
    if not os.path.isdir(baza):
        return ""
    kandydaci = sorted(
        w for w in os.listdir(baza)
        if w.endswith("-kierownictwo") and os.path.isdir(os.path.join(baza, w))
    )
    return os.path.join(baza, kandydaci[-1]) if kandydaci else ""


def main():
    parser = argparse.ArgumentParser(description="Położenia potoku")
    parser.add_argument("co", choices=["robocze", "katalog_pobran", "zrodlo_prawdy",
                                       "najnowsze_kierownictwo"])
    argumenty = parser.parse_args()
    print({"robocze": robocze, "katalog_pobran": katalog_pobran,
           "zrodlo_prawdy": zrodlo_prawdy,
           "najnowsze_kierownictwo": najnowsze_kierownictwo}[argumenty.co]())


if __name__ == "__main__":
    main()
