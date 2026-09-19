"""Odświeżenie danych adwokatów i radców z rejestrów otwartych (pkt 38, zarzut R5).

DECYZJA OPERATORA 19.09.2026: przed wytworzeniem zestawu kancelarii odświeżyć adresy
miejsca wykonywania zawodu z rejestrów (rejestradwokatow.pl, rejestrradcow.pl).

Najtańsza uczciwa droga, ustalona z witryn:

- **adwokaci** — rejestradwokatow.pl. robots.txt: `Crawl-delay: 10`, bez `Disallow`.
  Wykaz zbiorczy `/adwokat/list/strona/<N>` daje odnośniki do profili (100 na stronę);
  adres miejsca wykonywania zawodu jest na profilu `/adwokat/<slug>` — profil po profilu,
  1 żądanie na 10 s (przestrzegamy crawl-delay, nie 1/s).
- **radcowie** — rejestrradcow.pl przekierowuje do szukajradcy.pl. robots.txt tej
  witryny **zabrania `/search`**, więc wyszukiwarki nie ruszamy. Dozwolone są strony
  miast `/radca-prawny-<miasto>` (są w mapie strony `pages-sitemap.xml`) i profile
  `/lawyers/<slug>` — stamtąd bierzemy adres, 1 żądanie/s.
  UWAGA: szukajradcy.pl to katalog dobrowolny (część radców ma profil), więc pokrycie
  adresów jest **częściowe**; pełny adres każdego radcy jest wyłącznie za wyszukiwarką
  zabronioną przez robots — pozostaje do decyzji Operatora (patrz CZESC-3.md).

Pobieracz **niczego nie dopisuje do bazy**: zapisuje odświeżone rekordy do JSONL
(z URL i cytatem jako dowodem), z których `przygotuj_kancelarie.py` bierze adres,
gdy jest (wpisy jeszcze niepobrane — z bazy, oznaczone w dowodzie). Bieg jest
wznawialny: pomija klucze już zapisane, dopisuje do pliku wyniku i pliku postępu.
"""

import argparse
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = ("DanacoLEX/1.0 (+https://danaco-lex.pl; kontakt: dnaharnowicz@danaco-group.pl)")
BAZA_ADW = "https://rejestradwokatow.pl"
BAZA_RAD = "https://szukajradcy.pl"
# Crawl-delay wymuszony przez robots.txt rejestradwokatow.pl; radcowie bez robots — 1/s.
ODSTEP_ADW = 10.0
ODSTEP_RAD = 1.0

_NUMER_WPISU = re.compile(r"\(([A-ZŁŚŻŹĆŃÓĄĘ]+/Adw/\d+)\)")
_KOD = re.compile(r"\b(\d{2}-\d{3})\b")
_LAWYER_URL = re.compile(r"https://szukajradcy\.pl/lawyers/[A-Za-z0-9_-]+")
_ADW_SLUG = re.compile(r"https://rejestradwokatow\.pl/adwokat/([a-z0-9-]+)")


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


def _miejsca_adwokata(html):
    """Miejsca wykonywania zawodu z bloku `line_list_K` profilu adwokata.

    Każde miejsce: <strong>forma</strong><br>nazwa<br>ulica<br>kod miasto<br> oraz
    wiersze telefonów („Etykieta: numer") i „Email: …". Zwraca listę słowników
    w kształcie tabeli `adwokaci.miejsca_wykonywania` (zgodnym z kancelarie.py).
    """
    # Profil ma kilka bloków `line_list_K` (adres korespondencji, izba…); bierzemy
    # ten PO nagłówku „MIEJSCE WYKONYWANIA ZAWODU", do następnego nagłówka <h3>.
    poz = (html or "").find("MIEJSCE WYKONYWANIA")
    if poz < 0:
        return []
    blok = re.search(r'(?is)<div class="line_list_K">(.*?)(?:<h3|</section|</main|$)',
                     html[poz:])
    if not blok:
        return []
    tresc = blok.group(1)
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
        # ulica to pierwszy wiersz po nazwie bez etykiety; kod+miasto — wiersz z kodem.
        pola = []
        for f in reszta:
            if re.match(r"(?i)^email\s*:", f):
                continue  # e-mail miejsca pomijamy — kształt zgodny z bazą (bez pola email)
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


def parsuj_adwokata(html, url=""):
    """Rekord odświeżenia adwokata z profilu: imię i nazwisko, numer wpisu, status,
    miejsca wykonywania (z adresami), e-mail. `url` idzie do dowodu (zarzut R5)."""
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
    return {
        "rejestr": "adwokaci",
        "numer_wpisu": numer,
        "imie_nazwisko": imie_nazwisko,
        "status": status,
        "miejsca_wykonywania": miejsca,
        "url": url,
        "dowod": "Krajowy Rejestr Adwokatów, profil %s" % url,
        "pobrano": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


# --- Radcowie: szukajradcy.pl (strony miast + profile, bez /search) ----------------

def profile_radcow(html):
    """Odnośniki profili radców (`/lawyers/<slug>`) ze strony miasta, bez powtórzeń."""
    wynik, widziane = [], set()
    for url in _LAWYER_URL.findall(html or ""):
        if url not in widziane:
            widziane.add(url)
            wynik.append(url)
    return wynik


def parsuj_radce(html, url="", miejscowosc=""):
    """Rekord odświeżenia radcy z profilu szukajradcy.pl: imię i nazwisko, nazwa
    kancelarii, ulica, kod pocztowy, miejscowość, e-mail. `url` idzie do dowodu."""
    linie = _linie(html)
    imie_nazwisko = ""
    h1 = re.search(r'(?is)<h1[^>]*single-lawyer-contact__name[^>]*>(.*?)</h1>', html or "")
    if h1:
        imie_nazwisko = " ".join(re.sub(r"(?s)<[^>]+>", " ", h1.group(1)).split())
    numer_wpisu = ""
    for og in re.findall(r'(?i)og:title"\s+content="([^"]*)"', html or ""):
        m = re.search(r"-\s*([A-ZŁŚŻŹĆŃÓĄĘ]{1,3}/\d+)\s*$", og)
        if m:
            numer_wpisu = m.group(1)
            if not imie_nazwisko:
                imie_nazwisko = og.split(" - ")[0].title()
    if not miejscowosc:
        tyt = re.search(r"(?is)<title>(.*?)</title>", html or "")
        if tyt:
            czlon = [c.strip() for c in tyt.group(1).split(" - ")]
            if len(czlon) > 1 and czlon[0].lower() != "porady radców prawnych":
                miejscowosc = czlon[1]
    nazwa = ""
    for w in linie:
        if re.match(r"(?i)^kancelaria\b", w):
            nazwa = w
            break
    email = ""
    dop = re.search(r"[\w.\-]+@[\w.\-]+\.[a-z]{2,}", html or "")
    if dop:
        email = dop.group(0)
    ulica = kod = ""
    for i, w in enumerate(linie[:-1]):
        if w.rstrip(":").lower() == "adres":
            adres = linie[i + 1]
            mk = _KOD.search(adres)
            if mk:
                kod = mk.group(1)
                ulica = adres[:mk.start()].strip(" ,")
            else:
                ulica = adres.strip(" ,")
            break
    return {
        "rejestr": "radcowie",
        "imie_nazwisko": imie_nazwisko,
        "numer_wpisu": numer_wpisu,
        "nazwa_kancelarii": nazwa,
        "ulica": ulica,
        "kod_pocztowy": kod,
        "miejscowosc": miejscowosc,
        "email": email,
        "url": url,
        "dowod": "Krajowy Rejestr Radców Prawnych KIRP, profil %s" % url,
        "pobrano": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


# --- Warstwa sieciowa: pobranie z ponawianiem, User-Agent, odstęp -------------------

def pobierz(url, dane=None, prob=4, odstep_bledu=5.0):
    """Pobiera stronę z nagłówkiem User-Agent projektu i ponawianiem z odstępem.

    `dane` — słownik pól POST (dla wyszukiwarki adwokatów). Zwraca tekst albo "".
    Ponawia przy błędzie sieci i 5xx (odstęp rośnie), nie ponawia przy 404.
    """
    ciało = urllib.parse.urlencode(dane).encode() if dane else None
    for proba in range(prob):
        try:
            zad = urllib.request.Request(url, data=ciało, headers={"User-Agent": UA})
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
    """Odświeża adwokatów: wykaz zbiorczy → profile → adresy. Wznawialny."""
    kat = Path(wyjscie)
    kat.mkdir(parents=True, exist_ok=True)
    plik_wynik = kat / "adwokaci.jsonl"
    plik_postep = kat / "adwokaci-postep.txt"
    zrobione = _wczytaj_postep(plik_postep)
    _log(dziennik, "adwokaci: start, już zrobione %d" % len(zrobione))
    # Strona 1 wykazu podaje liczbę stron; przechodzimy je po kolei.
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
                if profil:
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


def bieg_radcowie(wyjscie, miasta, limit=0, odstep=ODSTEP_RAD, dziennik=None):
    """Odświeża radców: strony miast → profile → adresy. Wznawialny.

    `miasta` — lista adresów stron miast (z mapy strony); /search nie ruszamy (robots).
    """
    kat = Path(wyjscie)
    kat.mkdir(parents=True, exist_ok=True)
    plik_wynik = kat / "radcowie.jsonl"
    plik_postep = kat / "radcowie-postep.txt"
    zrobione = _wczytaj_postep(plik_postep)
    _log(dziennik, "radcowie: start, już zrobione %d, miast %d" % (len(zrobione), len(miasta)))
    zapisane = 0
    with plik_wynik.open("a", encoding="utf-8") as wynik, \
            plik_postep.open("a", encoding="utf-8") as postep:
        for miasto_url in miasta:
            html = pobierz(miasto_url)
            time.sleep(odstep)
            miasto = miasto_url.rsplit("radca-prawny-", 1)[-1]
            for url in profile_radcow(html):
                if url in zrobione:
                    continue
                profil = pobierz(url)
                time.sleep(odstep)
                if profil:
                    rekord = parsuj_radce(profil, url, miejscowosc=miasto)
                    wynik.write(json.dumps(rekord, ensure_ascii=False) + "\n")
                    wynik.flush()
                zrobione.add(url)
                postep.write(url + "\n")
                postep.flush()
                zapisane += 1
                if limit and zapisane >= limit:
                    _log(dziennik, "radcowie: osiągnięto limit %d" % limit)
                    return zapisane
    _log(dziennik, "radcowie: koniec, zapisano %d" % zapisane)
    return zapisane


def miasta_radcow():
    """Adresy stron miast radców z mapy strony (pages-sitemap.xml) — bez /search."""
    mapa = pobierz("%s/pages-sitemap.xml" % BAZA_RAD)
    adresy = re.findall(r"<loc>(https://szukajradcy\.pl/radca-prawny-[^<]+)</loc>", mapa)
    return sorted(set(adresy))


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
        stan["%s_przetworzone" % rejestr] = sum(1 for _ in pp.open(encoding="utf-8")) if pp.exists() else 0
        stan["%s_zapisane" % rejestr] = sum(1 for _ in pw.open(encoding="utf-8")) if pw.exists() else 0
    (kat / "postep.json").write_text(
        json.dumps(stan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return stan


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rejestr", choices=["adwokaci", "radcowie", "oba"], default="oba")
    parser.add_argument("--wyjscie", required=True, help="katalog na JSONL, postęp i dziennik")
    parser.add_argument("--limit", type=int, default=0, help="0 = całość; >0 = próba N wpisów")
    parser.add_argument("--odstep-adw", type=float, default=ODSTEP_ADW)
    parser.add_argument("--odstep-rad", type=float, default=ODSTEP_RAD)
    argumenty = parser.parse_args(argv)
    kat = Path(argumenty.wyjscie)
    kat.mkdir(parents=True, exist_ok=True)
    dziennik = str(kat / "dziennik.log")
    if argumenty.rejestr in ("adwokaci", "oba"):
        bieg_adwokaci(kat, argumenty.limit, argumenty.odstep_adw, dziennik)
        _zapisz_postep_json(kat)
    if argumenty.rejestr in ("radcowie", "oba"):
        bieg_radcowie(kat, miasta_radcow(), argumenty.limit, argumenty.odstep_rad, dziennik)
        _zapisz_postep_json(kat)
    stan = _zapisz_postep_json(kat)
    print(json.dumps(stan, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
