#!/bin/bash
# Zmierzony bieg wydajności zapisywany do warstwy roboczej.
#
# Liczby „88 żądań/s, p95 388 ms" siedziały w komentarzu kodu, a nowsze pomiary
# nigdzie — dryf wydajności był przez to niewykrywalny. Ten bieg zapisuje wynik
# do katalogu roboczego (ROBOCZE), więc następny pomiar da się porównać
# z poprzednim. Katalog wytwor/ zniknął (Operator 19.09.2026), a ścieżkę
# roboczą bierzemy z kod/ustawienia.py (część 2); dopóki go nie ma — robocze/.
#
#   kod/szukaj/bieg_wydajnosci.sh [adres-usługi]
set -uo pipefail
export PATH="/danaco/programy/narzedzia:$PATH"
KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$KORZEN" || exit 1
USLUGA="${1:-http://127.0.0.1:8773}"
ROBOCZE="$(python3 -c 'import sys; sys.path.insert(0, "kod")
try:
    import ustawienia
    print(ustawienia.ROBOCZE)
except Exception:
    print("robocze")' 2>/dev/null)"
ROBOCZE="${ROBOCZE:-robocze}"
RAPORT="$ROBOCZE/szukaj/WYDAJNOSC.md"
mkdir -p "$(dirname "$RAPORT")"

python3 - "$USLUGA" "$RAPORT" <<'KONIEC'
import concurrent.futures, json, statistics, sys, time, urllib.parse, urllib.request

usluga, raport = sys.argv[1], sys.argv[2]


def zmierz(sciezka, parametry, powtorzen=15):
    adres = "%s%s?%s" % (usluga, sciezka, urllib.parse.urlencode(parametry))
    czasy = []
    for _ in range(powtorzen):
        start = time.time()
        with urllib.request.urlopen(adres, timeout=30) as odpowiedz:
            odpowiedz.read()
        czasy.append((time.time() - start) * 1000)
    return statistics.median(czasy), max(czasy)


def pod_tlokiem(watkow, zadan=300):
    adres = "%s/szukaj?%s" % (usluga, urllib.parse.urlencode({"q": "sąd rejonowy", "limit": 25}))

    def raz(_):
        start = time.time()
        with urllib.request.urlopen(adres, timeout=60) as odpowiedz:
            odpowiedz.read()
        return time.time() - start

    start = time.time()
    with concurrent.futures.ThreadPoolExecutor(watkow) as pula:
        czasy = sorted(pula.map(raz, range(zadan)))
    trwanie = time.time() - start
    return zadan / trwanie, czasy[len(czasy) // 2] * 1000, czasy[int(len(czasy) * 0.95)] * 1000


# Identyfikator karty jest w API publiczny i niekolejny (pkt 58), więc bierzemy
# go z wyniku wyszukiwania, a nie wpisujemy numeru wewnętrznego na sztywno.
id_karty = ""
with urllib.request.urlopen(
        "%s/szukaj?%s" % (usluga, urllib.parse.urlencode({"q": "sąd najwyższy", "limit": 1})),
        timeout=30) as odpowiedz:
    wyniki = json.loads(odpowiedz.read()).get("wyniki") or []
    if wyniki:
        id_karty = wyniki[0]["id"]

próby = [
    ("zapytanie wąskie", "/szukaj", {"q": "sąd rejonowy w Łodzi", "limit": 25}),
    ("zapytanie szerokie", "/szukaj", {"q": "urząd", "limit": 25}),
    ("podpowiedź", "/podpowiedz", {"q": "warsz"}),
    ("właściwość", "/wlasciwe", {"teryt": "1465011"}),
    ("eksport CSV", "/eksport", {"postac": "csv", "q": "izba komornicza", "limit": 50}),
]
if id_karty:
    próby.insert(3, ("karta", "/instytucja", {"id": id_karty}))
wiersze = ["# Wydajność usługi wyszukiwania", "",
           "Pomiar z %s." % time.strftime("%Y-%m-%d %H:%M"), "",
           "| próba | mediana | maksimum |", "|---|---:|---:|"]
for nazwa, sciezka, parametry in próby:
    mediana, szczyt = zmierz(sciezka, parametry)
    wiersze.append("| %s | %.1f ms | %.1f ms |" % (nazwa, mediana, szczyt))

wiersze += ["", "| tłok | przepustowość | mediana | p95 |", "|---|---:|---:|---:|"]
for watkow in (1, 8, 32):
    przepustowosc, mediana, p95 = pod_tlokiem(watkow)
    wiersze.append("| %d wątków | %.0f zad./s | %.0f ms | %.0f ms |"
                   % (watkow, przepustowosc, mediana, p95))

with urllib.request.urlopen("%s/stan" % usluga, timeout=30) as odpowiedz:
    stan = json.loads(odpowiedz.read())
wiersze += ["", "Zasób w chwili pomiaru: %d kart, %d wpisów indeksu."
            % (stan["karty"], stan["wpisy_indeksu"]), ""]
open(raport, "w", encoding="utf-8").write("\n".join(wiersze) + "\n")
print("\n".join(wiersze[-6:]))
KONIEC
