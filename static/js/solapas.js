/* Solapas (T-DX-07, ENC-155, ENC-156; recurs a design/extern/; design-system §6.11): la barra de
   pestanyes de tota l'administració. Cada pestanya torna a carregar la seva pàgina; no es guarda cap
   pàgina viva.
   - El menú i els enllaços canvien la pestanya on ets; una fitxa n'obre una de nova o salta a la que
     ja hi ha; «+» obre l'inici. Una pestanya fixada no se'n va del seu lloc.
   - A sessionStorage només hi ha adreces, l'ordre, el punt de la pàgina i les seccions obertes. De
     cada adreça, el camí i els filtres coneguts: el text d'una cerca (un nom, un correu) no es desa,
     i en tornar a la pestanya no hi és. Els noms («Soci 0042 · Nom») i les fixades els dona el
     servidor cada cop, amb els permisos del moment (RN-M01-110 i P-96), i els noms no es desen
     enlloc. «Surt» ho buida.
   - Teclat: fletxes, Inici, Fi i Supr (patró del W3C); Maj+fletxa les reordena. Cap drecera del
     navegador (Ctrl+T, Ctrl+W, Ctrl+Tab, Alt+fletxa).
   Són enllaços, no `role="tab"`: cadascun porta a una altra pàgina. */
(function () {
  'use strict';
  if (window.name === 'cris-costat') return; // ENC-175: dins el marc, l'estat és del de fora
  var CLAU = 'cris-solapes';
  var MAXIM = 30; // pestanyes (i noms que es demanen)
  var PASSOS = 20; // adreces que recorda cada pestanya per a enrere i endavant
  var TANCADES = 10; // les que es poden tornar a obrir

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
    var d = tira.dataset;
    var llista = tira.querySelector('.solapes-llista');
    var mes = tira.querySelector('.solapes-mes');
    var menu = mes.querySelector('.solapes-menu');
    var menuLlista = menu.querySelector('ul');
    var boto = mes.querySelector('button');
    var avis = tira.querySelector('.solapes-avis');
    var inici = d.inici;
    var path = location.pathname;
    var filtres = (d.filtres || '').split(' ');
    var ara = neta(location.href); // l'única adreça d'aquesta pàgina que es desa
    var noms = {}; // només en memòria
    var bruta = false;
    var ocupat = false;
    var estat = llegeix();
    var meva;

    /* ENC-175: dues pantalles de costat. Del costat es recorda quina pestanya és, si és encongida i
       l'amplada (a la mateixa clau, només adreces). El servidor diu quines hi poden anar. */
    var ample = matchMedia('(min-width: 1280px)');
    var costats = {};
    var vistos = {}; // el títol de la pantalla del costat, si el servidor no en dona
    var textos = tira.querySelector('.solapes-costat-text').dataset;
    var costat = window.crisCostat && window.crisCostat(main.parentNode, main, textos, {
      icona: function (nom) { return tira.querySelector('.solapes-icona-' + nom).content.firstElementChild.cloneNode(true); },
      carregat: function (url, titol) {
        var s = estat.tabs[posicio(estat.costat)];
        if (!s) return;
        var on = neta(url);
        vistos[on] = titol;
        if (s.url !== on) { s.url = on; desa(); demana(); }
        if (!noms[on]) repinta();
      },
      // No es pot emmarcar (cal tornar a entrar, o és de seguretat): s'obre sencera.
      bloquejat: function (url) { treuCostat(); location.href = url; },
      tanca: function () {
        segurCostat(function () {
          var id = estat.costat;
          treuCostat();
          pinta();
          var a = llista.querySelector('.solapa[data-id="' + id + '"] a');
          (a && a.offsetParent ? a : boto).focus();
        });
      },
      minimitza: function () {
        estat.min = true;
        desa();
        costat.encongeix(pestanyaDe(estat.costat)).then(function () {
          var a = llista.querySelector('.solapa[data-id="' + estat.costat + '"] a');
          if (a) a.focus();
        });
      },
      ample: function (pct) { estat.ample = pct; desa(); }
    });
    function pestanyaDe(id) { return llista.querySelector('.solapa[data-id="' + id + '"]'); }
    function obreCostat(s) {
      // La barra queda enganxada a dalt: la segona pantalla comença just a sota.
      main.parentNode.style.setProperty('--costat-dalt', tira.offsetHeight + 'px');
      costat.obre(s.url, nom(s), estat.ample);
    }
    function treuCostat() {
      if (costat) costat.treu();
      delete estat.costat;
      delete estat.min;
      desa();
    }
    // Pregunta pel que hi ha escrit al costat, sense donar-ho encara per perdut.
    function preguntaCostat(fes) {
      if (!costat || !costat.brut()) { fes(); return; }
      if (window.crisPregunta && window.crisPregunta(d.avisTitol, textos.canvis, textos.continua, d.avisNo, fes)) return;
      if (window.confirm(textos.canvis)) fes();
    }
    function segurCostat(fes) {
      preguntaCostat(function () { if (costat) costat.desat(); fes(); });
    }
    function posaCostat(s) {
      if (!costat || !ample.matches || s === meva || !costats[s.url]) return;
      segurCostat(function () {
        estat.costat = s.id;
        delete estat.min;
        desa();
        pinta();
        obreCostat(s);
        costat.surtDe(pestanyaDe(s.id));
        costat.focus();
      });
    }
    function mostraCostat(s) {
      if (!costat) return;
      if (!costat.hiEs()) obreCostat(s);
      else if (!costat.amagat()) { costat.focus(); return; }
      delete estat.min;
      desa();
      costat.surtDe(pestanyaDe(s.id));
      costat.focus();
    }
    function alCostat(s) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'solapa-costat';
      b.tabIndex = -1;
      b.setAttribute('aria-label', textos.posa);
      b.title = textos.posa;
      b.setAttribute('aria-describedby', 'solapa-nom-' + s.id);
      b.append(tira.querySelector('.solapes-icona-costat').content.firstElementChild.cloneNode(true));
      b.addEventListener('click', function () { posaCostat(s); });
      return b;
    }
    // La guia mentre s'arrossega: la meitat dreta, sota la barra.
    function guiaCostat(ev, s, guia) {
      var caixa = main.parentNode.getBoundingClientRect(), barra = tira.getBoundingClientRect();
      var hiVa = costat && ample.matches && s !== meva && s.id !== estat.costat && costats[s.url] &&
        ev.clientY > barra.bottom + 16 && ev.clientX > caixa.left + caixa.width / 2;
      if (!hiVa) { if (guia) guia.remove(); return null; }
      if (guia) return guia;
      var nova = document.createElement('div');
      nova.className = 'costat-guia';
      nova.textContent = textos.posa;
      nova.style.left = caixa.left + caixa.width / 2 + 'px';
      nova.style.width = caixa.width / 2 - 8 + 'px';
      nova.style.top = barra.bottom + 8 + 'px';
      nova.style.bottom = '8px';
      document.body.append(nova);
      return nova;
    }
    ample.addEventListener('change', function () {
      if (!estat.costat) return;
      if (!ample.matches) { if (costat && costat.hiEs()) avisa(textos.estret); return; }
      avisa('');
      var s = estat.tabs[posicio(estat.costat)];
      if (s && !estat.min && costat && !costat.hiEs()) obreCostat(s);
    });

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
    function primera(prova) { return estat.tabs.filter(prova)[0]; }
    function fixades() { return estat.tabs.filter(function (t) { return t.fix; }); }
    function nova(url) { return { id: ++estat.n, url: url, y: 0, obertes: [] }; }
    function seccions() { return Array.prototype.slice.call(main.querySelectorAll('details.seccio-plegable')); }
    // Pujar des d'una subpàgina o baixar-hi des de la seva fitxa és la mateixa pestanya
    function mateixaFitxa(url) {
      var altra = cami(url);
      return altra.indexOf(path) === 0 || (esFitxa(altra) && path.indexOf(altra) === 0);
    }
    // Una fixada no se'n va del seu lloc: una altra pantalla obre (o troba) una pestanya a part
    function hiPotAnar(t) {
      if (!t.fix) return true;
      var lloc = cami(t.fix);
      return lloc === path || (esFitxa(lloc) && path.indexOf(lloc) === 0);
    }

    // El recorregut de cada pestanya, per a enrere i endavant
    function apunta(t) {
      var h = t.h || (t.h = []), p = t.p || 0;
      if (h[p] !== ara) {
        if (h[p - 1] === ara) p--;
        else if (h[p + 1] === ara) p++;
        else {
          h.splice(p + 1);
          h.push(ara);
          if (h.length > PASSOS) h.shift();
          p = h.length - 1;
        }
      }
      t.p = p;
    }

    /* Quina pestanya és aquesta pàgina. `tornada`: s'hi ha arribat amb enrere o endavant del
       navegador. Diu si s'hi torna des de la barra, i per tant cal recuperar on eres. */
    function situa(tornada) {
      // Cap on s'anava des de la barra. Si no s'arriba a marxar (canvis sense desar), no canvia res.
      var desti = estat.desti && neta(estat.desti.url) === ara ? estat.desti : null;
      delete estat.desti;
      var triada = desti && !desti.nova && posicio(desti.id) >= 0;
      var desada = tornada && history.state && history.state.crisTab;
      if (triada) estat.activa = desti.id;
      else if (desada && posicio(desada) >= 0) estat.activa = desada;

      var activa = estat.tabs[posicio(estat.activa)];
      meva = undefined;
      if (triada) meva = activa;
      else if (!(desti && desti.nova)) {
        if (activa && cami(activa.url) === path) meva = activa;
        else if (esFitxa(path)) {
          meva = primera(function (t) { return cami(t.url) === path; });
          if (!meva && activa && mateixaFitxa(activa.url) && hiPotAnar(activa)) meva = activa;
        } else if (activa) {
          meva = hiPotAnar(activa) ? activa : primera(function (t) { return !t.fix && cami(t.url) === path; });
        }
      }
      if (!meva) {
        meva = nova(ara);
        var on = activa ? Math.max(posicio(activa.id) + 1, fixades().length) : estat.tabs.length;
        estat.tabs.splice(on, 0, meva);
        if (estat.tabs.length > MAXIM) {
          var sobrera = primera(function (t) { return !t.fix && t !== meva && t.id !== estat.costat; });
          if (sobrera) estat.tabs.splice(posicio(sobrera.id), 1);
        }
      }
      var mateixa = meva.url === ara;
      if (cami(meva.url) !== path) { meva.y = 0; meva.obertes = []; }
      meva.url = ara;
      apunta(meva);
      estat.activa = meva.id;
      if (estat.costat === meva.id) delete estat.costat;
      history.replaceState(Object.assign({}, history.state, { crisTab: meva.id }), '');
      desa();
      return triada && mateixa;
    }

    function nom(s) {
      var url = s.fix || s.url;
      if (cami(url) === inici) return d.nova;
      return noms[url] || vistos[url] || (s === meva ? document.title.split(' · ')[0] : '…');
    }
    function avisa(text) { avis.textContent = text; }

    function ves(t, url) {
      estat.desti = { id: t.id, url: url };
      desa();
      location.href = url;
    }
    // Amb canvis sense desar es pregunta amb la finestra comuna (ENC-169), o amb la del navegador
    function segur(titol, text, si, fes) {
      if (window.crisPregunta && window.crisPregunta(titol, text, si, d.avisNo, function () { bruta = false; fes(); })) return;
      if (!window.confirm(text)) return;
      bruta = false;
      fes();
    }
    function recorda(s) {
      var t = estat.tancades || (estat.tancades = []);
      t.push({ url: s.url, h: s.h, p: s.p });
      if (t.length > TANCADES) t.shift();
    }

    function tanca(s, ambCostat) { // ambCostat: ja s'ha dit que sí al que hi ha escrit al costat
      var i = posicio(s.id);
      if (i < 0 || s.fix) return;
      if (s.id === estat.costat) { // la del costat: primer se'n va el panell
        segurCostat(function () { treuCostat(); tanca(s); });
        return;
      }
      // Tancar la d'ara navega: el costat es pregunta abans de treure-la de la barra.
      if (s === meva && !ambCostat && costat && costat.brut()) { preguntaCostat(function () { tanca(s, true); }); return; }
      if (s === meva && bruta) { segur(d.avisTitol, d.avisCanvis, d.avisSi, function () { tanca(s, ambCostat); }); return; }
      if (ambCostat) costat.desat();
      estat.tabs.splice(i, 1);
      recorda(s);
      if (s !== meva) {
        desa();
        pinta();
        var veina = llista.querySelectorAll('a')[Math.min(i, estat.tabs.length - 1)];
        if (veina && veina.offsetParent) veina.focus(); else boto.focus();
        return;
      }
      // Amb dues pantalles, en tancar la d'ara l'altra ho torna a ocupar tot.
      var seguent = (costat && costat.hiEs() && estat.tabs[posicio(estat.costat)]) || estat.tabs[i] || estat.tabs[i - 1];
      if (seguent) ves(seguent, seguent.url); else { desa(); location.href = inici; }
    }

    // Totes menys les fixades. La d'ara es recorda l'última: és la primera que es torna a obrir.
    function totes(ambCostat) {
      var al = estat.tabs[posicio(estat.costat)];
      var solta = al && !al.fix; // la del costat també es tanca
      if (!ambCostat && (solta || !meva.fix) && costat && costat.brut()) { preguntaCostat(function () { totes(true); }); return; }
      if (bruta && !meva.fix) { segur(d.avisTotes, d.avisTotesCanvis, d.avisTotesSi, function () { totes(ambCostat); }); return; }
      if (ambCostat) costat.desat();
      if (solta) treuCostat();
      estat.tabs.filter(function (t) { return !t.fix; })
        .sort(function (a, b) { return (a === meva) - (b === meva); })
        .forEach(recorda);
      estat.tabs = fixades();
      if (meva.fix) { desa(); pinta(); return; }
      if (estat.tabs.length) ves(estat.tabs[0], estat.tabs[0].url); else { desa(); location.href = inici; }
    }

    function reobre() {
      var t = (estat.tancades || []).pop();
      if (!t) return;
      var s = nova(t.url);
      s.h = t.h;
      s.p = t.p;
      estat.tabs.push(s);
      desa();
      pinta(); // si no s'arriba a marxar, ja es veu oberta
      ves(s, s.url);
    }

    function passa(pas) {
      var url = (meva.h || [])[meva.p + pas];
      if (url) ves(meva, url);
    }

    function envia(adreca, camps) {
      return fetch(adreca, {
        method: 'POST', body: camps, credentials: 'same-origin', redirect: 'manual',
        headers: {
          'Accept': 'application/json', 'X-Requested-With': 'fetch',
          'X-CSRFToken': tira.querySelector('input[name=csrfmiddlewaretoken]').value
        }
      }).then(function (r) { return /json/.test(r.headers.get('content-type')) ? r.json() : null; });
    }

    // Les fixades són les del servidor, al davant i en el seu ordre
    function sincronitza(llistaServidor) {
      var urls = llistaServidor.map(function (f) { noms[f.url] = f.title; costats[f.url] = f.side; return f.url; });
      estat.tabs.forEach(function (t) { if (t.fix && urls.indexOf(t.fix) < 0) delete t.fix; });
      var davant = urls.map(function (u) {
        var t = primera(function (s) { return s.fix === u; }) ||
          primera(function (s) { return !s.fix && s.url === neta(u); }) || nova(neta(u));
        t.fix = u;
        return t;
      });
      estat.tabs = davant.concat(estat.tabs.filter(function (t) { return !t.fix; }));
    }

    var canvisFixades = 0; // una llista demanada abans d'un canvi és vella i no el desfà
    function desaFixades(adreca, camps, fet) {
      avisa('');
      canvisFixades += 1;
      ocupat = true;
      tira.setAttribute('aria-busy', 'true');
      envia(adreca, camps).then(function (r) {
        if (!r || !r.pinned) { avisa((r && r.error) || d.error); return; }
        if (fet) fet(r.pinned);
        sincronitza(r.pinned);
        desa();
        repinta();
      }).catch(function () { avisa(d.error); }).then(function () {
        ocupat = false;
        tira.removeAttribute('aria-busy');
      });
    }

    function fixa() {
      var s = meva, posa = !s.fix;
      if (ocupat || cami(s.url) === inici) return;
      desaFixades(d.fixa, new URLSearchParams({ url: s.fix || s.url, pinned: posa ? '1' : '0' }), function (noves) {
        if (!posa) { delete s.fix; return; }
        var ja = fixades().map(function (t) { return t.fix; });
        var meu = noves.filter(function (f) { return ja.indexOf(f.url) < 0; })[0];
        if (meu) s.fix = meu.url; // l'adreça que ha desat el servidor, potser més curta
      });
    }

    function desaOrdre() {
      var camps = new URLSearchParams();
      fixades().forEach(function (t) { camps.append('url', t.fix); });
      desaFixades(d.ordre, camps);
    }

    // Les fixades només es mouen entre elles, i les altres també
    function mou(s, pas) {
      var i = posicio(s.id);
      var j = i + pas;
      if (i < 0 || j < 0 || j >= estat.tabs.length || !estat.tabs[j].fix !== !s.fix) return false;
      estat.tabs.splice(j, 0, estat.tabs.splice(i, 1)[0]);
      desa();
      pinta();
      return true;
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
      if (s.fix) a.setAttribute('aria-description', d.fixada);
      a.addEventListener('click', function (e) {
        if (e.button || e.ctrlKey || e.metaKey || e.shiftKey) return;
        if (costat && s.id === estat.costat && ample.matches) { // ja és al costat: hi va el focus
          e.preventDefault();
          mostraCostat(s);
          return;
        }
        estat.desti = { id: s.id, url: s.url };
        desa();
      });
      return a;
    }
    function agulla() { return tira.querySelector('.solapes-agulla').content.firstElementChild.cloneNode(true); }
    // El nom és sempre el mateix; quina pestanya és, a la descripció (un títol al nom es confonia
    // amb els camps de la pantalla)
    function creu(s, prefix) {
      var x = document.createElement('button');
      x.type = 'button';
      x.className = 'solapa-tanca';
      x.setAttribute('aria-label', d.tanca);
      x.setAttribute('aria-describedby', prefix + s.id);
      x.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="m7 7 10 10M17 7 7 17"/></svg>';
      x.addEventListener('click', function () { tanca(s); });
      return x;
    }

    function tecles(s, a) {
      a.addEventListener('keydown', function (e) {
        if (e.altKey || e.ctrlKey || e.metaKey) return; // són del navegador
        var tots = Array.prototype.slice.call(llista.querySelectorAll('a'));
        var i = tots.indexOf(a);
        var on = { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: tots.length - 1 }[e.key];
        if (e.shiftKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
          e.preventDefault();
          if (!mou(s, e.key === 'ArrowLeft' ? -1 : 1)) return;
          var moguda = llista.querySelector('.solapa[data-id="' + s.id + '"] a');
          if (moguda) moguda.focus();
          if (s.fix) desaOrdre();
        } else if (on !== undefined) {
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
        llista.querySelectorAll('button').forEach(function (b) { b.tabIndex = b.parentNode === a.parentNode ? 0 : -1; });
      });
    }

    function pestanya(s) {
      var li = document.createElement('li');
      li.className = 'solapa' + (s.fix ? ' es-fixada' : '') + (s === meva ? ' es-activa' + (bruta ? ' es-bruta' : '') : '') + (s.id === estat.costat ? ' es-costat' : '');
      li.dataset.id = s.id;
      var punt = document.createElement('span');
      punt.className = 'solapa-punt';
      punt.setAttribute('aria-hidden', 'true');
      var a = enllac(s, 'solapa-nom-');
      a.tabIndex = s === meva ? 0 : -1;
      tecles(s, a);
      if (s.fix) li.append(agulla());
      li.append(punt, a);
      if (s !== meva && s.id !== estat.costat && costats[s.url]) li.append(alCostat(s));
      if (!s.fix) {
        var x = creu(s, 'solapa-nom-');
        x.tabIndex = s === meva ? 0 : -1;
        li.append(x);
      }
      arrossega(li, s);
      return li;
    }

    /* Arrossegar (amb ratolí): en passar per sobre del centre d'una veïna, s'intercanvien. */
    function arrossega(li, s) {
      li.addEventListener('pointerdown', function (e) {
        if (e.button !== 0 || e.pointerType === 'touch' || e.target.closest('.solapa-tanca')) return;
        var x0 = e.clientX, y0 = e.clientY, mogut = false, canviat = false, actual = li, guia = null;
        function moviment(ev) {
          if (!mogut && Math.abs(ev.clientX - x0) < 6 && Math.abs(ev.clientY - y0) < 6) return;
          mogut = true;
          if (costat) costat.travessa(true);
          actual.classList.add('es-arrossega');
          guia = guiaCostat(ev, s, guia);
          if (guia) return;
          var germanes = Array.prototype.slice.call(llista.children);
          var i = germanes.indexOf(actual);
          var dreta = germanes[i + 1], esquerra = germanes[i - 1];
          var pas = 0;
          if (dreta && ev.clientX > dreta.getBoundingClientRect().left + dreta.offsetWidth / 2) pas = 1;
          else if (esquerra && ev.clientX < esquerra.getBoundingClientRect().left + esquerra.offsetWidth / 2) pas = -1;
          if (!pas || !mou(s, pas)) return;
          canviat = true; // mou torna a pintar: es continua amb l'element nou
          actual = llista.querySelector('.solapa[data-id="' + s.id + '"]') || actual;
          actual.classList.add('es-arrossega');
        }
        function fi() {
          document.removeEventListener('pointermove', moviment);
          document.removeEventListener('pointerup', fi);
          if (costat) costat.travessa(false);
          actual.classList.remove('es-arrossega');
          if (guia) { guia.remove(); posaCostat(s); }
          if (canviat && s.fix) desaOrdre();
          // Després d'arrossegar, el clic de deixar anar no obre la pestanya.
          if (mogut) actual.addEventListener('click', function para(ev) { ev.preventDefault(); ev.stopPropagation(); actual.removeEventListener('click', para, true); }, true);
        }
        document.addEventListener('pointermove', moviment);
        document.addEventListener('pointerup', fi);
      });
    }

    // Un nom que no hi cap s'esvaeix i, en passar-hi el cursor o el focus, corre (solapas.css).
    // La pestanya oberta, en canvi, creix el que li falta (P-1420 C, decisió 142).
    function mesura() {
      var oberta = llista.querySelector('.es-activa');
      if (oberta) {
        oberta.classList.remove('es-creix');
        var nomObert = oberta.querySelector('a');
        var falta = nomObert.scrollWidth - nomObert.clientWidth;
        if (falta > 0) {
          oberta.style.setProperty('--creix', falta + 'px');
          oberta.classList.add('es-creix');
        }
      }
      llista.querySelectorAll('a').forEach(function (a) {
        var sobra = a.scrollWidth - a.clientWidth;
        a.classList.toggle('es-llarg', sobra > 0);
        if (sobra > 0) a.style.setProperty('--corre', -sobra + 'px');
      });
    }

    // L'estat dels botons de la barra i els de la llista del mòbil
    function botons() {
      var fet = {
        enrere: !(meva.p > 0),
        endavant: !(meva.p < (meva.h || []).length - 1),
        fixa: cami(meva.url) === inici,
        reobre: !(estat.tancades || []).length,
        totes: !estat.tabs.some(function (t) { return !t.fix; })
      };
      tira.querySelectorAll('button[data-solapa]').forEach(function (b) {
        b.disabled = fet[b.dataset.solapa];
        if (b.dataset.solapa !== 'fixa') return;
        var frase = meva.fix ? b.dataset.deixa : b.dataset.posa;
        if (!b.classList.contains('solapes-boto')) { b.textContent = frase; return; }
        b.setAttribute('aria-pressed', meva.fix ? 'true' : 'false');
        b.title = frase;
      });
    }

    function pinta() {
      llista.textContent = '';
      menuLlista.textContent = '';
      estat.tabs.forEach(function (s) {
        llista.append(pestanya(s));
        var li = document.createElement('li'); // al mòbil, la llista surt del botó amb el nombre
        var obre = enllac(s, 'solapa-menu-nom-');
        if (s.fix) li.append(agulla(), obre);
        else li.append(obre, creu(s, 'solapa-menu-nom-'));
        menuLlista.append(li);
      });
      mes.querySelector('.solapes-mes-n').textContent = estat.tabs.length;
      boto.setAttribute('aria-label', d.mes.replace('%s', estat.tabs.length));
      tira.hidden = false;
      botons();
      mesura();
      centra();
    }
    function centra() {
      var aquesta = llista.querySelector('.es-activa');
      if (aquesta) llista.scrollLeft = aquesta.offsetLeft - (llista.clientWidth - aquesta.offsetWidth) / 2;
    }
    function repinta() { // sense perdre el focus d'una pestanya
      var focus = tira.contains(document.activeElement) && document.activeElement.getAttribute('href');
      pinta();
      var mateix = focus && llista.querySelector('a[href="' + CSS.escape(focus) + '"]');
      if (mateix) mateix.focus();
    }

    // Els noms i les fixades, amb els permisos d'ara. El que ja no es pot obrir perd la pestanya.
    function demana() {
      var demanades = estat.tabs.filter(function (s) { return cami(s.url) !== inici; }).map(function (s) { return s.url; });
      var camps = new URLSearchParams();
      demanades.forEach(function (u) { camps.append('url', u); });
      var quan = canvisFixades;
      envia(d.titols, camps).then(function (r) {
        if (!r || !r.tabs) return; // sense sessió o amb un error no es toca res
        r.tabs.forEach(function (t) { noms[t.url] = t.title; costats[t.url] = t.side; });
        if (quan === canvisFixades) sincronitza(r.pinned);
        estat.tabs = estat.tabs.filter(function (s) {
          return s === meva || s.fix || s.id === estat.costat || demanades.indexOf(s.url) < 0 || noms[s.url] !== undefined;
        });
        desa();
        repinta();
        // ENC-175: al costat només hi queda el que el servidor hi deixa anar (una vista prèvia
        // s'emmarca sola i no hi compta).
        var c = estat.costat && estat.tabs[posicio(estat.costat)];
        if (estat.costat && (!c || costats[c.url] === false)) {
          treuCostat();
          if (c) location.href = c.url; else pinta();
        } else if (c && noms[c.url] && costat) costat.anomena(noms[c.url]);
      }).catch(function () { /* sense xarxa: les pestanyes es queden sense nom */ });
    }

    var arribada = performance.getEntriesByType('navigation')[0];
    // Tornar a una pestanya: les seccions obertes i el punt de la pàgina (filtres i pàgina van a l'adreça)
    if (situa(arribada && arribada.type === 'back_forward')) {
      seccions().forEach(function (s, i) { s.open = meva.obertes.indexOf(s.id || i) >= 0; });
      var baixa = function () { window.scrollTo({ top: meva.y, behavior: 'instant' }); };
      if (document.readyState === 'complete') baixa(); else window.addEventListener('load', baixa);
    }
    window.addEventListener('pagehide', function () {
      if (posicio(meva.id) < 0) return;
      meva.y = window.scrollY;
      meva.obertes = [];
      seccions().forEach(function (s, i) { if (s.open) meva.obertes.push(s.id || i); });
      desa();
    });
    // Pàgina recuperada de la memòria del navegador: la barra es torna a llegir
    window.addEventListener('pageshow', function (e) {
      if (!e.persisted) return;
      estat = llegeix();
      situa(true);
      pinta();
      demana();
    });

    tira.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-solapa]');
      if (!b || b.disabled) return;
      avisa('');
      ({ enrere: function () { passa(-1); }, endavant: function () { passa(1); }, fixa: fixa, reobre: reobre, totes: totes })[b.dataset.solapa]();
    });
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
      estat.desti = { nova: true, url: inici };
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
      if (!bruta && !(costat && costat.brut())) return;
      e.preventDefault();
      e.returnValue = '';
    });

    pinta();
    if (estat.costat && posicio(estat.costat) < 0) delete estat.costat;
    // Torna a obrir la del costat (amb la finestra estreta o encongida, només és una pestanya).
    if (costat && estat.costat && ample.matches && !estat.min) obreCostat(estat.tabs[posicio(estat.costat)]);
    if (document.fonts) document.fonts.ready.then(function () { mesura(); centra(); }); // amb la lletra bona, les amplades canvien
    demana();
  });
})();
