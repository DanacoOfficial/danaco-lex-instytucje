"""Wzorzec modułu korekty — do skopiowania, nie do uruchamiania."""


def zastosuj(baza):
    """Nanosi korektę na otwartą bazę. Zwraca słownik liczb do dziennika."""
    raise NotImplementedError


def sprawdz(baza):
    """Zwraca wykaz zastrzeżeń pozostałych po korekcie; pusty znaczy czysto."""
    raise NotImplementedError
