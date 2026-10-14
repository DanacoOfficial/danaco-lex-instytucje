"""Ścieżki zaskarżenia czynności notariusza i komornika.

Warstwa zbudowana w `sciezki_odwolawcze` obejmuje organy administracji —
notariusz i komornik organami administracji nie są, więc wypadli z niej oba
największe rodzaje w bazie: 3 578 kancelarii notarialnych i 2 736 kancelarii
komorniczych. Droga zaskarżenia jest jednak w obu wypadkach wskazana wprost
w ustawie i prowadzi do sądu, nie do organu wyższego stopnia.

* **Notariusz.** Na odmowę dokonania czynności notarialnej służy zażalenie do
  sądu okręgowego właściwego ze względu na siedzibę kancelarii (art. 83 § 1
  Prawa o notariacie). Sąd rozpoznaje je jako sąd cywilny — nie ma tu ani
  drogi administracyjnej, ani skargi do sądu administracyjnego, więc kroku
  z WSA nie dokładamy.
* **Komornik.** Na czynność komornika, a także na zaniechanie czynności,
  służy skarga do sądu rejonowego, przy którym komornik działa (art. 767 § 1
  k.p.c.). Skargę wnosi się do samego komornika. Na postanowienie sądu
  zażalenie przysługuje tylko w wypadkach wskazanych w ustawie — dlatego krok
  drugi ma pewność „zależna od rodzaju sprawy", a nie „z przepisu".

Sąd wskazujemy kartą z bazy. U komorników pierwszeństwo ma nazwa własna, bo
niesie sąd wprost („Komornik Sądowy przy Sądzie Rejonowym w Bartoszycach");
dopiero gdy nazwa milczy, sięgamy po TERYT siedziby i obszary właściwości
sądów. U notariuszy zostaje sam TERYT — nazwa kancelarii sądu nie wymienia.

Sąd okręgowy odczytujemy przez sąd rejonowy: obszary właściwości okręgów są
w bazie zapisane szczątkowo, a każdy z 319 sądów rejonowych ma wskazaną
jednostkę nadrzędną. Droga przez rejonowy daje wskazanie pełniejsze i zgodne
z rozporządzeniem o siedzibach i obszarach właściwości sądów.
"""

import re

RODZAJ_NOTARIUSZ = "Kancelarie notarialne"
RODZAJ_KOMORNIK = "Komornicy sądowi"
RODZAJ_SR = "Sądy rejonowe"
RODZAJ_SO = "Sądy okręgowe"

PODSTAWA_NOTARIUSZ = "art. 83 § 1 ustawy — Prawo o notariacie"
PODSTAWA_KOMORNIK = "art. 767 § 1 k.p.c."
PODSTAWA_ZAZALENIE = "art. 767(4) § 1 k.p.c."

# Nazwa komornika niesie sąd, ale zaraz po nazwie miasta stoi imię, a bywa też
# słowo „zastępca". Nie zgadujemy, gdzie kończy się miasto — bierzemy do
# trzech słów po przyimku i sprawdzamy je wobec wykazu siedzib sądów,
# od najdłuższego („Nowy Dwór Mazowiecki") do najkrótszego („Ełk").
PRZY_SADZIE = re.compile(
    r"przy\s+Sądzie\s+Rejonowym\s+(?:we|w)\s+((?:[\w-]+\s*){1,3})")
# Nazwa własna sądu: „Sąd Rejonowy w Białymstoku" — ta sama forma miasta, co
# w nazwie komornika, więc daje klucz bez odmieniania czegokolwiek.
SIEDZIBA_SADU = re.compile(r"(?:we|w)\s+(.+)$")


def _obszary(baza, rodzaj):
    """TERYT → karta sądu właściwego, pod kluczem pełnym i pod skróconymi.

    Ostatnia cyfra kodu gminy mówi o jej rodzaju: gmina miejsko-wiejska ma
    osobny kod dla miasta i dla obszaru wiejskiego. Kancelaria w Piasecznie
    nosi 1418044, a obszar właściwości sądu 1418043 — ten sam Piaseczno,
    inna cyfra rodzaju. Dlatego obok klucza pełnego zapisujemy skrócony do
    gminy bez rodzaju i do powiatu, a dobór schodzi po nich kolejno.
    """
    wynik = {}
    for teryt, kartoteka, nazwa in baza.execute(
        "SELECT w.teryt, k.id, k.nazwa FROM wlasciwosc AS w"
        " JOIN karty AS k ON k.id = w.instytucja_id"
        " WHERE k.rodzaj = ? AND w.teryt <> ''", (rodzaj,)
    ):
        pelny = (teryt or "").strip()
        if not pelny:
            continue
        for dlugosc in (7, 6, 4):
            klucz = pelny[:dlugosc]
            if len(klucz) == dlugosc and klucz not in wynik:
                wynik[klucz] = (kartoteka, nazwa)
    return wynik


def _sady_wedle_siedziby(baza, rodzaj):
    """Nazwa siedziby → karta sądu, pod nazwą własną i pod brzmieniem z nazwy sądu.

    Nazwa komornika podaje miasto w miejscowniku („w Białymstoku"), a karta
    sądu w mianowniku („Białystok"). Zamiast odmieniać nazwy miast bierzemy
    drugi klucz wprost z nazwy sądu — ona nosi tę samą formę co nazwa
    komornika, bo obie mówią „Sąd Rejonowy w Białymstoku".
    """
    wynik = {}
    for kartoteka, nazwa, miejscowosc in baza.execute(
        "SELECT id, nazwa, miejscowosc FROM karty WHERE rodzaj = ?", (rodzaj,)
    ):
        klucze = [(miejscowosc or "").strip()]
        z_nazwy = SIEDZIBA_SADU.search(nazwa or "")
        if z_nazwy:
            klucze.append(z_nazwy.group(1).strip())
        for klucz_surowy in klucze:
            klucz = klucz_surowy.casefold()
            if klucz and klucz not in wynik:
                wynik[klucz] = (kartoteka, nazwa)
    return wynik


def _okregowy_wedle_rejonowego(baza):
    """Karta sądu rejonowego → karta jego sądu okręgowego, z jednostki nadrzędnej."""
    wynik = {}
    for rejonowy, okregowy, nazwa in baza.execute(
        "SELECT k.id, n.id, n.nazwa FROM karty AS k JOIN karty AS n"
        " ON n.id = k.jednostka_nadrzedna_id"
        " WHERE k.rodzaj = ? AND n.rodzaj = ?", (RODZAJ_SR, RODZAJ_SO)
    ):
        wynik[rejonowy] = (okregowy, nazwa)
    return wynik


def _po_teryt(obszary, teryt):
    """Sąd właściwy dla kodu TERYT — gmina, potem powiat jako przybliżenie."""
    kod = (teryt or "").strip()
    for dlugosc in (7, 6, 4):
        trafienie = obszary.get(kod[:dlugosc])
        if trafienie:
            return trafienie
    return None


def _sad_komornika(nazwa, wedle_nazwy):
    """Sąd wyczytany z nazwy własnej komornika, jeżeli nazwa go niesie."""
    dopasowanie = PRZY_SADZIE.search(nazwa or "")
    if not dopasowanie:
        return None
    czlony = dopasowanie.group(1).split()
    for ile in (3, 2, 1):
        trafienie = wedle_nazwy.get(" ".join(czlony[:ile]).casefold())
        if trafienie:
            return trafienie
    return None


def _kroki(baza):
    """Wylicza wiersze do wstawienia. Wydzielone, żeby `sprawdz` liczył tak samo."""
    rejonowe_obszar = _obszary(baza, RODZAJ_SR)
    okregowe_obszar = _obszary(baza, RODZAJ_SO)
    rejonowe_nazwa = _sady_wedle_siedziby(baza, RODZAJ_SR)
    nad_rejonowym = _okregowy_wedle_rejonowego(baza)

    def okregowy_dla(teryt):
        """Okręg właściwy: wprost z obszaru, a gdy go brak — przez rejonowy."""
        wskazanie = _po_teryt(okregowe_obszar, teryt)
        if wskazanie:
            return wskazanie
        rejonowy = _po_teryt(rejonowe_obszar, teryt)
        return nad_rejonowym.get(rejonowy[0]) if rejonowy else None

    wiersze, bez_sadu = [], {RODZAJ_NOTARIUSZ: 0, RODZAJ_KOMORNIK: 0}

    for kartoteka, teryt_j, teryt_s in baza.execute(
        "SELECT id, teryt_jednostki, teryt_siedziby FROM karty WHERE rodzaj = ?",
        (RODZAJ_NOTARIUSZ,),
    ).fetchall():
        sad = okregowy_dla(teryt_j or teryt_s)
        if sad is None:
            bez_sadu[RODZAJ_NOTARIUSZ] += 1
            continue
        wiersze.append((kartoteka, 1, 1, "odmowa dokonania czynności notarialnej",
                        "zazalenie_notariusz", sad[0], sad[1], PODSTAWA_NOTARIUSZ,
                        "z przepisu",
                        "zażalenie wnosi się za pośrednictwem notariusza, który odmówił"))

    for kartoteka, nazwa, teryt_j, teryt_s in baza.execute(
        "SELECT id, nazwa, teryt_jednostki, teryt_siedziby FROM karty WHERE rodzaj = ?",
        (RODZAJ_KOMORNIK,),
    ).fetchall():
        sad = _sad_komornika(nazwa, rejonowe_nazwa) \
            or _po_teryt(rejonowe_obszar, teryt_j or teryt_s)
        if sad is None:
            bez_sadu[RODZAJ_KOMORNIK] += 1
            continue
        wiersze.append((kartoteka, 1, 1, "czynność albo zaniechanie czynności komornika",
                        "skarga_na_komornika", sad[0], sad[1], PODSTAWA_KOMORNIK,
                        "z przepisu", "skargę wnosi się do komornika, który dokonał czynności"))
        okregowy = nad_rejonowym.get(sad[0]) or okregowy_dla(teryt_j or teryt_s)
        if okregowy is None:
            continue
        wiersze.append((kartoteka, 1, 2, "gdy ustawa przewiduje zażalenie",
                        "zazalenie_sad_okregowy", okregowy[0], okregowy[1],
                        PODSTAWA_ZAZALENIE, "zależna od rodzaju sprawy",
                        "zażalenie służy wyłącznie w wypadkach wskazanych w ustawie"))
    return wiersze, bez_sadu


def zastosuj(baza):
    wiersze, bez_sadu = _kroki(baza)
    baza.executemany(
        "INSERT OR REPLACE INTO sciezki_odwolawcze"
        " (instytucja_id, wariant, krok, warunek, tryb, organ_id, organ_nazwa,"
        "  podstawa_prawna, pewnosc, uwaga)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", wiersze)
    return {
        "krokow": len(wiersze),
        "kart": len({w[0] for w in wiersze}),
        "notariusze_bez_sadu": bez_sadu[RODZAJ_NOTARIUSZ],
        "komornicy_bez_sadu": bez_sadu[RODZAJ_KOMORNIK],
    }


def sprawdz(baza):
    uwagi = []
    for rodzaj in (RODZAJ_NOTARIUSZ, RODZAJ_KOMORNIK):
        bez = baza.execute(
            "SELECT COUNT(*) FROM karty k WHERE k.rodzaj = ? AND NOT EXISTS"
            " (SELECT 1 FROM sciezki_odwolawcze s WHERE s.instytucja_id = k.id)",
            (rodzaj,)).fetchone()[0]
        if bez:
            uwagi.append("%s bez ścieżki zaskarżenia: %d" % (rodzaj, bez))
    return uwagi
