"""Domknięcie hierarchii sądów i uzupełnienie tożsamości terytorialnej.

Trzy luki, które audyt zgłaszał trzykrotnie:

* **Sądy wojskowe stoją bez zwierzchnika.** Siedem sądów garnizonowych i dwa
  okręgowe nie mają jednostki nadrzędnej, więc w drzewie wiszą w próżni.
  Przynależność garnizonu do okręgu wynika z rozporządzenia o siedzibach
  wojskowych sądów, a nie z danych teleadresowych — dlatego jest tu wpisana
  wprost, z nazwy, a nie zgadywana z odległości.
* **Sądy apelacyjne bez jednostki nadrzędnej.** Jedenaście na jedenaście.
  Nad apelacją stoi Sąd Najwyższy i jest w bazie jako karta.
* **Tożsamość terytorialna miast na prawach powiatu.** 65 na 65 bez
  `teryt_jednostki`, choć mają `teryt_siedziby`. W mieście na prawach powiatu
  urząd stoi w tej samej jednostce, którą obsługuje, więc jeden kod jest
  drugim — to nie jest domysł, to definicja.
* **Trzynaście urzędów gmin bez nazwy gminy.** Kod `teryt_jednostki` mają;
  nazwę bierzemy od innych kart z tym samym kodem, nie z nazwy urzędu.

Czego ten moduł nie robi: nie dopisuje nadrzędnej tam, gdzie jej brak jest
stanem prawidłowym (Sąd Najwyższy, Trybunał Konstytucyjny), i nie zgaduje
gminy dla karty, która nie ma kodu terytorialnego — taką zgłasza zastrzeżeniem.
"""

# Rozporządzenie o siedzibach i obszarach właściwości wojskowych sądów:
# okręg poznański obejmuje garnizony zachodnie i północne, warszawski — wschodnie.
GARNIZON_DO_OKREGU = {
    "Wojskowy Sąd Garnizonowy w Gdyni": "Wojskowy Sąd Okręgowy w Poznaniu",
    "Wojskowy Sąd Garnizonowy w Olsztynie": "Wojskowy Sąd Okręgowy w Warszawie",
    "Wojskowy Sąd Garnizonowy w Poznaniu": "Wojskowy Sąd Okręgowy w Poznaniu",
    "Wojskowy Sąd Garnizonowy w Szczecinie": "Wojskowy Sąd Okręgowy w Poznaniu",
    "Wojskowy Sąd Garnizonowy we Wrocławiu": "Wojskowy Sąd Okręgowy w Poznaniu",
    "Wojskowy Sąd Garnizonowy w Lublinie": "Wojskowy Sąd Okręgowy w Warszawie",
    "Wojskowy Sąd Garnizonowy w Warszawie": "Wojskowy Sąd Okręgowy w Warszawie",
}

SAD_NAJWYZSZY = "Sąd Najwyższy"
RODZAJE_POD_SN = ("Sądy apelacyjne", "Wojskowe sądy okręgowe")

# Miasto na prawach powiatu: w kodzie TERC powiat ma numer od 61 wzwyż,
# a gmina jest miejska (ostatnia cyfra 1).
RODZAJ_MIASTA_NPP = "%miast na prawach powiatu%"


def _numer_karty(baza, nazwa):
    wiersz = baza.execute(
        "SELECT id FROM karty WHERE nazwa = ? ORDER BY id LIMIT 1", (nazwa,)
    ).fetchone()
    return wiersz[0] if wiersz else None


def _dopisz_powiazanie(baza, instytucja_id, cel_id, rola):
    baza.execute(
        "INSERT OR IGNORE INTO powiazania(instytucja_id, cel_id, rola) VALUES (?,?,?)",
        (instytucja_id, cel_id, rola),
    )


def zastosuj(baza):
    liczby = {
        "sady_wojskowe_podpiete": 0,
        "apelacje_podpiete": 0,
        "teryt_jednostki_miast": 0,
        "gmina_uzupelniona": 0,
    }

    for garnizon, okreg in GARNIZON_DO_OKREGU.items():
        dziecko = _numer_karty(baza, garnizon)
        rodzic = _numer_karty(baza, okreg)
        if not dziecko or not rodzic:
            continue
        zmiana = baza.execute(
            "UPDATE karty SET jednostka_nadrzedna_id = ?"
            " WHERE id = ? AND jednostka_nadrzedna_id IS NULL",
            (rodzic, dziecko),
        ).rowcount
        if zmiana:
            _dopisz_powiazanie(baza, dziecko, rodzic, "jednostka odwoławcza")
            liczby["sady_wojskowe_podpiete"] += zmiana

    najwyzszy = _numer_karty(baza, SAD_NAJWYZSZY)
    if najwyzszy:
        for rodzaj in RODZAJE_POD_SN:
            wiersze = baza.execute(
                "SELECT id FROM karty WHERE rodzaj = ? AND jednostka_nadrzedna_id IS NULL",
                (rodzaj,),
            ).fetchall()
            for (karta_id,) in wiersze:
                baza.execute(
                    "UPDATE karty SET jednostka_nadrzedna_id = ? WHERE id = ?",
                    (najwyzszy, karta_id),
                )
                _dopisz_powiazanie(baza, karta_id, najwyzszy, "jednostka odwoławcza")
                liczby["apelacje_podpiete"] += 1

    wiersze = baza.execute(
        "SELECT id, teryt_siedziby FROM karty"
        " WHERE rodzaj LIKE ? AND IFNULL(TRIM(teryt_jednostki), '') = ''"
        "   AND LENGTH(IFNULL(teryt_siedziby, '')) = 7",
        (RODZAJ_MIASTA_NPP,),
    ).fetchall()
    for karta_id, teryt in wiersze:
        # Sprawdzamy kształt kodu, zamiast ufać samemu rodzajowi katalogowemu.
        if teryt[2:4] < "61" or teryt[6] != "1":
            continue
        baza.execute(
            "UPDATE karty SET teryt_jednostki = ? WHERE id = ?", (teryt, karta_id))
        liczby["teryt_jednostki_miast"] += 1

    wiersze = baza.execute(
        "SELECT id, teryt_jednostki FROM karty"
        " WHERE IFNULL(TRIM(gmina), '') = '' AND IFNULL(TRIM(teryt_jednostki), '') <> ''"
    ).fetchall()
    for karta_id, teryt in wiersze:
        wzorzec = baza.execute(
            "SELECT gmina, powiat, wojewodztwo FROM karty"
            " WHERE teryt_jednostki = ? AND IFNULL(TRIM(gmina), '') <> ''"
            " GROUP BY gmina ORDER BY COUNT(*) DESC LIMIT 2",
            (teryt,),
        ).fetchall()
        # Dwie różne nazwy gminy na jeden kod znaczą, że kod jest niepewny.
        if len(wzorzec) != 1:
            continue
        gmina, powiat, wojewodztwo = wzorzec[0]
        baza.execute(
            "UPDATE karty SET gmina = ?,"
            " powiat = CASE WHEN IFNULL(TRIM(powiat), '') = '' THEN ? ELSE powiat END,"
            " wojewodztwo = CASE WHEN IFNULL(TRIM(wojewodztwo), '') = ''"
            "                    THEN ? ELSE wojewodztwo END"
            " WHERE id = ?",
            (gmina, powiat, wojewodztwo, karta_id),
        )
        liczby["gmina_uzupelniona"] += 1

    return liczby


def sprawdz(baza):
    uwagi = []
    wiszace = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE rodzaj IN (%s)"
        " AND jednostka_nadrzedna_id IS NULL"
        % ",".join("?" * (len(RODZAJE_POD_SN) + 1)),
        (*RODZAJE_POD_SN, "Wojskowe sądy garnizonowe"),
    ).fetchone()[0]
    if wiszace:
        uwagi.append("sądy bez jednostki nadrzędnej: %d" % wiszace)

    miasta = baza.execute(
        "SELECT COUNT(*) FROM karty WHERE rodzaj LIKE ?"
        " AND IFNULL(TRIM(teryt_jednostki), '') = ''",
        (RODZAJ_MIASTA_NPP,),
    ).fetchone()[0]
    if miasta:
        uwagi.append("miasta na prawach powiatu bez tożsamości terytorialnej: %d" % miasta)

    gminy = baza.execute(
        "SELECT nazwa FROM karty WHERE rodzaj LIKE '%gmin%'"
        " AND IFNULL(TRIM(gmina), '') = ''"
    ).fetchall()
    for (nazwa,) in gminy:
        uwagi.append("urząd gminy bez nazwy gminy, brak kodu do odczytu: %s" % nazwa)
    return uwagi
