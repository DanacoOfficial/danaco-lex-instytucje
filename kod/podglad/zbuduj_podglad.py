"""Budowa podglądu katalogu instytucji do klikania.

Podgląd działa z pliku (bez serwera): drzewo katalogowe po lewej, wykaz i karty
po prawej, wyszukiwarka po każdym słowie osobno — ta sama zasada, co w silniku
bazy odpytywanej.
"""

import argparse
import contextlib
import json
import os
import sys
import shutil
import sqlite3

STRONA = """<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="copyright" content="© Danaco Holding Group" />
<meta name="author" content="Danaco LEX" />
<meta name="publisher" content="Danaco LEX — danaco-lex.pl" />
<link rel="license" href="https://danaco-lex.pl/licencja" />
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
<footer id="stopka"></footer>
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
#stopka { order:2; padding:14px 24px; border-top:1px solid var(--ramka); font-size:13px; opacity:.7; }
#stopka a { color:var(--akcent); }
body { display:flex; flex-direction:column; min-height:100vh; }
main { flex:1; display:flex; gap:24px; padding:16px 24px 48px; align-items:flex-start; }
#drzewo { flex:0 0 340px; font-size:14px; }
#drzewo ul { list-style:none; margin:0; padding-left:14px; }
#drzewo > ul { padding-left:0; }
#drzewo .grupa { font-weight:600; cursor:pointer; display:block; padding:3px 0; }
#drzewo .podgrupa { font-weight:500; opacity:.85; }
#drzewo a { color:var(--akcent); text-decoration:none; display:block; padding:2px 0; }
#drzewo a:hover, #drzewo a.wybrany { text-decoration:underline; }
#drzewo .liczba { opacity:.6; font-size:12px; }
#tresc { flex:1; min-width:0; }
.karta { border:1px solid var(--ramka); border-radius:6px; padding:16px; margin-bottom:12px; }
.karta h2 { font-size:18px; margin:0 0 6px; }
.karta h3 { font-size:14px; margin:16px 0 6px; font-weight:600; opacity:.8; }
.karta .rodzaj { font-size:13px; opacity:.7; margin-bottom:8px; }
.wykaz li { margin:4px 0; }
.wykaz a { color:var(--akcent); }
.strony { margin-top:14px; display:flex; gap:4px; flex-wrap:wrap; align-items:center; }
.strony button { background:transparent; border:1px solid var(--ramka); color:var(--tekst);
  min-width:2rem; padding:.35rem .5rem; font-size:14px; }
.strony button:hover:not(:disabled) { border-color:var(--akcent); color:var(--akcent); }
.strony button.biezaca { background:var(--akcent); color:#fff; border-color:var(--akcent); }
.strony button.strzalka { border:0; font-size:18px; line-height:1; padding:.2rem .4rem; }
.strony button:disabled { opacity:.3; cursor:default; }
.strony .przerwa { padding:0 .2rem; opacity:.5; }
.strony .opis-stron { margin-left:.8rem; font-size:13px; opacity:.6; }
.komorka { border-top:1px solid var(--ramka); padding-top:8px; margin-top:8px; font-size:14px; }
table { border-collapse:collapse; font-size:14px; table-layout:fixed; width:100%; }
td { padding:2px 12px 2px 0; vertical-align:top; }
td.etykieta { font-weight:600; opacity:.85; width:190px; word-break:break-word; }
@media (max-width:640px) { td.etykieta { width:130px; } }
details { margin-top:10px; font-size:14px; }
summary { cursor:pointer; color:var(--akcent); }
.karta a { color:var(--akcent); }
.rachunek { margin-bottom:.5rem; }
.rachunek .przeznaczenie { display:block; font-size:13px; opacity:.75; }
.rachunek .numer { font-variant-numeric:tabular-nums; }
.rachunek .liczba { margin-left:.4rem; }
.akt { margin-bottom:.6rem; }
.akt .liczba { display:block; font-size:12px; }
details.komorka { border-top:1px solid var(--ramka); padding-top:6px; margin-top:6px; }
details.komorka > summary { list-style:none; }
details.komorka > summary::-webkit-details-marker { display:none; }
details.komorka > summary::before { content:'▸ '; color:var(--akcent); }
details.komorka[open] > summary::before { content:'▾ '; }
@media (max-width:800px) { main { flex-direction:column; } #drzewo { flex:1 1 auto; } }
"""

# Reguły normalizacji NIE są w skrypcie przepisane ręcznie — wstawia je poniżej
# `stale_normalizacji()` wprost z `kod/szukaj/normalizacja.py`. Dopóki były
# dwie kopie jednej reguły, rozjeżdżały się po cichu: podgląd obcinał klucz do
# sześciu znaków, usługa do ośmiu, więc na to samo zapytanie odpowiadały
# różnymi zbiorami dla każdego rdzenia dłuższego niż sześć znaków — czyli dla
# większości nazw urzędowych.
SKRYPT = r"""'use strict';
__STALE_NORMALIZACJI__

function bezZnakow(t) { return (t||'').toLowerCase().replace(/[ąćęłńóśźż]/g, z => DIAKRYTYKI[z]); }
function slowa(t) { return bezZnakow(t).split(/[^0-9a-z]+/).filter(Boolean); }
function rdzen(s) {
  if (NIETYKALNE.has(s) || s.length <= 3) return s;
  for (const k of KONCOWKI) if (s.endsWith(k) && s.length - k.length >= 3) return s.slice(0, -k.length);
  return s;
}
function klucz(s) { return rdzen(s).slice(0, DLUGOSC_KLUCZA); }

let katalog = [], skroty = [], indeks = new Map(), karty = new Map(), stan = {};
// Mapa `id → wpis`: bez niej komparator sortowania robił dwa liniowe przeglądy
// 23 913-elementowej tablicy na każde porównanie.
let poSkrocie = new Map();

async function wczytaj() {
  katalog = await (await fetch('dane/katalog.json')).json();
  skroty = await (await fetch('dane/skroty.json')).json();
  stan = await (await fetch('dane/metryka.json')).json();
  poSkrocie = new Map(skroty.map(w => [w[0], w]));
  skroty.forEach(w => {
    const tekst = w[1] + ' ' + w[2] + ' ' + w[3] + ' ' + w[5];
    new Set(slowa(tekst).filter(s => s.length >= 2).map(klucz)).forEach(k => {
      if (!indeks.has(k)) indeks.set(k, []);
      indeks.get(k).push(w[0]);
    });
  });
  const stopka = document.getElementById('stopka');
  if (stopka) {
    stopka.innerHTML = bezpieczny(stan.prawa || '© Danaco Holding Group') + ' · ' +
      (stan.wydawca || 'Danaco LEX') + ' · <a href="https://' +
      (stan.witryna || 'danaco-lex.pl') + '">' + (stan.witryna || 'danaco-lex.pl') + '</a>';
  }
  document.getElementById('metryka').textContent =
    stan.instytucje + ' instytucji w ' + stan.rodzaje + ' rodzajach, ' + stan.komorki +
    ' komórek organizacyjnych, ' + stan.osoby + ' osób funkcyjnych'
    + (stan.pobrano ? '; stan na ' + stan.pobrano : '')
    + (stan.ze_sciezka_procent != undefined
        ? '. Ścieżkę odwoławczą ma ' + stan.ze_sciezka_procent + '% kart, podstawę prawną '
          + stan.z_podstawa_procent + '%.'
        : '');
  zbudujDrzewo();
  // Odnośnik do karty ma działać także wklejony z cudzej wiadomości, nie tylko
  // klikany na miejscu: bez tego adres „#karta-2832" otwierał stronę główną,
  // więc wskazanie konkretnej instytucji nie dawało się nikomu przesłać.
  if (!zKotwicy()) pokazLisc(katalog[0].tree, 0);
  window.addEventListener('hashchange', zKotwicy);
}

function zKotwicy() {
  const dopasowanie = /^#karta-(\d+)$/.exec(window.location.hash || '');
  if (!dopasowanie) return false;
  const id = Number(dopasowanie[1]);
  if (!poSkrocie.has(id)) return false;
  pokazKarte(id);
  return true;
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
    naglowek.textContent = '+ ' + nazwaGrupy;
    const lista = document.createElement('ul');
    lista.style.display = 'none';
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
        etykieta.className = 'grupa podgrupa';
        etykieta.textContent = '+ ' + nazwaPodgrupy;
        gniazdo = document.createElement('ul');
        gniazdo.style.display = 'none';
        etykieta.onclick = () => {
          const schowana = gniazdo.style.display === 'none';
          gniazdo.style.display = schowana ? '' : 'none';
          etykieta.textContent = (schowana ? '− ' : '+ ') + nazwaPodgrupy;
        };
        pod.append(etykieta, gniazdo);
        lista.append(pod);
      }
      liscie.forEach(l => {
        const pozycja = document.createElement('li');
        const odnosnik = document.createElement('a');
        odnosnik.href = '#' + l.tree;
        odnosnik.dataset.tree = l.tree;
        odnosnik.innerHTML = bezpieczny(l.rodzaj)
          + ' <span class="liczba">(' + Number(l.liczba) + ')</span>';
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
  if (!karty.has(tree)) {
    const plik = await (await fetch('dane/karty/' + tree + '.json')).json();
    karty.set(tree, Array.isArray(plik) ? plik : plik.karty);
  }
  return karty.get(tree);
}

async function pokazLisc(tree, strona) {
  zaznacz(tree);
  const dane = await kartyLiscia(tree);
  const opis = katalog.find(l => l.tree === tree);
  wypiszWykaz(opis.rodzaj, dane.map(k => k.id), strona, tree);
}

const NA_STRONIE = 25;

function numeryStron(ile, biezaca) {
  // Skrócone stronicowanie: pierwsza, ostatnia, bieżąca z sąsiadami, reszta
  // zwinięta w wielokropek. Trzynaście przycisków w rzędzie nikomu nie służy.
  const SASIEDZI = 1;
  const wybrane = new Set([0, ile - 1]);
  for (let n = biezaca - SASIEDZI; n <= biezaca + SASIEDZI; n++) {
    if (n >= 0 && n < ile) wybrane.add(n);
  }
  const numery = [...wybrane].sort((a, b) => a - b);
  const wynik = [];
  numery.forEach((n, i) => {
    if (i > 0 && n - numery[i - 1] > 1) wynik.push('…');
    wynik.push(n);
  });
  return wynik;
}

function stronicowanie(ile, biezaca, przejdz) {
  const pasek = document.createElement('div');
  pasek.className = 'strony';

  const strzalka = (znak, cel, czynna) => {
    const przycisk = document.createElement('button');
    przycisk.textContent = znak;
    przycisk.className = 'strzalka';
    przycisk.disabled = !czynna;
    if (czynna) przycisk.onclick = () => przejdz(cel);
    return przycisk;
  };

  pasek.append(strzalka('‹', biezaca - 1, biezaca > 0));
  numeryStron(ile, biezaca).forEach(pozycja => {
    if (pozycja === '…') {
      const przerwa = document.createElement('span');
      przerwa.className = 'przerwa';
      przerwa.textContent = '…';
      pasek.append(przerwa);
      return;
    }
    const przycisk = document.createElement('button');
    przycisk.textContent = pozycja + 1;
    if (pozycja === biezaca) przycisk.className = 'biezaca';
    przycisk.onclick = () => przejdz(pozycja);
    pasek.append(przycisk);
  });
  pasek.append(strzalka('›', biezaca + 1, biezaca < ile - 1));

  const opis = document.createElement('span');
  opis.className = 'opis-stron';
  opis.textContent = 'strona ' + (biezaca + 1) + ' z ' + ile;
  pasek.append(opis);
  return pasek;
}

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
    const w = poSkrocie.get(id);
    const li = document.createElement('li');
    const a = document.createElement('a');
    a.href = '#karta-' + id;
    a.textContent = w[1] + (w[2] ? ' — ' + w[2] : '') + (w[6] && w[6] !== w[2] ? ' (pow. ' + w[6] + ')' : '');
    a.onclick = zdarzenie => { zdarzenie.preventDefault(); pokazKarte(id); };
    li.append(a);
    lista.append(li);
  });
  tresc.append(lista);
  const ile = Math.ceil(identyfikatory.length / NA_STRONIE);
  if (ile > 1) tresc.append(stronicowanie(ile, strona, n => wypiszWykaz(tytul, identyfikatory, n, tree)));
}

// Treść kart pochodzi z rejestrów zewnętrznych, więc do znaczników wchodzi
// wyłącznie po ucieczce. Dziś w zasobie nie ma ani jednego znaku „<" w nazwie
// czy adresie, ale jedno zatrute pole w kwartalnym pobraniu dawałoby trwały
// skrypt na stronie podglądu — a ta stoi za hasłem i pokazuje całą bazę.
function bezpieczny(tekst) {
  return String(tekst == null ? '' : tekst)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

// Odnośnik przyjmujemy wyłącznie w schemacie http i https. „javascript:" w polu
// adresu witryny wykonałby się po kliknięciu; wartość spoza tych schematów
// pokazujemy jako zwykły tekst, bo bywa nią telefon albo tytuł strony.
function bezpiecznyAdres(adres) {
  const wartosc = String(adres || '').trim();
  return /^https?:\/\//i.test(wartosc) ? wartosc : '';
}

function wiersz(etykieta, wartosc) {
  if (!wartosc) return '';
  return '<tr><td class="etykieta">' + bezpieczny(etykieta) + ':</td><td>'
    + wartosc + '</td></tr>';
}

function poczta(adresy) {
  if (!adresy) return '';
  return adresy.split(/[;,]\s*/).filter(Boolean)
    .map(a => '<a href="mailto:' + bezpieczny(a.trim()) + '">'
      + bezpieczny(a.trim()) + '</a>').join('<br />');
}

function strona(adresy) {
  if (!adresy) return '';
  return adresy.split(/[;\s]+/).filter(Boolean)
    .map(a => {
      const cel = bezpiecznyAdres(a);
      return cel
        ? '<a href="' + bezpieczny(cel) + '" target="_blank" rel="noopener">'
          + bezpieczny(a) + '</a>'
        : bezpieczny(a);
    }).join('<br />');
}

function nazwaOsoby(o) {
  const zbedny = (o.tytul || '').toLowerCase();
  const wFunkcji = zbedny && (o.funkcja || '').toLowerCase().includes(zbedny);
  const tytul = o.tytul && !wFunkcji ? o.tytul + ' ' : '';
  return tytul + [o.imie, o.nazwisko].filter(Boolean).join(' ');
}

function odnosnikKarty(id, tekst) {
  return '<a href="#karta-' + Number(id) + '" data-karta="' + Number(id) + '">'
    + bezpieczny(tekst) + '</a>';
}

async function pokazKarte(id) {
  const w = poSkrocie.get(id);
  // Adres strony ma wskazywać otwartą kartę, żeby dało się ją przesłać dalej.
  if (window.location.hash !== '#karta-' + id) {
    history.replaceState(null, '', '#karta-' + id);
  }
  const dane = await kartyLiscia(w[4]);
  const k = dane.find(x => x.id === id);
  const adres = [k.ulica, [k.kod_pocztowy, k.miejscowosc].filter(Boolean).join(' ')]
    .filter(Boolean).map(bezpieczny).join('<br />');
  const polozenie = [k.grupa, k.podgrupa, k.rodzaj].filter(Boolean).map(bezpieczny).join(' · ');

  let html = '<div class="karta"><h2>' + bezpieczny(k.nazwa) + '</h2>';
  html += '<div class="rodzaj">' + polozenie + '</div><table>';  // polozenie już bezpieczne
  html += wiersz('adres', adres);
  html += wiersz('tel.', bezpieczny(k.telefon));
  html += wiersz('faks', bezpieczny(k.faks));
  html += wiersz('e-mail', poczta(k.email));
  html += wiersz('www', strona(k.www));
  html += wiersz('ePUAP', bezpieczny(k.epuap));
  html += wiersz('e-Doręczenia', bezpieczny(k.edoreczenia));
  html += wiersz('NIP', bezpieczny(k.nip));
  html += wiersz('REGON', bezpieczny(k.regon));
  html += wiersz('TERYT', bezpieczny(k.teryt_siedziby));
  html += wiersz('obszar',
    [k.wojewodztwo, k.powiat, k.gmina].filter(Boolean).map(bezpieczny).join(', '));
  if (k.jednostka_nadrzedna)
    html += wiersz('jednostka nadrzędna', odnosnikKarty(k.jednostka_nadrzedna.id,
      k.jednostka_nadrzedna.nazwa + ' (' + k.jednostka_nadrzedna.rodzaj + ')'));
  (k.powiazania || []).filter(p => p.rola === 'jednostka odwoławcza').forEach(p => {
    html += wiersz(p.rola,
      p.cel_id ? odnosnikKarty(p.cel_id, p.cel_nazwa) : bezpieczny(p.cel_nazwa));
  });
  if ((k.rachunki_wykaz || []).length) {
    const konta = k.rachunki_wykaz.map(r =>
      '<div class="rachunek"><span class="przeznaczenie">' + bezpieczny(r.rodzaj_rachunku)
      + '</span><span class="numer">' + bezpieczny(r.numer) + '</span>' +
      (r.opis ? '<span class="liczba">' + bezpieczny(r.opis) + '</span>' : '')
      + '</div>').join('');
    html += wiersz('rachunki', konta);
  } else if (k.rachunki) {
    html += wiersz('rachunki', bezpieczny(k.rachunki).replace(/\n/g, '<br />'));
  }
  if (k.uwagi) html += wiersz('uwagi', bezpieczny(k.uwagi));
  html += '</table>';

  if ((k.osoby || []).length) {
    html += '<details><summary>Osoby funkcyjne (' + k.osoby.length + ')</summary><table>';
    k.osoby.forEach(o => { html += wiersz(o.funkcja, bezpieczny(nazwaOsoby(o))); });
    html += '</table></details>';
  }

  if ((k.komorki || []).length) {
    html += '<details><summary>Wydziały i komórki organizacyjne (' + k.komorki.length + ')</summary>';
  }
  (k.komorki || []).forEach(x => {
    const tytul = [x.numer && !x.nazwa.startsWith(x.numer) ? x.numer : '', x.nazwa].filter(Boolean).join(' ');
    html += '<details class="komorka"><summary><strong>' + bezpieczny(tytul)
      + '</strong></summary><table>';
    html += wiersz('adres', [x.ulica, [x.kod_pocztowy, x.miejscowosc].filter(Boolean).join(' ')]
      .filter(Boolean).map(bezpieczny).join('<br />'));
    html += wiersz('tel.', bezpieczny(x.telefon));
    html += wiersz('faks', bezpieczny(x.faks));
    html += wiersz('e-mail', poczta(x.email));
    html += wiersz('www', strona(x.www));
    html += wiersz('przewodniczący', bezpieczny(x.przewodniczacy));
    html += wiersz('rodzaj spraw', bezpieczny(x.rodzaj_spraw_nazwa || x.rodzaj_spraw));
    if (x.komorka_odwolawcza)
      html += wiersz('odwołania rozpoznaje', bezpieczny(x.komorka_odwolawcza
        + (x.jednostka_odwolawcza ? ' — ' + x.jednostka_odwolawcza : '')));
    else if (x.jednostka_odwolawcza)
      html += wiersz('sąd odwoławczy', bezpieczny(x.jednostka_odwolawcza));
    if (x.uwagi) html += wiersz('uwagi', bezpieczny(x.uwagi));
    html += '</table></details>';
  });
  if ((k.komorki || []).length) html += '</details>';

  if ((k.podstawy_prawne || []).length) {
    html += '<details open><summary>Podstawa prawna właściwości (' + k.podstawy_prawne.length + ')</summary><table>';
    k.podstawy_prawne.forEach(p => {
      const opis = '<div class="akt"><strong>' + bezpieczny(p.adres_publikacyjny) + '</strong>' +
        (p.jednostka_redakcyjna
          ? ' <span class="liczba">' + bezpieczny(p.jednostka_redakcyjna) + '</span>' : '') +
        '<div>' + bezpieczny(p.tytul) + '</div>' +
        '<div class="liczba">ELI ' + bezpieczny(p.eli) +
        (p.data_wejscia_w_zycie ? ' · w życie od ' + bezpieczny(p.data_wejscia_w_zycie) : '') +
        (p.data_ogloszenia ? ' · ogłoszono ' + bezpieczny(p.data_ogloszenia) : '') + '</div>' +
        (p.nazwa_w_akcie
          ? '<div class="liczba">w akcie jako: ' + bezpieczny(p.nazwa_w_akcie) + '</div>' : '') +
        '</div>';
      html += wiersz(bezpieczny(p.zakres) || 'podstawa prawna', opis);
    });
    html += '</table></details>';
  }

  if ((k.sciezka_odwolawcza || []).length) {
    html += '<details><summary>Ścieżka odwoławcza</summary>';
    k.sciezka_odwolawcza.forEach(w => {
      if (w.warunek) html += '<p class="liczba">' + bezpieczny(w.warunek) + '</p>';
      html += '<table>';
      w.kroki.forEach(s => {
        const opis = '<div><strong>' + bezpieczny(s.organ_nazwa) + '</strong></div>' +
          (s.podstawa_prawna
            ? '<div class="liczba">' + bezpieczny(s.podstawa_prawna) + '</div>' : '') +
          (s.uwaga ? '<div class="liczba">' + bezpieczny(s.uwaga) + '</div>' : '') +
          (s.pewnosc ? '<div class="liczba">ustalenie: ' + bezpieczny(s.pewnosc) + '</div>' : '');
        html += wiersz('krok ' + s.krok + ' — ' + bezpieczny(String(s.tryb || '').replace(/_/g, ' ')), opis);
      });
      html += '</table>';
    });
    html += '</details>';
  }

  if (k.wlasciwosc && k.wlasciwosc.length) {
    html += '<details><summary>Właściwość miejscowa (' + k.wlasciwosc.length + ')</summary><p>' +
      k.wlasciwosc.map(o => bezpieczny(o.obszar)
        + (o.rodzaj_obszaru ? ' <span class="liczba">(' + bezpieczny(o.rodzaj_obszaru) + ')</span>' : ''))
        .join(', ') +
      '</p></details>';
  }
  const powiazane = (k.powiazania || []).filter(p => p.rola !== 'jednostka odwoławcza' && p.cel_id);
  if (powiazane.length) {
    html += '<details><summary>Instytucje powiązane obszarem (' + powiazane.length + ')</summary><ul class="wykaz">' +
      powiazane.map(p => '<li>' + odnosnikKarty(p.cel_id, p.cel_nazwa) +
        (p.cel_rodzaj ? ' <span class="liczba">' + bezpieczny(p.cel_rodzaj) + '</span>' : '')
        + '</li>').join('') +
      '</ul></details>';
  }
  if (k.jednostki_podlegle && k.jednostki_podlegle.length) {
    html += '<details><summary>Jednostki podległe (' + k.jednostki_podlegle.length + ')</summary><ul class="wykaz">' +
      k.jednostki_podlegle.map(p => '<li>' + odnosnikKarty(p.id, p.nazwa) + '</li>').join('') + '</ul></details>';
  }

  html += '<p class="rodzaj znak">' + bezpieczny(k.prawa || '© Danaco Holding Group') + ' · ' +
    bezpieczny(k.wydawca || 'Danaco LEX') + ' · ' + bezpieczny(k.witryna || 'danaco-lex.pl') +
    (stan.pobrano ? ' · stan na ' + bezpieczny(stan.pobrano) : '') + '</p>';
  html += '</div>';

  const tresc = document.getElementById('tresc');
  tresc.innerHTML = html;
  tresc.querySelectorAll('a[data-karta]').forEach(a => {
    a.onclick = zdarzenie => { zdarzenie.preventDefault(); pokazKarte(Number(a.dataset.karta)); };
  });
  window.scrollTo(0, 0);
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
    const x = poSkrocie.get(a), y = poSkrocie.get(b);
    return x[1].length - y[1].length || x[1].localeCompare(y[1], 'pl');
  });
  wypiszWykaz('Wyniki wyszukiwania', identyfikatory, 0, null);
});

wczytaj();
"""


def szczegoly(baza, ident):
    """Dokładki karty: komórki z odwołaniami, osoby, właściwość, rachunki, powiązania."""
    komorki = [
        dict(x)
        for x in baza.execute(
            """
            SELECT k.numer, k.nazwa, k.rodzaj_spraw, k.rodzaj_spraw_nazwa, k.ulica, k.kod_pocztowy, k.miejscowosc,
                   k.telefon, k.faks, k.email, k.www, k.przewodniczacy, k.uwagi,
                   jo.nazwa AS jednostka_odwolawcza, ko.nazwa AS komorka_odwolawcza
              FROM komorki AS k
              LEFT JOIN karty AS jo ON jo.id = k.jednostka_odwolawcza_id
              LEFT JOIN komorki AS ko ON ko.id = k.komorka_odwolawcza_id
             WHERE k.instytucja_id = ? ORDER BY k.id
            """,
            (ident,),
        )
    ]
    osoby = [
        dict(x)
        for x in baza.execute(
            """
            SELECT funkcja, kieruje, tytul, imie, nazwisko, telefon, email
              FROM osoby WHERE instytucja_id = ? ORDER BY kieruje DESC, nazwisko
            """,
            (ident,),
        )
    ]
    nadrzedna = baza.execute(
        """
        SELECT nadrzedna.id, nadrzedna.nazwa, nadrzedna.rodzaj
          FROM karty AS karta JOIN karty AS nadrzedna ON nadrzedna.id = karta.jednostka_nadrzedna_id
         WHERE karta.id = ?
        """,
        (ident,),
    ).fetchone()
    return {
        "komorki": komorki,
        "osoby": osoby,
        "kierownictwo": [o for o in osoby if o["kieruje"]],
        "jednostka_nadrzedna": dict(nadrzedna) if nadrzedna else None,
        "jednostki_podlegle": [
            dict(x)
            for x in baza.execute(
                "SELECT id, nazwa FROM karty WHERE jednostka_nadrzedna_id = ? ORDER BY nazwa LIMIT 300",
                (ident,),
            )
        ],
        "powiazania": [
            dict(x)
            for x in baza.execute(
                """
                SELECT p.cel_id, p.rola, p.cel_nazwa, c.rodzaj AS cel_rodzaj
                  FROM powiazania AS p LEFT JOIN karty AS c ON c.id = p.cel_id
                 WHERE p.instytucja_id = ? AND p.rola <> 'jednostka podległa'
                 ORDER BY p.rola, c.rodzaj, p.cel_nazwa
                """,
                (ident,),
            )
        ],
        "wlasciwosc": [
            dict(x)
            for x in baza.execute(
                """
                SELECT obszar, rodzaj_obszaru FROM wlasciwosc
                 WHERE instytucja_id = ? AND obszar <> '' ORDER BY rodzaj_obszaru, obszar
                """,
                (ident,),
            )
        ],
        "rachunki_wykaz": [
            dict(x)
            for x in baza.execute(
                "SELECT rodzaj_rachunku, numer, opis FROM rachunki WHERE instytucja_id = ? ORDER BY rowid",
                (ident,),
            )
        ],
        "podstawy_prawne": podstawy_prawne(baza, ident),
        "sciezka_odwolawcza": sciezka_odwolawcza(baza, ident),
    }


ZAPYTANIE_PODSTAW = """
SELECT eli, jednostka_redakcyjna, tytul, adres_publikacyjny,
       data_ogloszenia, data_wejscia_w_zycie, zakres, nazwa_w_akcie
  FROM podstawy_prawne
 WHERE instytucja_id = ? AND w_mocy = 1
 ORDER BY rocznik, pozycja, jednostka_redakcyjna
"""


def podstawy_prawne(baza, ident):
    """Akty ustalające siedzibę albo obszar właściwości — tylko te w mocy.

    Podgląd buduje się także z baz sprzed tej warstwy, więc brak tabeli nie
    może przerywać budowy: wychodzi wtedy karta bez sekcji podstawy prawnej.
    """
    try:
        return [dict(x) for x in baza.execute(ZAPYTANIE_PODSTAW, (ident,))]
    except sqlite3.DatabaseError:
        return []


def sciezka_odwolawcza(baza, ident):
    """Droga odwołania od rozstrzygnięcia jednostki, w wariantach i krokach.

    Podgląd buduje się także z baz sprzed tej warstwy, więc brak tabeli daje
    kartę bez sekcji, a nie przerwaną budowę.
    """
    try:
        wiersze = baza.execute(
            "SELECT wariant, krok, warunek, tryb, organ_id, organ_nazwa,"
            " podstawa_prawna, pewnosc, uwaga FROM sciezki_odwolawcze"
            " WHERE instytucja_id = ? ORDER BY wariant, krok", (ident,)
        ).fetchall()
    except sqlite3.DatabaseError:
        return []
    warianty = {}
    for wiersz in wiersze:
        krok = dict(wiersz)
        numer = krok.pop("wariant")
        wariant = warianty.setdefault(
            numer, {"wariant": numer, "warunek": krok.get("warunek"), "kroki": []})
        wariant["kroki"].append(krok)
    return [warianty[n] for n in sorted(warianty)]


def stale_normalizacji():
    """Stałe normalizacji wypisane z `kod/szukaj/normalizacja.py` jako kod JS.

    Jedno źródło reguły dla usługi i dla podglądu. Wcześniej skrypt podglądu
    niósł ręcznie przepisaną kopię, która rozjechała się z oryginałem.
    """
    sys.path.insert(0, os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "szukaj"))
    import normalizacja as norm

    diakrytyki = {chr(z): chr(n) for z, n in norm.DIAKRYTYKI.items() if chr(z).islower()}
    return "\n".join((
        "const DIAKRYTYKI = %s;" % json.dumps(diakrytyki, ensure_ascii=False),
        "const KONCOWKI = %s;" % json.dumps(
            sorted(norm.KONCOWKI, key=len, reverse=True), ensure_ascii=False),
        "const NIETYKALNE = new Set(%s);" % json.dumps(
            sorted(norm.NIETYKALNE), ensure_ascii=False),
        "const DLUGOSC_KLUCZA = %d;" % norm.DLUGOSC_KLUCZA,
        "const NAJKROTSZY_RDZEN = %d;" % 3,
    ))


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
        plik.write(SKRYPT.replace("__STALE_NORMALIZACJI__", stale_normalizacji()))

    try:
        wpisy = dict(baza.execute("SELECT klucz, wartosc FROM metryka").fetchall())
    except sqlite3.DatabaseError:
        wpisy = {}
    znak = {
        "prawa": wpisy.get("prawa", "© Danaco Holding Group"),
        "wydawca": wpisy.get("wydawca", "Danaco LEX"),
        "witryna": wpisy.get("witryna", "danaco-lex.pl"),
        # Data stanu bazy — karta i stopka podają ją czytelnikowi, więc musi
        # tu dotrzeć; bez niej stopka kończyła się na „stan na .".
        "stan_na": wpisy.get("stan_na", ""),
    }
    katalog = [
        dict(w)
        for w in baza.execute("SELECT * FROM katalog WHERE liczba > 0 ORDER BY kolejnosc")
    ]
    with open(os.path.join(katalog_wyjscia, "dane", "katalog.json"), "w", encoding="utf-8") as plik:
        json.dump(katalog, plik, ensure_ascii=False)

    skroty = [
        [w["id"], w["nazwa"], w["miejscowosc"], w["rodzaj"], w["tree"], w["grupa"], w["powiat"]]
        for w in baza.execute(
            "SELECT id, nazwa, miejscowosc, rodzaj, tree, grupa, powiat FROM karty ORDER BY id"
        )
    ]
    with open(os.path.join(katalog_wyjscia, "dane", "skroty.json"), "w", encoding="utf-8") as plik:
        json.dump(skroty, plik, ensure_ascii=False)

    for pozycja in katalog:
        karty = []
        # Gałąź czytamy z tablicy przynależności: jednostka bywa w dwóch
        # gałęziach naraz i ma tam stać, mimo że karta jest jedna.
        for wiersz in baza.execute(
            "SELECT k.* FROM karty k JOIN karty_katalog kk ON kk.karta_id = k.id"
            " WHERE kk.tree = ? ORDER BY k.nazwa", (pozycja["tree"],)
        ):
            karta = dict(wiersz)
            for pole in ("tekst", "nazwa_norm", "miejscowosc_norm", "zrodla", "zrodlo_url",
                         "id_zastany", "tabela_zastana", "zrodlo_id", "kind"):
                karta.pop(pole, None)
            karta.update(szczegoly(baza, karta["id"]))
            karta.update(znak)
            karty.append(karta)
        with open(
            os.path.join(katalog_wyjscia, "dane", "karty", "%s.json" % pozycja["tree"]), "w", encoding="utf-8"
        ) as plik:
            # Znak wydawcy w każdym pliku danych — kto pobierze plik, pobierze znak.
            json.dump(
                {"prawa": znak["prawa"], "wydawca": znak["wydawca"],
                 "witryna": znak["witryna"], "karty": karty},
                plik, ensure_ascii=False,
            )

    metryka = {
        "instytucje": baza.execute("SELECT COUNT(*) FROM karty").fetchone()[0],
        "komorki": baza.execute("SELECT COUNT(*) FROM komorki").fetchone()[0],
        "osoby": baza.execute("SELECT COUNT(*) FROM osoby").fetchone()[0],
        "rodzaje": len(katalog),
        "grupy": baza.execute("SELECT COUNT(DISTINCT grupa) FROM karty").fetchone()[0],
        # Data stanu: podana przy wywołaniu, a gdy jej nie podano — z metryki
        # bazy. Bez tego stopka karty kończyła się zdaniem „stan na ." — kropką
        # po pustym miejscu, co czyta się jak usterka, bo nią jest.
        "pobrano": pobrano or znak.get("stan_na", ""),
        "wydawca": znak.get("wydawca", "Danaco LEX"),
        "prawa": znak.get("prawa", "© Danaco Holding Group"),
        "witryna": znak.get("witryna", "danaco-lex.pl"),
    }
    # Pokrycie warstw prawnych podawane wprost. Obejmują część zasobu, nie
    # całość, a milczenie o tym sprawiałoby wrażenie kompletności, którego ta
    # baza nie ma prawa robić — czytelnik ma wiedzieć zawczasu, nie odkryć
    # na karcie, która podstawy prawnej nie ma.
    wszystkie = metryka["instytucje"] or 1
    for nazwa, zapytanie in (
        ("ze_sciezka", "SELECT COUNT(DISTINCT instytucja_id) FROM sciezki_odwolawcze"),
        ("z_podstawa", "SELECT COUNT(DISTINCT instytucja_id) FROM podstawy_prawne"),
    ):
        with contextlib.suppress(sqlite3.DatabaseError):
            ile = baza.execute(zapytanie).fetchone()[0]
            metryka[nazwa] = ile
            metryka[nazwa + "_procent"] = round(100.0 * ile / wszystkie)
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
