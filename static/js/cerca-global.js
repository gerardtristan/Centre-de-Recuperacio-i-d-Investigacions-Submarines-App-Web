/* Cerca global de l'administració (ENC-153; RN-M01-110; design-system §6.51). Ctrl+K (⌘K al Mac).
   El text va per POST i no es desa enlloc. A sessionStorage només hi ha els camins de les pantalles
   obertes, sense paràmetres i mai cap nom: els títols els torna el servidor amb els permisos del
   moment. Sense sessió d'administració no en queda res. */
(function () {
  'use strict';
  var CLAU = 'cris-recents';
  var MAXIM = 10;   // camins
  var MINIM = 2;    // lletres
  var ESPERA = 300; // ms després de l'última tecla

  function oblida() { try { sessionStorage.removeItem(CLAU); } catch (e) { /* res a esborrar */ } }
  function recents() { try { return JSON.parse(sessionStorage.getItem(CLAU)) || []; } catch (e) { return []; } }

  var caixa = document.querySelector('[data-cerca]');
  // A l'entrada de l'administració la sessió ja s'ha acabat: tampoc no hi queda cap pestanya (§6.11)
  if (document.querySelector('[data-entrada-admin]')) { try { sessionStorage.removeItem('cris-solapes'); } catch (e) { /* res */ } }
  if (!caixa) { oblida(); return; }
  document.querySelectorAll('.lateral-compte form').forEach(function (f) { f.addEventListener('submit', oblida); }); // «Surt»

  var aqui = location.pathname;
  if (aqui !== caixa.dataset.inici) {
    var llista = [aqui].concat(recents().filter(function (u) { return u !== aqui; })).slice(0, MAXIM);
    try { sessionStorage.setItem(CLAU, JSON.stringify(llista)); } catch (e) { /* sense memòria */ }
  }

  var obrir = document.querySelector('[data-cerca-obre]');
  var camp = caixa.querySelector('.cerca-camp');
  var cos = caixa.querySelector('.cerca-cos');
  var recompte = caixa.querySelector('[data-cerca-recompte]');
  var temps = null;
  var ctrl = null;
  var triat = null;

  obrir.hidden = false;
  if (/Mac|iPhone|iPad/.test(navigator.platform)) document.querySelectorAll('[data-cerca-tecla]').forEach(function (t) { t.textContent = '⌘ K'; });

  function atura() {
    clearTimeout(temps);
    temps = null;
    if (ctrl) ctrl.abort();
    ctrl = null;
  }

  // Teletipo (ENC-157, decisió 135): una sola marca llisca fins a la fila triada.
  var marc = document.createElement('span');
  marc.className = 'cerca-marc';
  marc.setAttribute('aria-hidden', 'true');
  function marca() {
    if (!triat) { marc.remove(); return; }
    if (marc.parentNode !== cos) cos.prepend(marc); // nova: ja neix al seu lloc, sense lliscar
    marc.style.transform = 'translate(' + triat.offsetLeft + 'px, ' + triat.offsetTop + 'px)';
    marc.style.width = triat.offsetWidth + 'px';
    marc.style.height = triat.offsetHeight + 'px';
  }

  function tria(opcio) {
    if (triat) triat.setAttribute('aria-selected', 'false');
    triat = opcio || null;
    marca();
    if (!triat) { camp.removeAttribute('aria-activedescendant'); return; }
    triat.setAttribute('aria-selected', 'true');
    camp.setAttribute('aria-activedescendant', triat.id);
  }

  // Després de cada canvi del contingut: llista o no, la primera opció triada i el recompte per al lector
  function pintat() {
    var opcions = cos.querySelectorAll('[role=option]');
    if (opcions.length) cos.setAttribute('role', 'listbox'); else cos.removeAttribute('role');
    camp.setAttribute('aria-expanded', opcions.length ? 'true' : 'false');
    triat = null;
    tria(opcions[0]);
  }

  function estat(nom) {
    cos.replaceChildren(caixa.querySelector('template[data-cerca-estat="' + nom + '"]').content.cloneNode(true));
    pintat();
    recompte.textContent = cos.textContent.trim();
  }

  // Sense accents ni majúscules, lletra per lletra: així les posicions són les del text original
  function pla(text) { return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }

  function ressalta(element, busca) {
    var text = element.textContent.normalize('NFC');
    var net = pla(text);
    var i = net.indexOf(busca);
    if (i < 0 || net.length !== text.length) return;
    var marca = document.createElement('mark');
    marca.textContent = text.slice(i, i + busca.length);
    element.replaceChildren(text.slice(0, i), marca, text.slice(i + busca.length));
  }

  function busca() {
    atura();
    var q = camp.value.trim();
    var dades = new URLSearchParams();
    if (q.length < MINIM) q = '';
    dades.append('q', q);
    if (!q) recents().slice(0, MAXIM).forEach(function (u) { dades.append('recent', u); });
    var aquest = ctrl = new AbortController();
    if (!cos.querySelector('[role=option]')) estat('carregant');
    cos.setAttribute('aria-busy', 'true');
    fetch(caixa.dataset.url, {
      method: 'POST', body: dades, credentials: 'same-origin', redirect: 'manual', signal: aquest.signal,
      headers: { 'X-Requested-With': 'fetch', 'X-CSRFToken': caixa.querySelector('input[name=csrfmiddlewaretoken]').value }
    }).then(function (r) {
      if (ctrl !== aquest) return; // una cerca més nova ja ha començat
      if (r.type === 'opaqueredirect' || r.status === 401) return estat('sessio');
      if (r.status === 429) return estat('massa');
      if (!r.ok) return estat('error');
      return r.text().then(function (html) {
        if (ctrl !== aquest) return;
        cos.innerHTML = html; // fragment del nostre servidor, ja escapat
        if (q) cos.querySelectorAll('[data-cerca-text]').forEach(function (el) { ressalta(el, pla(q)); });
        pintat();
        var n = cos.querySelectorAll('[role=option]:not(.cerca-mes)').length;
        recompte.textContent = !n ? cos.textContent.trim()
          : n === 1 ? caixa.dataset.un : caixa.dataset.molts.replace('%s', n);
      });
    }).catch(function (e) {
      if (e.name !== 'AbortError' && ctrl === aquest) estat('error');
    }).finally(function () {
      if (ctrl === aquest) { ctrl = null; cos.removeAttribute('aria-busy'); }
    });
  }

  function buida() { // no queda cap nom ni cap text a la pàgina
    atura();
    camp.value = '';
    cos.replaceChildren();
    recompte.textContent = '';
    pintat();
  }

  function obre(text) {
    if (caixa.open) { camp.select(); return; }
    buida();
    camp.value = text || '';
    caixa.showModal(); // el navegador reté el focus i el torna en tancar
    camp.focus();
    busca();
  }

  // L'avís de «tancada» pot arribar tard: si la finestra ja s'ha tornat a obrir, no es toca res
  caixa.addEventListener('close', function () { if (!caixa.open) buida(); });
  obrir.addEventListener('click', function () { obre(); });

  // El camp gran de l'inici (ENC-154): amb el cursor a dins si hi ha ratolí (al mòbil no, que obriria
  // el teclat), i en escriure-hi el text passa a la finestra. Mai no en queda res al camp.
  var inici = document.querySelector('[data-cerca-inici]');
  if (inici) {
    var entrada = inici.querySelector('input');
    var passa = function (e) {
      if (e.isComposing) return; // accents amb tecla morta: s'espera la lletra sencera
      var text = entrada.value;
      entrada.value = '';
      obre(text);
    };
    inici.hidden = false;
    entrada.addEventListener('input', passa);
    entrada.addEventListener('compositionend', passa);
    entrada.addEventListener('click', function () { obre(); });
    entrada.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); obre(); } });
    if (window.matchMedia('(pointer: fine)').matches) entrada.focus();
  }
  caixa.querySelector('[data-cerca-tanca]').addEventListener('click', function () { caixa.close(); });
  caixa.addEventListener('click', function (e) { if (e.target === caixa) caixa.close(); }); // clic al fons

  document.addEventListener('keydown', function (e) {
    if (e.defaultPrevented || e.altKey || e.shiftKey || !(e.ctrlKey || e.metaKey) || String(e.key).toLowerCase() !== 'k') return;
    e.preventDefault(); // també dins d'un camp de text, sense tocar el que s'hi ha escrit
    obre();
  });

  camp.addEventListener('input', function () {
    atura();
    temps = setTimeout(busca, ESPERA);
  });
  camp.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      var opcions = Array.prototype.slice.call(cos.querySelectorAll('[role=option]'));
      if (!opcions.length) return;
      var i = (opcions.indexOf(triat) + (e.key === 'ArrowDown' ? 1 : -1) + opcions.length) % opcions.length;
      tria(opcions[i]);
      triat.scrollIntoView({ block: 'nearest' });
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (temps) busca(); // el que hi ha a la vista encara és del text d'abans
      else if (triat && !ctrl) triat.click();
    } else if (e.key === 'Escape') {
      e.preventDefault(); // en un camp de cerca, el navegador només el buidaria
      caixa.close();
    }
  });
  cos.addEventListener('mousemove', function (e) {
    var opcio = e.target.closest('[role=option]');
    if (opcio && opcio !== triat) tria(opcio);
  });
  // En tornar enrere des de la memòria del navegador, la finestra no hi ha de ser
  window.addEventListener('pageshow', function (e) { if (e.persisted && caixa.open) caixa.close(); });
})();
