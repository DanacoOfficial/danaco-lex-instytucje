"""Słownik rodzajów: po co człowiek idzie do instytucji tego rodzaju.

Drzewo katalogowe podaje nazwy rodzajów — 189 pozycji w brzmieniu urzędowym.
Nazwa urzędowa wystarcza człowiekowi, który wie, czego szuka, ale nie wystarcza
asystentowi, który ma odgadnąć rodzaj ze zdania „gdzie wyrobię dowód" albo
„kto rozpozna moje odwołanie od decyzji o warunkach zabudowy". Ten słownik
dokłada do każdego rodzaju dwie rzeczy:

* **sprawy** — po co się tam idzie, w słowach, jakimi mówi petent, nie ustawa;
* **potocznie** — nazwy, którymi ludzie nazywają tę instytucję, łącznie
  z nazwami nieurzędowymi („magistrat", „skarbówka", „sanepid").

Słownik jest **częścią zasobu**, nie ozdobą asystenta: wchodzi do bazy tablicą
`opisy_rodzajow` i idzie z nią do każdego, kto bazę dostanie. Dzięki temu
asystent na platformie nie musi wiedzieć nic o polskiej administracji — pyta
bazę, a baza mu mówi, czego szukać.

Zasada redakcyjna: opis mówi, **co załatwisz**, a nie czym instytucja jest.
„Urząd gminy" opisany jako „organ wykonawczy gminy" nikomu nie pomaga; opisany
jako „dowód osobisty, meldunek, podatek od nieruchomości, śmieci, warunki
zabudowy" — pomaga od razu.
"""

# rodzaj z katalogu → (sprawy, nazwy potoczne)
OPISY = {
    # ——— Administracja terenowa i samorząd ———
    "Urzędy gmin": (
        "dowód osobisty, meldunek, podatek od nieruchomości i rolny, odpady, "
        "warunki zabudowy, zezwolenie na alkohol, dodatek mieszkaniowy, "
        "wycinka drzew, rejestr wyborców",
        ("urząd gminy", "gmina", "wójt", "urząd miasta", "burmistrz", "magistrat",
         "urząd miasta i gminy")),
    "Urzędy miast na prawach powiatu": (
        "sprawy gminne i powiatowe w jednym urzędzie: dowód, meldunek, prawo jazdy, "
        "rejestracja pojazdu, pozwolenie na budowę, podatki lokalne",
        ("prezydent miasta", "magistrat", "ratusz", "urząd miejski")),
    "Urzędy dzielnic": (
        "sprawy mieszkańca załatwiane w dzielnicy dużego miasta — meldunek, dowód, "
        "sprawy lokalowe, dodatki",
        ("urząd dzielnicy", "delegatura", "ratusz dzielnicowy")),
    "Starostwa powiatowe": (
        "prawo jazdy, rejestracja i wyrejestrowanie pojazdu, pozwolenie na budowę, "
        "geodezja i ewidencja gruntów, karta wędkarska, orzeczenie o "
        "niepełnosprawności przez zespół powiatowy",
        ("starostwo", "starosta", "powiat", "wydział komunikacji")),
    "Urząd wojewódzki": (
        "legalizacja pobytu i praca cudzoziemca, paszport, obywatelstwo, "
        "odwołania od decyzji starosty i wójta, zezwolenia na broń przez Policję",
        ("wojewoda", "urząd wojewódzki", "wydział spraw obywatelskich",
         "wydział cudzoziemców")),
    "Urzędy marszałkowskie": (
        "dofinansowania i fundusze europejskie w regionie, drogi wojewódzkie, "
        "zezwolenia środowiskowe, opłaty za korzystanie ze środowiska",
        ("marszałek", "urząd marszałkowski", "samorząd województwa")),
    "Urzędy stanu cywilnego": (
        "akt urodzenia, małżeństwa i zgonu, odpisy aktów, ślub cywilny, "
        "zmiana imienia i nazwiska, uznanie ojcostwa",
        ("USC", "urząd stanu cywilnego", "akty stanu cywilnego")),
    "Samorządowe kolegia odwoławcze": (
        "odwołanie od decyzji wójta, burmistrza, prezydenta i starosty — "
        "podatki lokalne, świadczenia, warunki zabudowy, opłaty",
        ("SKO", "kolegium odwoławcze", "kolegium")),
    "Regionalne izby obrachunkowe": (
        "nadzór nad finansami gmin i powiatów, opinie o budżetach, "
        "skargi na gospodarkę finansową samorządu",
        ("RIO", "izba obrachunkowa")),
    "Urzędy centralne": (
        "sprawy załatwiane przez urząd o zasięgu krajowym — rejestry centralne, "
        "nadzór, decyzje w pierwszej instancji dla całego kraju",
        ("urząd centralny", "główny inspektorat", "agencja")),
    "Ministerstwa": (
        "sprawy resortowe, odwołania od decyzji organów centralnych, "
        "petycje i wnioski o informację publiczną do resortu",
        ("ministerstwo", "resort", "minister")),
    "Agencje państwowe": (
        "programy wsparcia, dopłaty i zadania zlecone państwa prowadzone przez agencję",
        ("agencja", "agencja rządowa")),
    "Archiwa państwowe": (
        "kwerenda archiwalna, akta osobowe zlikwidowanych zakładów pracy, "
        "dokumenty do emerytury, poszukiwania genealogiczne",
        ("archiwum", "archiwum państwowe")),
    "Kuratoria oświaty": (
        "nadzór nad szkołami, skarga na szkołę, awans zawodowy nauczyciela, "
        "sprawy rekrutacji i obowiązku szkolnego",
        ("kuratorium", "kurator oświaty")),
    "Wojewódzkie urzędy ochrony zabytków": (
        "pozwolenie na prace przy zabytku, wpis do rejestru zabytków, "
        "zalecenia konserwatorskie",
        ("konserwator zabytków", "WUOZ", "wojewódzki konserwator")),
    "Inspekcja geodezyjna i kartograficzna": (
        "nadzór nad geodezją, skargi na prace geodezyjne, ewidencja gruntów",
        ("inspekcja geodezyjna", "WINGiK")),
    "Urzędy miar": (
        "legalizacja wag i mierników, wzorcowanie, zatwierdzenie typu przyrządu",
        ("urząd miar", "okręgowy urząd miar", "obwodowy urząd miar")),
    "Straże gminne i miejskie": (
        "wykroczenia porządkowe, parkowanie, zgłoszenie uciążliwości, mandaty",
        ("straż miejska", "straż gminna")),
    "Wojskowe centra rekrutacji": (
        "kwalifikacja wojskowa, powołanie, służba dobrowolna, książeczka wojskowa",
        ("WCR", "WKU", "wojskowa komenda uzupełnień")),
    "Izby morskie": (
        "orzekanie w sprawach wypadków morskich",
        ("izba morska",)),
    "Urzędy morskie": (
        "sprawy żeglugi i pasa nadbrzeżnego, pozwolenia na obszarach morskich",
        ("urząd morski",)),
    "Urzędy żeglugi śródlądowej": (
        "uprawnienia żeglugowe, bezpieczeństwo żeglugi na wodach śródlądowych",
        ("urząd żeglugi śródlądowej",)),
    "Najwyższa Izba Kontroli": (
        "zgłoszenie nieprawidłowości w wydatkowaniu środków publicznych, "
        "wyniki kontroli",
        ("NIK", "izba kontroli")),
    "IPN Komisja Ścigania Zbrodni przeciwko Narodowi Polskiemu": (
        "wniosek o udostępnienie akt, status pokrzywdzonego, sprawy lustracyjne",
        ("IPN", "instytut pamięci")),
    "Narodowy Instytut Dziedzictwa": (
        "opinie i ewidencja zabytków, programy ochrony dziedzictwa",
        ("NID", "instytut dziedzictwa")),
}

OPISY.update({
    # ——— Pomoc społeczna i rodzina ———
    "Ośrodki pomocy społecznej": (
        "zasiłek stały i okresowy, dodatek osłonowy i mieszkaniowy, "
        "usługi opiekuńcze, skierowanie do domu pomocy, praca socjalna, "
        "500+ dla osób niesamodzielnych",
        ("OPS", "GOPS", "MOPS", "opieka społeczna", "pomoc społeczna")),
    "Miejskie Ośrodki Pomocy Społecznej/Miejskie Ośrodki Pomocy Rodzinie": (
        "pomoc społeczna w mieście na prawach powiatu — zasiłki, usługi opiekuńcze, "
        "wsparcie rodziny, piecza zastępcza",
        ("MOPS", "MOPR", "opieka społeczna")),
    "Powiatowe Centra Pomocy Rodzinie": (
        "piecza zastępcza, wsparcie osób z niepełnosprawnością, dofinansowania PFRON, "
        "interwencja kryzysowa, usamodzielnienie wychowanków",
        ("PCPR", "centrum pomocy rodzinie")),
    "Centra usług społecznych": (
        "usługi społeczne gminy w jednym miejscu — opieka, wsparcie rodziny, "
        "aktywizacja, zadania dawnego ośrodka pomocy",
        ("CUS", "centrum usług społecznych")),
    "Domy pomocy społecznej": (
        "całodobowa opieka dla osób starszych, przewlekle chorych i z "
        "niepełnosprawnością; skierowanie wydaje ośrodek pomocy, decyzję starosta",
        ("DPS", "dom opieki", "dom starców")),
    "Placówki opiekuńczo-wychowawcze": (
        "opieka nad dziećmi pozbawionymi opieki rodziców — domy dziecka, "
        "placówki socjalizacyjne i interwencyjne",
        ("dom dziecka", "placówka opiekuńcza", "POW")),
    "Środowiskowe domy samopomocy": (
        "dzienne wsparcie dla osób z zaburzeniami psychicznymi i "
        "niepełnosprawnością intelektualną",
        ("ŚDS", "środowiskowy dom samopomocy")),
    "Ośrodki interwencji kryzysowej": (
        "pomoc w kryzysie: przemoc domowa, nagła utrata bliskiej osoby, "
        "schronienie interwencyjne, wsparcie psychologiczne",
        ("OIK", "interwencja kryzysowa", "pomoc w kryzysie")),
    "Ośrodki adopcyjne": (
        "procedura adopcyjna, szkolenia dla kandydatów, poszukiwanie rodzin",
        ("ośrodek adopcyjny", "adopcja")),
    "Regionalne Ośrodki Polityki Społecznej": (
        "koordynacja pomocy społecznej w województwie, świadczenia rodzinne "
        "w sprawach transgranicznych, programy regionalne",
        ("ROPS",)),

    # ——— Praca, ubezpieczenia, świadczenia ———
    "Powiatowe Urzędy Pracy": (
        "rejestracja bezrobotnego, zasiłek dla bezrobotnych, staż, "
        "dotacja na działalność, ubezpieczenie zdrowotne bezrobotnego",
        ("PUP", "urząd pracy", "pośredniak")),
    "Powiatowe Urzędy Pracy - filie": (
        "obsługa bezrobotnych poza siedzibą powiatowego urzędu pracy",
        ("filia urzędu pracy", "PUP filia")),
    "Wojewódzkie Urzędy Pracy": (
        "programy rynku pracy w regionie, koordynacja świadczeń dla pracujących "
        "za granicą, rejestr agencji zatrudnienia",
        ("WUP", "wojewódzki urząd pracy")),
    "Wojewódzkie Urzędy Pracy -filie, oddziały terenowe i zamiejscowe": (
        "obsługa spraw wojewódzkiego urzędu pracy poza jego siedzibą",
        ("WUP oddział", "filia WUP")),
    "Zakład Ubezpieczeń Społecznych – jednostki terytorialne": (
        "emerytura i renta, zwolnienia lekarskie, zasiłek chorobowy i macierzyński, "
        "składki przedsiębiorcy, kapitał początkowy, PUE ZUS",
        ("ZUS", "oddział ZUS", "inspektorat ZUS")),
    "Centrala Zakładu Ubezpieczeń Społecznych": (
        "sprawy centralne ZUS, interpretacje, odwołania na szczeblu centrali",
        ("centrala ZUS",)),
    "Kasa Rolniczego Ubezpieczenia Społecznego": (
        "ubezpieczenie rolnika, emerytura i renta rolnicza, zasiłki, "
        "wypadek przy pracy rolniczej",
        ("KRUS", "kasa rolnicza")),
    "Fundusz Gwarantowanych Świadczeń Pracowniczych": (
        "wypłata zaległego wynagrodzenia po niewypłacalności pracodawcy",
        ("FGŚP", "fundusz gwarantowanych świadczeń")),
    "Państwowa Inspekcja Pracy": (
        "skarga na pracodawcę, kontrola warunków pracy, legalność zatrudnienia, "
        "wypadek przy pracy",
        ("PIP", "inspekcja pracy", "inspektor pracy")),
    "Główny Inspektorat Pracy": (
        "nadzór nad inspekcją pracy, odwołania i sprawy centralne",
        ("GIP", "główny inspektorat pracy")),
    "Państwowy Fundusz Rehabilitacji Osób Niepełnosprawnych": (
        "dofinansowania dla osób z niepełnosprawnością i pracodawców, "
        "wpłaty obowiązkowe, programy wsparcia",
        ("PFRON",)),
    "Powiatowe zespoły do spraw orzekania o stopniu niepełnosprawności": (
        "orzeczenie o niepełnosprawności i stopniu niepełnosprawności, "
        "legitymacja, karta parkingowa",
        ("zespół do spraw orzekania", "orzeczenie o niepełnosprawności",
         "powiatowy zespół")),
})

OPISY.update({
    # ——— Sądy, prokuratura, zawody prawnicze ———
    "Sądy rejonowe": (
        "pozew do 100 tys. zł, sprawy rodzinne i rozwodowe przez okręgowy, "
        "spadek, nakaz zapłaty, wykroczenia, księgi wieczyste, skarga na komornika",
        ("sąd rejonowy", "sąd", "SR", "wydział cywilny", "wydział ksiąg wieczystych")),
    "Sądy okręgowe": (
        "rozwód i separacja, pozew powyżej 100 tys. zł, apelacja od sądu rejonowego, "
        "odwołanie od decyzji ZUS, sąd penitencjarny",
        ("sąd okręgowy", "SO", "sąd pracy i ubezpieczeń")),
    "Sądy apelacyjne": (
        "apelacja od wyroku sądu okręgowego",
        ("sąd apelacyjny", "SA")),
    "Sąd Najwyższy": (
        "skarga kasacyjna, zagadnienia prawne, kasacja w sprawach karnych",
        ("SN", "sąd najwyższy")),
    "Sądy Administracyjne": (
        "skarga na decyzję administracyjną po wyczerpaniu odwołania, "
        "skarga na bezczynność urzędu",
        ("WSA", "wojewódzki sąd administracyjny", "sąd administracyjny")),
    "Naczelny Sąd Administracyjny": (
        "skarga kasacyjna od wyroku wojewódzkiego sądu administracyjnego",
        ("NSA", "naczelny sąd administracyjny")),
    "Trybunał Konstytucyjny": (
        "skarga konstytucyjna, pytania prawne o zgodność z Konstytucją",
        ("TK", "trybunał konstytucyjny")),
    "Trybunał Stanu": (
        "odpowiedzialność konstytucyjna osób zajmujących najwyższe stanowiska",
        ("trybunał stanu",)),
    "Wojskowe sądy garnizonowe": (
        "sprawy karne żołnierzy w pierwszej instancji",
        ("sąd garnizonowy", "sąd wojskowy")),
    "Wojskowe sądy okręgowe": (
        "sprawy karne żołnierzy, odwołania od sądów garnizonowych",
        ("wojskowy sąd okręgowy",)),
    "Sąd ochrony konkurencji i konsumentów": (
        "odwołania od decyzji UOKiK, Prezesa URE, UKE i KNF",
        ("SOKiK", "sąd ochrony konkurencji")),
    "Stałe polubowne sądy konsumenckie": (
        "polubowne rozstrzygnięcie sporu konsumenta z przedsiębiorcą",
        ("sąd polubowny konsumencki", "polubowny sąd konsumencki")),
    "Sąd Polubowny": (
        "arbitraż — rozstrzygnięcie sporu poza sądem powszechnym",
        ("arbitraż", "sąd arbitrażowy", "sąd polubowny")),
    "Prokuratury rejonowe": (
        "zawiadomienie o przestępstwie, śledztwo i dochodzenie, "
        "zażalenie na odmowę wszczęcia i umorzenie",
        ("prokuratura", "prokuratura rejonowa", "prokurator")),
    "Prokuratury okręgowe": (
        "sprawy poważniejsze i nadzór nad prokuraturami rejonowymi, "
        "zażalenia na postanowienia prokuratora rejonowego",
        ("prokuratura okręgowa",)),
    "Prokuratury regionalne": (
        "sprawy o największym ciężarze gatunkowym, nadzór nad okręgowymi",
        ("prokuratura regionalna",)),
    "Prokuratura Krajowa": (
        "sprawy centralne prokuratury, nadzór nad całą strukturą",
        ("prokuratura krajowa", "PK")),
    "Prokuratury — jednostki pozostałe": (
        "wydziały zamiejscowe i jednostki szczególne prokuratury",
        ("wydział zamiejscowy prokuratury",)),
    "Komornicy sądowi": (
        "egzekucja należności, zajęcie wynagrodzenia i rachunku, licytacja, "
        "spis inwentarza, doręczenie komornicze",
        ("komornik", "kancelaria komornicza", "egzekucja")),
    "Kancelarie notarialne": (
        "akt notarialny, umowa sprzedaży nieruchomości, testament, "
        "poświadczenie dziedziczenia, pełnomocnictwo, poświadczenie podpisu",
        ("notariusz", "kancelaria notarialna", "akt notarialny")),
    "Izby komornicze": (
        "samorząd komorniczy — skarga na komornika w trybie dyscyplinarnym, "
        "wykaz komorników w apelacji",
        ("izba komornicza",)),
    "Izby notarialne": (
        "samorząd notarialny — nadzór nad notariuszami, wykaz notariuszy",
        ("izba notarialna",)),
    "Krajowa Rada Komornicza": (
        "organ krajowy samorządu komorniczego",
        ("KRK komornicza", "krajowa rada komornicza")),
    "Krajowa Rada Notarialna": (
        "organ krajowy samorządu notarialnego, Rejestr Spadkowy",
        ("KRN", "krajowa rada notarialna")),
    "Okręgowe rady adwokackie": (
        "samorząd adwokacki — lista adwokatów, skarga na adwokata, "
        "pomoc prawna z urzędu",
        ("ORA", "rada adwokacka", "adwokaci")),
    "Naczelna Rada Adwokacka": (
        "organ krajowy adwokatury",
        ("NRA", "naczelna rada adwokacka")),
    "Okręgowe izby radców prawnych": (
        "samorząd radcowski — lista radców, skarga na radcę prawnego",
        ("OIRP", "izba radców", "radcowie prawni")),
    "Krajowa Izba Radców Prawnych": (
        "organ krajowy samorządu radców prawnych",
        ("KIRP",)),
    "Krajowa Izba Doradców Podatkowych": (
        "samorząd doradców podatkowych — lista doradców, sprawy zawodowe",
        ("KIDP", "doradcy podatkowi")),
    "Regionalne oddziały Krajowej Izby Doradców Podatkowych": (
        "obsługa doradców podatkowych w regionie",
        ("oddział KIDP",)),
    "Polska Izba Biegłych Rewidentów": (
        "samorząd biegłych rewidentów — lista, sprawy zawodowe",
        ("PIBR", "biegli rewidenci")),
    "Regionalne oddziały Polskiej Izby Biegłych Rewidentów": (
        "obsługa biegłych rewidentów w regionie",
        ("oddział PIBR",)),
    "Polska Izba Rzeczników Patentowych": (
        "samorząd rzeczników patentowych — lista, sprawy zawodowe",
        ("PIRP", "rzecznicy patentowi")),
    "Krajowy Rejestr Karny": (
        "zaświadczenie o niekaralności — punkt informacyjny przy sądzie",
        ("KRK", "niekaralność", "zaświadczenie o niekaralności")),
    "Zespoły kuratorskiej służby sądowej": (
        "kurator sądowy — nadzór nad wykonaniem orzeczeń, wywiad środowiskowy",
        ("kurator sądowy", "zespół kuratorski")),
    "Opiniodawcze zespoły sądowych specjalistów": (
        "opinia dla sądu w sprawach rodzinnych i nieletnich",
        ("OZSS", "biegli sądowi rodzinni")),
    "Zakłady poprawcze i schroniska dla nieletnich": (
        "wykonanie środków wobec nieletnich",
        ("zakład poprawczy", "schronisko dla nieletnich")),
})

OPISY.update({
    # ——— Podatki i administracja skarbowa ———
    "Urzędy skarbowe": (
        "PIT i VAT, zaświadczenie o niezaleganiu, NIP, czynny żal, "
        "podatek od spadków i darowizn, PCC, zwrot podatku",
        ("urząd skarbowy", "US", "skarbówka", "fiskus")),
    "Wojewódzkie urzędy skarbowe": (
        "obsługa podatników o szczególnym statusie — duże podmioty, banki, fundusze",
        ("wyspecjalizowany urząd skarbowy", "WUS")),
    "Izby administracji skarbowej": (
        "odwołanie od decyzji naczelnika urzędu skarbowego i celno-skarbowego",
        ("IAS", "izba skarbowa", "izba administracji skarbowej")),
    "Urzędy celno-skarbowe": (
        "kontrola celno-skarbowa, akcyza, gry hazardowe, postępowanie karne skarbowe",
        ("UCS", "urząd celno-skarbowy", "celnicy")),
    "Delegatury urzędów celno-skarbowych": (
        "obsługa spraw celno-skarbowych poza siedzibą urzędu",
        ("delegatura UCS",)),
    "Oddziały celne": (
        "zgłoszenie celne, odprawa towaru, sprawy przywozu i wywozu",
        ("oddział celny", "odprawa celna", "urząd celny")),
    "Krajowa Informacja Skarbowa": (
        "interpretacja indywidualna prawa podatkowego, informacja telefoniczna",
        ("KIS", "krajowa informacja skarbowa", "interpretacja podatkowa")),
    "Krajowa administracja skarbowa — jednostki pozostałe": (
        "pozostałe jednostki KAS",
        ("KAS",)),

    # ——— Zdrowie ———
    "Oddziały NFZ": (
        "ubezpieczenie zdrowotne, EKUZ, potwierdzenie skierowania, "
        "leczenie za granicą, skarga na świadczeniodawcę",
        ("NFZ", "fundusz zdrowia", "oddział NFZ")),
    "Powiatowe stacje sanitarno-epidemiologiczne": (
        "zgłoszenie zatrucia i choroby zakaźnej, odbiór lokalu gastronomicznego, "
        "książeczka sanepidowska, kontrola warunków higienicznych",
        ("sanepid", "stacja sanitarno-epidemiologiczna", "PSSE")),
    "Wojewódzkie Stacje Sanitarno-Epidemiologiczne": (
        "odwołania od decyzji powiatowego inspektora sanitarnego, "
        "badania laboratoryjne, nadzór wojewódzki",
        ("WSSE", "wojewódzki sanepid")),
    "Graniczne Stacje Sanitarno-Epidemiologiczne": (
        "nadzór sanitarny na przejściach granicznych",
        ("graniczny sanepid", "GSSE")),
    "Główny Inspektorat Sanitarny": (
        "nadzór krajowy nad inspekcją sanitarną, odwołania szczebla centralnego",
        ("GIS", "główny inspektorat sanitarny")),
    "Inspektoraty farmaceutyczne": (
        "zezwolenia na aptekę, nadzór nad obrotem lekami, reklamacje jakościowe",
        ("inspekcja farmaceutyczna", "WIF", "inspektor farmaceutyczny")),
    "Komisje Bioetyczne": (
        "opinia o badaniu klinicznym i eksperymencie medycznym",
        ("komisja bioetyczna", "bioetyka")),

    # ——— Inspekcje i nadzór ———
    "Powiatowe inspektoraty nadzoru budowlanego": (
        "samowola budowlana, zgłoszenie zakończenia budowy, pozwolenie na "
        "użytkowanie, katastrofa budowlana, stan techniczny budynku",
        ("PINB", "nadzór budowlany", "inspektor nadzoru budowlanego")),
    "Wojewódzkie Inspektoraty Nadzoru Budowlanego": (
        "odwołania od decyzji powiatowego inspektora nadzoru budowlanego",
        ("WINB", "wojewódzki nadzór budowlany")),
    "Główny Urząd Nadzoru Budowlanego": (
        "nadzór krajowy nad budownictwem, odwołania szczebla centralnego",
        ("GUNB", "główny inspektor nadzoru budowlanego")),
    "Inspektoraty weterynarii": (
        "rejestracja gospodarstwa i zwierząt, nadzór nad produkcją żywności "
        "zwierzęcej, choroby zakaźne zwierząt, kontrola uboju",
        ("weterynaria", "powiatowy lekarz weterynarii", "inspekcja weterynaryjna")),
    "Inspektoraty ochrony roślin i nasiennictwa": (
        "kontrola środków ochrony roślin, paszport roślin, badanie nasion, "
        "rejestr przedsiębiorców",
        ("PIORiN", "ochrona roślin", "inspekcja nasienna")),
    "Inspektoraty ochrony środowiska": (
        "zgłoszenie zanieczyszczenia, kontrola emisji i odpadów, "
        "interwencja w sprawie hałasu i spalania odpadów",
        ("WIOŚ", "inspekcja ochrony środowiska")),
    "Inspekcja Handlowa": (
        "skarga na sprzedawcę, reklamacja towaru, kontrola jakości i cen, "
        "polubowne rozstrzyganie sporów",
        ("inspekcja handlowa", "WIIH", "rzecznik konsumentów")),
    "Inspektoraty jakości handlowej artykułów rolno-spożywczych": (
        "kontrola jakości żywności, znakowanie produktów, świadectwa jakości",
        ("IJHARS", "jakość handlowa")),
    "Inspektoraty transportu drogowego": (
        "kontrola przewozu, czas pracy kierowcy, zezwolenia transportowe, "
        "kary za przeciążenie",
        ("ITD", "inspekcja transportu drogowego")),
    "Urzędy górnicze": (
        "nadzór nad ruchem zakładu górniczego, koncesje i bezpieczeństwo",
        ("OUG", "urząd górniczy", "nadzór górniczy")),
    "Urząd Ochrony Konkurencji i Konsumentów": (
        "praktyki naruszające zbiorowe interesy konsumentów, zmowy cenowe, "
        "bezpieczeństwo produktów",
        ("UOKiK", "ochrona konkurencji", "ochrona konsumentów")),

    # ——— Służby mundurowe ———
    "Jednostki Policji — komendy powiatowe i komisariaty": (
        "zawiadomienie o przestępstwie, zgłoszenie kradzieży, zaświadczenia, "
        "sprawy broni i licencji, mandat i odmowa jego przyjęcia",
        ("policja", "komenda policji", "komisariat", "posterunek")),
    "Komendy Wojewódzkie Policji": (
        "sprawy wojewódzkie Policji, pozwolenie na broń, skargi na policjantów",
        ("KWP", "komenda wojewódzka policji")),
    "Komenda Stołeczna Policji": (
        "Policja w Warszawie i powiatach okołowarszawskich",
        ("KSP", "komenda stołeczna")),
    "Komenda Główna Policji": (
        "sprawy centralne Policji",
        ("KGP", "komenda główna policji")),
    "Komendy Państwowej Straży Pożarnej": (
        "odbiór obiektu przez straż, zgłoszenie zagrożenia, opinie i uzgodnienia "
        "przeciwpożarowe",
        ("straż pożarna", "PSP", "komenda straży pożarnej")),
    "Komendy Wojewódzkie Państwowej Straży Pożarnej": (
        "odwołania od decyzji komendanta powiatowego PSP, sprawy wojewódzkie",
        ("KW PSP", "komenda wojewódzka straży pożarnej")),
    "Komenda Główna Państwowej Straży Pożarnej": (
        "sprawy centralne straży pożarnej",
        ("KG PSP", "komenda główna straży pożarnej")),
    "Jednostki Straży Granicznej": (
        "przekroczenie granicy, sprawy cudzoziemców, zaproszenia, kontrola legalności pobytu",
        ("straż graniczna", "SG", "placówka straży granicznej")),
    "Oddziały Straży Granicznej": (
        "sprawy oddziałowe Straży Granicznej",
        ("oddział straży granicznej",)),
    "Komenda Główna Straży Granicznej": (
        "sprawy centralne Straży Granicznej",
        ("KG SG",)),
    "Jednostki ABW": (
        "sprawy bezpieczeństwa państwa, poświadczenia bezpieczeństwa",
        ("ABW", "agencja bezpieczeństwa")),
    "Zakłady karne": (
        "odbywanie kary, widzenia, paczki, skarga na decyzję dyrektora",
        ("więzienie", "zakład karny", "ZK")),
    "Areszty śledcze": (
        "tymczasowe aresztowanie, widzenia, korespondencja",
        ("areszt", "areszt śledczy")),
    "Okręgowe Inspektoraty Służby Więziennej": (
        "nadzór nad jednostkami penitencjarnymi w okręgu",
        ("OISW", "inspektorat służby więziennej")),
    "Centralny Zarząd Służby Więziennej": (
        "sprawy centralne więziennictwa",
        ("CZSW", "służba więzienna")),
})

OPISY.update({
    # ——— Transport, drogi, środowisko, rolnictwo ———
    "Zarządy dróg powiatowych": (
        "zajęcie pasa drogowego, zjazd z drogi, uzgodnienie przyłącza, "
        "szkoda na drodze powiatowej",
        ("ZDP", "zarząd dróg powiatowych", "drogi powiatowe")),
    "Zarządy dróg wojewódzkich": (
        "zajęcie pasa i zjazd przy drodze wojewódzkiej, uzgodnienia",
        ("ZDW", "drogi wojewódzkie")),
    "Oddziały GDDKiA": (
        "drogi krajowe i autostrady — zajęcie pasa, zjazd, szkody, inwestycje",
        ("GDDKiA", "dyrekcja dróg krajowych", "drogi krajowe")),
    "Wojewódzkie ośrodki ruchu drogowego": (
        "egzamin na prawo jazdy, kursy reedukacyjne, badania techniczne pojazdów "
        "w stacji kontroli",
        ("WORD", "egzamin na prawo jazdy", "ośrodek ruchu drogowego")),
    "Jednostki Wód Polskich": (
        "zgoda wodnoprawna, opłaty za usługi wodne, urządzenia wodne, "
        "zgłoszenie zanieczyszczenia wód",
        ("Wody Polskie", "nadzór wodny", "zarząd zlewni", "RZGW")),
    "Regionalne dyrekcje ochrony środowiska": (
        "decyzja środowiskowa, obszary Natura 2000, ochrona gatunkowa, "
        "zezwolenia na czynności wobec gatunków chronionych",
        ("RDOŚ", "dyrekcja ochrony środowiska")),
    "Parki narodowe": (
        "wstęp i zezwolenia na terenie parku, ochrona przyrody, edukacja",
        ("park narodowy",)),
    "Parki krajobrazowe": (
        "ochrona krajobrazu, uzgodnienia inwestycji na terenie parku",
        ("park krajobrazowy",)),
    "Nadleśnictwa": (
        "zakup drewna, zezwolenia na wjazd do lasu, szkody łowieckie, "
        "gospodarka leśna, lasy prywatne pod nadzorem",
        ("nadleśnictwo", "lasy państwowe", "leśnictwo")),
    "Regionalne Dyrekcje Lasów Państwowych": (
        "nadzór nad nadleśnictwami, odwołania od decyzji nadleśniczego",
        ("RDLP", "dyrekcja lasów")),
    "Dyrekcja Generalna Lasów Państwowych": (
        "sprawy centralne Lasów Państwowych",
        ("DGLP", "generalna dyrekcja lasów")),
    "Zakłady (leśne) o zasięgu krajowym": (
        "wyspecjalizowane jednostki Lasów Państwowych o zasięgu krajowym",
        ("zakład leśny",)),
    "Państwowa Straż Rybacka": (
        "kontrola połowów, kłusownictwo, ochrona wód",
        ("straż rybacka",)),
    "Placówki ARiMR": (
        "dopłaty bezpośrednie, wnioski obszarowe, rejestracja zwierząt, "
        "programy rozwoju obszarów wiejskich",
        ("ARiMR", "agencja restrukturyzacji", "biuro powiatowe ARiMR", "dopłaty")),
    "Oddziały KOWR": (
        "obrót ziemią rolną, dzierżawa i sprzedaż gruntów Zasobu Własności Rolnej",
        ("KOWR", "krajowy ośrodek wsparcia rolnictwa", "ziemia rolna")),

    # ——— Nauka, kultura, oświata ———
    "Uczelnie publiczne": (
        "rekrutacja, dyplomy i suplementy, nostryfikacja, sprawy studenckie",
        ("uczelnia", "uniwersytet", "politechnika", "akademia", "szkoła wyższa")),
    "Instytuty badawcze": (
        "badania na zlecenie, ekspertyzy i opinie, certyfikacja",
        ("instytut badawczy", "instytut")),
    "Instytuty Polskiej Akademii Nauk": (
        "badania naukowe, ekspertyzy, studia doktoranckie",
        ("instytut PAN", "PAN", "polska akademia nauk")),
    "Okręgowe komisje egzaminacyjne": (
        "matura i egzamin ósmoklasisty — wyniki, wgląd do pracy, odwołania",
        ("OKE", "komisja egzaminacyjna", "matura")),
    "Muzea wpisane do Państwowego Rejestru Muzeów": (
        "zbiory, wystawy, udostępnianie i wypożyczanie muzealiów",
        ("muzeum", "rejestr muzeów")),
    "Państwowe instytucje kultury": (
        "programy kultury, dotacje, wydarzenia prowadzone przez państwo",
        ("instytucja kultury", "narodowe centrum kultury")),

    # ——— Finanse ———
    "Narodowy Bank Polski": (
        "wymiana zniszczonych banknotów, kursy walut, sprawy emisyjne",
        ("NBP", "bank centralny")),
    "Komisja Nadzoru Finansowego": (
        "skarga na bank, ubezpieczyciela i firmę inwestycyjną, "
        "zezwolenia i rejestry podmiotów rynku finansowego",
        ("KNF", "nadzór finansowy")),
    "Bankowy Fundusz Gwarancyjny": (
        "gwarancje depozytów, przymusowa restrukturyzacja banku",
        ("BFG", "gwarancje depozytów")),
    "Giełda Papierów Wartościowych": (
        "notowania, emisje, sprawy rynku regulowanego",
        ("GPW", "giełda")),
    "Krajowy Depozyt Papierów Wartościowych": (
        "rozrachunek transakcji, rejestr papierów wartościowych",
        ("KDPW",)),
    "Krajowa Izba Rozliczeniowa": (
        "rozliczenia międzybankowe, Elixir, split payment",
        ("KIR", "izba rozliczeniowa")),
    "Krajowa Spółdzielcza Kasa Oszczędnościowo-Kredytowa": (
        "sprawy kas spółdzielczych",
        ("Kasa Krajowa", "SKOK")),
    "BondSpot S.A.": ("rynek obrotu obligacjami", ("BondSpot",)),
    "Izba Domów Maklerskich": ("samorząd domów maklerskich", ("IDM",)),
    "Stowarzyszenie Emitentów Giełdowych": ("wsparcie spółek notowanych", ("SEG",)),
    "Związek Maklerów i Doradców": ("samorząd maklerów i doradców", ("ZMiD",)),
    "Samorządowe organizacje zrzeszające banki": (
        "zrzeszenia banków spółdzielczych", ("związek banków",)),
    "Banki Centralne Państw UE (bez Polski)": (
        "banki centralne państw członkowskich — dane kontaktowe",
        ("bank centralny", "EBC")),
    "Krajowa Izba Gospodarcza": (
        "izba gospodarcza — legalizacja dokumentów handlowych, arbitraż",
        ("KIG", "izba gospodarcza")),
    "Główny Urząd Statystyczny": (
        "REGON, sprawozdania statystyczne, dane publiczne",
        ("GUS", "statystyka")),
    "Urzędy statystyczne": (
        "REGON i sprawozdawczość w województwie, dane regionalne",
        ("urząd statystyczny", "urząd statystyczny GUS")),

    # ——— Samorządy zawodowe (poza prawniczymi) ———
    "Okręgowe izby lekarskie": (
        "prawo wykonywania zawodu lekarza, skarga na lekarza, "
        "odpowiedzialność zawodowa",
        ("izba lekarska", "OIL", "lekarze")),
    "Okręgowe izby pielęgniarek i położnych": (
        "prawo wykonywania zawodu, kształcenie, odpowiedzialność zawodowa",
        ("izba pielęgniarek", "OIPiP")),
    "Okręgowe izby aptekarskie": (
        "prawo wykonywania zawodu farmaceuty, sprawy aptek",
        ("izba aptekarska", "OIA", "farmaceuci")),
    "Okręgowe izby lekarsko-weterynaryjne": (
        "prawo wykonywania zawodu lekarza weterynarii, zakłady lecznicze zwierząt",
        ("izba weterynaryjna", "lekarze weterynarii")),
    "Okręgowe izby architektów": (
        "uprawnienia architektoniczne, wpis na listę, odpowiedzialność zawodowa",
        ("izba architektów", "IARP", "architekci")),
    "Okręgowe izby inżynierów budownictwa": (
        "uprawnienia budowlane, wpis na listę, odpowiedzialność zawodowa",
        ("izba inżynierów", "PIIB", "inżynierowie budownictwa")),

    # ——— Dyplomacja ———
    "Ambasady RP": (
        "paszport i sprawy obywatela za granicą, wizy, legalizacja dokumentów, "
        "pomoc konsularna",
        ("ambasada", "ambasada RP", "placówka dyplomatyczna")),
    "Konsulaty generalne RP": (
        "paszport, wiza, sprawy konsularne w okręgu konsularnym",
        ("konsulat", "konsulat generalny")),
    "Konsulaty RP": ("sprawy konsularne", ("konsulat",)),
    "Wydziały konsularne placówek RP": (
        "sprawy konsularne przy ambasadzie — paszporty, wizy, akty stanu cywilnego",
        ("wydział konsularny",)),
    "Konsulaty honorowe RP": (
        "pomoc konsularna w ograniczonym zakresie, kontakt lokalny",
        ("konsulat honorowy", "konsul honorowy")),
    "Stałe przedstawicielstwa RP": (
        "przedstawicielstwo przy organizacji międzynarodowej",
        ("stałe przedstawicielstwo",)),
    "Instytuty Polskie": (
        "promocja kultury polskiej za granicą",
        ("instytut polski",)),
    "Inne placówki RP za granicą": ("pozostałe placówki RP", ("placówka RP",)),
    "Ambasady państw obcych w Polsce": (
        "wiza i sprawy konsularne obcego państwa, legalizacja dokumentów",
        ("ambasada obca", "ambasada w Warszawie")),
    "Ambasady państw obcych akredytowane dla Polski z siedzibą za granicą": (
        "ambasada obcego państwa akredytowana dla Polski, ale urzędująca "
        "poza Polską — sprawy załatwia się w jej siedzibie za granicą",
        ("ambasada nierezydująca", "ambasada akredytowana")),
    "Konsulaty zawodowe państw obcych w Polsce": (
        "wizy i sprawy konsularne obcego państwa w Polsce",
        ("konsulat obcy", "konsulat generalny obcego państwa")),
    "Konsulaty honorowe państw obcych w Polsce": (
        "kontakt lokalny z obcym państwem w ograniczonym zakresie",
        ("konsulat honorowy obcego państwa",)),

    # ——— Unia Europejska ———
    "Instytucje unijne": ("sprawy instytucji Unii Europejskiej", ("UE", "instytucja unijna")),
    "Agencje Unii Europejskiej": ("wyspecjalizowane agencje UE", ("agencja UE",)),
    "Organy doradcze": ("organy doradcze UE", ("organ doradczy UE",)),
    "Organy finansowe": ("organy finansowe UE", ("organ finansowy UE",)),
    "Organy międzyinstytucjonalne": ("organy międzyinstytucjonalne UE", ("organ UE",)),
    "Przedstawicielstwa i punkty informacyjne": (
        "informacja o Unii Europejskiej w Polsce", ("punkt informacyjny UE",)),
    "Rada Europy": ("organy Rady Europy, w tym Trybunał w Strasburgu",
                    ("Rada Europy", "ETPC", "Strasburg")),
    "Regionalne centra informacji europejskiej": (
        "informacja i szkolenia o funduszach europejskich", ("centrum informacji europejskiej",)),
})
