"""Ścieżka odwoławcza karty: dokąd, w jakim trybie, w jakim terminie.

Moduł buduje dwie tablice. `terminy_zaskarzenia` to słownik środków zaskarżenia
— przy każdym termin i przepis, z którego termin wynika. `sciezki_odwolawcze`
wiąże kartę z kolejnymi szczeblami zaskarżenia: krok pierwszy to organ drugiej
instancji, dalsze kroki to droga sądowa.

Trzy rzeczy, które odróżniają ten moduł od zgadywania:

1. Każdy wiersz niesie `podstawa_prawna` — przepis, na którym stoi. Reguły bez
   przepisu w tablicy REGULY nie ma; wszystkie przepisy zostały sprawdzone
   w tekstach jednolitych z Dziennika Ustaw, nie z pamięci.
2. Każdy wiersz niesie `pewnosc`. „z przepisu" znaczy, że ustawa wskazuje organ
   wprost i jednoznacznie. „zależne od rodzaju sprawy" znaczy, że organ drugiej
   instancji zależy od tego, w jakiej sprawie wydano rozstrzygnięcie — wtedy
   kartę opisuje kilka wariantów, a `warunek` mówi, kiedy który. „nieustalona"
   znaczy, że ścieżki nie dało się ustalić — i tak jest zapisane, zamiast
   podstawienia organu prawdopodobnego.
3. Organ terenowy wskazywany jest imiennie. Nie „SKO", lecz konkretne kolegium
   właściwe dla powiatu, w którym leży jednostka. Rozstrzyga o tym TERYT karty,
   a nie podobieństwo nazw.

Moduł nie rusza roli powiązania „jednostka odwoławcza" — ta rola opisuje
zwierzchnictwo instancyjne sądów i porządkuje ją `odwolawczosc`. Ścieżki sądów
budowane są z tych właśnie powiązań, żeby dwa moduły nie orzekały o tym samym
osobno.
"""

import sqlite3

PEWNOSC_PRZEPIS = "z przepisu"
PEWNOSC_ZALEZNA = "zależne od rodzaju sprawy"
PEWNOSC_BRAK = "nieustalona"
PEWNOSCI = (PEWNOSC_PRZEPIS, PEWNOSC_ZALEZNA, PEWNOSC_BRAK)

# Środki zaskarżenia wraz z terminem i przepisem, z którego termin wynika.
# Kolumna `liczony_od` jest osobno, bo o utracie terminu rozstrzyga nie długość,
# lecz zdarzenie, od którego termin biegnie.
TERMINY = (
    (
        "odwolanie_kpa",
        "odwołanie od decyzji",
        "14 dni",
        "od dnia doręczenia decyzji stronie, a gdy decyzję ogłoszono ustnie — od dnia ogłoszenia",
        "art. 129 § 2 k.p.a.",
        "odwołanie wnosi się za pośrednictwem organu, który wydał decyzję (art. 129 § 1 k.p.a.);"
        " przepisy szczególne mogą przewidywać inny termin (art. 129 § 3 k.p.a.)",
    ),
    (
        "zazalenie_kpa",
        "zażalenie na postanowienie",
        "7 dni",
        "od dnia doręczenia postanowienia stronie, a gdy je ogłoszono ustnie — od dnia ogłoszenia",
        "art. 141 § 2 k.p.a.",
        "zażalenie służy tylko wtedy, gdy kodeks tak stanowi (art. 141 § 1 k.p.a.)",
    ),
    (
        "odwolanie_op",
        "odwołanie od decyzji organu podatkowego",
        "14 dni",
        "od dnia doręczenia decyzji stronie",
        "art. 223 § 2 Ordynacji podatkowej",
        "odwołanie wnosi się za pośrednictwem organu, który wydał decyzję (art. 223 § 1 O.p.)",
    ),
    (
        "zazalenie_op",
        "zażalenie na postanowienie organu podatkowego",
        "7 dni",
        "od dnia doręczenia postanowienia stronie",
        "art. 236 § 2 Ordynacji podatkowej",
        "zażalenie służy tylko wtedy, gdy ustawa tak stanowi (art. 236 § 1 O.p.)",
    ),
    (
        "skarga_wsa",
        "skarga do wojewódzkiego sądu administracyjnego",
        "30 dni",
        "od dnia doręczenia skarżącemu rozstrzygnięcia w sprawie",
        "art. 53 § 1 p.p.s.a.",
        "skargę można wnieść po wyczerpaniu środków zaskarżenia (art. 52 § 1 p.p.s.a.)",
    ),
    (
        "skarga_kasacyjna_nsa",
        "skarga kasacyjna do Naczelnego Sądu Administracyjnego",
        "30 dni",
        "od dnia doręczenia stronie odpisu orzeczenia z uzasadnieniem",
        "art. 177 § 1 p.p.s.a.",
        "służy od wyroku lub postanowienia kończącego postępowanie (art. 173 § 1 p.p.s.a.)",
    ),
    (
        "apelacja_cywilna",
        "apelacja w sprawie cywilnej",
        "2 tygodnie",
        "od doręczenia stronie skarżącej wyroku z uzasadnieniem",
        "art. 369 § 1 k.p.c.",
        "przy przedłużeniu terminu sporządzenia uzasadnienia termin wynosi trzy tygodnie"
        " (art. 369 § 1[1] k.p.c.)",
    ),
    (
        "apelacja_karna",
        "apelacja w sprawie karnej",
        "14 dni",
        "od daty doręczenia wyroku z uzasadnieniem",
        "art. 445 § 1 k.p.k.",
        "wniosek o uzasadnienie składa się w terminie zawitym 7 dni od ogłoszenia wyroku"
        " (art. 422 § 1 k.p.k.)",
    ),
    (
        "skarga_kasacyjna_sn",
        "skarga kasacyjna do Sądu Najwyższego",
        "2 miesiące",
        "od dnia doręczenia orzeczenia z uzasadnieniem stronie skarżącej",
        "art. 398[5] § 1 k.p.c.",
        "służy od prawomocnego orzeczenia sądu drugiej instancji (art. 398[1] § 1 k.p.c.)"
        " i podlega ustawowym wyłączeniom przedmiotowym",
    ),
    (
        "kasacja_sn",
        "kasacja do Sądu Najwyższego",
        "30 dni",
        "od daty doręczenia orzeczenia z uzasadnieniem",
        "art. 524 § 1 k.p.k.",
        "służy od prawomocnego wyroku sądu odwoławczego kończącego postępowanie"
        " (art. 519 k.p.k.)",
    ),
    (
        "brak",
        "środka zaskarżenia nie ustalono",
        "—",
        "—",
        "—",
        "wiersz oznacza lukę w wiedzy modułu, nie brak środka zaskarżenia w prawie",
    ),
)

# Obszary właściwości samorządowych kolegiów odwoławczych wprost z rozporządzenia
# Prezesa Rady Ministrów z 17 listopada 2003 r. (Dz. U. Nr 198, poz. 1925).
# Kluczem jest kod powiatu, w którym kolegium ma siedzibę — identyfikuje kolegium
# niezależnie od numeracji kart, która przy każdym składaniu bazy bywa inna.
# Wartością są nazwy powiatów i miast na prawach powiatu w brzmieniu przepisu.
SKO_OBSZARY = {
    "0261": ("bolesławiecki", "jeleniogórski", "kamiennogórski", "lubański", "lwówecki",
             "zgorzelecki", "Jelenia Góra"),
    "0262": ("głogowski", "górowski", "jaworski", "legnicki", "lubiński", "polkowicki",
             "złotoryjski", "Legnica"),
    "0265": ("dzierżoniowski", "kłodzki", "świdnicki", "wałbrzyski", "ząbkowicki"),
    "0264": ("milicki", "oleśnicki", "oławski", "strzeliński", "średzki", "trzebnicki",
             "wołowski", "wrocławski", "Wrocław"),
    "0461": ("bydgoski", "inowrocławski", "mogileński", "nakielski", "sępoleński", "świecki",
             "tucholski", "żniński", "Bydgoszcz"),
    "0463": ("brodnicki", "chełmiński", "golubsko-dobrzyński", "grudziądzki", "toruński",
             "wąbrzeski", "Grudziądz", "Toruń"),
    "0464": ("aleksandrowski", "lipnowski", "radziejowski", "rypiński", "włocławski",
             "Włocławek"),
    "0661": ("bialski", "łukowski", "parczewski", "radzyński", "Biała Podlaska"),
    "0662": ("chełmski", "krasnostawski", "włodawski", "Chełm"),
    "0663": ("kraśnicki", "lubartowski", "lubelski", "łęczyński", "opolski", "puławski",
             "rycki", "świdnicki", "Lublin"),
    "0664": ("biłgorajski", "hrubieszowski", "janowski", "tomaszowski", "zamojski", "Zamość"),
    "0861": ("gorzowski", "międzyrzecki", "słubicki", "strzelecko-drezdenecki", "sulęciński",
             "Gorzów Wielkopolski"),
    "0862": ("krośnieński", "nowosolski", "świebodziński", "wschowski", "zielonogórski",
             "żagański", "żarski", "Zielona Góra"),
    "1061": ("brzeziński", "łęczycki", "łódzki wschodni", "pabianicki", "zgierski", "Łódź"),
    "1062": ("bełchatowski", "opoczyński", "piotrkowski", "radomszczański", "tomaszowski",
             "Piotrków Trybunalski"),
    "1014": ("łaski", "pajęczański", "poddębicki", "sieradzki", "wieluński", "wieruszowski",
             "zduńskowolski"),
    "1063": ("kutnowski", "łowicki", "rawski", "skierniewicki", "Skierniewice"),
    "1262": ("gorlicki", "limanowski", "nowosądecki", "nowotarski", "tatrzański", "Nowy Sącz"),
    "1261": ("chrzanowski", "krakowski", "miechowski", "myślenicki", "olkuski", "oświęcimski",
             "proszowicki", "suski", "wadowicki", "wielicki", "Kraków"),
    "1263": ("bocheński", "brzeski", "dąbrowski", "tarnowski", "Tarnów"),
    "1402": ("ciechanowski", "mławski", "płoński", "pułtuski", "żuromiński"),
    "1461": ("makowski", "przasnyski", "ostrołęcki", "ostrowski", "wyszkowski", "Ostrołęka"),
    "1462": ("gostyniński", "płocki", "sierpecki", "Płock"),
    "1463": ("białobrzeski", "grójecki", "kozienicki", "lipski", "przysuski", "radomski",
             "szydłowiecki", "zwoleński", "Radom"),
    "1464": ("garwoliński", "łosicki", "miński", "siedlecki", "sokołowski", "węgrowski",
             "Siedlce"),
    "1465": ("grodziski", "legionowski", "nowodworski", "otwocki", "piaseczyński", "pruszkowski",
             "sochaczewski", "warszawski zachodni", "wołomiński", "żyrardowski", "Warszawa"),
    "1661": ("brzeski", "głubczycki", "kędzierzyńsko-kozielski", "kluczborski", "krapkowicki",
             "namysłowski", "nyski", "oleski", "opolski", "prudnicki", "strzelecki", "Opole"),
    "1861": ("bieszczadzki", "brzozowski", "jasielski", "krośnieński", "leski", "sanocki",
             "Krosno"),
    "1862": ("jarosławski", "lubaczowski", "przemyski", "przeworski", "Przemyśl"),
    "1863": ("dębicki", "leżajski", "łańcucki", "ropczycko-sędziszowski", "rzeszowski",
             "strzyżowski", "Rzeszów"),
    "1864": ("kolbuszowski", "mielecki", "niżański", "stalowowolski", "tarnobrzeski",
             "Tarnobrzeg"),
    "2061": ("białostocki", "bielski", "hajnowski", "moniecki", "siemiatycki", "sokólski",
             "Białystok"),
    "2062": ("grajewski", "kolneński", "łomżyński", "wysokomazowiecki", "zambrowski", "Łomża"),
    "2063": ("augustowski", "sejneński", "suwalski", "Suwałki"),
    "2261": ("gdański", "kartuski", "kościerski", "kwidzyński", "malborski", "nowodworski",
             "pucki", "starogardzki", "sztumski", "tczewski", "wejherowski", "Gdańsk", "Gdynia",
             "Sopot"),
    "2263": ("bytowski", "chojnicki", "człuchowski", "lęborski", "słupski", "Słupsk"),
    "2461": ("bielski", "cieszyński", "pszczyński", "żywiecki", "Bielsko-Biała"),
    "2464": ("częstochowski", "kłobucki", "lubliniecki", "myszkowski", "zawierciański",
             "Częstochowa"),
    "2469": ("będziński", "bieruńsko-lędziński", "gliwicki", "mikołowski", "raciborski",
             "rybnicki", "tarnogórski", "wodzisławski", "Bytom", "Chorzów", "Dąbrowa Górnicza",
             "Gliwice", "Jastrzębie-Zdrój", "Jaworzno", "Katowice", "Mysłowice",
             "Piekary Śląskie", "Ruda Śląska", "Rybnik", "Siemianowice Śląskie", "Sosnowiec",
             "Świętochłowice", "Tychy", "Zabrze", "Żory"),
    "2661": ("buski", "jędrzejowski", "kazimierski", "kielecki", "konecki", "opatowski",
             "ostrowiecki", "pińczowski", "sandomierski", "skarżyski", "starachowicki",
             "staszowski", "włoszczowski", "Kielce"),
    "2861": ("braniewski", "elbląski", "iławski", "nowomiejski", "ostródzki", "Elbląg"),
    "2862": ("bartoszycki", "działdowski", "ełcki", "giżycki", "gołdapski", "kętrzyński",
             "lidzbarski", "mrągowski", "nidzicki", "olecki", "olsztyński", "piski",
             "szczycieński", "węgorzewski", "Olsztyn"),
    "3061": ("jarociński", "kaliski", "kępiński", "krotoszyński", "ostrowski", "ostrzeszowski",
             "pleszewski", "Kalisz"),
    "3062": ("kolski", "koniński", "słupecki", "turecki", "Konin"),
    "3063": ("gostyński", "kościański", "leszczyński", "rawicki", "wolsztyński", "Leszno"),
    "3019": ("chodzieski", "czarnkowsko-trzcianecki", "obornicki", "pilski", "wągrowiecki",
             "złotowski"),
    "3064": ("gnieźnieński", "grodziski", "międzychodzki", "nowotomyski", "poznański",
             "szamotulski", "średzki", "śremski", "wrzesiński", "Poznań"),
    "3261": ("białogardzki", "drawski", "kołobrzeski", "koszaliński", "sławieński",
             "szczecinecki", "świdwiński", "wałecki", "Koszalin"),
    "3262": ("choszczeński", "goleniowski", "gryficki", "gryfiński", "kamieński", "łobeski",
             "myśliborski", "policki", "pyrzycki", "stargardzki", "Szczecin", "Świnoujście"),
}

# Powiat zmienił nazwę po ogłoszeniu rozporządzenia; to ten sam obszar, nie nowy.
# Klucz to nazwa dzisiejsza z bazy, wartość — nazwa użyta w przepisie.
ALIASY_POWIATOW = {"karkonoski": "jeleniogórski"}

RODZAJ_SKO = "Samorządowe kolegia odwoławcze"
RODZAJ_WOJEWODA = "Urząd wojewódzki"
RODZAJ_WSA = "Sądy Administracyjne"
RODZAJ_NSA = "Naczelny Sąd Administracyjny"
RODZAJ_SN = "Sąd Najwyższy"
RODZAJ_WINB = "Wojewódzkie Inspektoraty Nadzoru Budowlanego"
RODZAJ_GINB = "Główny Urząd Nadzoru Budowlanego"
RODZAJ_WSSE = "Wojewódzkie Stacje Sanitarno-Epidemiologiczne"
RODZAJ_GIS = "Główny Inspektorat Sanitarny"
RODZAJ_IAS = "Izby administracji skarbowej"

# Ogon administracyjnosądowy — wspólny dla wszystkich ścieżek kończących się
# decyzją ostateczną organu administracji.
OGON_SADOWY = (
    ("skarga_wsa", "wsa", "art. 3 § 2 pkt 1 i art. 13 § 2 p.p.s.a.", None),
    ("skarga_kasacyjna_nsa", "nsa", "art. 173 § 1 p.p.s.a.", None),
)

_SKO_JST = (
    "art. 17 pkt 1 k.p.a. w zw. z art. 1 ust. 1 ustawy o samorządowych kolegiach odwoławczych"
)
_UWAGA_SZCZEGOLNA = (
    "kolegium jest organem wyższego stopnia, jeżeli przepisy szczególne nie stanowią inaczej"
)

# Reguły: rodzaj karty → warianty ścieżki. Wariant to (warunek, pewność, kroki),
# krok to (tryb, organ, podstawa prawna, uwaga). Organ „wsa", „sko", „wojewoda",
# „winb", „wsse", „ias" rozstrzyga się terytorialnie; „nsa", „sn", „ginb", „gis"
# to organy krajowe; „ten_sam" to organ, który wydał rozstrzygnięcie.
REGULY: dict[str, tuple] = {
    "Urzędy gmin": (
        (
            "sprawa indywidualna należąca do właściwości gminy, rozstrzygana w trybie k.p.a.",
            PEWNOSC_ZALEZNA,
            (("odwolanie_kpa", "sko", _SKO_JST, _UWAGA_SZCZEGOLNA),) + OGON_SADOWY,
        ),
        (
            "sprawa podatkowa — podatki i opłaty lokalne, w których wójt (burmistrz, prezydent"
            " miasta) jest organem podatkowym pierwszej instancji",
            PEWNOSC_ZALEZNA,
            (("odwolanie_op", "sko", "art. 13 § 1 pkt 3 Ordynacji podatkowej", None),)
            + OGON_SADOWY,
        ),
        (
            "sprawa, w której przepis szczególny wskazuje wojewodę jako organ wyższego stopnia",
            PEWNOSC_ZALEZNA,
            (
                (
                    "odwolanie_kpa",
                    "wojewoda",
                    "art. 17 pkt 1 k.p.a. — zastrzeżenie „chyba że ustawy szczególne stanowią"
                    " inaczej”",
                    "baza nie rozstrzyga, które kategorie spraw obejmuje to zastrzeżenie;"
                    " organ właściwy podaje pouczenie w samym rozstrzygnięciu",
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Urzędy dzielnic": (
        (
            "sprawa indywidualna należąca do właściwości gminy, rozstrzygana w trybie k.p.a.",
            PEWNOSC_ZALEZNA,
            (
                (
                    "odwolanie_kpa",
                    "sko",
                    _SKO_JST,
                    "decyzje burmistrza dzielnicy zapadają z upoważnienia prezydenta miasta;"
                    " organem pierwszej instancji pozostaje organ gminy",
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Urzędy miast na prawach powiatu": (
        (
            "sprawa indywidualna należąca do właściwości gminy albo powiatu, rozstrzygana"
            " w trybie k.p.a.",
            PEWNOSC_ZALEZNA,
            (("odwolanie_kpa", "sko", _SKO_JST, _UWAGA_SZCZEGOLNA),) + OGON_SADOWY,
        ),
        (
            "sprawa podatkowa, w której prezydent miasta jest organem podatkowym pierwszej"
            " instancji",
            PEWNOSC_ZALEZNA,
            (("odwolanie_op", "sko", "art. 13 § 1 pkt 3 Ordynacji podatkowej", None),)
            + OGON_SADOWY,
        ),
        (
            "sprawa z zakresu administracji architektoniczno-budowlanej — m.in. pozwolenie na"
            " budowę, sprzeciw wobec zgłoszenia",
            PEWNOSC_ZALEZNA,
            (
                (
                    "odwolanie_kpa",
                    "wojewoda",
                    "art. 82 ust. 3 Prawa budowlanego w zw. z art. 92 ust. 1 pkt 2 i ust. 2"
                    " ustawy o samorządzie powiatowym",
                    "prezydent miasta na prawach powiatu wykonuje zadania starosty",
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Starostwa powiatowe": (
        (
            "sprawa indywidualna należąca do właściwości powiatu, rozstrzygana w trybie k.p.a.",
            PEWNOSC_ZALEZNA,
            (("odwolanie_kpa", "sko", _SKO_JST, _UWAGA_SZCZEGOLNA),) + OGON_SADOWY,
        ),
        (
            "sprawa z zakresu administracji architektoniczno-budowlanej — m.in. pozwolenie na"
            " budowę, sprzeciw wobec zgłoszenia",
            PEWNOSC_ZALEZNA,
            (("odwolanie_kpa", "wojewoda", "art. 82 ust. 3 Prawa budowlanego", None),)
            + OGON_SADOWY,
        ),
        (
            "sprawa podatkowa, w której starosta jest organem podatkowym pierwszej instancji",
            PEWNOSC_ZALEZNA,
            (("odwolanie_op", "sko", "art. 13 § 1 pkt 3 Ordynacji podatkowej", None),)
            + OGON_SADOWY,
        ),
    ),
    "Urzędy stanu cywilnego": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_kpa",
                    "wojewoda",
                    "art. 11 ust. 2 ustawy — Prawo o aktach stanu cywilnego",
                    "wojewoda jest organem odwoławczym od decyzji z zakresu rejestracji stanu"
                    " cywilnego, także gdy wydał je kierownik urzędu stanu cywilnego",
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Ośrodki pomocy społecznej": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_kpa",
                    "sko",
                    "art. 110 ust. 7 ustawy o pomocy społecznej w zw. z art. 17 pkt 1 k.p.a.",
                    "kierownik ośrodka wydaje decyzje z upoważnienia wójta (burmistrza,"
                    " prezydenta miasta); organem pierwszej instancji jest organ gminy",
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Centra usług społecznych": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_kpa",
                    "sko",
                    "art. 110 ust. 8a ustawy o pomocy społecznej w zw. z art. 26 ustawy"
                    " o realizowaniu usług społecznych przez centrum usług społecznych"
                    " i art. 17 pkt 1 k.p.a.",
                    None,
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Powiatowe Centra Pomocy Rodzinie": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_kpa",
                    "sko",
                    "art. 112 ust. 5 ustawy o pomocy społecznej w zw. z art. 17 pkt 1 k.p.a.",
                    "decyzje wydaje starosta albo z jego upoważnienia kierownik centrum",
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Powiatowe inspektoraty nadzoru budowlanego": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (("odwolanie_kpa", "winb", "art. 83 ust. 2 Prawa budowlanego", None),) + OGON_SADOWY,
        ),
    ),
    "Wojewódzkie Inspektoraty Nadzoru Budowlanego": (
        (
            "rozstrzygnięcie wydane przez wojewódzkiego inspektora w pierwszej instancji"
            " (art. 83 ust. 3 Prawa budowlanego)",
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_kpa",
                    "ginb",
                    "art. 17 pkt 3 k.p.a. w zw. z art. 88 ust. 1 Prawa budowlanego",
                    "Prawo budowlane nie nazywa Głównego Inspektora organem wyższego stopnia"
                    " wprost; wynika to z jego pozycji organu nadrzędnego",
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Powiatowe stacje sanitarno-epidemiologiczne": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_kpa",
                    "wsse",
                    "art. 12 ust. 2 pkt 1 ustawy o Państwowej Inspekcji Sanitarnej",
                    None,
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Graniczne Stacje Sanitarno-Epidemiologiczne": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_kpa",
                    "wsse",
                    "art. 12 ust. 2 pkt 1 ustawy o Państwowej Inspekcji Sanitarnej",
                    "przepis wskazuje państwowego wojewódzkiego inspektora sanitarnego; kartę"
                    " wiąże się z inspektorem województwa, w którym leży przejście graniczne",
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Wojewódzkie Stacje Sanitarno-Epidemiologiczne": (
        (
            "rozstrzygnięcie wydane przez państwowego wojewódzkiego inspektora sanitarnego"
            " w pierwszej instancji",
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_kpa",
                    "gis",
                    "art. 12 ust. 2 pkt 2 ustawy o Państwowej Inspekcji Sanitarnej",
                    None,
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Urzędy skarbowe": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_op",
                    "ias",
                    "art. 13 § 1 pkt 2 lit. a Ordynacji podatkowej",
                    None,
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Wojewódzkie urzędy skarbowe": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (("odwolanie_op", "ias", "art. 13 § 1 pkt 2 lit. a Ordynacji podatkowej", None),)
            + OGON_SADOWY,
        ),
    ),
    "Urzędy celno-skarbowe": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_op",
                    "ias",
                    "art. 13 § 1 pkt 2 lit. a Ordynacji podatkowej",
                    None,
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Izby administracji skarbowej": (
        (
            "rozstrzygnięcie wydane przez dyrektora izby w pierwszej instancji",
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_op",
                    "ten_sam",
                    "art. 13 § 1 pkt 2 lit. c Ordynacji podatkowej",
                    "odwołanie rozpatruje ten sam organ, który wydał decyzję w pierwszej"
                    " instancji",
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Powiatowe Urzędy Pracy": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_kpa",
                    "wojewoda",
                    "art. 31 pkt 2 ustawy o rynku pracy i służbach zatrudnienia",
                    "decyzje wydaje starosta albo z jego upoważnienia dyrektor urzędu pracy",
                ),
            )
            + OGON_SADOWY,
        ),
    ),
    "Powiatowe Urzędy Pracy - filie": (
        (
            None,
            PEWNOSC_PRZEPIS,
            (
                (
                    "odwolanie_kpa",
                    "wojewoda",
                    "art. 31 pkt 2 ustawy o rynku pracy i służbach zatrudnienia",
                    "filia nie jest odrębnym organem; rozstrzygnięcie pochodzi od starosty",
                ),
            )
            + OGON_SADOWY,
        ),
    ),
}

# Nazwa rodzaju miejskich ośrodków bywa zapisana z „Rodziny" albo z „Rodzinie";
# obie postaci wskazują ten sam byt, a reguła jest ta sama co dla ośrodków gminnych.
REGULY["Miejskie Ośrodki Pomocy Społecznej/Miejskie Ośrodki Pomocy Rodziny"] = REGULY[
    "Ośrodki pomocy społecznej"
]
REGULY["Miejskie Ośrodki Pomocy Społecznej/Miejskie Ośrodki Pomocy Rodzinie"] = REGULY[
    "Ośrodki pomocy społecznej"
]

# Ścieżki sądów budowane z powiązań instancyjnych. Klucz to rodzaj sądu niższego,
# wartość — warianty: (warunek, tryb zaskarżenia, podstawa, tryb kasacyjny,
# organ kasacyjny, podstawa kasacyjna).
REGULY_SADOWE: dict[str, tuple] = {
    "Sądy rejonowe": (
        ("sprawa cywilna", "apelacja_cywilna", "art. 367 § 2 k.p.c.",
         "skarga_kasacyjna_sn", "sn", "art. 398[1] § 1 k.p.c."),
        # Art. 24 § 2 k.p.k. — sąd okręgowy rozpoznaje środki odwoławcze od
        # orzeczeń sądu rejonowego. Wcześniej stał tu art. 25 § 3, który mówi
        # o czym innym: o przekazaniu sprawy sądowi okręgowemu jako sądowi
        # pierwszej instancji ze względu na jej wagę. Przy 320 kartach sądów
        # rejonowych wskazywaliśmy więc przepis, który nie dotyczy odwołania.
        ("sprawa karna", "apelacja_karna", "art. 24 § 2 k.p.k.",
         "kasacja_sn", "sn", "art. 519 k.p.k."),
    ),
    "Sądy okręgowe": (
        ("sprawa cywilna rozpoznana przez sąd okręgowy w pierwszej instancji",
         "apelacja_cywilna", "art. 367 § 2 k.p.c.",
         "skarga_kasacyjna_sn", "sn", "art. 398[1] § 1 k.p.c."),
        ("sprawa karna rozpoznana przez sąd okręgowy w pierwszej instancji",
         "apelacja_karna", "art. 26 k.p.k.",
         "kasacja_sn", "sn", "art. 519 k.p.k."),
    ),
    "Sądy apelacyjne": (
        ("sprawa cywilna", "skarga_kasacyjna_sn", "art. 398[1] § 1 k.p.c.", None, None, None),
        ("sprawa karna", "kasacja_sn", "art. 519 k.p.k.", None, None, None),
    ),
    "Wojskowe sądy garnizonowe": (
        (None, "apelacja_karna", "art. 654 § 3 k.p.k.", "kasacja_sn", "sn", "art. 519 k.p.k."),
    ),
    "Wojskowe sądy okręgowe": (
        ("orzeczenie wydane przez wojskowy sąd okręgowy w pierwszej instancji",
         "apelacja_karna", "art. 655 § 1 pkt 1 k.p.k.", None, None, None),
    ),
}

ROLA_ODWOLAWCZA = "jednostka odwoławcza"


def _teryt(teryt_jednostki, teryt_siedziby):
    """TERYT karty: najpierw obszar jednostki, potem adres siedziby."""
    for wartosc in (teryt_jednostki, teryt_siedziby):
        oczyszczone = (wartosc or "").strip()
        if len(oczyszczone) >= 4 and oczyszczone[:4].isdigit():
            return oczyszczone
    return ""


def _organy_wojewodzkie(baza, rodzaj):
    """Organ danego rodzaju dla każdego województwa, wskazany przez właściwość.

    Świadomie nie sięgamy po adres siedziby: kilka rodzajów ma w bazie karty
    zapasowe bez adresu i karty delegatur w tym samym mieście. Wpis właściwości
    o rodzaju „województwo" jest jednoznaczny i pochodzi od wydawcy danych.
    """
    wynik = {}
    for kod_surowy, kartoteka, nazwa in baza.execute(
        """
        SELECT w.teryt, k.id, k.nazwa
          FROM wlasciwosc AS w JOIN karty AS k ON k.id = w.instytucja_id
         WHERE k.rodzaj = ? AND w.rodzaj_obszaru = 'województwo'
        """,
        (rodzaj,),
    ):
        kod = (kod_surowy or "").strip()[:2]
        if len(kod) == 2 and kod not in wynik:
            wynik[kod] = (kartoteka, nazwa)
    return wynik


def _organ_krajowy(baza, rodzaj):
    """Jedyna karta danego rodzaju; przy innej liczbie kart — brak wskazania."""
    karty = baza.execute("SELECT id, nazwa FROM karty WHERE rodzaj = ?", (rodzaj,)).fetchall()
    return karty[0] if len(karty) == 1 else None


def _powiaty_bazy(baza):
    """Kod powiatu → nazwa powiatu, wedle przewagi wystąpień w kartach."""
    licznik: dict = {}
    for kod, nazwa, ile in baza.execute(
        """
        SELECT substr(COALESCE(NULLIF(teryt_jednostki, ''), teryt_siedziby), 1, 4),
               powiat, COUNT(*)
          FROM karty
         WHERE COALESCE(NULLIF(teryt_jednostki, ''), teryt_siedziby) <> ''
           AND powiat IS NOT NULL AND powiat <> ''
         GROUP BY 1, 2
        """
    ):
        if not kod or not kod.isdigit():
            continue
        poprzednie = licznik.get(kod)
        if poprzednie is None or ile > poprzednie[1]:
            licznik[kod] = (nazwa.strip(), ile)
    return {kod: nazwa for kod, (nazwa, _) in licznik.items()}


def _sko_wg_powiatu(baza):
    """Kod powiatu → karta kolegium właściwego dla tego powiatu.

    Zwraca też wykaz nazw z rozporządzenia, którym nie odpowiada żaden powiat
    w bazie — to sygnał, że nazwa powiatu w bazie odbiega od brzmienia przepisu
    i przypisanie mogłoby po cichu wypaść.
    """
    powiaty = _powiaty_bazy(baza)
    wedle_wojewodztwa: dict = {}
    for kod, nazwa in powiaty.items():
        klucz = ALIASY_POWIATOW.get(nazwa, nazwa)
        wedle_wojewodztwa.setdefault(kod[:2], {}).setdefault(klucz.casefold(), kod)

    kolegia = {}
    for kartoteka, nazwa, teryt_jednostki, teryt_siedziby in baza.execute(
        "SELECT id, nazwa, teryt_jednostki, teryt_siedziby FROM karty WHERE rodzaj = ?",
        (RODZAJ_SKO,),
    ):
        kod = _teryt(teryt_jednostki, teryt_siedziby)[:4]
        if kod in SKO_OBSZARY:
            kolegia[kod] = (kartoteka, nazwa)

    przypisanie = {}
    nietrafione = []
    for siedziba, obszar in SKO_OBSZARY.items():
        kolegium = kolegia.get(siedziba)
        if kolegium is None:
            nietrafione.append("brak karty kolegium o siedzibie w powiecie %s" % siedziba)
            continue
        nazwy = wedle_wojewodztwa.get(siedziba[:2], {})
        for pozycja in obszar:
            kod = nazwy.get(pozycja.casefold())
            if kod is None:
                nietrafione.append(
                    "powiat „%s” z rozporządzenia nie odpowiada żadnemu powiatowi"
                    " w województwie %s" % (pozycja, siedziba[:2])
                )
                continue
            przypisanie[kod] = kolegium
    return przypisanie, sorted(set(nietrafione))


def _przygotuj_tablice(baza):
    baza.execute(
        """
        CREATE TABLE IF NOT EXISTS terminy_zaskarzenia (
            tryb TEXT PRIMARY KEY, nazwa TEXT NOT NULL, termin TEXT NOT NULL,
            liczony_od TEXT NOT NULL, podstawa_prawna TEXT NOT NULL, uwaga TEXT
        ) WITHOUT ROWID
        """
    )
    baza.execute(
        """
        CREATE TABLE IF NOT EXISTS sciezki_odwolawcze (
            id INTEGER PRIMARY KEY,
            instytucja_id INTEGER NOT NULL,
            wariant INTEGER NOT NULL,
            krok INTEGER NOT NULL,
            warunek TEXT,
            tryb TEXT NOT NULL,
            organ_id INTEGER,
            organ_nazwa TEXT NOT NULL,
            podstawa_prawna TEXT NOT NULL,
            pewnosc TEXT NOT NULL,
            uwaga TEXT
        )
        """
    )
    # Jeden krok jednego wariantu ma istnieć raz. Bez tego warunku karta
    # dostawała ścieżkę podwójnie, gdy trafiła do dwóch reguł naraz — a wtedy
    # czytelnik widzi każdy krok odwołania dwa razy i nie wie, czy to pomyłka,
    # czy dwie różne drogi.
    baza.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS i_sciezki_jednoznacznie"
        " ON sciezki_odwolawcze(instytucja_id, wariant, krok, tryb)"
    )
    baza.execute(
        "CREATE INDEX IF NOT EXISTS i_sciezki_inst"
        " ON sciezki_odwolawcze(instytucja_id, wariant, krok)"
    )


def zastosuj(baza):
    """Buduje ścieżki odwoławcze od zera. Zwraca słownik liczb do dziennika."""
    _przygotuj_tablice(baza)
    baza.execute("DELETE FROM sciezki_odwolawcze")
    baza.execute("DELETE FROM terminy_zaskarzenia")
    baza.executemany(
        "INSERT INTO terminy_zaskarzenia(tryb, nazwa, termin, liczony_od, podstawa_prawna, uwaga)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        TERMINY,
    )

    sko, nietrafione = _sko_wg_powiatu(baza)
    terenowe = {
        "sko": None,
        "wojewoda": _organy_wojewodzkie(baza, RODZAJ_WOJEWODA),
        "wsa": _organy_wojewodzkie(baza, RODZAJ_WSA),
        "winb": _organy_wojewodzkie(baza, RODZAJ_WINB),
        "wsse": _organy_wojewodzkie(baza, RODZAJ_WSSE),
        "ias": _organy_wojewodzkie(baza, RODZAJ_IAS),
    }
    krajowe = {
        "nsa": _organ_krajowy(baza, RODZAJ_NSA),
        "sn": _organ_krajowy(baza, RODZAJ_SN),
        "ginb": _organ_krajowy(baza, RODZAJ_GINB),
        "gis": _organ_krajowy(baza, RODZAJ_GIS),
    }

    liczby = {
        "wierszy": 0,
        "kart_ze_sciezka": 0,
        "kart_nieustalonych": 0,
        "przypisan_z_przepisu": 0,
        "przypisan_zaleznych": 0,
        "kolegiow_wskazanych": 0,
        "powiatow_bez_kolegium": 0,
        "nietrafione_nazwy_powiatow": len(nietrafione),
    }
    wiersze = []

    def organ(klucz, kod_powiatu, karta_wlasna, nazwa_wlasna):
        """Rozwiązuje wskazanie organu na parę (id karty, nazwa) albo None."""
        if klucz == "ten_sam":
            return (karta_wlasna, nazwa_wlasna)
        if klucz == "sko":
            return sko.get(kod_powiatu)
        if klucz in krajowe:
            return krajowe[klucz]
        odwzorowanie = terenowe.get(klucz)
        return odwzorowanie.get(kod_powiatu[:2]) if odwzorowanie else None

    administracyjne = tuple(sorted(REGULY))
    for kartoteka, nazwa, rodzaj, teryt_jednostki, teryt_siedziby in baza.execute(
        "SELECT id, nazwa, rodzaj, teryt_jednostki, teryt_siedziby FROM karty WHERE rodzaj IN (%s)"
        % ",".join("?" * len(administracyjne)),
        administracyjne,
    ):
        warianty = REGULY[rodzaj]
        kod = _teryt(teryt_jednostki, teryt_siedziby)[:4]
        ma_sciezke = False
        for numer, (warunek, pewnosc, kroki) in enumerate(warianty, start=1):
            ustalone: list = []
            for krok, (tryb, klucz, podstawa, uwaga) in enumerate(kroki, start=1):
                cel = organ(klucz, kod, kartoteka, nazwa)
                if cel is None:
                    ustalone = []
                    break
                ustalone.append((krok, tryb, cel, podstawa, uwaga))
            if not ustalone:
                continue
            ma_sciezke = True
            for krok, tryb, (cel_id, cel_nazwa), podstawa, uwaga in ustalone:
                wiersze.append(
                    (kartoteka, numer, krok, warunek, tryb, cel_id, cel_nazwa, podstawa,
                     pewnosc, uwaga)
                )
                if pewnosc == PEWNOSC_PRZEPIS:
                    liczby["przypisan_z_przepisu"] += 1
                elif pewnosc == PEWNOSC_ZALEZNA:
                    liczby["przypisan_zaleznych"] += 1
        if ma_sciezke:
            liczby["kart_ze_sciezka"] += 1
        else:
            # Karta objęta regułą, której nie dało się rozwiązać terytorialnie —
            # najczęściej brak TERYT albo powiat spoza obszarów rozporządzenia.
            wiersze.append(
                (kartoteka, 1, 1, None, "brak", None, "organu nie ustalono",
                 "—", PEWNOSC_BRAK,
                 "reguła dla tego rodzaju istnieje, ale nie udało się wskazać jednostki"
                 " właściwej dla obszaru karty — sprawdź TERYT karty")
            )
            liczby["kart_nieustalonych"] += 1

    # Sądy: kierunek instancyjny bierzemy z powiązań, żeby nie budować drugiej,
    # rozjeżdżającej się z pierwszą mapy zwierzchnictwa sądów.
    for kartoteka, rodzaj, cel_id, cel_nazwa in baza.execute(
        """
        SELECT k.id, k.rodzaj, p.cel_id, COALESCE(c.nazwa, p.cel_nazwa)
          FROM powiazania AS p
          JOIN karty AS k ON k.id = p.instytucja_id
          LEFT JOIN karty AS c ON c.id = p.cel_id
         WHERE p.rola = ?
        """,
        (ROLA_ODWOLAWCZA,),
    ):
        warianty_sadowe = REGULY_SADOWE.get(rodzaj)
        if not warianty_sadowe or cel_nazwa is None:
            continue
        pewnosc = PEWNOSC_ZALEZNA if len(warianty_sadowe) > 1 else PEWNOSC_PRZEPIS
        for numer, (warunek, tryb, podstawa, tryb_kas, klucz_kas, podstawa_kas) in enumerate(
            warianty_sadowe, start=1
        ):
            wiersze.append(
                (kartoteka, numer, 1, warunek, tryb, cel_id, cel_nazwa, podstawa, pewnosc,
                 "środek służy od orzeczeń wydanych w pierwszej instancji")
            )
            if pewnosc == PEWNOSC_PRZEPIS:
                liczby["przypisan_z_przepisu"] += 1
            else:
                liczby["przypisan_zaleznych"] += 1
            if tryb_kas is None:
                continue
            cel_kas = krajowe.get(klucz_kas)
            if cel_kas is None:
                continue
            wiersze.append(
                (kartoteka, numer, 2, warunek, tryb_kas, cel_kas[0], cel_kas[1], podstawa_kas,
                 pewnosc, "środek nadzwyczajny, obwarowany ustawowymi wyłączeniami")
            )

    # Ta sama karta bywa dopasowana dwiema regułami do tego samego kroku tego
    # samego wariantu — wtedy druga reguła nie wnosi nic nowego, a wpis się
    # powtarza. Liczymy takie zbiegi, żeby było wiadomo, że zachodzą, i
    # wstawiamy z `OR REPLACE`: bieg korekt musi dać się powtórzyć, a złamanie
    # warunku jednoznaczności przerywało cały łańcuch.
    klucze = set()
    for wiersz in wiersze:
        odcisk = (wiersz[0], wiersz[1], wiersz[2], wiersz[4])
        if odcisk in klucze:
            liczby["zbiegi_regul"] = liczby.get("zbiegi_regul", 0) + 1
        klucze.add(odcisk)
    baza.executemany(
        """
        INSERT OR REPLACE INTO sciezki_odwolawcze
            (instytucja_id, wariant, krok, warunek, tryb, organ_id, organ_nazwa,
             podstawa_prawna, pewnosc, uwaga)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        wiersze,
    )
    liczby["wierszy"] = len(wiersze)
    liczby["kart_ze_sciezka"] = baza.execute(
        "SELECT COUNT(DISTINCT instytucja_id) FROM sciezki_odwolawcze WHERE pewnosc <> ?",
        (PEWNOSC_BRAK,),
    ).fetchone()[0]
    liczby["kolegiow_wskazanych"] = len({cel[0] for cel in sko.values()})
    liczby["powiatow_bez_kolegium"] = len(set(_powiaty_bazy(baza)) - set(sko))
    return liczby


def sprawdz(baza):
    """Zwraca wykaz zastrzeżeń; pusty znaczy, że tablica jest wewnętrznie spójna."""
    zastrzezenia = []
    try:
        baza.execute("SELECT 1 FROM sciezki_odwolawcze LIMIT 1").fetchone()
    except sqlite3.OperationalError:
        return ["tablica sciezki_odwolawcze nie powstała"]

    braki = baza.execute(
        """
        SELECT COUNT(*) FROM sciezki_odwolawcze
         WHERE podstawa_prawna IS NULL OR trim(podstawa_prawna) = ''
            OR (podstawa_prawna = '—' AND pewnosc <> ?)
        """,
        (PEWNOSC_BRAK,),
    ).fetchone()[0]
    if braki:
        zastrzezenia.append("wierszy bez podstawy prawnej: %d" % braki)

    for pewnosc, ile in baza.execute(
        "SELECT pewnosc, COUNT(*) FROM sciezki_odwolawcze GROUP BY pewnosc"
    ):
        if pewnosc not in PEWNOSCI:
            zastrzezenia.append("nieznane oznaczenie pewności „%s” (%d wierszy)" % (pewnosc, ile))

    sieroty = baza.execute(
        """
        SELECT COUNT(*) FROM sciezki_odwolawcze AS s
         WHERE s.organ_id IS NOT NULL
           AND NOT EXISTS (SELECT 1 FROM karty AS k WHERE k.id = s.organ_id)
        """
    ).fetchone()[0]
    if sieroty:
        zastrzezenia.append("wskazań na nieistniejącą kartę organu: %d" % sieroty)

    bez_organu = baza.execute(
        "SELECT COUNT(*) FROM sciezki_odwolawcze WHERE organ_id IS NULL AND pewnosc <> ?",
        (PEWNOSC_BRAK,),
    ).fetchone()[0]
    if bez_organu:
        zastrzezenia.append("przypisań bez wskazanej karty organu: %d" % bez_organu)

    # Odwołanie do samego siebie ma jedną dopuszczoną postać — dyrektor izby
    # administracji skarbowej rozpatruje odwołanie od własnej decyzji pierwszej
    # instancji. Każdy inny taki wiersz jest błędem kierunku.
    petle = baza.execute(
        """
        SELECT COUNT(*) FROM sciezki_odwolawcze AS s JOIN karty AS k ON k.id = s.instytucja_id
         WHERE s.organ_id = s.instytucja_id AND k.rodzaj <> ?
        """,
        (RODZAJ_IAS,),
    ).fetchone()[0]
    if petle:
        zastrzezenia.append("ścieżek prowadzących do organu, który wydał rozstrzygnięcie: %d" % petle)

    osierocone_tryby = baza.execute(
        """
        SELECT COUNT(*) FROM sciezki_odwolawcze AS s
         WHERE NOT EXISTS (SELECT 1 FROM terminy_zaskarzenia AS t WHERE t.tryb = s.tryb)
        """
    ).fetchone()[0]
    if osierocone_tryby:
        zastrzezenia.append("wierszy z trybem spoza słownika terminów: %d" % osierocone_tryby)

    # Nazwa z rozporządzenia bez odpowiednika w bazie sama w sobie nie szkodzi —
    # baza niepełna po prostu nie ma tego powiatu. Szkodzi dopiero powiat, który
    # w bazie jest, a kolegium nie dostał: wtedy karta zostaje bez ścieżki.
    bez_kolegium = sorted(set(_powiaty_bazy(baza)) - set(_sko_wg_powiatu(baza)[0]))
    if bez_kolegium:
        zastrzezenia.append(
            "powiaty bez przypisanego kolegium (%d): %s"
            % (len(bez_kolegium), ", ".join(bez_kolegium))
        )

    return zastrzezenia
