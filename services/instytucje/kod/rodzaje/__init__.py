"""Rejestr rodzajów instytucji — jedno miejsce prawdy o rodzajach.

Rodzaj (np. „Urzędy gmin", „Sądy rejonowe") niósł dotąd przypisane atrybuty
w kilku rozłącznych plikach: grupę katalogową w `korekty/taksonomia.py`, typ
z Katalogu Podmiotów Publicznych w `korekty/identyfikatory.py`, kod gałęzi
i nazwę zastaną w `scalanie/mapa_rodzajow.json`. Rozjazd między nimi był
niewidoczny, dopóki nie zawiódł konkretny bieg. Ten pakiet zbiera atrybuty
rodzaju w jednym module `rejestr`, żeby zmiana szła w jednym miejscu.
"""
