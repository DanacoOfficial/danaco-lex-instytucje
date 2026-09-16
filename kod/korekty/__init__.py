"""Korekty jednorazowe nanoszone na bazę po scaleniu.

Każdy moduł naprawia jedną rodzinę wad wykrytych w audycie i wystawia dwie
funkcje: `zastosuj(baza)` nanosi poprawkę i zwraca liczby do dziennika,
`sprawdz(baza)` zwraca wykaz zastrzeżeń pozostałych po korekcie (pusty, gdy
czysto). Korekty są częścią składania bazy, nie biegu kwartalnego — bieg
kwartalny odświeża wyłącznie treść pól i niczego nie naprawia.
"""
