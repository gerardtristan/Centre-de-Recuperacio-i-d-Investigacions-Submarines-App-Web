/* Ramillete (T-DX-08 i T-DX-59): la navegació de l'àrea del soci.
   - Barra (fins a 1023 px): el botó central obre i tanca el ventall. Focus atrapat dins del ventall,
     Esc i tocar fora el tanquen, i les fletxes recorren les opcions.
   - Panell (a partir de 1024 px): els botons amb `data-desplega` obren i tanquen la llista que
     controlen (la fletxa de «Mostra el QR» i «Més»). Esc la tanca i torna el focus al botó; el menú
     flotant (`data-desplega="flotant"`) porta el focus a la primera opció, les fletxes el recorren i
     tocar fora el tanca.
   Sense JavaScript no surt res d'això: hi ha la navegació de la capçalera i els enllaços de sempre. */
(function () {
  'use strict';
  document.addEventListener('DOMContentLoaded', function () {
    var nav = document.querySelector('[data-ramillete]');
    if (!nav) return;
    var boto = nav.querySelector('.ramillete-boto');
    // T-DX-238: només les visibles (les entrades d'un grup tancat no es poden enfocar)
    var opcions = function () {
      return Array.prototype.slice.call(nav.querySelectorAll('.ramillete-item'))
        .filter(function (el) { return el.getClientRects().length > 0; });
    };
    document.documentElement.classList.add('ramillete-actiu');

    function obre() {
      nav.classList.add('es-obert');
      boto.setAttribute('aria-expanded', 'true');
      var primera = opcions()[0];
      if (primera) primera.focus();
    }
    function tanca(tornaAlBoto) {
      nav.classList.remove('es-obert');
      boto.setAttribute('aria-expanded', 'false');
      if (tornaAlBoto) boto.focus();
    }
    boto.addEventListener('click', function () {
      if (nav.classList.contains('es-obert')) tanca(true); else obre();
    });
    nav.addEventListener('keydown', function (e) {
      if (!nav.classList.contains('es-obert')) return;
      var llista = opcions().concat(boto);
      var i = llista.indexOf(document.activeElement);
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        llista[(i + (e.key === 'ArrowDown' ? 1 : llista.length - 1)) % llista.length].focus();
      }
      if (e.key === 'Tab') {  // focus atrapat: del botó a la primera opció i de l'última al botó
        e.preventDefault();
        llista[(i + (e.shiftKey ? llista.length - 1 : 1)) % llista.length].focus();
      }
    });

    // Panell: els desplegables.
    var desplegables = Array.prototype.slice.call(nav.querySelectorAll('[data-desplega]'));
    function llistaDe(b) { return document.getElementById(b.getAttribute('aria-controls')); }
    function enllacos(b) { return Array.prototype.slice.call(llistaDe(b).querySelectorAll('a')); }
    function obert(b) { return b.getAttribute('aria-expanded') === 'true'; }
    function posa(b, obrir) {
      b.setAttribute('aria-expanded', obrir ? 'true' : 'false');
      llistaDe(b).hidden = !obrir;
      if (obrir && b.dataset.desplega === 'flotant') enllacos(b)[0].focus();
    }
    desplegables.forEach(function (b) {
      b.addEventListener('click', function () { posa(b, !obert(b)); });
      if (b.dataset.desplega !== 'flotant') return;
      // El menú flotant es tanca quan el focus en surt (Tab), perquè no tapi les entrades.
      b.parentNode.addEventListener('focusout', function (e) {
        if (obert(b) && !b.parentNode.contains(e.relatedTarget)) posa(b, false);
      });
      llistaDe(b).addEventListener('keydown', function (e) {
        if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
        e.preventDefault();
        var llista = enllacos(b);
        var i = llista.indexOf(document.activeElement);
        llista[(i + (e.key === 'ArrowDown' ? 1 : llista.length - 1)) % llista.length].focus();
      });
    });

    // Esc tanca el ventall encara que el focus sigui fora, o el desplegable on és el focus.
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      if (nav.classList.contains('es-obert')) { e.preventDefault(); tanca(true); return; }
      desplegables.forEach(function (b) {
        if (obert(b) && (b === document.activeElement || llistaDe(b).contains(document.activeElement))) {
          e.preventDefault();
          posa(b, false);
          b.focus();
        }
      });
    });
    document.addEventListener('pointerdown', function (e) {
      if (nav.classList.contains('es-obert') && !e.target.closest('.ramillete-accio')) tanca(false);
      desplegables.forEach(function (b) {
        if (b.dataset.desplega === 'flotant' && obert(b) && !b.parentNode.contains(e.target)) posa(b, false);
      });
    });
  });
})();

/* Retorno (ENC-174, design-system §6.41): al mòbil, cada botó de la barra recorda el seu camí.
   A `sessionStorage` només hi ha, per apartat, l'adreça, el nom i el punt de cada pantalla; mai el
   que s'ha escrit. En una pàgina sense la barra (entrar, sortir, sessió caducada) s'esborra tot.
   Tornar a un apartat torna a posar les pantalles anteriors a l'historial, perquè l'enrere del
   telèfon i la fletxa vagin al mateix lloc. Les pantalles de pagament no es recorden. */
(function () {
  'use strict';
  var CLAU = 'cris-retorn';
  function read() {
    try { return JSON.parse(sessionStorage.getItem(CLAU)) || {}; } catch (e) { return {}; }
  }
  function write(all) {
    try { sessionStorage.setItem(CLAU, JSON.stringify(all)); } catch (e) { /* sense memòria */ }
  }

  document.addEventListener('DOMContentLoaded', function () {
    var nav = document.querySelector('[data-ramillete]');
    if (!nav) { try { sessionStorage.removeItem(CLAU); } catch (e) { /* res a esborrar */ } return; }

    var here = location.pathname;
    var from = document.referrer.indexOf(location.origin + '/') === 0
      ? new URL(document.referrer).pathname : '';
    var current = nav.querySelector('.ramillete-barra a[aria-current="page"]');
    var section = current && !nav.hasAttribute('data-retorn-efimera')
      ? current.getAttribute('href') : '';
    var parent = null;

    // Una entrada posada per `pushState` pot tornar amb la pàgina d'un altre lloc: es recarrega.
    function check() { if (location.pathname !== here) location.reload(); }
    window.addEventListener('pageshow', check);
    window.addEventListener('popstate', check);

    var all = read();
    var back = all.vull === here ||
      (performance.getEntriesByType('navigation')[0] || {}).type === 'back_forward';
    delete all.vull;

    if (section) {
      var stack = all[section] || [];
      var root = { u: section, t: current.textContent.trim(), y: 0 };
      var screen = { u: here, t: document.title.replace(/ · C\.R\.I\.S\.$/, ''), y: 0 };
      var at = stack.map(function (s) { return s.u; }).indexOf(here);
      if (here === section) stack = [back && stack[0] ? stack[0] : root];
      else if (from && at > -1) stack = stack.slice(0, at + 1);
      else if (from && stack.length && stack[stack.length - 1].u === from) stack.push(screen);
      else stack = [root, screen];  // d'un correu o d'un altre lloc: enrere és l'inici de l'apartat
      all[section] = stack;
      if (stack.length > 1) parent = stack[stack.length - 2];
      var y = stack[stack.length - 1].y;
      if (back && y) window.addEventListener('load', function () { window.scrollTo(0, y); });
    }
    write(all);

    window.addEventListener('pagehide', function () {
      var now = read();
      var top = section && now[section] && now[section][now[section].length - 1];
      if (top && top.u === here) { top.y = Math.round(window.scrollY); write(now); }
    });

    function dirty() {
      var fields = document.querySelectorAll(
        'main form[method="post" i] :is(input:not([type=hidden]), textarea, select)');
      return Array.prototype.some.call(fields, function (f) {
        if (f.type === 'checkbox' || f.type === 'radio') return f.checked !== f.defaultChecked;
        if (f.tagName !== 'SELECT') return f.value !== f.defaultValue;
        var initial = Array.prototype.findIndex.call(f.options, function (o) { return o.defaultSelected; });
        return f.selectedIndex !== Math.max(initial, 0);
      });
    }
    function ask(leave) {
      var t = nav.dataset;
      if (!dirty() || !window.crisPregunta ||
          !window.crisPregunta(t.retornPregunta, t.retornText, t.retornSi, t.retornNo, leave)) leave();
    }
    function goTo(url) {
      var now = read();
      now.vull = url;
      write(now);
      location.assign(url);
    }
    // El botó d'un altre apartat: a on hi eres, si la pantalla encara s'obre.
    function open(link) {
      var target = link.getAttribute('href');
      var stack = read()[target];
      if (link === current || !stack) { location.assign(target); return; }
      var last = stack[stack.length - 1];
      if (last.u === target) { goTo(target); return; }
      link.setAttribute('aria-busy', 'true');
      fetch(last.u, { redirect: 'manual' }).then(function (response) {
        if (!response.ok) {
          var now = read();
          delete now[target];
          write(now);
          location.assign(target);
          return;
        }
        stack.slice(0, -1).forEach(function (s) { history.pushState(null, '', s.u); });
        goTo(last.u);
      }, function () { location.assign(target); });
    }
    function plain(e) { return e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey; }

    Array.prototype.forEach.call(nav.querySelectorAll('.ramillete-barra > li > a'), function (link) {
      link.addEventListener('click', function (e) {
        if (plain(e)) return;
        e.preventDefault();
        if (link.getAttribute('aria-busy') !== 'true') ask(function () { open(link); });
      });
    });

    var main = document.getElementById('contingut');
    var template = nav.querySelector('[data-retorn-plantilla]');
    if (!parent || !main || !template) return;
    var arrow = template.content.firstElementChild.cloneNode(true);
    arrow.href = parent.u;
    arrow.querySelector('[data-retorn-nom]').textContent = parent.t;
    arrow.addEventListener('click', function (e) {
      if (plain(e)) return;
      e.preventDefault();
      ask(function () {
        if (from === parent.u) { history.back(); return; }
        var now = read();
        now.vull = parent.u;
        write(now);
        location.replace(parent.u);
      });
    });
    main.insertBefore(arrow, main.firstChild);
  });
})();
