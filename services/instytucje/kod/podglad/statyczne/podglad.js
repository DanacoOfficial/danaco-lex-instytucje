'use strict';
// Klient podglądu Operatora. Wszystko czyta z /api/* usługi podglądu, która
// odpytuje bazę stojącą w przedsionku — tę poddaną weryfikacji przed wejściem
// na produkcję — bezpośrednio, więc praca w toku widoczna od razu. Treść kart pochodzi z rejestrów, więc do znaczników wchodzi wyłącznie
// po ucieczce (bezp.).

function bezp(t) {
  return String(t == null ? '' : t)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}
function bezpAdres(a) {
  const w = String(a || '').trim();
  return /^https?:\/\//i.test(w) ? w : '';
}
async function pobierz(sciezka) {
  const o = await fetch(sciezka, { headers: { 'Accept': 'application/json' } });
  if (!o.ok) throw new Error('odpowiedź ' + o.status);
  return o.json();
}

async function wczytajStan() {
  const pasek = document.getElementById('pasek-stanu');
  try {
    const s = await pobierz('/api/stan');
    const r = s.roznice || {};
    const czesci = [
      '<span class="znacznik">' + bezp(s.warstwa) + '</span>',
      'zbudowano: ' + bezp(s.zbudowano || '—'),
      'rewizja: ' + bezp(s.rewizja),
      'stan na: ' + bezp(s.stan_na || '—'),
    ];
    if (!r.bez_produkcji) {
      let pasekRoznic = '<span class="dodane-etk">+' + Number(r.dodane || 0) + '</span>/'
        + '<span class="zniknione-etk">−' + Number(r.zniknione || 0) + '</span>/'
        + '~' + Number(r.zmienione || 0) + ' kart wobec produkcji';
      const km = Number(r.komorki_zmienione || 0), os = Number(r.osoby_zmienione || 0);
      if (km || os) pasekRoznic += ' · komórki ~' + km + ' · osoby ~' + os;
      czesci.push(pasekRoznic);
    } else {
      czesci.push('bez porównania z produkcją');
    }
    pasek.innerHTML = czesci.join(' · ');
    const stopka = document.getElementById('stopka');
    stopka.textContent = (s.wydawca || 'Danaco LEX') + ' · podgląd wyłącznie dla Operatora';
  } catch (e) {
    pasek.textContent = 'nie udało się wczytać stanu: ' + e.message;
  }
}

let katalog = [];
async function wczytajDrzewo() {
  const odp = await pobierz('/api/katalog');
  katalog = odp.katalog || [];
  const korzen = document.createElement('ul');
  const grupy = new Map();
  katalog.forEach(l => {
    if (!grupy.has(l.grupa)) grupy.set(l.grupa, []);
    grupy.get(l.grupa).push(l);
  });
  grupy.forEach((liscie, nazwaGrupy) => {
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
    liscie.forEach(l => {
      const poz = document.createElement('li');
      // Gałąź katalogu WYKONUJE wyszukiwanie w miejscu — nie prowadzi nigdzie.
      // Odnośnik `href="#galaz"` obiecywał kotwicę, której w dokumencie nie ma
      // (190 zarzutów dostępności w audycie 21.09.2026); właściwym elementem dla
      // czynności jest przycisk, który czytnik ekranu zapowie jako czynność.
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'galaz';
      b.innerHTML = bezp((l.podgrupa ? l.podgrupa + ' · ' : '') + l.rodzaj)
        + ' <span class="liczba">(' + Number(l.liczba) + ')</span>';
      b.onclick = () => szukajFiltrem({ tree: l.tree }, l.rodzaj);
      poz.append(b);
      lista.append(poz);
    });
    li.append(naglowek, lista);
    korzen.append(li);
  });
  const drzewo = document.getElementById('drzewo');
  drzewo.innerHTML = '';
  drzewo.append(korzen);
}

function wiersz(etykieta, wartosc) {
  if (!wartosc) return '';
  return '<tr><td class="etykieta">' + bezp(etykieta) + ':</td><td>' + wartosc + '</td></tr>';
}
function poczta(adresy) {
  if (!adresy) return '';
  return String(adresy).split(/[;,]\s*/).filter(Boolean)
    .map(a => '<a href="mailto:' + bezp(a.trim()) + '">' + bezp(a.trim()) + '</a>').join('<br />');
}
function strona(adresy) {
  if (!adresy) return '';
  return String(adresy).split(/[;\s]+/).filter(Boolean).map(a => {
    const cel = bezpAdres(a);
    return cel ? '<a href="' + bezp(cel) + '" target="_blank" rel="noopener">' + bezp(a) + '</a>' : bezp(a);
  }).join('<br />');
}

async function szukajFiltrem(filtry, tytul) {
  const p = new URLSearchParams(filtry);
  const odp = await pobierz('/api/szukaj?' + p.toString());
  const tresc = document.getElementById('tresc');
  tresc.innerHTML = '';
  if (odp.blad) { tresc.textContent = odp.blad; return; }
  const h = document.createElement('h2');
  h.textContent = (tytul || 'Wyniki') + ' — ' + odp.liczba;
  tresc.append(h);
  const lista = document.createElement('ul');
  lista.className = 'wykaz';
  (odp.wyniki || []).forEach(w => {
    const li = document.createElement('li');
    const a = document.createElement('a');
    a.href = '#karta-' + w.id;
    a.textContent = w.nazwa + (w.miejscowosc ? ' — ' + w.miejscowosc : '');
    a.onclick = z => { z.preventDefault(); pokazKarte(w.id); };
    li.append(a);
    lista.append(li);
  });
  tresc.append(lista);
}

// Mapa Google (pkt 110): „Wyznacz trasę” bez klucza; ramka Maps Embed API
// ładowana dopiero po kliknięciu, w obrębie strony, bez nowego okna.
function wierszMapy(k) {
  if (!k.mapa || !k.mapa.zapytanie) return '';
  const trasa = 'https://www.google.com/maps/dir/?api=1&destination='
    + encodeURIComponent(k.mapa.zapytanie);
  let przyciski = '';
  if (k.mapa_osadzenie) {
    przyciski += '<button type="button" class="pokaz-mape">Pokaż na mapie Google</button> ';
  }
  przyciski += '<a class="trasa" href="' + bezp(trasa) + '">Wyznacz trasę</a>'
    + '<div class="mapa-ramka"></div>';
  return wiersz('mapa', przyciski);
}

function podepnijMape(tresc, id) {
  const przycisk = tresc.querySelector('button.pokaz-mape');
  if (!przycisk) return;
  przycisk.onclick = async () => {
    przycisk.disabled = true;
    const m = await pobierz('/api/mapa?id=' + encodeURIComponent(String(id)));
    const miejsce = tresc.querySelector('.mapa-ramka');
    if (!m.osadzenie) { miejsce.textContent = 'Mapa niedostępna.'; return; }
    const ramka = document.createElement('iframe');
    ramka.src = m.osadzenie;
    ramka.width = '100%';
    ramka.height = '360';
    ramka.style.border = '0';
    ramka.loading = 'lazy';
    ramka.referrerPolicy = 'strict-origin-when-cross-origin';
    ramka.title = 'Mapa Google';
    miejsce.replaceChildren(ramka);
    przycisk.remove();
  };
}

async function pokazKarte(id) {
  const k = await pobierz('/api/instytucja?id=' + encodeURIComponent(String(id)));
  if (k.blad) { document.getElementById('tresc').textContent = k.blad; return; }
  const adres = [k.ulica, [k.kod_pocztowy, k.miejscowosc].filter(Boolean).join(' ')]
    .filter(Boolean).map(bezp).join('<br />');
  const polozenie = [k.grupa, k.podgrupa, k.rodzaj].filter(Boolean).map(bezp).join(' · ');
  let html = '<div class="karta"><h2>' + bezp(k.nazwa) + '</h2>';
  html += '<div class="rodzaj">' + polozenie + '</div><table>';
  html += wiersz('adres', adres);
  html += wierszMapy(k);
  html += wiersz('tel.', bezp([k.telefon, k.telefon_dopisek].filter(Boolean).join(' — ')));
  html += wiersz('faks', bezp([k.faks, k.faks_dopisek].filter(Boolean).join(' — ')));
  html += wiersz('e-mail', poczta(k.email));
  html += wiersz('www', strona(k.www));
  html += wiersz('ePUAP', bezp(k.epuap));
  html += wiersz('e-Doręczenia', bezp(k.edoreczenia));
  html += wiersz('NIP', bezp(k.nip));
  html += wiersz('REGON', bezp(k.regon));
  html += wiersz('TERYT', bezp(k.teryt_siedziby));
  html += wiersz('obszar', [k.wojewodztwo, k.powiat, k.gmina].filter(Boolean).map(bezp).join(', '));
  if (k.jednostka_nadrzedna)
    html += wiersz('jednostka nadrzędna', odnosnik(k.jednostka_nadrzedna.id,
      k.jednostka_nadrzedna.nazwa));
  html += '</table>';
  if ((k.osoby || []).length) {
    html += '<details><summary>Osoby funkcyjne (' + k.osoby.length + ')</summary><table>';
    k.osoby.forEach(o => html += wiersz(o.funkcja,
      bezp([o.tytul, o.imie, o.nazwisko].filter(Boolean).join(' '))));
    html += '</table></details>';
  }
  if ((k.komorki || []).length) {
    html += '<details><summary>Wydziały i komórki (' + k.komorki.length + ')</summary>';
    k.komorki.forEach(x => {
      html += '<div style="margin:8px 0"><strong>' + bezp([x.numer, x.nazwa].filter(Boolean).join(' '))
        + '</strong><table>';
      html += wiersz('tel.', bezp(x.telefon));
      html += wiersz('e-mail', poczta(x.email));
      html += wiersz('przewodniczący', bezp(x.przewodniczacy));
      html += '</table></div>';
    });
    html += '</details>';
  }
  const miejscowa = (k.wlasciwosc || []).filter(o => o.rodzaj_obszaru !== 'zakres spraw');
  const rzeczowa = (k.wlasciwosc || []).filter(o => o.rodzaj_obszaru === 'zakres spraw');
  if (miejscowa.length) {
    html += '<details><summary>Właściwość miejscowa (' + miejscowa.length + ')</summary><p>'
      + miejscowa.map(o => bezp(o.obszar)
        + (o.rodzaj_obszaru ? ' <span class="liczba">(' + bezp(o.rodzaj_obszaru) + ')</span>' : ''))
        .join(', ') + '</p></details>';
  }
  if (rzeczowa.length) {
    html += '<details><summary>Zakres spraw</summary>' + rzeczowa.map(o => '<p>' + bezp(o.zakres)
      + ((o.zakres_dane || []).length ? ' <span class="liczba">(' + o.zakres_dane.map(bezp).join(', ')
        + ')</span>' : '') + '</p>').join('') + '</details>';
  }
  if ((k.jednostki_podlegle || []).length) {
    html += '<details><summary>Jednostki podległe (' + k.jednostki_podlegle.length
      + ')</summary><ul class="wykaz">'
      + k.jednostki_podlegle.map(p => '<li>' + odnosnik(p.id, p.nazwa) + '</li>').join('')
      + '</ul></details>';
  }
  html += '</div>';
  const tresc = document.getElementById('tresc');
  tresc.innerHTML = html;
  podepnijMape(tresc, id);
  tresc.querySelectorAll('a[data-karta]').forEach(a =>
    a.onclick = z => { z.preventDefault(); pokazKarte(a.dataset.karta); });
  if (window.location.hash !== '#karta-' + id) history.replaceState(null, '', '#karta-' + id);
  window.scrollTo(0, 0);
}
// Identyfikator karty jest publiczny i niekolejny (pkt 58) — nieprzezroczysty napis.
function odnosnik(id, tekst) {
  const kod = bezp(String(id));
  return '<a href="#karta-' + kod + '" data-karta="' + kod + '">' + bezp(tekst) + '</a>';
}

async function pokazZmiany() {
  const z = await pobierz('/api/zmiany');
  const tresc = document.getElementById('tresc');
  tresc.innerHTML = '';
  if (z.bez_produkcji) {
    tresc.innerHTML = '<p>Brak bazy produkcji do porównania — pokazywana jest sama baza z przedsionka.</p>';
    return;
  }
  const l = z.liczby || {};
  const h = document.createElement('h2');
  h.innerHTML = 'Zmiany względem produkcji '
    + '<span class="plakietka">karty +' + Number(l.dodane || 0) + ' / −' + Number(l.zniknione || 0)
    + ' / ~' + Number(l.zmienione || 0) + '</span>';
  if (Number(l.komorki_zmienione || 0) || Number(l.osoby_zmienione || 0)) {
    h.innerHTML += ' <span class="plakietka">komórki ~' + Number(l.komorki_zmienione || 0)
      + ' · osoby ~' + Number(l.osoby_zmienione || 0) + '</span>';
  }
  tresc.append(h);
  const bufor = document.createElement('div');
  const grupaPodrzednych = (tytul, dane) => {
    if (!dane || !(dane.zmienione || []).length) return '';
    let s = '<div class="grupa-zmian"><h3>' + tytul + '</h3><ul class="wykaz">';
    dane.zmienione.forEach(m => {
      s += '<li>' + bezp(m.nazwa);
      Object.keys(m.pola).forEach(pole => {
        const w = m.pola[pole];
        s += '<span class="zmiana-pole">' + bezp(pole) + ': '
          + '<span class="przed">' + bezp(w.przed || '∅') + '</span> → '
          + '<span class="po">' + bezp(w.po || '∅') + '</span></span>';
      });
      s += '</li>';
    });
    return s + '</ul></div>';
  };
  if ((z.zmienione || []).length) {
    let s = '<div class="grupa-zmian"><h3>Zmienione</h3><ul class="wykaz">';
    z.zmienione.forEach(m => {
      s += '<li>' + odnosnik(m.id, m.nazwa);
      Object.keys(m.pola).forEach(pole => {
        const w = m.pola[pole];
        s += '<span class="zmiana-pole">' + bezp(pole) + ': '
          + '<span class="przed">' + bezp(w.przed || '∅') + '</span> → '
          + '<span class="po">' + bezp(w.po || '∅') + '</span></span>';
      });
      s += '</li>';
    });
    s += '</ul></div>';
    bufor.innerHTML += s;
  }
  if ((z.dodane || []).length) {
    bufor.innerHTML += '<div class="grupa-zmian"><h3 class="dodane-etk">Dodane</h3><ul class="wykaz">'
      + z.dodane.map(d => '<li>' + odnosnik(d.id, d.nazwa) + '</li>').join('') + '</ul></div>';
  }
  if ((z.zniknione || []).length) {
    bufor.innerHTML += '<div class="grupa-zmian"><h3 class="zniknione-etk">Zniknione '
      + '(są w produkcji, nie ma w przedsionku)</h3><ul class="wykaz">'
      + z.zniknione.map(d => '<li>' + bezp(d.nazwa) + ' <span class="liczba">#'
        + bezp(String(d.id)) + '</span></li>').join('') + '</ul></div>';
  }
  bufor.innerHTML += grupaPodrzednych('Zmienione komórki (wydziały)', z.komorki);
  bufor.innerHTML += grupaPodrzednych('Zmienione osoby funkcyjne', z.osoby);
  tresc.append(bufor);
  bufor.querySelectorAll('a[data-karta]').forEach(a =>
    a.onclick = z2 => { z2.preventDefault(); pokazKarte(a.dataset.karta); });
}

// Wzór wpisu każdego filtru zaawansowanego = format zapisu w bazie (pkt 39).
// Usługa niczego nie przekształca: wpis spoza wzoru daje komunikat o wzorze.
const WZORY_POL = {
  nazwa: 'nazwa instytucji — np. Sąd Rejonowy Wrocław, komornik Kowalski',
  nip: 'NIP: 10 cyfr bez odstępów, np. 5213199092',
  regon: 'REGON: 9 albo 14 cyfr z zerami na początku',
  teryt: 'TERYT: 7 cyfr z zerem na początku, np. 1465011',
  telefon: 'telefon: +48 22 270 70 69 albo +48 660 558 097',
  email: 'e-mail: adres z @ i domeną',
  imie_nazwisko: 'imię i nazwisko, np. Jan Kowalski',
};
const wyborPola = document.getElementById('pole-wyszukiwania');
wyborPola.addEventListener('change', () => {
  document.getElementById('zapytanie').placeholder = WZORY_POL[wyborPola.value] || '';
});
document.getElementById('pole').addEventListener('submit', z => {
  z.preventDefault();
  const fraza = document.getElementById('zapytanie').value.trim();
  const pole = wyborPola.value || 'nazwa';
  if (!fraza) return;
  const filtry = pole === 'nazwa' ? { q: fraza } : { q: fraza, pole: pole };
  szukajFiltrem(filtry, pole === 'nazwa' ? 'Wyniki wyszukiwania' : 'Wyniki filtru ' + pole);
});
document.getElementById('btn-zmiany').addEventListener('click', pokazZmiany);

function zKotwicy() {
  const m = /^#karta-([0-9A-Za-z]+)$/.exec(window.location.hash || '');
  if (m) pokazKarte(m[1]);
}
window.addEventListener('hashchange', zKotwicy);

wczytajStan();
wczytajDrzewo().then(zKotwicy);
