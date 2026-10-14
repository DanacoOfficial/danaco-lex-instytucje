"""Odświeżenie danych adwokatów i radców z rejestrów otwartych (pkt 38, zarzut R5).

DECYZJA OPERATORA 19.09.2026: przed wytworzeniem zestawu kancelarii odświeżyć dane
adwokatów i radców z rejestrów (rejestradwokatow.pl, rejestrradcow.pl).

Droga pobrania, ustalona z witryn (sprostowane w rundzie 4, zarzut R5f):

- **adwokaci** — rejestradwokatow.pl. robots.txt: `Crawl-delay: 10`, bez `Disallow`.
  Wykaz zbiorczy `/adwokat/list/strona/<N>` daje odnośniki do profili; adres miejsca
  wykonywania zawodu jest wyłącznie na profilu `/adwokat/<slug>` — profil po profilu,
  jeden strumień, 1 żądanie na 10 s (crawl-delay wiążący dla hosta; nie rozkładamy
  zapytań na inne serwery ani adresy, żeby go obejść). To pobranie daje realny adres.

- **radcowie** — rejestrradcow.pl. Serwis **nie przekierowuje** (HTTP 200) i **nie ma
  robots.txt** (404). Ma własny wykaz zbiorczy `POST /Home/GetDataW` z parametrem
  `page` (ok. 3 836 stron po 15 wpisów, ~57,5 tys. radców). Wykaz podaje nazwisko,
  imiona, numer wpisu, izbę (OIRP), miejscowość (siedzibę izby) i stan wykonywania
  zawodu — **nie podaje adresu wykonywania zawodu**. Stąd odświeżamy z niego stan
  wpisu (numer, izba, miejscowość, stan) z URL i cytatem jako dowodem; adresu ulicy
  wykaz nie niesie, więc go nie uzupełniamy. Wyszukiwarki szukajradcy.pl `/search`
  **nie ruszamy** (zabroniona przez robots.txt tamtego hosta). Pobranie wykazu jest
  równoległe (do 4 połączeń), wznawialne po stronach, z pauzą przy 429/5xx.

Pobieracz **niczego nie dopisuje do bazy**: zapisuje odświeżone rekordy do JSONL
(z URL i dosłownym cytatem jako dowodem, zarzut R5e), z których `przygotuj_kancelarie.py`
bierze dane, gdy są. Bieg jest wznawialny: pomija klucze już zapisane (adwokaci — slug,
radcowie — numer strony), dopisuje do pliku wyniku i pliku postępu. Profil/strona,
której nie udało się pobrać, **nie trafia do pliku postępu** (zarzut R5a) — zostanie
pobrana ponownie przy wznowieniu.
"""

import argparse
import html
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

UA = ("DanacoLEX/1.0 (+https://danaco-lex.pl; kontakt: dnaharnowicz@danaco-group.pl)")
BAZA_ADW = "https://rejestradwokatow.pl"
BAZA_RAD = "https://rejestrradcow.pl"
# Crawl-delay wymuszony przez robots.txt rejestradwokatow.pl; radcowie bez robots.
ODSTEP_ADW = 10.0
ODSTEP_RAD = 0.0
# Wykaz radców: do 4 równoległych połączeń z tego serwera (decyzja Operatora, tempo).
ROWNOLEGLE_RAD = 4
STRON_RAD_NA_START = 3836

# Numer wpisu adwokata bez względu na wielkość liter (zarzut R5a): „(WAW/ADW/12106)".
_NUMER_WPISU = re.compile(r"\(([A-Za-zŁŚŻŹĆŃÓĄĘłśżźćńóąę]+/Adw/\d+)\)", re.IGNORECASE)
_KOD = re.compile(r"\b(\d{2}-\d{3})\b")
_ADW_SLUG = re.compile(r"https://rejestradwokatow\.pl/adwokat/([a-z0-9-]+)")
# Wiersz wykazu radców: sześć komórek `col-sm-2` (nazwisko, imiona, nr, OIRP, miasto, stan).
_WIERSZ_RAD = re.compile(r'(?is)<div\s+Class="row data[12]"\s*>(.*?)</div>\s*</div>')
_KOMORKA_RAD = re.compile(
    r'(?is)visible-sm visible-md\s+visible-lg col-sm-2"\s*>(.*?)</div>')
_OSTATNIA_STRONA = re.compile(r'(?is)id="(\d+)"\s*>\s*Ostatnia')


def _bez_skryptow(html):
    html = re.sub(r"(?is)<script.*?</script>", " ", html or "")
    html = re.sub(r"(?is)<style.*?</style>", " ", html)
    return html


def _linie(html):
    """Widoczny tekst strony rozbity na wiersze (bez skryptów i znaczników)."""
    html = _bez_skryptow(html)
    html = html.replace("&nbsp;", " ").replace("&amp;", "&")
    tekst = re.sub(r"(?s)<[^>]+>", "\n", html)
    return [w.strip() for w in tekst.splitlines() if w.strip()]


# --- Adwokaci: rejestradwokatow.pl -------------------------------------------------

def slugi_adwokatow(html):
    """Odnośniki profili adwokatów ze strony wykazu (albo wyników), bez powtórzeń."""
    wynik, widziane = [], set()
    for dop in _ADW_SLUG.finditer(html or ""):
        slug = dop.group(1)
        if slug in ("wyszukaj", "list") or slug in widziane:
            continue
        widziane.add(slug)
        wynik.append(slug)
    return wynik


def _blok_miejsca(html):
    """Fragment HTML bloku „MIEJSCE WYKONYWANIA ZAWODU" (do następnego nagłówka)."""
    poz = (html or "").find("MIEJSCE WYKONYWANIA")
    if poz < 0:
        return ""
    blok = re.search(r'(?is)<div class="line_list_K">(.*?)(?:<h3|</section|</main|$)',
                     html[poz:])
    return blok.group(1) if blok else ""


def _miejsca_adwokata(html):
    """Miejsca wykonywania zawodu z bloku `line_list_K` profilu adwokata.

    Każde miejsce: <strong>forma</strong><br>nazwa<br>ulica<br>kod miasto<br> oraz
    wiersze telefonów („Etykieta: numer") i „Email: …". Zwraca listę słowników
    w kształcie tabeli `adwokaci.miejsca_wykonywania` (zgodnym z kancelarie.py).
    """
    tresc = _blok_miejsca(html)
    if not tresc:
        return []
    miejsca = []
    for kawalek in re.split(r'(?is)<div>', tresc):
        if "<strong>" not in kawalek:
            continue
        fragmenty = [f.strip() for f in re.split(r"(?i)<br\s*/?>", kawalek)]
        fragmenty = [re.sub(r"(?s)<[^>]+>", " ", f).replace("&amp;", "&").strip()
                     for f in fragmenty]
        fragmenty = [" ".join(f.split()) for f in fragmenty if f.strip()]
        if not fragmenty:
            continue
        forma = fragmenty[0]
        nazwa = ulica = kod_miejscowosc = ""
        telefony = []
        reszta = fragmenty[1:]
        pola = []
        for f in reszta:
            if re.match(r"(?i)^email\s*:", f):
                continue  # e-mail miejsca pomijamy — kształt zgodny z bazą
            m = re.match(r"(?i)^(kom[oó]rkowy|stacjonarny|telefon|faks|brak informacji|"
                         r"tel\.?|fax)\s*:\s*(.+)$", f)
            if m:
                telefony.append(m.group(2).strip())
                continue
            pola.append(f)
        if pola:
            nazwa = pola[0]
        for f in pola[1:]:
            if _KOD.search(f) and not kod_miejscowosc:
                kod_miejscowosc = f
            elif not ulica:
                ulica = f
        miejsca.append({"forma": forma, "nazwa": nazwa, "ulica": ulica,
                        "kod_miejscowosc": kod_miejscowosc, "telefony": telefony})
    return miejsca


def _cytat_miejsca(html):
    """Dosłowny cytat bloku miejsca wykonywania (zarzut R5e) — z adresem w treści."""
    poz = (html or "").find("MIEJSCE WYKONYWANIA")
    if poz < 0:
        return ""
    urwany = html[poz:]
    kres = re.search(r"(?is)<h3", urwany[1:])
    if kres:
        urwany = urwany[:kres.start() + 1]
    linie = _linie(urwany)
    return " · ".join(linie)[:500]


def parsuj_adwokata(html, url=""):
    """Rekord odświeżenia adwokata z profilu: imię i nazwisko, numer wpisu, status,
    miejsca wykonywania (z adresami), cytat. `url` i cytat idą do dowodu (R5, R5e)."""
    linie = _linie(html)
    numer = ""
    dop = _NUMER_WPISU.search(html or "")
    if dop:
        numer = dop.group(1)
    imie_nazwisko = ""
    for i, w in enumerate(linie):
        if w.startswith("(") and _NUMER_WPISU.search(w) and i > 0:
            imie_nazwisko = linie[i - 1]
            break
    status = ""
    for i, w in enumerate(linie[:-1]):
        if w.rstrip(":").lower() == "status":
            status = linie[i + 1]
            break
    miejsca = _miejsca_adwokata(html)
    cytat = _cytat_miejsca(html) if miejsca else ""
    return {
        "rejestr": "adwokaci",
        "numer_wpisu": numer,
        "imie_nazwisko": imie_nazwisko,
        "status": status,
        "miejsca_wykonywania": miejsca,
        "url": url,
        "cytat": cytat,
        "dowod": "Krajowy Rejestr Adwokatów, profil %s" % url,
        "pobrano": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


# --- Radcowie: rejestrradcow.pl (wykaz zbiorczy POST /Home/GetDataW) ---------------

def _tekst_komorki(fragment):
    """Widoczny tekst komórki wykazu z rozwiniętymi encjami HTML (zarzut R5f, R5e).

    Bez `html.unescape` izby z polskimi znakami zapisane encją (np. „OIRP Ł&#211;DŹ")
    nie dopasowują się do bazy, a cytat radcy niesie surowe „&#211;”.
    """
    return " ".join(html.unescape(re.sub(r"(?s)<[^>]+>", " ", fragment or "")).split())


def wiersze_radcow(html):
    """Rekordy radców z jednej strony wykazu zbiorczego rejestrradcow.pl.

    Sześć kolumn: nazwisko, imiona, numer wpisu, izba (OIRP), miejscowość, stan.
    Miejscowość to nazwa z wykazu (nie slug, zarzut R5c); adresu ulicy wykaz nie ma.
    """
    wynik = []
    for dop in _WIERSZ_RAD.finditer(html or ""):
        komorki = [_tekst_komorki(k) for k in _KOMORKA_RAD.findall(dop.group(1))]
        if len(komorki) < 6:
            continue
        nazwisko, imiona, numer, izba, miejscowosc, stan = komorki[:6]
        wynik.append({"nazwisko": nazwisko, "imiona": imiona, "numer_wpisu": numer,
                      "izba": izba, "miejscowosc": miejscowosc, "stan": stan})
    return wynik


def liczba_stron_radcow(html):
    """Ostatnia strona wykazu radców z odnośnika „Ostatnia" (zarzut R5b, R5f)."""
    dop = _OSTATNIA_STRONA.search(html or "")
    return int(dop.group(1)) if dop else 1


def _rekord_radcy(wiersz, strona):
    # URL odtwarza żądanie, z którego pochodzi cytat: POST /Home/GetDataW page=N
    # (GET /Home/Index?page=N zawsze zwraca stronę 1 — zarzut R5e).
    url = "%s/Home/GetDataW" % BAZA_RAD
    zadanie = "POST %s page=%d" % (url, strona)
    cytat = " ".join(x for x in (wiersz["nazwisko"], wiersz["imiona"],
                                 wiersz["numer_wpisu"], wiersz["izba"],
                                 wiersz["miejscowosc"], wiersz["stan"]) if x)
    return {
        "rejestr": "radcowie",
        "nazwisko": wiersz["nazwisko"],
        "imiona": wiersz["imiona"],
        "numer_wpisu": wiersz["numer_wpisu"],
        "izba": wiersz["izba"],
        "miejscowosc": wiersz["miejscowosc"],
        "stan": wiersz["stan"],
        "url": url,
        "zadanie": zadanie,
        "cytat": cytat,
        "dowod": ("Krajowy Rejestr Radców Prawnych KIRP, wykaz zbiorczy "
                  "rejestrradcow.pl, %s (wpis, izba, miejscowość, stan; "
                  "wykaz nie podaje adresu wykonywania zawodu)" % zadanie),
        "pobrano": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def pobierz_strone_radcow(strona):
    """Jedna strona wykazu zbiorczego radców (POST /Home/GetDataW, page=N)."""
    dane = {"nazwisko": "", "imie": "", "nrwpisu": "", "districts": "0",
            "cities": "0", "stan": "0", "page": str(strona)}
    return pobierz("%s/Home/GetDataW" % BAZA_RAD, dane=dane)


# --- Warstwa sieciowa: pobranie z ponawianiem, User-Agent, odstęp -------------------

def pobierz(url, dane=None, prob=5, odstep_bledu=5.0):
    """Pobiera stronę z nagłówkiem User-Agent projektu i ponawianiem z odstępem.

    `dane` — słownik pól POST. Zwraca tekst albo "". Ponawia przy błędzie sieci,
    5xx i 429 (odstęp rośnie — pauza wymagana decyzją Operatora), nie ponawia 404.
    """
    ciało = urllib.parse.urlencode(dane).encode() if dane else None
    naglowki = {"User-Agent": UA}
    if dane:
        naglowki["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
        naglowki["X-Requested-With"] = "XMLHttpRequest"
    for proba in range(prob):
        try:
            zad = urllib.request.Request(url, data=ciało, headers=naglowki)
            with urllib.request.urlopen(zad, timeout=40) as odp:
                return odp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as blad:
            if blad.code == 404:
                return ""
            if blad.code < 500 and blad.code != 429:
                return ""
        except (urllib.error.URLError, TimeoutError, OSError):
            pass
        time.sleep(odstep_bledu * (proba + 1))
    return ""


def _wczytaj_postep(sciezka):
    zrobione = set()
    if sciezka.exists():
        with sciezka.open(encoding="utf-8") as plik:
            for wiersz_surowy in plik:
                wiersz = wiersz_surowy.strip()
                if wiersz:
                    zrobione.add(wiersz)
    return zrobione


def bieg_adwokaci(wyjscie, limit=0, odstep=ODSTEP_ADW, dziennik=None):
    """Odświeża adwokatów: wykaz zbiorczy → profile → adresy. Wznawialny.

    Jeden strumień, crawl-delay `odstep` (10 s). Profil, którego nie udało się
    pobrać, nie trafia do pliku postępu (zarzut R5a) — zostanie pobrany ponownie.
    """
    kat = Path(wyjscie)
    kat.mkdir(parents=True, exist_ok=True)
    plik_wynik = kat / "adwokaci.jsonl"
    plik_postep = kat / "adwokaci-postep.txt"
    zrobione = _wczytaj_postep(plik_postep)
    _log(dziennik, "adwokaci: start, już zrobione %d" % len(zrobione))
    strona1 = pobierz("%s/adwokat/list/strona/1" % BAZA_ADW)
    strony = _liczba_stron_adw(strona1)
    _log(dziennik, "adwokaci: stron wykazu %d" % strony)
    zapisane = 0
    with plik_wynik.open("a", encoding="utf-8") as wynik, \
            plik_postep.open("a", encoding="utf-8") as postep:
        for nr in range(1, strony + 1):
            html = strona1 if nr == 1 else pobierz("%s/adwokat/list/strona/%d" % (BAZA_ADW, nr))
            time.sleep(odstep)
            for slug in slugi_adwokatow(html):
                if slug in zrobione:
                    continue
                url = "%s/adwokat/%s" % (BAZA_ADW, slug)
                profil = pobierz(url)
                time.sleep(odstep)
                if not profil:
                    # Profil niepobrany — NIE oznaczamy jako zrobiony (zarzut R5a).
                    _log(dziennik, "adwokaci: nie pobrano %s — do ponowienia" % slug)
                    continue
                rekord = parsuj_adwokata(profil, url)
                wynik.write(json.dumps(rekord, ensure_ascii=False) + "\n")
                wynik.flush()
                zrobione.add(slug)
                postep.write(slug + "\n")
                postep.flush()
                zapisane += 1
                if limit and zapisane >= limit:
                    _log(dziennik, "adwokaci: osiągnięto limit %d" % limit)
                    return zapisane
    _log(dziennik, "adwokaci: koniec, zapisano %d" % zapisane)
    return zapisane


def _liczba_stron_adw(html):
    numery = [int(n) for n in re.findall(r"/adwokat/list/strona/(\d+)", html or "")]
    return max(numery) if numery else 1


def bieg_radcowie(wyjscie, limit=0, rownolegle=ROWNOLEGLE_RAD, dziennik=None):
    """Odświeża radców z wykazu zbiorczego rejestrradcow.pl. Wznawialny po stronach.

    Wszystkie strony wykazu (zarzut R5b), do `rownolegle` połączeń naraz (decyzja
    Operatora, tempo). Strona, której nie udało się pobrać, nie trafia do postępu.
    """
    kat = Path(wyjscie)
    kat.mkdir(parents=True, exist_ok=True)
    plik_wynik = kat / "radcowie.jsonl"
    plik_postep = kat / "radcowie-postep.txt"
    zrobione = {int(x) for x in _wczytaj_postep(plik_postep) if x.isdigit()}
    strona1 = pobierz_strone_radcow(1)
    strony = liczba_stron_radcow(strona1)
    _log(dziennik, "radcowie: start, już zrobione stron %d, stron wykazu %d"
         % (len(zrobione), strony))
    if limit:
        strony = min(strony, limit)
    do_zrobienia = [n for n in range(1, strony + 1) if n not in zrobione]
    blokada = threading.Lock()
    licznik = {"wpisy": 0, "strony": 0}
    wynik = plik_wynik.open("a", encoding="utf-8")
    postep = plik_postep.open("a", encoding="utf-8")

    def obsluz(nr):
        html = strona1 if nr == 1 else pobierz_strone_radcow(nr)
        if not html:
            return nr, None
        return nr, wiersze_radcow(html)

    try:
        with ThreadPoolExecutor(max_workers=rownolegle) as pula:
            zadania = {pula.submit(obsluz, nr): nr for nr in do_zrobienia}
            for przyszlosc in as_completed(zadania):
                nr, wiersze = przyszlosc.result()
                if wiersze is None:
                    _log(dziennik, "radcowie: nie pobrano strony %d — do ponowienia" % nr)
                    continue
                with blokada:
                    for wiersz in wiersze:
                        wynik.write(json.dumps(_rekord_radcy(wiersz, nr),
                                               ensure_ascii=False) + "\n")
                    wynik.flush()
                    postep.write("%d\n" % nr)
                    postep.flush()
                    licznik["wpisy"] += len(wiersze)
                    licznik["strony"] += 1
                    if licznik["strony"] % 200 == 0:
                        _log(dziennik, "radcowie: stron %d, wpisów %d"
                             % (licznik["strony"], licznik["wpisy"]))
    finally:
        wynik.close()
        postep.close()
    _log(dziennik, "radcowie: koniec, stron %d, wpisów %d"
         % (licznik["strony"], licznik["wpisy"]))
    return licznik["wpisy"]


def _log(dziennik, tekst):
    wiersz = "%s %s" % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), tekst)
    if dziennik:
        with open(dziennik, "a", encoding="utf-8") as plik:
            plik.write(wiersz + "\n")
    print(wiersz, flush=True)


def _zapisz_postep_json(kat):
    """Migawka postępu (liczby) do pliku, by dało się śledzić bieg z zewnątrz."""
    kat = Path(kat)
    stan: dict[str, object] = {"czas": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    for rejestr in ("adwokaci", "radcowie"):
        pp = kat / ("%s-postep.txt" % rejestr)
        pw = kat / ("%s.jsonl" % rejestr)
        stan["%s_postep" % rejestr] = sum(1 for _ in pp.open(encoding="utf-8")) if pp.exists() else 0
        stan["%s_zapisane" % rejestr] = sum(1 for _ in pw.open(encoding="utf-8")) if pw.exists() else 0
    (kat / "postep.json").write_text(
        json.dumps(stan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return stan


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rejestr", choices=["adwokaci", "radcowie", "oba"], default="oba")
    parser.add_argument("--wyjscie", required=True, help="katalog na JSONL, postęp i dziennik")
    parser.add_argument("--limit", type=int, default=0, help="0 = całość; >0 = próba N")
    parser.add_argument("--odstep-adw", type=float, default=ODSTEP_ADW)
    parser.add_argument("--rownolegle-rad", type=int, default=ROWNOLEGLE_RAD)
    argumenty = parser.parse_args(argv)
    kat = Path(argumenty.wyjscie)
    kat.mkdir(parents=True, exist_ok=True)
    dziennik = str(kat / "dziennik.log")
    if argumenty.rejestr in ("radcowie", "oba"):
        bieg_radcowie(kat, argumenty.limit, argumenty.rownolegle_rad, dziennik)
        _zapisz_postep_json(kat)
    if argumenty.rejestr in ("adwokaci", "oba"):
        bieg_adwokaci(kat, argumenty.limit, argumenty.odstep_adw, dziennik)
        _zapisz_postep_json(kat)
    stan = _zapisz_postep_json(kat)
    print(json.dumps(stan, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
