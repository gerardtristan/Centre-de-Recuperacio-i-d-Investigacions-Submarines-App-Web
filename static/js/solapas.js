/* Solapas (T-DX-07, ENC-155; recurs a design/extern/; design-system §6.11): la barra de pestanyes de
   tota l'administració. Cada pestanya torna a carregar la seva pàgina; no es guarda cap pàgina viva.
   - El menú i els enllaços canvien la pestanya on ets; una fitxa n'obre una de nova o salta a la que
     ja hi ha; «+» obre l'inici.
   - A sessionStorage només hi ha adreces, l'ordre, el punt de la pàgina i les seccions obertes. De
     cada adreça, el camí i els filtres coneguts: el text d'una cerca (un nom, un correu) no es desa,
     i en tornar a la pestanya no hi és. Els noms («Soci 0042 · Nom») els dona el servidor cada cop, amb els permisos del moment (RN-M01-110 i
     P-96), i no es desen enlloc. «Surt» ho buida.
   - Teclat (patró de pestanyes del W3C): fletxes, Inici, Fi i Supr; Alt+fletxa les reordena.
   Són enllaços, no `role="tab"`: cadascun porta a una altra pàgina. */
(function () {
  'use strict';
  var CLAU = 'cris-solapes';
  var MAXIM = 30; // pestanyes (i noms que es demanen)

  function llegeix() {
    try {
      var e = JSON.parse(sessionStorage.getItem(CLAU));
      if (e && Array.isArray(e.tabs)) return e;
    } catch (x) { /* res desat o il·legible */ }
    return { tabs: [], activa: 0, n: 0 };
  }
  function cami(url) { return url.split('?')[0]; }
  function esFitxa(path) { return /\/\d+\/$/.test(path); }

  document.addEventListener('DOMContentLoaded', function () {
    var fora = false; // després de «Surt» no s'hi torna a escriure res
    document.querySelectorAll('.lateral-compte form').forEach(function (f) {
      f.addEventListener('submit', function () {
        fora = true;
        try { sessionStorage.removeItem(CLAU); } catch (e) { /* res */ }
      });
    });
    var tira = document.querySelector('[data-solapes]');
    if (!tira || !tira.dataset.titols) return;

    var main = document.getElementById('contingut');
    var avisos = main.querySelector('.missatges-pagina');
    if (avisos) main.prepend(avisos); // ENC-154: també al DOM a dalt: es llegeix en l'ordre que es veu
    var llista = tira.querySelector('.solapes-llista');
    var mes = tira.querySelector('.solapes-mes');
    var menu = mes.querySelector('ul');
    var boto = mes.querySelector('button');
    var inici = tira.dataset.inici;
    var path = location.pathname;
    var filtres = (tira.dataset.filtres || '').split(' ');
    var ara = neta(location.href); // l'única adreça d'aquesta pàgina que es desa
    var noms = {}; // només en memòria
    var bruta = false;
    var estat = llegeix();

    // El camí i els filtres coneguts, com al servidor (accounts/internal_address.py)
    function neta(url) {
      var u = new URL(url, location.href);
      var p = new URLSearchParams();
      u.searchParams.forEach(function (v, k) {
        if (filtres.indexOf(k) >= 0 && /^[\w.:-]{1,64}$/.test(v)) p.append(k, v);
      });
      var q = p.toString();
      return u.pathname + (q ? '?' + q : '');
    }
    function desa() {
      if (fora) return;
      try { sessionStorage.setItem(CLAU, JSON.stringify(estat)); } catch (e) { /* només la pàgina actual */ }
    }
    function posicio(id) {
      for (var i = 0; i < estat.tabs.length; i++) if (estat.tabs[i].id === id) return i;
      return -1;
    }
    function seccions() { return Array.prototype.slice.call(main.querySelectorAll('details.seccio-plegable')); }
    // Pujar des d'una subpàgina o baixar-hi des de la seva fitxa és la mateixa pestanya
    function mateixaFitxa(url) {
      var altra = cami(url);
      return altra.indexOf(path) === 0 || (esFitxa(altra) && path.indexOf(altra) === 0);
    }

    // Quina pestanya és aquesta pàgina
    var activa = estat.tabs[posicio(estat.activa)];
    var torna = estat.torna;
    var meva;
    if (!estat.nova) {
      if (activa && cami(activa.url) === path) meva = activa;
      else if (esFitxa(path)) {
        meva = estat.tabs.filter(function (t) { return cami(t.url) === path; })[0];
        if (!meva && activa && mateixaFitxa(activa.url)) meva = activa;
      } else meva = activa;
    }
    if (!meva) {
      meva = { id: ++estat.n, url: path, y: 0, obertes: [] };
      estat.tabs.splice(activa ? posicio(activa.id) + 1 : estat.tabs.length, 0, meva);
      if (estat.tabs.length > MAXIM) estat.tabs.splice(estat.tabs[0] === meva ? 1 : 0, 1);
    }
    var mateixa = meva.url === ara;
    if (cami(meva.url) !== path) { meva.y = 0; meva.obertes = []; }
    meva.url = ara;
    estat.activa = meva.id;
    delete estat.nova;
    delete estat.torna;
    desa();

    // Tornar a una pestanya: les seccions obertes i el punt de la pàgina (filtres i pàgina van a l'adreça)
    if (torna === meva.id && mateixa) {
      seccions().forEach(function (d, i) { d.open = meva.obertes.indexOf(d.id || i) >= 0; });
      var baixa = function () { window.scrollTo({ top: meva.y, behavior: 'instant' }); };
      if (document.readyState === 'complete') baixa(); else window.addEventListener('load', baixa);
    }
    window.addEventListener('pagehide', function () {
      if (posicio(meva.id) < 0) return;
      meva.y = window.scrollY;
      meva.obertes = [];
      seccions().forEach(function (d, i) { if (d.open) meva.obertes.push(d.id || i); });
      desa();
    });

    function nom(s) {
      if (cami(s.url) === inici) return tira.dataset.nova;
      return noms[s.url] || (s === meva ? document.title.split(' · ')[0] : '…');
    }

    function tanca(s) {
      var i = posicio(s.id);
      if (i < 0) return;
      if (s === meva && bruta) {
        var d = tira.dataset;
        // ENC-169: la finestra comuna amb els verbs; sense, la pregunta del navegador
        if (window.crisPregunta && window.crisPregunta(d.avisTitol, d.avisCanvis, d.avisSi, d.avisNo, function () { bruta = false; tanca(s); })) return;
        if (!window.confirm(d.avisCanvis)) return;
        bruta = false;
      }
      estat.tabs.splice(i, 1);
      if (s !== meva) {
        desa();
        pinta();
        var veina = llista.querySelectorAll('a')[Math.min(i, estat.tabs.length - 1)];
        if (veina && veina.offsetParent) veina.focus(); else boto.focus();
        return;
      }
      var seguent = estat.tabs[i] || estat.tabs[i - 1];
      if (seguent) estat.torna = estat.activa = seguent.id;
      desa();
      location.href = seguent ? seguent.url : inici;
    }

    function mou(s, pas) {
      var i = posicio(s.id);
      var j = i + pas;
      if (i < 0 || j < 0 || j >= estat.tabs.length) return;
      estat.tabs.splice(j, 0, estat.tabs.splice(i, 1)[0]);
      desa();
      pinta();
    }

    function enllac(s, prefix) {
      var a = document.createElement('a');
      a.href = s.url;
      a.draggable = false; // l'arrossegament natiu de l'enllaç es menjaria el de la pestanya
      a.title = nom(s);
      var text = document.createElement('span');
      text.id = prefix + s.id;
      text.textContent = a.title;
      a.append(text);
      if (s === meva) a.setAttribute('aria-current', 'page');
      a.addEventListener('click', function (e) {
        if (e.button || e.ctrlKey || e.metaKey || e.shiftKey) return;
        estat.torna = estat.activa = s.id;
        desa();
      });
      return a;
    }
    // El nom és sempre el mateix; quina pestanya és, a la descripció (un títol al nom es confonia
    // amb els camps de la pantalla)
    function creu(s, prefix) {
      var x = document.createElement('button');
      x.type = 'button';
      x.className = 'solapa-tanca';
      x.setAttribute('aria-label', tira.dataset.tanca);
      x.setAttribute('aria-describedby', prefix + s.id);
      x.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="m7 7 10 10M17 7 7 17"/></svg>';
      x.addEventListener('click', function () { tanca(s); });
      return x;
    }

    function tecles(s, a) {
      a.addEventListener('keydown', function (e) {
        var tots = Array.prototype.slice.call(llista.querySelectorAll('a'));
        var i = tots.indexOf(a);
        var on = { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: tots.length - 1 }[e.key];
        if (e.altKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
          e.preventDefault();
          mou(s, e.key === 'ArrowLeft' ? -1 : 1);
          var ara = llista.querySelector('.solapa[data-id="' + s.id + '"] a');
          if (ara) ara.focus();
        } else if (on !== undefined && !e.altKey && !e.ctrlKey && !e.metaKey) {
          e.preventDefault();
          tots[(on + tots.length) % tots.length].focus();
        } else if (e.key === 'Delete') {
          e.preventDefault();
          tanca(s);
        } else if (e.key === ' ') {
          e.preventDefault();
          a.click();
        }
      });
      // Una sola parada de tabulador: la pestanya on ets, o la que s'ha triat amb les fletxes
      a.addEventListener('focus', function () {
        llista.querySelectorAll('a').forEach(function (b) { b.tabIndex = b === a ? 0 : -1; });
      });
    }

    function pestanya(s) {
      var li = document.createElement('li');
      li.className = 'solapa' + (s === meva ? ' es-activa' + (bruta ? ' es-bruta' : '') : '');
      li.dataset.id = s.id;
      var punt = document.createElement('span');
      punt.className = 'solapa-punt';
      punt.setAttribute('aria-hidden', 'true');
      var a = enllac(s, 'solapa-nom-');
      a.tabIndex = s === meva ? 0 : -1;
      tecles(s, a);
      var x = creu(s, 'solapa-nom-');
      x.tabIndex = s === meva ? 0 : -1;
      li.append(punt, a, x);
      arrossega(li, s);
      return li;
    }

    /* Arrossegar (amb ratolí): en passar per sobre del centre d'una veïna, s'intercanvien. */
    function arrossega(li, s) {
      li.addEventListener('pointerdown', function (e) {
        if (e.button !== 0 || e.pointerType === 'touch' || e.target.closest('.solapa-tanca')) return;
        var x0 = e.clientX, mogut = false, actual = li;
        function moviment(ev) {
          if (!mogut && Math.abs(ev.clientX - x0) < 6) return;
          mogut = true;
          actual.classList.add('es-arrossega');
          var germanes = Array.prototype.slice.call(llista.children);
          var i = germanes.indexOf(actual);
          var dreta = germanes[i + 1], esquerra = germanes[i - 1];
          var pas = 0;
          if (dreta && ev.clientX > dreta.getBoundingClientRect().left + dreta.offsetWidth / 2) pas = 1;
          else if (esquerra && ev.clientX < esquerra.getBoundingClientRect().left + esquerra.offsetWidth / 2) pas = -1;
          if (!pas) return;
          mou(s, pas); // torna a pintar: es continua amb l'element nou
          actual = llista.querySelector('.solapa[data-id="' + s.id + '"]') || actual;
          actual.classList.add('es-arrossega');
        }
        function fi() {
          document.removeEventListener('pointermove', moviment);
          document.removeEventListener('pointerup', fi);
          actual.classList.remove('es-arrossega');
          // Després d'arrossegar, el clic de deixar anar no obre la pestanya.
          if (mogut) actual.addEventListener('click', function para(ev) { ev.preventDefault(); ev.stopPropagation(); actual.removeEventListener('click', para, true); }, true);
        }
        document.addEventListener('pointermove', moviment);
        document.addEventListener('pointerup', fi);
      });
    }

    // Un nom que no hi cap s'esvaeix i, en passar-hi el cursor o el focus, corre (solapas.css)
    function mesura() {
      llista.querySelectorAll('a').forEach(function (a) {
        var sobra = a.scrollWidth - a.clientWidth;
        a.classList.toggle('es-llarg', sobra > 0);
        if (sobra > 0) a.style.setProperty('--corre', -sobra + 'px');
      });
    }

    function pinta() {
      llista.textContent = '';
      menu.textContent = '';
      estat.tabs.forEach(function (s) {
        llista.append(pestanya(s));
        var li = document.createElement('li'); // al mòbil, la llista surt del botó amb el nombre
        li.append(enllac(s, 'solapa-menu-nom-'), creu(s, 'solapa-menu-nom-'));
        menu.append(li);
      });
      mes.querySelector('.solapes-mes-n').textContent = estat.tabs.length;
      boto.setAttribute('aria-label', tira.dataset.mes.replace('%s', estat.tabs.length));
      tira.hidden = false;
      mesura();
      var aquesta = llista.querySelector('.es-activa');
      if (aquesta) llista.scrollLeft = aquesta.offsetLeft - (llista.clientWidth - aquesta.offsetWidth) / 2;
    }

    boto.addEventListener('click', function () {
      var obre = menu.hidden;
      menu.hidden = !obre;
      boto.setAttribute('aria-expanded', obre ? 'true' : 'false');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape' || menu.hidden) return;
      boto.click();
      boto.focus();
    });
    tira.querySelector('.solapes-nova').addEventListener('click', function (e) {
      if (e.button || e.ctrlKey || e.metaKey || e.shiftKey) return;
      estat.nova = true;
      desa();
    });

    // Canvis sense desar en un formulari que desa: punt a la pestanya i avís en marxar
    main.addEventListener('input', function (e) {
      var f = e.target.closest('form');
      // El que es busca o es filtra no es desa: no hi ha res a perdre
      if (e.target.type === 'search' || (f && f.id === 'llistat-form')) return;
      if (!f || bruta || (f.method !== 'post' && !f.hasAttribute('hx-post'))) return;
      bruta = true;
      var li = llista.querySelector('.solapa.es-activa');
      if (li) li.classList.add('es-bruta');
    });
    // Només enviar el formulari el dona per desat: un POST que el redibuixa no desa res
    main.addEventListener('submit', function () { bruta = false; });
    window.addEventListener('beforeunload', function (e) {
      if (!bruta) return;
      e.preventDefault();
      e.returnValue = '';
    });

    pinta();
    if (document.fonts) document.fonts.ready.then(mesura); // amb la lletra bona, les amplades canvien

    // Els noms, amb els permisos d'ara. Una pantalla que ja no es pot obrir perd la pestanya.
    var demanades = estat.tabs.filter(function (s) { return cami(s.url) !== inici; }).map(function (s) { return s.url; });
    if (!demanades.length) return;
    var dades = new URLSearchParams();
    demanades.forEach(function (u) { dades.append('url', u); });
    fetch(tira.dataset.titols, {
      method: 'POST', body: dades, credentials: 'same-origin', redirect: 'manual',
      headers: {
        'Accept': 'application/json', 'X-Requested-With': 'fetch',
        'X-CSRFToken': tira.querySelector('input[name=csrfmiddlewaretoken]').value
      }
    }).then(function (r) { return r.ok && /json/.test(r.headers.get('content-type')) ? r.json() : null; }).then(function (resposta) {
      if (!resposta) return; // sense sessió o amb un error no es toca res
      resposta.tabs.forEach(function (t) { noms[t.url] = t.title; });
      estat.tabs = estat.tabs.filter(function (s) {
        return s === meva || demanades.indexOf(s.url) < 0 || noms[s.url] !== undefined;
      });
      desa();
      var focus = tira.contains(document.activeElement) && document.activeElement.getAttribute('href');
      pinta();
      var mateix = focus && llista.querySelector('a[href="' + CSS.escape(focus) + '"]');
      if (mateix) mateix.focus();
    }).catch(function () { /* sense xarxa: les pestanyes es queden sense nom */ });
  });
})();
