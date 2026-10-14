"""Powierzchnia dla asystenta: manifest narzędzi, otwarcia i wyjaśnienie pustki.

Asystent rozmawiający z człowiekiem stoi na platformie (e-kancelaria,
danaco-lex.pl), nie tutaj — tam jest okno czatu, historia rozmowy, klucz do
modelu i uprawnienia. Tutaj zostaje **kontrakt**, z którego asystent korzysta,
i trzy rzeczy, bez których model zaczyna zgadywać:

1. **Manifest narzędzi** — opis tras w postaci definicji funkcji, gotowy do
   podania modelowi. Model ma wołać `szukaj_instytucji(rodzaj=…, miejscowosc=…)`,
   a nie wpisywać zdanie w pole `q`; różnica decyduje o tym, czy odpowiedź
   będzie prawdziwa, czy ładna.
2. **Otwarcia** — zdania, którymi asystent zaczyna rozmowę. Nie są wymyślone:
   biorą się z tego, co baza naprawdę potrafi i czego jest w niej najwięcej.
3. **Wyjaśnienie pustego wyniku** — puste zapytanie bez powodu jest dla modelu
   zaproszeniem do zmyślania. Baza mówi wprost, czego nie rozpoznała i co
   zrobić dalej.

Manifest opisuje trasy usługi `api_szukaj.py`. Zmiana trasy bez zmiany manifestu
jest błędem — pilnuje tego test `kod/szukaj/testy/test_asystent.py`.
"""

import sqlite3

WERSJA = "1.2.0"

# Sufity, które usługa wymusza. Asystent, który ich nie zna, dowiaduje się
# o nich odpowiedzią 400 — i nie wie, kiedy przestać stronicować.
SUFITY = {
    "q": "do 200 znaków i 12 członów; dłuższe zapytanie jest przycinane",
    "limit": "do 200 kart w jednym pytaniu",
    "offset": "do 200 — stronicowanie jest płytkie; głębiej wyłącznie po"
              " zawężeniu filtrem obszaru albo rodzaju",
    "ile": "do 100 przy `najblizsze_instytucje`",
}

BLEDY = {
    "400": "parametr nieznany, poza sufitem albo w złej postaci — treść błędu "
           "podaje jego nazwę; popraw wywołanie, nie powtarzaj go bez zmian. "
           "Tym samym kodem kończy się `szukaj_instytucji` bez `q` i bez "
           "żadnego filtru: trasa nie wydaje całego wykazu",
    "404": "nie ma karty o tym identyfikatorze albo trasy o tej nazwie",
    "429": "zbyt wiele pytań naraz — odczekaj i powtórz",
    "503": "usługa przeciążona; powtórz po chwili",
}

MANIFEST = {
    "wersja": WERSJA,
    "opis": (
        "Repozytorium instytucji publicznych RP. Narzędzia zwracają dane z bazy; "
        "nie zawierają porady prawnej i nie wolno ich uzupełniać wiedzą modelu. "
        "Każda karta ma `id` — podawaj je użytkownikowi jako odnośnik."
    ),
    "sufity": SUFITY,
    "bledy": BLEDY,
    "stronicowanie": (
        "Wynik `/szukaj` niesie `liczba` (wszystkich trafień), `limit` i `offset`. "
        "Kolejną stronę bierze się przez `offset += limit`, dopóki "
        "`offset + limit < liczba`. Stronicowanie jest płytkie (offset do 200): "
        "gdy trafień jest więcej, zawęź wynik filtrem obszaru albo rodzaju, "
        "nie przewijaj. Pytanie o stronę poza `liczba` zwraca pustkę, nie błąd."
    ),
    "zasady": [
        "Fakty bierz wyłącznie z bazy. Wiedza językowa służy tylko do ułożenia "
        "zapytania: adres, telefon, NIP, termin i organ właściwy pochodzą z wyniku "
        "narzędzia, nigdy z wiedzy modelu.",
        "Okno bez filtru (`szukaj_instytucji` z samym `q`) szuka WYŁĄCZNIE po "
        "nazwie instytucji. Nazwa potoczna (»skarbówka«, »pośredniak«) nie znajduje "
        "nic — przełóż ją sam na oficjalny rodzaj z `drzewo_katalogowe` i podaj "
        "go w `rodzaj`. Gdy nie masz pewności co do rodzaju — dopytaj użytkownika.",
        "Każde kryterium inne niż nazwa podawaj jawnie: NIP, REGON, telefon, "
        "e-mail, TERYT i nazwisko przez `pole=` z wpisem w formacie zapisu bazy; "
        "obszar i rodzaj przez filtry `wojewodztwo`, `powiat`, `miejscowosc`, "
        "`rodzaj`. Usługa niczego nie zgaduje ani nie przekształca.",
        "Gdy pytanie dotyczy tego, kto rozpozna sprawę albo gdzie się odwołać, "
        "użyj `organy_wlasciwe` dla miejsca, a przy konkretnej instytucji — "
        "`karta_instytucji` i jej pole `sciezka_odwolawcza` (każdy krok niesie "
        "`termin_zaskarzenia`).",
        "Wynik pusty czytaj z pola `przyczyna`: gdy jest `slowa_niepasujace`, "
        "znaczy to, że wskazane słowo nie pada w żadnej nazwie — nie zmyślaj.",
    ],
    "narzedzia": [
        {
            "nazwa": "szukaj_instytucji",
            "trasa": "GET /szukaj",
            "opis": "Wyszukiwanie kart instytucji. Okno bez `pole` szuka po nazwie; "
                    "łącz filtry zamiast opisywać sprawę zdaniem.",
            "parametry": {
                "q": "wartość: po nazwie pojedyncze słowa nazwy/miejscowości/rodzaju, "
                     "a przy `pole` — wpis w formacie zapisu bazy",
                "pole": "jawny filtr wartości: nazwa (domyślnie), nip, regon, "
                        "telefon, email, teryt, imie_nazwisko",
                "rodzaj": "dokładna nazwa rodzaju z `drzewo_katalogowe`",
                "grupa": "gałąź drzewa katalogowego",
                "podgrupa": "gałąź niższego szczebla, gdy grupa ją ma",
                "tree": "znak gałęzi katalogu — wskazanie najwęższe",
                "miejscowosc": "nazwa miejscowości",
                "powiat": "nazwa powiatu",
                "wojewodztwo": "nazwa województwa",
                "limit": "ile kart zwrócić, do 200",
                "offset": "przesunięcie dla kolejnych stron, do 200 (stronicowanie płytkie)",
                "porzadek": "`odleglosc` porządkuje wedle odległości od punktu",
                "szer": "szerokość geograficzna punktu odniesienia",
                "dl": "długość geograficzna punktu odniesienia",
            },
            "zwraca": "liczbę trafień, karty skrócone (id, nazwa, rodzaj, adres), "
                      "fasety do zawężenia, `podpowiedz_obszar` przy nazwie w wielu "
                      "miastach oraz — przy zerze — `przyczyna`/`slowa_niepasujace`",
        },
        {
            "nazwa": "karta_instytucji",
            "trasa": "GET /instytucja",
            "opis": "Pełna karta: adres, kontakt, kierownictwo, komórki, "
                    "właściwość miejscowa, podstawy prawne i ścieżka odwoławcza.",
            "parametry": {"id": "identyfikator karty z wyniku wyszukiwania"},
            "zwraca": "komplet pól karty wraz z `sciezka_odwolawcza` (warianty "
                      "i kroki: organ, tryb, podstawa prawna, `termin_zaskarzenia`) "
                      "oraz `zrodlo_domena` do stopki źródła",
        },
        {
            "nazwa": "organy_wlasciwe",
            "trasa": "GET /wlasciwe",
            "opis": "Komplet organów właściwych dla miejsca: urząd gminy, "
                    "starostwo, sąd, prokuratura, urząd skarbowy, kolegium "
                    "odwoławcze i inne. Używaj, gdy pytanie dotyczy adresu "
                    "albo miejsca zamieszkania.",
            "parametry": {
                "teryt": "kod TERYT gminy — wskazanie jednoznaczne",
                "gmina": "nazwa gminy",
                "kod": "kod pocztowy",
            },
            "zwraca": "organy pogrupowane wedle roli; przy wskazaniu "
                      "niejednoznacznym `niejednoznaczne = true` i wykaz gmin "
                      "do wyboru",
        },
        {
            "nazwa": "najblizsze_instytucje",
            "trasa": "GET /najblizej",
            "opis": "Instytucje danego rodzaju wedle odległości od punktu.",
            "parametry": {
                "szer": "szerokość geograficzna punktu",
                "dl": "długość geograficzna punktu",
                "teryt": "albo kod gminy zamiast współrzędnych",
                "rodzaj": "rodzaj instytucji",
                "ile": "ile kart zwrócić, do 100",
            },
            "zwraca": "karty wraz z odległością w kilometrach",
        },
        {
            "nazwa": "podpowiedz_nazwe",
            "trasa": "GET /podpowiedz",
            "opis": "Podpowiedzi nazw do niedokończonego słowa. Używaj, gdy "
                    "użytkownik podał nazwę niepełną albo z literówką.",
            "parametry": {"q": "początek nazwy", "limit": "ile podpowiedzi"},
            "zwraca": "nazwy wraz z identyfikatorami kart",
        },
        {
            "nazwa": "drzewo_katalogowe",
            "trasa": "GET /katalog",
            "opis": "Drzewo grup, podgrup i rodzajów wraz z licznikami. "
                    "Używaj do orientacji, co w bazie w ogóle jest.",
            "parametry": {},
            "zwraca": "gałęzie z liczbą kart",
        },
        {
            "nazwa": "eksport_karty",
            "trasa": "GET /eksport",
            "opis": "Karta w postaci gotowej do wklejenia do pisma: blok "
                    "adresowy, wizytówka vCard albo wykaz CSV.",
            "parametry": {
                "postac": "blok | vcard | csv",
                "id": "identyfikator karty",
                "q": "albo zapytanie, z którego powstaje wykaz CSV",
                "tree": "albo gałąź katalogu do wykazu CSV",
                "limit": "ile kart w wykazie",
            },
            "zwraca": "plik tekstowy ze znakiem wydawcy — odpowiedź nie jest "
                      "JSON-em, tylko treścią pliku z nagłówkiem "
                      "`Content-Disposition: attachment`",
        },
        {
            "nazwa": "manifest_narzedzi",
            "trasa": "GET /narzedzia",
            "opis": "Ten manifest. Pobierz go na starcie sesji i sprawdzaj pole "
                    "`wersja` — zmiana wersji znaczy, że zestaw narzędzi się zmienił.",
            "parametry": {},
            "zwraca": "opis wszystkich narzędzi wraz z zasadami użycia",
        },
        {
            "nazwa": "otwarcia_rozmowy",
            "trasa": "GET /otwarcia",
            "opis": "Propozycje, którymi asystent zaczyna rozmowę, zanim "
                    "użytkownik cokolwiek napisze.",
            "parametry": {},
            "zwraca": "powitanie i wykaz propozycji wraz z gotowym wywołaniem "
                      "narzędzia dla każdej",
        },
    ],
}

# Otwarcia rozmowy. Każde niesie gotowe wywołanie narzędzia, żeby kliknięcie
# propozycji nie wymagało od modelu ani jednego domysłu.
OTWARCIA = (
    {
        "tekst": "Znajdź urząd w mojej miejscowości",
        "narzedzie": "organy_wlasciwe",
        # Kod pocztowy idzie w `kod`, nie w `gmina` — inaczej trasa szuka gminy
        # o nazwie będącej kodem i nie znajduje nic (pkt 52).
        "parametry": {"kod": "<kod pocztowy>"},
        "podpowiedz": "Podaj kod pocztowy albo — parametrem `gmina` — nazwę gminy; "
                      "wskażę komplet organów właściwych dla tego miejsca.",
    },
    {
        "tekst": "Gdzie załatwię konkretną sprawę",
        "narzedzie": "drzewo_katalogowe",
        "parametry": {},
        "podpowiedz": "Opisz sprawę zwykłymi słowami — dobiorę z drzewa oficjalny "
                      "rodzaj instytucji i wyszukam go filtrem `rodzaj`.",
    },
    {
        "tekst": "Gdzie się odwołać od decyzji",
        "narzedzie": "karta_instytucji",
        "parametry": {"id": "<id instytucji, która wydała decyzję>"},
        "podpowiedz": "Powiedz, kto wydał decyzję — pokażę drogę odwołania "
                      "krok po kroku wraz z podstawą prawną.",
    },
    {
        "tekst": "Dane teleadresowe sądu, prokuratury albo komornika",
        "narzedzie": "szukaj_instytucji",
        "parametry": {"q": "<nazwa albo miasto>", "grupa": "Sądy i komornicy"},
        "podpowiedz": "Podaj nazwę albo miasto.",
    },
    {
        "tekst": "Najbliższy urząd danego rodzaju",
        "narzedzie": "najblizsze_instytucje",
        "parametry": {"rodzaj": "<rodzaj>", "teryt": "<kod gminy>"},
        "podpowiedz": "Powiedz, czego szukasz i gdzie jesteś.",
    },
)

POWITANIE = (
    "Jestem asystentem repozytorium instytucji publicznych. Znajdę urząd, sąd, "
    "prokuraturę, komornika albo notariusza, wskażę organ właściwy dla adresu "
    "i pokażę drogę odwołania od decyzji. Powiedz, czego szukasz, albo wybierz:"
)


def otwarcia():
    """Powitanie i propozycje — to, czym asystent zaczyna rozmowę."""
    return {"powitanie": POWITANIE, "propozycje": [dict(o) for o in OTWARCIA]}


def _fraza_trafia(baza, fraza):
    """Czy sama fraza, bez filtrów, cokolwiek znajduje."""
    try:
        from kod.szukaj import silnik  # noqa: PLC0415 — awaria silnika daje odpowiedź „nie trafia”
        ile, _, _ = silnik.szukaj(baza, fraza, limit=1)
        return ile > 0
    except Exception:  # noqa: BLE001
        return False


def wyjasnij_puste(baza, parametry, podpowiedzi_nazw=None):
    """Dlaczego zapytanie nie dało nic i co zrobić dalej.

    Pusty wynik bez powodu jest dla modelu zaproszeniem do zmyślania: „widocznie
    takiej instytucji nie ma". Najczęściej jest, tylko filtr nie pasuje do
    zasobu — nieistniejąca miejscowość, rodzaj zapisany inaczej, dwa filtry,
    które się wykluczają.
    """
    powody, kroki = [], []
    rodzaj = (parametry.get("rodzaj") or "").strip()
    miejscowosc = (parametry.get("miejscowosc") or "").strip()
    grupa = (parametry.get("grupa") or "").strip()
    fraza = (parametry.get("q") or "").strip()

    def jest(kolumna, wartosc):
        try:
            return baza.execute(
                "SELECT 1 FROM karty WHERE %s = ? LIMIT 1" % kolumna, (wartosc,)
            ).fetchone() is not None
        except sqlite3.DatabaseError:
            return True

    if rodzaj and not jest("rodzaj", rodzaj):
        powody.append("rodzaj %r nie występuje w katalogu" % rodzaj)
        kroki.append({"narzedzie": "drzewo_katalogowe", "parametry": {}})
    if grupa and not jest("grupa", grupa):
        powody.append("grupa %r nie występuje w drzewie katalogowym" % grupa)
        kroki.append({"narzedzie": "drzewo_katalogowe", "parametry": {}})
    if miejscowosc and not jest("miejscowosc", miejscowosc):
        powody.append("miejscowość %r nie występuje przy żadnej karcie" % miejscowosc)
        kroki.append({"narzedzie": "podpowiedz_nazwe", "parametry": {"q": miejscowosc}})

    # Pozostałe filtry wyszukiwania. Bez nich odpowiedź na zapytanie
    # z nieistniejącym województwem brzmiała „żadne słowo nie trafiło w indeks
    # nazw" — czyli nieprawdę, po której asystent powtarza to samo pytanie.
    for pole, narzedzie in (("wojewodztwo", "drzewo_katalogowe"),
                            ("powiat", "organy_wlasciwe"),
                            ("podgrupa", "drzewo_katalogowe"),
                            ("tree", "drzewo_katalogowe")):
        wartosc = (parametry.get(pole) or "").strip()
        kolumna = pole if pole != "tree" else "tree"
        if wartosc and not jest(kolumna, wartosc):
            powody.append("%s %r nie występuje przy żadnej karcie" % (pole, wartosc))
            kroki.append({"narzedzie": narzedzie, "parametry": {}})

    if not powody and rodzaj and miejscowosc:
        powody.append(
            "rodzaj i miejscowość występują osobno, ale nie razem — w %s nie ma "
            "instytucji rodzaju %r" % (miejscowosc, rodzaj))
        kroki.append({"narzedzie": "najblizsze_instytucje",
                      "parametry": {"rodzaj": rodzaj, "teryt": "<kod gminy>"}})
    if not powody and fraza and _fraza_trafia(baza, fraza):
        # Fraza sama w sobie coś znajduje — pustka bierze się z połączenia jej
        # z filtrem, nie z niej. Powiedzenie „żadne słowo nie trafiło w indeks"
        # byłoby nieprawdą i kazałoby asystentowi szukać literówki tam, gdzie
        # jej nie ma.
        uzyte = [n for n in ("rodzaj", "grupa", "podgrupa", "tree", "miejscowosc",
                             "powiat", "wojewodztwo") if (parametry.get(n) or "").strip()]
        powody.append(
            "zapytanie %r znajduje karty, ale nie wśród spełniających filtr: %s"
            % (fraza, ", ".join(uzyte) if uzyte else "—"))
        kroki.append({"narzedzie": "szukaj_instytucji", "parametry": {"q": fraza}})
    if not powody and fraza:
        if len(fraza.split()) > 3:
            powody.append(
                "zapytanie jest zdaniem; wyszukiwarka pracuje na słowach nazwy, "
                "miejscowości i rodzaju")
            kroki.append({"narzedzie": "drzewo_katalogowe", "parametry": {}})
        else:
            powody.append("żadne słowo zapytania nie trafiło w indeks nazw")
            kroki.append({"narzedzie": "podpowiedz_nazwe", "parametry": {"q": fraza}})
    if not powody:
        powody.append("filtry są poprawne, ale nie ma karty spełniającej je razem")

    wynik = {"przyczyna": "; ".join(powody), "podpowiedzi": kroki}
    if podpowiedzi_nazw:
        wynik["bliskie_nazwy"] = podpowiedzi_nazw
    return wynik
