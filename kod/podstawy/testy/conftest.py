"""Oprawa testów warstwy podstaw prawnych: baza syntetyczna i akty udawane.

Testy nie wychodzą do API Sejmu ani do Tiki. Treść aktu podstawiamy tekstem
zbudowanym tak, jak składa go Dziennik Ustaw — wraz z żywą paginą, łamaniem
wyrazu na dywizie i odnośnikiem doklejonym do numeracji, bo właśnie te trzy
rzeczy psuły wypis nazw przy pracy na prawdziwych plikach.
"""

import os
import sqlite3
import sys

import pytest

KORZEN = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(KORZEN, "kod", "podstawy"))

KARTY = (
    (1, "Sąd Rejonowy w Białymstoku", "Sądy rejonowe"),
    (2, "Sąd Rejonowy Warszawa-Śródmieście w Warszawie", "Sądy rejonowe"),
    (3, "Sąd Okręgowy w Białymstoku", "Sądy okręgowe"),
    (4, "Prokuratura Rejonowa dla Wrocławia-Fabryczna we Wrocławiu", "Prokuratury rejonowe"),
    (5, "Prokuratura Rejonowa w Nakle nad Notecią", "Prokuratury rejonowe"),
    (6, "Urząd Skarbowy w Końskich", "Urzędy skarbowe"),
    (7, "Drugi Urząd Skarbowy w Kielcach", "Urzędy skarbowe"),
    (8, "Sąd Rejonowy w Koszalinie", "Sądy rejonowe"),
)

AKT_SADY = """DZIENNIK USTAW
§ 1. Ustala się siedziby, obszary właściwości oraz zakres spraw rozpoznawanych przez sądy apelacyjne:
1) Sąd Apelacyjny w Białymstoku – obejmujący obszar właściwości sądów okręgowych.
§ 2. Ustala się siedziby, obszary właściwości oraz zakres spraw rozpoznawanych przez sądy okręgowe:
1) w obszarze właściwości Sądu Apelacyjnego w Białymstoku:
a) Sąd Okręgowy w Białymstoku – obejmujący obszar właściwości sądów rejonowych;
§ 3. Ustala się siedziby, obszary właściwości oraz zakres spraw rozpoznawanych przez sądy rejonowe:
1) w obszarze właściwości Sądu Okręgowego w Białymstoku:
a) Sąd Rejonowy w Białymstoku – dla miasta Białystok,
Dziennik Ustaw – 8 – Poz. 492
b)2) Sąd Rejonowy Warszawa-
Śródmieście w Warszawie – dla części miasta stołecznego Warszawy;
§ 3a. Ilekroć w § 3 jest mowa o sprawach z zakresu prawa cywilnego,
§ 4. Rozporządzenie wchodzi w życie z dniem 1 stycznia 2019 r.
"""

AKT_PROKURATURY = """
§ 2. Tworzy się następujące prokuratury regionalne oraz ustala ich siedziby i obszary właściwości:
1) Prokuraturę Regionalną we Wrocławiu – obejmującą obszar właściwości Prokuratur Okręgowych;
§ 3. Ustala się siedziby i obszary właściwości prokuratur okręgowych:
1) w obszarze właściwości Prokuratury Regionalnej we Wrocławiu:
a) Prokuraturę Okręgową we Wrocławiu – obejmującą obszar właściwości Prokuratur Rejonowych;
§ 4. Ustala się siedziby i obszary właściwości prokuratur rejonowych:
1) w obszarze właściwości Prokuratury Okręgowej we Wrocławiu:
a) Prokuraturę Rejonową dla Wrocławia-Fabryczna we Wrocławiu dla części miasta Wrocławia,
b) Prokuraturę Rejonową w Nakle n. Notecią dla powiatu nakielskiego;
§ 5. Rozporządzenie wchodzi w życie z dniem 4 marca 2016 r.
"""

AKT_SKARBOWE = """
Lp. Nazwa i siedziba naczelnika urzędu skarbowego Terytorialny zasięg działania
1 2 3
województwo świętokrzyskie
3016) Naczelnik Urzędu Skarbowego w Końskich powiat konecki obejmujący gminy: Fałków, Końskie
3005) Naczelnik Drugiego Urzędu Skarbowego w Kielcach część miasta na prawach powiatu – Kielce
Załącznik nr 3
§ 3. Rozporządzenie wchodzi w życie z dniem 1 marca 2017 r.
"""


@pytest.fixture
def baza(tmp_path):
    sciezka = tmp_path / "instytucje.db"
    polaczenie = sqlite3.connect(sciezka)
    polaczenie.execute("CREATE TABLE karty (id INTEGER PRIMARY KEY, nazwa TEXT, rodzaj TEXT)")
    polaczenie.executemany("INSERT INTO karty VALUES (?,?,?)", KARTY)
    polaczenie.commit()
    return polaczenie
