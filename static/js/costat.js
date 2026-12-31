/* ENC-175 (Genio; design-system §6.63): dues pantalles de l'administració de costat. La segona és
   un marc de la mateixa administració (`name="cris-costat"`: s'hi veu sense menú ni pestanyes).
   Aquí només hi ha el panell, la ratlla del mig, F6 i el gest d'encongir-se fins a la pestanya; quina
   pestanya hi va i què es recorda ho sap solapas.js. */
(function () {
  'use strict';
  if (window.crisCostat) return; // la comparació el torna a carregar
  var MINIM = 30, MAXIM = 70, PAS = 5;

  function ms() { return parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--m-gir')) || 0; }

  // El gest de Genio. `surt`: de la pestanya cap al lloc; si no, del lloc fins a la pestanya.
  function vola(panell, pestanya, surt) {
    if (!ms() || !pestanya || !panell.animate) return Promise.resolve();
    var a = panell.getBoundingClientRect(), b = pestanya.getBoundingClientRect();
    if (!a.width || !a.height) return Promise.resolve();
    var lluny = {
      transform: 'translate(' + (b.left - a.left) + 'px,' + (b.top - a.top) + 'px) scale(' + b.width / a.width + ',' + b.height / a.height + ')',
      opacity: 0.3
    };
    var aqui = { transform: 'none', opacity: 1 };
    panell.style.transformOrigin = '0 0';
    return panell.animate(surt ? [lluny, aqui] : [aqui, lluny], { duration: ms(), easing: 'cubic-bezier(.77, 0, .175, 1)' })
      .finished.catch(function () { /* s'ha tancat abans d'acabar */ });
  }

  // La mostra de la comparació (`data-genio-mostra`): el mateix gest, sense cap pantalla.
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-genio-mostra] button');
    if (!b) return;
    var mostra = b.closest('[data-genio-mostra]'), panell = mostra.querySelector('[data-genio-panell]');
    var pestanya = mostra.querySelector('[data-genio-pestanya]');
    if (panell.hidden) { panell.hidden = false; vola(panell, pestanya, true); }
    else vola(panell, pestanya, false).then(function () { panell.hidden = true; });
  });

  function element(tag, classe, text) {
    var e = document.createElement(tag);
    e.className = classe;
    if (text) e.textContent = text;
    return e;
  }
  function boto(nom, icona, fes) {
    var b = element('button', 'solapes-boto');
    b.type = 'button';
    b.setAttribute('aria-label', nom);
    b.title = nom;
    b.append(icona);
    b.addEventListener('click', fes);
    return b;
  }

  /* `columna`: la del menú cap a la dreta; `main`: la primera meitat; `t`: els textos; `crides`:
     { carregat(url), bloquejat(url), tanca(), minimitza(), ample(percentatge), icona(nom) }. */
  window.crisCostat = function (columna, main, t, crides) {
    var p = null; // { aside, ratlla, marc, brut, darrer, url }

    function posaAmple(pct) {
      pct = Math.round(Math.min(MAXIM, Math.max(MINIM, pct)));
      columna.style.setProperty('--meitat', pct + '%');
      if (p) p.ratlla.setAttribute('aria-valuenow', pct);
      return pct;
    }

    function canviaMeitat(e) {
      if (e.key !== 'F6' || !p || !p.aside.getClientRects().length) return;
      e.preventDefault();
      if (document.activeElement === p.marc) { window.focus(); main.focus(); } else p.marc.focus();
    }

    // El nom del marc i del panell, per al lector de pantalla.
    function anomena(nom) {
      if (!p || !nom) return;
      p.marc.title = nom;
      p.aside.setAttribute('aria-label', t.alCostat + ': ' + nom);
    }

    // El marc s'ha carregat: o és una pantalla nostra, o el navegador l'ha bloquejada.
    function carregat() {
      var doc = null;
      try { doc = p.marc.contentDocument; } catch (x) { /* d'un altre origen: bloquejada */ }
      if (!doc) { crides.bloquejat(p.darrer || p.url); return; }
      if (doc.location.href === 'about:blank') return;
      p.brut = false;
      p.darrer = null;
      p.url = doc.location.href;
      var titol = doc.title.split(' · ')[0];
      anomena(titol);
      crides.carregat(p.url, titol);
      var avui = p;
      // Només la pantalla, com solapas.js: una finestra de dins (`dialeg.js`) té el seu propi avís.
      var cos = doc.getElementById('contingut') || doc;
      cos.addEventListener('input', function (e) {
        var f = e.target.closest('form');
        if (e.target.type === 'search' || !f || f.id === 'llistat-form') return;
        if (f.method === 'post' || f.hasAttribute('hx-post')) avui.brut = true;
      });
      cos.addEventListener('submit', function () { avui.brut = false; });
      // Un enllaç de dins el marc no passa per l'avís de fora: es pregunta des de dins.
      doc.defaultView.addEventListener('beforeunload', function (e) {
        if (!avui.brut) return;
        e.preventDefault();
        e.returnValue = '';
      });
      // On s'anava, per si la resposta no es pot emmarcar (seguretat, entrar) i s'ha d'obrir
      // sencera: només un enllaç que es queda al marc. En bombolla, per saber si l'han aturat.
      doc.addEventListener('click', function (e) {
        var a = e.target.closest('a[href]');
        if (!a || e.defaultPrevented || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
        if (a.target || a.hasAttribute('download') || a.origin !== doc.location.origin) return;
        avui.darrer = a.href;
      });
      doc.addEventListener('keydown', canviaMeitat);
    }

    function obre(url, nom, amplada) {
      if (p) treu();
      var ratlla = element('div', 'costat-ratlla');
      ratlla.tabIndex = 0;
      ratlla.setAttribute('role', 'separator');
      ratlla.setAttribute('aria-orientation', 'vertical');
      ratlla.setAttribute('aria-label', t.separador);
      ratlla.setAttribute('aria-valuemin', MINIM);
      ratlla.setAttribute('aria-valuemax', MAXIM);
      var aside = element('aside', 'costat');
      var cap = element('header', 'costat-cap');
      var titol = element('p', 'costat-titol', t.alCostat);
      var marc = document.createElement('iframe');
      marc.name = 'cris-costat';
      cap.append(titol, boto(t.minimitza, crides.icona('menys'), crides.minimitza), boto(t.tanca, crides.icona('creu'), crides.tanca));
      aside.append(cap, marc);
      p = { aside: aside, ratlla: ratlla, marc: marc, brut: false, darrer: null, url: url };
      anomena(nom);
      marc.addEventListener('load', carregat);
      marc.src = url;
      columna.append(ratlla, aside);
      columna.classList.add('amb-costat');
      main.tabIndex = -1;
      posaAmple(amplada || 50);

      ratlla.addEventListener('keydown', function (e) {
        var ara = +ratlla.getAttribute('aria-valuenow');
        var nou = { ArrowLeft: ara - PAS, ArrowRight: ara + PAS, Home: MINIM, End: MAXIM }[e.key];
        if (nou === undefined) return;
        e.preventDefault();
        crides.ample(posaAmple(nou));
      });
      ratlla.addEventListener('pointerdown', function (e) {
        if (e.button !== 0) return;
        e.preventDefault();
        ratlla.setPointerCapture(e.pointerId);
        marc.style.pointerEvents = 'none'; // si no, el marc es queda el ratolí
        var caixa = columna.getBoundingClientRect();
        function moviment(ev) { crides.ample(posaAmple((ev.clientX - caixa.left) / caixa.width * 100)); }
        function fi() {
          marc.style.pointerEvents = '';
          ratlla.removeEventListener('pointermove', moviment);
          ratlla.removeEventListener('lostpointercapture', fi);
        }
        ratlla.addEventListener('pointermove', moviment);
        ratlla.addEventListener('lostpointercapture', fi);
      });
    }

    function treu() {
      if (!p) return;
      p.aside.remove();
      p.ratlla.remove();
      p = null;
      columna.classList.remove('amb-costat');
      main.removeAttribute('tabindex');
    }

    function amaga(si) {
      p.aside.hidden = si;
      p.ratlla.hidden = si;
      columna.classList.toggle('amb-costat', !si);
    }

    document.addEventListener('keydown', canviaMeitat);
    return {
      obre: obre,
      treu: treu,
      hiEs: function () { return !!p; },
      amagat: function () { return !!p && p.aside.hidden; },
      brut: function () { return !!p && p.brut; },
      desat: function () { if (p) p.brut = false; }, // s'ha dit que sí, es perden
      focus: function () { if (p) p.marc.focus(); },
      anomena: anomena,
      travessa: function (si) { if (p) p.marc.style.pointerEvents = si ? 'none' : ''; },
      surtDe: function (pestanya) { if (p) { amaga(false); vola(p.aside, pestanya, true); } },
      encongeix: function (pestanya) {
        if (!p) return Promise.resolve();
        var aquest = p;
        return vola(p.aside, pestanya, false).then(function () { if (p === aquest) amaga(true); });
      }
    };
  };
})();
