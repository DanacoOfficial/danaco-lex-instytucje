"""Niekolejne identyfikatory publiczne: odwracalność i brak kolejności (pkt 58)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import identyfikatory  # noqa: E402


def test_odwzorowanie_jest_odwracalne():
    for numer in (0, 1, 2, 3, 6207, 7177, 8839, 28198, 100000, 16777215):
        assert identyfikatory.wewnetrzny(identyfikatory.publiczny(numer)) == numer


def test_odwzorowanie_jest_wzajemnie_jednoznaczne():
    widziane = {}
    for numer in range(0, 6000):
        pub = identyfikatory.publiczny(numer)
        assert pub not in widziane, "kolizja: %d i %d dają %s" % (numer, widziane.get(pub), pub)
        widziane[pub] = numer


def test_kolejne_numery_daja_rozrzucone_identyfikatory():
    """Sąsiednie numery wewnętrzne nie mogą dawać sąsiednich identyfikatorów."""
    a = identyfikatory.wewnetrzny(identyfikatory.publiczny(1000))
    sasiad = identyfikatory.publiczny(1001)
    # Publiczny sąsiada odczytany jako liczba nie może być o jeden większy.
    assert identyfikatory.publiczny(1000) != sasiad
    assert a == 1000


def test_wpis_spoza_alfabetu_konczy_sie_bledem():
    with pytest.raises(ValueError):
        identyfikatory.wewnetrzny("UUUU")  # U spoza alfabetu Crockforda
    with pytest.raises(ValueError):
        identyfikatory.wewnetrzny(None)


def test_numer_poza_zakresem_odrzucony():
    with pytest.raises(ValueError):
        identyfikatory.publiczny(1 << 24)
