"""Budowa podglądu katalogu instytucji do klikania.

Podgląd działa z pliku (bez serwera): drzewo katalogowe po lewej, wykaz i karty
po prawej, wyszukiwarka po każdym słowie osobno — ta sama zasada, co w silniku
bazy odpytywanej.
"""

import argparse
import json
import os
import shutil
import sqlite3

STRONA = """<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Repozytorium instytucji — Danaco LEX</title>
<link rel="stylesheet" href="styl.css" />
</head>
<body>
<header>
  <h1>Repozytorium instytucji</h1>
  <form id="pole" autocomplete="off">
    <input id="zapytanie" type="search" placeholder="nazwa, rodzaj albo miejscowość — np. sądy, Wrocław, komornik Kraków" />
    <button type="submit">Szukaj</button>
  </form>
  <p id="metryka"></p>
</header>
<main>
  <nav id="drzewo" aria-label="katalog"></nav>
  <section id="tresc"></section>
</main>
<script src="podglad.js"></script>
</body>
</html>
"""

STYL = """:root { color-scheme: light dark; --tlo:#fff; --tekst:#222; --akcent:#3b7a57; --ramka:#dcdcdc; }
@media (prefers-color-scheme: dark) { :root { --tlo:#15181a; --tekst:#e6e6e6; --ramka:#333; } }
* { box-sizing: border-box; }
body { margin:0; font: 15px/1.5 "Segoe UI", system-ui, sans-serif; background:var(--tlo); color:var(--tekst); }
header { padding:16px 24px; border-bottom:1px solid var(--ramka); }
h1 { font-size:20px; margin:0 0 10px; }
form { display:flex; gap:8px; max-width:720px; }
input[type=search] { flex:1; padding:8px 10px; border:1px solid var(--ramka); border-radius:4px; background:var(--tlo); color:var(--tekst); }
button { padding:8px 16px; border:0; border-radius:4px; background:var(--akcent); color:#fff; cursor:pointer; }
#metryka { margin:8px 0 0; font-size:13px; opacity:.75; }
main { display:flex; gap:24px; padding:16px 24px 48px; align-items:flex-start; }
#drzewo { flex:0 0 340px; font-size:14px; }
#drzewo ul { list-style:none; margin:0; padding-left:14px; }
#drzewo > ul { padding-left:0; }
#drzewo .grupa { font-weight:600; cursor:pointer; display:block; padding:3px 0; }
#drzewo a { color:var(--akcent); text-decoration:none; display:block; padding:2px 0; }
#drzewo a:hover, #drzewo a.wybrany { text-decoration:underline; }
#drzewo .liczba { opacity:.6; font-size:12px; }
#tresc { flex:1; min-width:0; }
.karta { border:1px solid var(--ramka); border-radius:6px; padding:16px; margin-bottom:12px; }
.karta h2 { font-size:18px; margin:0 0 6px; }
.karta .rodzaj { font-size:13px; opacity:.7; margin-bottom:8px; }
.wykaz li { margin:4px 0; }
.wykaz a { color:var(--akcent); }
.strony { margin-top:12px; display:flex; gap:6px; flex-wrap:wrap; }
.strony button { background:transparent; border:1px solid var(--ramka); color:var(--tekst); }
.strony button.biezaca { background:var(--akcent); color:#fff; border-color:var(--akcent); }
.komorka { border-top:1px solid var(--ramka); padding-top:8px; margin-top:8px; font-size:14px; }
table { border-collapse:collapse; font-size:14px; }
td { padding:2px 10px 2px 0; vertical-align:top; }
@media (max-width:800px) { main { flex-direction:column; } #drzewo { flex:1 1 auto; } }
"""

SKRYPT = """'use strict';
const DIAKRYTYKI = {'ą':'a','ć':'c','ę':'e','ł':'l','ń':'n','ó':'o','ś':'s','ź':'z','ż':'z'};
const KONCOWKI = ['ego','emu','ich','ych','imi','ami','ach','iem','owi','ow','ie','iu','ia','ym','im','ej','em','u','y','i','a','e','o'];
const NIETYKALNE = new Set(['sad','sn','nsa','us','zus','nfz','krus','ue','ipn','nik','gus','nbp','kas','pip','gis','abw']);
const DLUGOSC_KLUCZA = 6;

function bezZnakow(t) { return (t||'').toLowerCase().replace(/[ąćęłńóśźż]/g, z => DIAKRYTYKI[z]); }
function slowa(t) { return bezZnakow(t).split(/[^0-9a-z]+/).filter(Boolean); }
function rdzen(s) {
  if (NIETYKALNE.has(s) || s.length <= 3) return s;
  for (const k of KONCOWKI) if (s.endsWith(k) && s.length - k.length >= 3) return s.slice(0, -k.length);
  return s;
}
function klucz(s) { return rdzen(s).slice(0, DLUGOSC_KLUCZA); }

let katalog = [], skroty = [], indeks = new Map(), karty = new Map(), stan = {};

async function wczytaj() {
  katalog = await (await fetch('dane/katalog.json')).json();
  skroty = await (await fetch('dane/skroty.json')).json();
  stan = await (await fetch('dane/metryka.json')).json();
  skroty.forEach(w => {
    const tekst = w[1] + ' ' + w[2] + ' ' + w[3] + ' ' + w[5];
    new Set(slowa(tekst).filter(s => s.length >= 2).map(klucz)).forEach(k => {
      if (!indeks.has(k)) indeks.set(k, []);
      indeks.get(k).push(w[0]);
    });
  });
  document.getElementById('metryka').textContent =
    stan.instytucje + ' instytucji w ' + stan.rodzaje + ' rodzajach, ' + stan.komorki +
    ' komórek organizacyjnych; stan na ' + stan.pobrano;
  zbudujDrzewo();
  pokazLisc(katalog[0].tree, 0);
}

function zbudujDrzewo() {
  const korzen = document.createElement('ul');
  const grupy = new Map();
  katalog.forEach(l => {
    if (!grupy.has(l.grupa)) grupy.set(l.grupa, new Map());
    const podgrupa = l.podgrupa || '';
    const g = grupy.get(l.grupa);
    if (!g.has(podgrupa)) g.set(podgrupa, []);
    g.get(podgrupa).push(l);
  });
  grupy.forEach((podgrupy, nazwaGrupy) => {
    const li = document.createElement('li');
    const naglowek = document.createElement('span');
    naglowek.className = 'grupa';
    naglowek.textContent = '− ' + nazwaGrupy;
    const lista = document.createElement('ul');
    naglowek.onclick = () => {
      const schowana = lista.style.display === 'none';
      lista.style.display = schowana ? '' : 'none';
      naglowek.textContent = (schowana ? '− ' : '+ ') + nazwaGrupy;
    };
    podgrupy.forEach((liscie, nazwaPodgrupy) => {
      let gniazdo = lista;
      if (nazwaPodgrupy) {
        const pod = document.createElement('li');
        const etykieta = document.createElement('span');
        etykieta.className = 'grupa';
        etykieta.textContent = nazwaPodgrupy;
        gniazdo = document.createElement('ul');
        pod.append(etykieta, gniazdo);
        lista.append(pod);
      }
      liscie.forEach(l => {
        const pozycja = document.createElement('li');
        const odnosnik = document.createElement('a');
        odnosnik.href = '#' + l.tree;
        odnosnik.dataset.tree = l.tree;
        odnosnik.innerHTML = l.rodzaj + ' <span class="liczba">(' + l.liczba + ')</span>';
        odnosnik.onclick = zdarzenie => { zdarzenie.preventDefault(); pokazLisc(l.tree, 0); };
        pozycja.append(odnosnik);
        gniazdo.append(pozycja);
      });
    });
    li.append(naglowek, lista);
    korzen.append(li);
  });
  document.getElementById('drzewo').append(korzen);
}

function zaznacz(tree) {
  document.querySelectorAll('#drzewo a').forEach(a => a.classList.toggle('wybrany', a.dataset.tree === tree));
}

async function kartyLiscia(tree) {
  if (!karty.has(tree)) karty.set(tree, await (await fetch('dane/karty/' + tree + '.json')).json());
  return karty.get(tree);
}

async function pokazLisc(tree, strona) {
  zaznacz(tree);
  const dane = await kartyLiscia(tree);
  const opis = katalog.find(l => l.tree === tree);
  wypiszWykaz(opis.rodzaj, dane.map(k => k.id), strona, tree);
}

const NA_STRONIE = 25;

function wypiszWykaz(tytul, identyfikatory, strona, tree) {
  const tresc = document.getElementById('tresc');
  tresc.innerHTML = '';
  const naglowek = document.createElement('h2');
  naglowek.textContent = tytul + ' — ' + identyfikatory.length;
  tresc.append(naglowek);
  const lista = document.createElement('ul');
  lista.className = 'wykaz';
  const wycinek = identyfikatory.slice(strona * NA_STRONIE, (strona + 1) * NA_STRONIE);
  wycinek.forEach(id => {
    const w = skroty.find(s => s[0] === id);
    const li = document.createElement('li');
    const a = document.createElement('a');
    a.href = '#karta-' + id;
    a.textContent = w[1] + (w[2] ? ' — ' + w[2] : '');
    a.onclick = zdarzenie => { zdarzenie.preventDefault(); pokazKarte(id); };
    li.append(a);
    lista.append(li);
  });
  tresc.append(lista);
  const strony = document.createElement('div');
  strony.className = 'strony';
  const ile = Math.ceil(identyfikatory.length / NA_STRONIE);
  for (let n = 0; n < ile && ile > 1; n++) {
    const przycisk = document.createElement('button');
    przycisk.textContent = n + 1;
    if (n === strona) przycisk.className = 'biezaca';
    przycisk.onclick = () => wypiszWykaz(tytul, identyfikatory, n, tree);
    strony.append(przycisk);
  }
  tresc.append(strony);
}

function wiersz(etykieta, wartosc) {
  if (!wartosc) return '';
  return '<tr><td><strong>' + etykieta + '</strong></td><td>' + wartosc + '</td></tr>';
}

async function pokazKarte(id) {
  const w = skroty.find(s => s[0] === id);
  const dane = await kartyLiscia(w[4]);
  const karta = dane.find(k => k.id === id);
  const tresc = document.getElementById('tresc');
  const adres = [karta.ulica, [karta.kod_pocztowy, karta.miejscowosc].filter(Boolean).join(' ')].filter(Boolean).join('<br />');
  let html = '<div class="karta"><h2>' + karta.nazwa + '</h2>' +
    '<div class="rodzaj">' + karta.grupa + (karta.podgrupa ? ' · ' + karta.podgrupa : '') + ' · ' + karta.rodzaj + '</div>' +
    '<table>' + wiersz('adres', adres) + wiersz('tel', karta.telefon) + wiersz('faks', karta.faks) +
    wiersz('email', karta.email) + wiersz('www', karta.www) + wiersz('ePUAP', karta.epuap) +
    wiersz('rachunki', (karta.rachunki || '').replace(/\\n/g, '<br />')) +
    wiersz('uwagi', karta.uwagi) + '</table>';
  (karta.komorki || []).forEach(k => {
    html += '<div class="komorka"><strong>' + k.nazwa + '</strong><table>' +
      wiersz('adres', [k.ulica, [k.kod_pocztowy, k.miejscowosc].filter(Boolean).join(' ')].filter(Boolean).join('<br />')) +
      wiersz('tel', k.telefon) + wiersz('email', k.email) + wiersz('uwagi', k.uwagi) + '</table></div>';
  });
  (karta.powiazania || []).forEach(p => {
    html += '<div class="komorka">powiązanie: ' + p.nazwa + '</div>';
  });
  html += '<p class="rodzaj">źródło: <a href="' + karta.zrodlo_url + '">karta w wykazie urzędowym</a></p></div>';
  tresc.innerHTML = html;
}

function szukaj(zapytanie) {
  const czlony = slowa(zapytanie).filter(s => s.length >= 2);
  if (!czlony.length) return null;
  let wynik = null;
  for (const slowo of czlony) {
    const k = klucz(slowo);
    const trafienia = new Set();
    indeks.forEach((identyfikatory, kluczWpisu) => {
      const zgodny = kluczWpisu.startsWith(k) || (kluczWpisu.length >= 3 && k.startsWith(kluczWpisu));
      if (zgodny) identyfikatory.forEach(id => trafienia.add(id));
    });
    wynik = wynik === null ? trafienia : new Set([...wynik].filter(id => trafienia.has(id)));
    if (!wynik.size) break;
  }
  return [...wynik];
}

document.getElementById('pole').addEventListener('submit', zdarzenie => {
  zdarzenie.preventDefault();
  const identyfikatory = szukaj(document.getElementById('zapytanie').value);
  if (identyfikatory === null) return;
  zaznacz(null);
  identyfikatory.sort((a, b) => {
    const x = skroty.find(s => s[0] === a), y = skroty.find(s => s[0] === b);
    return x[1].length - y[1].length || x[1].localeCompare(y[1], 'pl');
  });
  wypiszWykaz('Wyniki wyszukiwania', identyfikatory, 0, null);
});

wczytaj();
"""


def zbuduj(sciezka_bazy, katalog_wyjscia, pobrano):
    baza = sqlite3.connect(sciezka_bazy)
    baza.row_factory = sqlite3.Row
    if os.path.exists(katalog_wyjscia):
        shutil.rmtree(katalog_wyjscia)
    os.makedirs(os.path.join(katalog_wyjscia, "dane", "karty"))

    with open(os.path.join(katalog_wyjscia, "index.html"), "w", encoding="utf-8") as plik:
        plik.write(STRONA)
    with open(os.path.join(katalog_wyjscia, "styl.css"), "w", encoding="utf-8") as plik:
        plik.write(STYL)
    with open(os.path.join(katalog_wyjscia, "podglad.js"), "w", encoding="utf-8") as plik:
        plik.write(SKRYPT)

    katalog = [dict(w) for w in baza.execute("SELECT * FROM katalog ORDER BY kolejnosc")]
    with open(os.path.join(katalog_wyjscia, "dane", "katalog.json"), "w", encoding="utf-8") as plik:
        json.dump(katalog, plik, ensure_ascii=False)

    skroty = [
        [w["id"], w["nazwa"], w["miejscowosc"], w["rodzaj"], w["tree"], w["grupa"]]
        for w in baza.execute("SELECT id, nazwa, miejscowosc, rodzaj, tree, grupa FROM instytucje ORDER BY id")
    ]
    with open(os.path.join(katalog_wyjscia, "dane", "skroty.json"), "w", encoding="utf-8") as plik:
        json.dump(skroty, plik, ensure_ascii=False)

    for pozycja in katalog:
        karty = []
        for wiersz in baza.execute("SELECT * FROM instytucje WHERE tree = ? ORDER BY nazwa", (pozycja["tree"],)):
            karta = dict(wiersz)
            karta.pop("tekst", None)
            karta.pop("nazwa_norm", None)
            karta.pop("miejscowosc_norm", None)
            karta["komorki"] = [
                {k: v for k, v in dict(x).items() if k != "tekst"}
                for x in baza.execute("SELECT * FROM komorki WHERE instytucja_id = ? ORDER BY id", (karta["id"],))
            ]
            karta["powiazania"] = [
                dict(x)
                for x in baza.execute(
                    "SELECT cel_nazwa AS nazwa, cel_kind AS kind FROM powiazania WHERE instytucja_id = ?",
                    (karta["id"],),
                )
            ]
            karty.append(karta)
        with open(
            os.path.join(katalog_wyjscia, "dane", "karty", "%s.json" % pozycja["tree"]), "w", encoding="utf-8"
        ) as plik:
            json.dump(karty, plik, ensure_ascii=False)

    metryka = {
        "instytucje": baza.execute("SELECT COUNT(*) FROM instytucje").fetchone()[0],
        "komorki": baza.execute("SELECT COUNT(*) FROM komorki").fetchone()[0],
        "rodzaje": len(katalog),
        "grupy": baza.execute("SELECT COUNT(DISTINCT grupa) FROM instytucje").fetchone()[0],
        "pobrano": pobrano,
    }
    with open(os.path.join(katalog_wyjscia, "dane", "metryka.json"), "w", encoding="utf-8") as plik:
        json.dump(metryka, plik, ensure_ascii=False)
    baza.close()
    return metryka


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baza", required=True)
    parser.add_argument("--wyjscie", required=True)
    parser.add_argument("--pobrano", default="")
    argumenty = parser.parse_args()
    metryka = zbuduj(argumenty.baza, argumenty.wyjscie, argumenty.pobrano)
    print(json.dumps(metryka, ensure_ascii=False))


if __name__ == "__main__":
    main()
