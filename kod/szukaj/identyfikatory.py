# -*- coding: utf-8 -*-
"""Niekolejne identyfikatory publiczne kart (Operator 19.09.2026, pkt 58).

Dziś karta ma w API kolejny numer wewnętrzny (6207, 7177, 8839), więc skrypt
przechodzi `id=1…30000` bez jednego wyszukiwania i pobiera cały zasób. Warstwa
ta zamienia numer wewnętrzny na identyfikator publiczny, który nie zdradza
sąsiada: kolejne numery wewnętrzne dają identyfikatory rozrzucone po całej
przestrzeni, a odwzorowanie jest odwracalne, więc odnośnik do karty jest stały.

Mechanizm: sieć Feistela na 24 bitach (dwie połówki po 12 bitów, cztery rundy).
Permutacja jest wzajemnie jednoznaczna na zakresie 0…16 777 215 — pokrywa
dzisiejsze 28 tys. kart i docelowe ~100 tys. po wejściu kancelarii (pkt 38).
Wynik zapisujemy w bazie 32 Crockforda, żeby identyfikator nie wyglądał jak
liczba i nie kusił do zliczania. To zaciemnienie, nie szyfr — właściwą obroną
przed pobieraniem jest budżet kart, limity i wykrywanie wzorca (część 7); ta
warstwa odbiera skryptowi jedynie darmowe przejście po kolejnych numerach.

Odwzorowanie trzyma część 6 — samo wywołanie `publiczny`/`wewnetrzny`, bez
tablicy w bazie: permutacja jest wyliczana, więc nie ma czego utrzymywać ani
co rozjechać z produkcją.
"""

import hashlib

BITY = 24
BITY_POLOWY = BITY // 2
MASKA = (1 << BITY_POLOWY) - 1
ZAKRES = 1 << BITY
RUND = 4

# Klucz rundy. Nie jest tajemnicą kryptograficzną — służy stałości odwzorowania
# między wydaniami, nie ochronie. Zmiana klucza przenumerowałaby wszystkie
# odnośniki publiczne, więc jest stały.
KLUCZ = b"danaco-lex-instytucje-id-publiczny-1"

ALFABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # Crockford base32, bez I L O U
_WSTECZ = {znak: i for i, znak in enumerate(ALFABET)}


def _runda(polowa, numer):
    materiał = KLUCZ + bytes((numer, polowa & 0xFF, (polowa >> 8) & 0xFF))
    return int.from_bytes(hashlib.blake2b(materiał, digest_size=2).digest(), "big") & MASKA


def _feistel(wartosc, odwrotnie=False):
    lewa = (wartosc >> BITY_POLOWY) & MASKA
    prawa = wartosc & MASKA
    rundy = range(RUND - 1, -1, -1) if odwrotnie else range(RUND)
    for numer in rundy:
        if odwrotnie:
            lewa, prawa = prawa ^ _runda(lewa, numer), lewa
        else:
            lewa, prawa = prawa, lewa ^ _runda(prawa, numer)
    return (lewa << BITY_POLOWY) | prawa


def _na_base32(liczba):
    if liczba == 0:
        return ALFABET[0]
    znaki = []
    while liczba:
        liczba, reszta = divmod(liczba, 32)
        znaki.append(ALFABET[reszta])
    return "".join(reversed(znaki))


def _z_base32(tekst):
    liczba = 0
    for znak in tekst.strip().upper():
        if znak not in _WSTECZ:
            raise ValueError("identyfikator zawiera znak spoza alfabetu: %r" % znak)
        liczba = liczba * 32 + _WSTECZ[znak]
    return liczba


def publiczny(wewnetrzny):
    """Identyfikator publiczny dla numeru wewnętrznego karty."""
    liczba = int(wewnetrzny)
    if not 0 <= liczba < ZAKRES:
        raise ValueError("numer wewnętrzny poza zakresem odwzorowania: %d" % liczba)
    return _na_base32(_feistel(liczba))


def wewnetrzny(publiczny_id):
    """Numer wewnętrzny odczytany z identyfikatora publicznego.

    Zgłasza `ValueError`, gdy wpis nie jest identyfikatorem — warstwa usługi
    zamienia to na odmowę 404, a nie na awarię.
    """
    if publiczny_id is None:
        raise ValueError("pusty identyfikator")
    liczba = _z_base32(str(publiczny_id))
    if not 0 <= liczba < ZAKRES:
        raise ValueError("identyfikator poza zakresem odwzorowania")
    return _feistel(liczba, odwrotnie=True)
