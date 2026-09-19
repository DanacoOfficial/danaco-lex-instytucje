"""Higiena pól kontaktowych: znaki końca wiersza, adresy, poczta, telefony.

Cztery usterki tego samego rodzaju — wartość niesie treść, ale w zapisie, który
psuje odbiór:

* **Data zamiast numeru domu.** Arkusz kalkulacyjny zamienił „2/4/6" na
  „2.04.2006". Dotyczy czterech kart, w tym Sądu Najwyższego i Kancelarii Sejmu.
* **Znak końca wiersza w 9 kolumnach.** Każdy odbiorca eksportujący dane do CSV
  dostaje rozsypany plik — wiersz łamie się w połowie rekordu.
* **Adres witryny bez schematu i poczta rozdzielona przecinkiem.** Odnośnik bez
  `https://` nie jest odnośnikiem, a przecinek między adresami poczty nie jest
  separatorem, którego oczekuje klient pocztowy.
* **Telefon z objaśnieniem.** „(14) 611-10-51 do 53, (22) 19524 (infolinia)" —
  `pola_tekstowe` odrzuca taki zapis w całości, bo nie umie go sprowadzić do
  jednego numeru, więc zostaje surowy. Numery dają się jednak znormalizować
  osobno, a objaśnienie zachować przy numerze, do którego należy.

Czego ten moduł nie robi: nie zgaduje numeru domu tam, gdzie zapis jest po
prostu nietypowy („Langiewicza 18/2.19", „pok. 204"), i nie odrzuca telefonu,
którego nie umie rozebrać — zostawia go, jak był.
"""

import re

from kod.korekty.pola_tekstowe import kanoniczny_telefon

# Arkusz zapisuje „2/4/6" jako „2.04.2006": dzień, miesiąc dwucyfrowo, rok 200N.
# Wzorzec jest wąski celowo — „18/2.19" ma zostać nietknięte.
DATA_W_ADRESIE = re.compile(r"\b(\d{1,2})\.0(\d)\.200(\d)\b")

# Kolumny kart, w których zwijamy białe znaki. `tekst` też — indeks czyta z niego
# słowa, a łamanie wiersza nie niesie w nim żadnej treści.
KOLUMNY_ZWIJANE = (
    "nazwa", "nazwa_glowna", "ulica", "kod_pocztowy", "miejscowosc",
    "wojewodztwo", "powiat", "gmina", "telefon", "faks", "email", "www",
    "epuap", "edoreczenia", "nip", "regon", "rachunki", "uwagi", "tekst",
)
KOLUMNY_ZWIJANE_INNE = (
    ("komorki", ("nazwa", "rodzaj_spraw", "telefon", "email")),
    ("osoby", ("funkcja", "imie", "nazwisko", "telefon", "email")),
)

BIALE = re.compile(r"[\s ]+")
SCHEMAT = re.compile(r"^[a-z][a-z0-9+.-]*://", re.I)
# Adres poczty: rozdzielamy średnikiem, bo przecinek bywa częścią nazwy własnej.
ROZDZIELACZ_POCZTY = re.compile(r"\s*[;,]\s*")
POCZTA = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)

# Telefon: człon to numer z ewentualnym objaśnieniem — przed numerem w postaci
# etykiety („do spraw karnych: …"), po numerze w nawiasie albo po myślniku.
# Człony rozdziela przecinek, średnik albo koniec wiersza.
CZLON_TELEFONU = re.compile(r"[;,\n\r]+")
ETYKIETA = re.compile(r"^([^:0-9]{3,}):\s*")
OBJASNIENIE = re.compile(r"\s*[–—-]\s*([^\d].*)$|\s*\(([^()]*[A-Za-ząćęłńóśźż][^()]*)\)\s*$")
# Zakres („do 53", „i 56") nie jest osobnym numerem — należy do poprzedniego.
ZAKRES = re.compile(r"^(?:do|i|oraz)\s+\d{1,3}$", re.I)
# Zakres doklejony do numeru bez przecinka: „747-38-00 i 56", „611-10-51 do 53".
# Bez wydzielenia ginął przy sprowadzaniu numeru do postaci kanonicznej,
# a jest informacją — mówi, że pod tym urzędem stoi kilka numerów po kolei.
ZAKRES_W_CZLONIE = re.compile(r"\s+((?:do|i|oraz)\s+\d{1,3})\s*$", re.I)
CYFRA_W_TEKSCIE = re.compile(r"\d")


def _zwin(wartosc):
    """Zwija każdy ciąg białych znaków — w tym łamanie wiersza — do jednej spacji."""
    if not wartosc:
        return wartosc
    return BIALE.sub(" ", wartosc).strip()


def _adres_bez_daty(ulica):
    """„Plac Krasińskich 2.04.2006" → „Plac Krasińskich 2/4/6"."""
    return DATA_W_ADRESIE.sub(lambda m: "%s/%s/%s" % (m.group(1), m.group(2), m.group(3)), ulica)


def _witryna_ze_schematem(www):
    wartosc = _zwin(www)
    if not wartosc or SCHEMAT.match(wartosc):
        return wartosc
    # Bez schematu przeglądarka czyta adres jako ścieżkę względną.
    return "https://" + wartosc.lstrip("/")


def _poczta_uporzadkowana(email):
    wartosc = _zwin(email)
    if not wartosc:
        return wartosc
    adresy = []
    for czesc in ROZDZIELACZ_POCZTY.split(wartosc):
        # Biały znak znaczy tu dwie różne rzeczy. Gdy w członie jest jedna
        # małpa, to ślad po łamaniu wiersza wewnątrz adresu („do@mops.krakow.
        # pl") i znika. Gdy małp jest kilka, to jedyny separator między
        # adresami — wtedy człon trzeba po nim rozdzielić, inaczej dwa adresy
        # sklejają się w jeden byt.
        kawalki = [czesc] if czesc.count("@") <= 1 else BIALE.split(czesc)
        for kawalek in kawalki:
            # Kropka na końcu to znak przestankowy zdania, nie część domeny.
            adres = BIALE.sub("", kawalek).rstrip(".;,")
            if adres and adres not in adresy:
                adresy.append(adres)
    return "; ".join(adresy)


def _telefon_z_objasnieniem(wartosc, kanoniczny_telefon):
    """Normalizuje numery w polu, zachowując objaśnienie przy właściwym numerze.

    Zasada ostrożności: nierozpoznanego członu nie zgadujemy i nie doklejamy do
    sąsiedniego numeru — pierwsza wersja tego modułu skleiła tak trzy numery
    sądu w Wejherowie w jeden ciąg. Człon, którego nie da się sprowadzić do
    numeru (infolinia pięciocyfrowa, numer alarmowy doklejony do właściwego),
    idzie na koniec jako tekst przy numerach, które się rozebrały. Dopiero gdy
    nie rozebrał się ani jeden człon, zwracamy pusty ciąg i wołający zostawia
    wartość bez zmian: lepiej wydać zapis nieporządny niż okrojony.
    """
    if not wartosc or not wartosc.strip():
        return ""
    czlony = [c.strip() for c in CZLON_TELEFONU.split(wartosc) if c.strip()]
    if not czlony:
        return ""
    wyniki: list = []
    nierozebrane: list = []
    for czlon_zrodlo in czlony:
        czlon = czlon_zrodlo
        if ZAKRES.match(czlon):
            if not wyniki:
                return ""
            wyniki[-1] = "%s %s" % (wyniki[-1], czlon)
            continue
        if not CYFRA_W_TEKSCIE.search(czlon):
            # Człon bez cyfr to sam opis — nie umiemy go przypisać, odpuszczamy pole.
            return ""

        opisy = []
        zakres = ZAKRES_W_CZLONIE.search(czlon)
        if zakres:
            opisy.append(zakres.group(1).strip())
            czlon = czlon[: zakres.start()].strip()
        etykieta = ETYKIETA.match(czlon)
        if etykieta:
            opisy.append(etykieta.group(1).strip())
            czlon = czlon[etykieta.end():].strip()
        dopasowanie = OBJASNIENIE.search(czlon)
        if dopasowanie:
            opisy.append((dopasowanie.group(1) or dopasowanie.group(2) or "").strip())
            czlon = czlon[: dopasowanie.start()].strip()
        numer = kanoniczny_telefon(czlon)
        if not numer:
            # Człon, którego nie da się sprowadzić do numeru — najczęściej
            # infolinia pięciocyfrowa („(22) 19524") albo numer alarmowy
            # doklejony do właściwego. Nie zgadujemy go i nie doklejamy do
            # sąsiada: idzie na koniec jako tekst, przy numerach, które się
            # rozebrały. Dopiero brak choćby jednego numeru każe odpuścić pole.
            nierozebrane.append(" ".join((czlon, *(o for o in opisy if o))).strip())
            continue
        dopisek = ", ".join(o for o in opisy if o)
        wyniki.append("%s (%s)" % (numer, dopisek) if dopisek else numer)
    if not wyniki:
        return ""
    if nierozebrane:
        return "; ".join(wyniki) + " (" + "; ".join(nierozebrane) + ")"
    return "; ".join(wyniki)


def zastosuj(baza):
    liczby = {
        "adres_z_daty": 0,
        "zwiniete_biale_znaki": 0,
        "witryna_ze_schematem": 0,
        "poczta_uporzadkowana": 0,
        "telefon_rozebrany": 0,
        "witryna_z_pola_poczty": 0,
    }

    for karta_id, ulica in baza.execute(
        "SELECT id, ulica FROM karty WHERE ulica IS NOT NULL AND ulica <> ''"
    ).fetchall():
        nowa = _adres_bez_daty(ulica)
        if nowa != ulica:
            baza.execute("UPDATE karty SET ulica = ? WHERE id = ?", (nowa, karta_id))
            liczby["adres_z_daty"] += 1

    # Telefony idą przed zwijaniem białych znaków: koniec wiersza rozdziela
    # tu człony i po zwinięciu nie dałoby się ich już od siebie odróżnić.
    wiersze = baza.execute(
        "SELECT id, telefon, telefon_zrodlowy FROM karty"
        " WHERE telefon IS NOT NULL AND telefon <> '' AND telefon NOT LIKE '+48%'"
    ).fetchall()
    for karta_id, telefon, zrodlowy in wiersze:
        nowa = _telefon_z_objasnieniem(telefon, kanoniczny_telefon)
        if nowa and nowa != telefon:
            baza.execute(
                "UPDATE karty SET telefon = ?, telefon_zrodlowy = ? WHERE id = ?",
                (nowa, zrodlowy or telefon, karta_id),
            )
            liczby["telefon_rozebrany"] += 1

    for kolumna in KOLUMNY_ZWIJANE:
        wiersze = baza.execute(
            f"SELECT id, {kolumna} FROM karty"
            f" WHERE {kolumna} IS NOT NULL AND {kolumna} <> ''"
        ).fetchall()
        for karta_id, wartosc in wiersze:
            nowa = _zwin(wartosc)
            if nowa != wartosc:
                baza.execute(
                    f"UPDATE karty SET {kolumna} = ? WHERE id = ?", (nowa, karta_id))
                liczby["zwiniete_biale_znaki"] += 1

    for tabela, kolumny in KOLUMNY_ZWIJANE_INNE:
        for kolumna in kolumny:
            wiersze = baza.execute(
                f"SELECT id, {kolumna} FROM {tabela}"
                f" WHERE {kolumna} IS NOT NULL AND {kolumna} <> ''"
            ).fetchall()
            for wiersz_id, wartosc in wiersze:
                nowa = _zwin(wartosc)
                if nowa != wartosc:
                    baza.execute(
                        f"UPDATE {tabela} SET {kolumna} = ? WHERE id = ?", (nowa, wiersz_id))
                    liczby["zwiniete_biale_znaki"] += 1

    for karta_id, www in baza.execute(
        "SELECT id, www FROM karty WHERE www IS NOT NULL AND www <> ''"
    ).fetchall():
        nowa = _witryna_ze_schematem(www)
        if nowa != www:
            baza.execute("UPDATE karty SET www = ? WHERE id = ?", (nowa, karta_id))
            liczby["witryna_ze_schematem"] += 1

    # Adres witryny wpisany w pole poczty. Klient pocztowy dostaje wtedy
    # adres, pod który nie wyśle listu, a witryna zostaje nieznana, choć jest.
    # Przenosimy tylko wtedy, gdy pole witryny jest puste — nie nadpisujemy
    # adresu ustalonego z lepszego źródła.
    for karta_id, email in baza.execute(
        "SELECT id, email FROM karty WHERE email <> '' AND email NOT LIKE '%@%'"
        " AND IFNULL(TRIM(www), '') = ''"
    ).fetchall():
        baza.execute(
            "UPDATE karty SET www = ?, email = '' WHERE id = ?",
            (_witryna_ze_schematem(email.strip()), karta_id))
        liczby["witryna_z_pola_poczty"] += 1

    for karta_id, email in baza.execute(
        "SELECT id, email FROM karty WHERE email IS NOT NULL AND email <> ''"
    ).fetchall():
        nowa = _poczta_uporzadkowana(email)
        if nowa != email:
            baza.execute("UPDATE karty SET email = ? WHERE id = ?", (nowa, karta_id))
            liczby["poczta_uporzadkowana"] += 1

    return liczby


def sprawdz(baza):
    uwagi = []
    # Telefony, których nie da się sprowadzić do postaci kanonicznej. To nie są
    # usterki zapisu, tylko usterki źródła: numer urwany („(41) 368-24-4”),
    # kierunkowy, którego nie ma („(39) 324-70-25”), numer siedmiocyfrowy sprzed
    # reformy albo sama infolinia. Zgadywanie brakujących cyfr byłoby wpisaniem
    # do bazy numeru, pod którym nikt nie odbiera, więc pole zostaje w brzmieniu
    # źródła — ale ma być policzone, a nie przemilczane.
    poza_postacia = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE telefon <> '' AND telefon NOT LIKE '+%'"
    ).fetchone()[0]
    if poza_postacia:
        uwagi.append("telefony poza postacią kanoniczną (usterka źródła): %d"
                     % poza_postacia)
    bez_malpy = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE email <> '' AND email NOT LIKE '%@%'"
    ).fetchone()[0]
    if bez_malpy:
        uwagi.append("wartości w polu poczty bez znaku @: %d" % bez_malpy)
    daty = baza.execute(
        r"SELECT COUNT(*) FROM karty WHERE ulica GLOB '*[0-9].0[0-9].200[0-9]*'"
    ).fetchone()[0]
    if daty:
        uwagi.append("adresy nadal zapisane jako data: %d" % daty)

    lamane = 0
    for kolumna in KOLUMNY_ZWIJANE:
        lamane += baza.execute(
            f"SELECT COUNT(*) FROM karty WHERE {kolumna} LIKE '%'||char(10)||'%'"
            f" OR {kolumna} LIKE '%'||char(13)||'%'"
        ).fetchone()[0]
    if lamane:
        uwagi.append("wartości ze znakiem końca wiersza: %d" % lamane)

    bez_schematu = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE www <> '' AND www NOT LIKE '%://%'"
    ).fetchone()[0]
    if bez_schematu:
        uwagi.append("adresy witryn bez schematu: %d" % bez_schematu)

    poczta = baza.execute(
        "SELECT COUNT(*) FROM karty"
        " WHERE email LIKE '%,%' OR REPLACE(email, '; ', '') LIKE '% %'"
    ).fetchone()[0]
    if poczta:
        uwagi.append("pola poczty z przecinkiem albo spacją: %d" % poczta)

    # Adres, który nie ma kształtu adresu, jest gorszy od pustego pola.
    niepoprawne = 0
    for (wartosc,) in baza.execute("SELECT email FROM karty WHERE email <> ''"):
        if any(not POCZTA.match(a) for a in wartosc.split("; ")):
            niepoprawne += 1
    if niepoprawne:
        uwagi.append("pola poczty o kształcie niebędącym adresem: %d" % niepoprawne)
    return uwagi
