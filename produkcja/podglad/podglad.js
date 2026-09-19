'use strict';
// Klient podglądu Operatora. Wszystko czyta z /api/* usługi podglądu, która
// odpytuje najnowszą roboczą wersję bazy bezpośrednio — praca w toku widoczna
// od razu. Treść kart pochodzi z rejestrów, więc do znaczników wchodzi wyłącznie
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
      const a = document.createElement('a');
      a.href = '#' + l.tree;
      a.dataset.tree = l.tree;
      a.innerHTML = bezp((l.podgrupa ? l.podgrupa + ' · ' : '') + l.rodzaj)
        + ' <span class="liczba">(' + Number(l.liczba) + ')</span>';
      a.onclick = z => { z.preventDefault(); szukajFiltrem({ tree: l.tree }, l.rodzaj); };
      poz.append(a);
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

async function pokazKarte(id) {
  const k = await pobierz('/api/instytucja?id=' + Number(id));
  if (k.blad) { document.getElementById('tresc').textContent = k.blad; return; }
  const adres = [k.ulica, [k.kod_pocztowy, k.miejscowosc].filter(Boolean).join(' ')]
    .filter(Boolean).map(bezp).join('<br />');
  const polozenie = [k.grupa, k.podgrupa, k.rodzaj].filter(Boolean).map(bezp).join(' · ');
  let html = '<div class="karta"><h2>' + bezp(k.nazwa) + '</h2>';
  html += '<div class="rodzaj">' + polozenie + '</div><table>';
  html += wiersz('adres', adres);
  html += wiersz('tel.', bezp(k.telefon));
  html += wiersz('faks', bezp(k.faks));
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
  if ((k.wlasciwosc || []).length) {
    html += '<details><summary>Właściwość miejscowa (' + k.wlasciwosc.length + ')</summary><p>'
      + k.wlasciwosc.map(o => bezp(o.obszar)
        + (o.rodzaj_obszaru ? ' <span class="liczba">(' + bezp(o.rodzaj_obszaru) + ')</span>' : ''))
        .join(', ') + '</p></details>';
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
  tresc.querySelectorAll('a[data-karta]').forEach(a =>
    a.onclick = z => { z.preventDefault(); pokazKarte(Number(a.dataset.karta)); });
  if (window.location.hash !== '#karta-' + id) history.replaceState(null, '', '#karta-' + id);
  window.scrollTo(0, 0);
}
function odnosnik(id, tekst) {
  return '<a href="#karta-' + Number(id) + '" data-karta="' + Number(id) + '">' + bezp(tekst) + '</a>';
}

async function pokazZmiany() {
  const z = await pobierz('/api/zmiany');
  const tresc = document.getElementById('tresc');
  tresc.innerHTML = '';
  if (z.bez_produkcji) {
    tresc.innerHTML = '<p>Brak bazy produkcji do porównania — pokazywana jest sama warstwa robocza.</p>';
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
      + '(są w produkcji, nie ma w roboczej)</h3><ul class="wykaz">'
      + z.zniknione.map(d => '<li>' + bezp(d.nazwa) + ' <span class="liczba">#'
        + Number(d.id) + '</span></li>').join('') + '</ul></div>';
  }
  bufor.innerHTML += grupaPodrzednych('Zmienione komórki (wydziały)', z.komorki);
  bufor.innerHTML += grupaPodrzednych('Zmienione osoby funkcyjne', z.osoby);
  tresc.append(bufor);
  bufor.querySelectorAll('a[data-karta]').forEach(a =>
    a.onclick = z2 => { z2.preventDefault(); pokazKarte(Number(a.dataset.karta)); });
}

document.getElementById('pole').addEventListener('submit', z => {
  z.preventDefault();
  const fraza = document.getElementById('zapytanie').value.trim();
  if (fraza) szukajFiltrem({ q: fraza }, 'Wyniki wyszukiwania');
});
document.getElementById('btn-zmiany').addEventListener('click', pokazZmiany);

function zKotwicy() {
  const m = /^#karta-(\d+)$/.exec(window.location.hash || '');
  if (m) pokazKarte(Number(m[1]));
}
window.addEventListener('hashchange', zKotwicy);

wczytajStan();
wczytajDrzewo().then(zKotwicy);
