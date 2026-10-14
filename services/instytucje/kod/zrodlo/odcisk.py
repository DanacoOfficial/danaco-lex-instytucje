"""Odcisk treści tabeli — niezależny od kolejności wierszy.

Odcisk liczony osobno dla każdej tabeli (por. pkt 3) służy do dowodu, że baza
zbudowana ze źródła prawdy jest treściowo równa produkcji (pkt 91). Kolejność
wierszy nie ma znaczenia: wiersze sprowadzamy do postaci kanonicznej i sortujemy
przed zliczeniem skrótu.
"""

import hashlib

from kod.zrodlo import kodek
from kod.zrodlo.wczytaj import wczytaj


def odcisk_wierszy(wiersze):
    """Odcisk zbioru wierszy (słowników), niezależny od kolejności."""
    postacie = sorted(kodek.kanoniczny(w) for w in wiersze)
    skrot = hashlib.sha256()
    for postac in postacie:
        skrot.update(postac.encode("utf-8"))
        skrot.update(b"\n")
    return "%s:%d" % (skrot.hexdigest()[:16], len(postacie))


def odcisk_tabeli(baza, tabela):
    """Odcisk tabeli w otwartej bazie."""
    kolumny = [w[1] for w in baza.execute("PRAGMA table_info('%s')" % tabela)]
    if not kolumny:
        return odcisk_wierszy([])
    sql = "SELECT %s FROM \"%s\"" % (", ".join('"%s"' % k for k in kolumny), tabela)
    wiersze = (dict(zip(kolumny, w, strict=True)) for w in baza.execute(sql))
    return odcisk_wierszy(wiersze)


def odcisk(korzen, tabela):
    """Odcisk tabeli odtworzonej ze źródła prawdy (interfejs K4)."""
    return odcisk_wierszy(wczytaj(korzen, tabela))
