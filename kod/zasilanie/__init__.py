"""Zasilanie bazy zbiorami z otwartych źródeł.

Moduły w tym katalogu wczytują do bazy materiał zebrany poza potokiem
składania: rejestry, wykazy i zbiory urzędowe, których nie ma ani w drzewie
katalogowym, ani w warstwie zastanej. Każdy moduł ma funkcję
`wczytaj(baza, sciezka_jsonl)`, odporną na powtórne uruchomienie — bieg
kwartalny nie ma prawa powielić kart, które już są.
"""
