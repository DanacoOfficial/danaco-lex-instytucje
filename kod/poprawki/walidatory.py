"""Cyfry kontrolne NIP i REGON — zabezpieczenie przed wpisaniem błędnej wartości.

Używane przy pkt 9 (NIP/REGON urzędów gmin) i pkt 17 (błędne REGON-y): każda
wartość docelowa musi przejść cyfrę kontrolną, zanim trafi do zestawu zmian.
"""

WAGI_NIP = (6, 5, 7, 2, 3, 4, 5, 6, 7)
WAGI_REGON9 = (8, 9, 2, 3, 4, 5, 6, 7)
WAGI_REGON14 = (2, 4, 8, 5, 0, 9, 7, 3, 6, 1, 2, 4, 8)


def nip_ok(nip):
    nip = (nip or "").replace("-", "").replace(" ", "")
    if len(nip) != 10 or not nip.isdigit():
        return False
    suma = sum(w * int(c) for w, c in zip(WAGI_NIP, nip[:9], strict=True))
    return suma % 11 == int(nip[9])


def regon_ok(regon):
    regon = (regon or "").replace("-", "").replace(" ", "")
    if not regon.isdigit() or len(regon) not in (9, 14):
        return False
    if len(regon) == 9:
        suma = sum(w * int(c) for w, c in zip(WAGI_REGON9, regon[:8], strict=True))
        return suma % 11 % 10 == int(regon[8])
    suma = sum(w * int(c) for w, c in zip(WAGI_REGON14, regon[:13], strict=True))
    return suma % 11 % 10 == int(regon[13])
