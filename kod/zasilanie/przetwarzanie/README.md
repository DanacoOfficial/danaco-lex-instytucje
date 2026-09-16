# Przetworzenie materiału źródłowego na zbiór

Skrypty, które zamieniają to, co wydają rejestry (PDF, XLS, tabele HTML), na
jednolity zbiór `jsonl` w `robocza/zrodla/2026-09-17-rozbudowa/`. Są narzędziem
pozyskania, nie częścią potoku bazy: bieg kwartalny ich nie woła, a wołać będzie
ten, kto zechce odświeżyć zbiór z nowego wydania rejestru.

Do bazy wszystkie zbiory wchodzą jedną drogą — `kod/zasilanie/wczytaj_zbiory.py`.
