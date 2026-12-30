/* ENC-176 (Alambique; design-system §6.60): el dibuix del mapa de pàgines. Les targetes són a l'HTML
   i els cables es llegeixen de les files `data-de`; connectar envia el formulari de la fila, i el
   servidor decideix. Del recurs: el cable corbat, s'enganxa a la targeta que s'hi acosta i es dibuixa
   en connectar. Sense JavaScript i en pantalles estretes, les dues taules. */
(function () {
  "use strict";
  var arrel = document.querySelector("[data-mapa-arrel]");
  if (!arrel) return;
  var mapa = arrel.querySelector("[data-mapa]");
  var taules = arrel.querySelector("[data-mapa-taules]");
  var llenc = mapa.querySelector(".mapa-llenc");
  var mida = mapa.querySelector(".mapa-mida");
  var mon = mapa.querySelector(".mapa-mon");
  var svg = mapa.querySelector("svg");
  var estat = mapa.querySelector("[data-mapa-estat]");
  var vista = arrel.querySelector("[data-mapa-vista]");
  var trencats = arrel.querySelector("[data-mapa-trencats]");
  var reduit = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var ample = matchMedia("(min-width: 52rem)");
  var NS = "http://www.w3.org/2000/svg";
  var AMPLE = 296, ALT = 176, VORA = 32, IMAN = 64;
  var k = 1, tria = "", nomesTrencats = false;
  // Qui treballa amb la taula hi torna després d'enviar un formulari.
  // Fins que es tanca la pestanya, només això: si es mira en taula i l'últim enllaç fet (adreces).
  var CLAU = 'cris-mapa';
  var desat = {};
  try { desat = JSON.parse(sessionStorage.getItem(CLAU)) || {}; } catch (e) { /* res desat */ }
  function recorda() { try { sessionStorage.setItem(CLAU, JSON.stringify(desat)); } catch (e) { /* sense memòria */ } }
  var enTaula = !!desat.taula;

  var cards = [].slice.call(mon.querySelectorAll("[data-dibuix]"));
  var targetes = {};
  cards.forEach(function (el) { targetes[el.dataset.dibuix] = el; });
  var enllacos = [].slice.call(arrel.querySelectorAll("[data-de][data-estat]")).map(function (fila) {
    return {
      de: fila.dataset.de, a: fila.dataset.a, trencat: fila.dataset.estat !== "ok",
      pendent: fila.hasAttribute("data-publicat") !== fila.hasAttribute("data-esborrany"),
      form: fila.querySelector("form")
    };
  });
  var nou = desat.nou;
  if (nou) { delete desat.nou; recorda(); }

  // El formulari «Afegeix al menú» de la fila d'una pàgina: només hi és si s'hi pot afegir.
  function alMenu(key) {
    var form = arrel.querySelector('tr[data-targeta="' + key + '"] form');
    return form || (mapa.hasAttribute("data-mostra") && targetes[key].dataset.adreca &&
      !enllacos.some(function (l) { return l.de === "principal" && l.a === key; }));
  }

  // Sense posició desada: el menú a l'esquerra, cada pàgina a la columna des d'on s'hi arriba i,
  // al final, les que ningú no hi arriba.
  function colloca() {
    var columna = {}, cua = [], plens = [];
    ["principal", "peu", "ajuda"].forEach(function (key) {
      if (targetes[key]) { columna[key] = 0; cua.push(key); }
    });
    for (var i = 0; i < cua.length; i++) {
      enllacos.forEach(function (l) {
        if (l.de === cua[i] && targetes[l.a] && columna[l.a] === undefined) {
          columna[l.a] = columna[l.de] + 1;
          cua.push(l.a);
        }
      });
    }
    var fora = 1 + Math.max.apply(null, [0].concat(cua.map(function (key) { return columna[key]; })));
    var soltes = 0;
    cards.forEach(function (el) {
      var c = columna[el.dataset.dibuix];
      // Les que no s'hi arriba, en columnes de quatre: moltes no fan una sola tira.
      if (c === undefined) c = fora + Math.floor(soltes++ / 4);
      var fila = plens[c] || 0;
      plens[c] = fila + 1;
      var x = el.dataset.x, y = el.dataset.y;
      mou(el, x === undefined ? VORA + c * AMPLE : +x, y === undefined ? VORA + fila * ALT : +y);
    });
  }
  function mou(el, x, y) {
    el.x = Math.max(0, Math.round(x));
    el.y = Math.max(0, Math.round(y));
    el.style.left = el.x + "px";
    el.style.top = el.y + "px";
  }
  function mides() {
    var w = 0, h = 0;
    cards.forEach(function (el) {
      w = Math.max(w, el.x + el.offsetWidth);
      h = Math.max(h, el.y + el.offsetHeight);
    });
    return { w: w + VORA, h: h + VORA };
  }
  function escala() {
    var m = mides();
    mon.style.transform = "scale(" + k + ")";
    mida.style.width = m.w * k + "px";
    mida.style.height = m.h * k + "px";
  }

  function corba(x1, y1, x2, y2) {
    var d = Math.max(48, Math.abs(x2 - x1) / 2);
    return "M" + x1 + " " + y1 + "C" + (x1 + d) + " " + y1 + " " + (x2 - d) + " " + y2 + " " + x2 + " " + y2;
  }
  function cami(d, classes) {
    var p = document.createElementNS(NS, "path");
    p.setAttribute("class", "mapa-cable" + classes);
    p.setAttribute("d", d);
    p.setAttribute("pathLength", "1");
    svg.appendChild(p);
    return p;
  }
  function port(el, x, y, classes) {
    var s = document.createElement("span");
    s.className = "mapa-port" + classes;
    s.setAttribute("aria-hidden", "true");
    s.style.left = x + "px";
    s.style.top = y + "px";
    el.appendChild(s);
    return s;
  }
  function on(n, i, alt) { return Math.round(alt * (i + 1) / (n + 1)); }

  function dibuixa() {
    svg.textContent = "";
    mon.querySelectorAll(".mapa-port").forEach(function (p) { p.remove(); });
    var surten = {}, entren = {};
    var visibles = enllacos.filter(function (l) {
      return targetes[l.de] && l.de !== l.a && (targetes[l.a] || l.trencat);
    });
    visibles.forEach(function (l) {
      (surten[l.de] = surten[l.de] || []).push(l);
      if (targetes[l.a]) (entren[l.a] = entren[l.a] || []).push(l);
    });
    cards.forEach(function (el) {
      var key = el.dataset.dibuix, out = surten[key] || [], w = el.offsetWidth, h = el.offsetHeight;
      // El menú, el peu i l'ajuda tenen un sol punt de sortida; una pàgina, un per enllaç.
      var sol = !el.dataset.adreca && !el.classList.contains("es-retirada");
      out.forEach(function (l, i) { l.y1 = sol ? h / 2 : on(out.length, i, h); l.x1 = w; });
      (entren[key] || []).forEach(function (l, i, tots) { l.y2 = on(tots.length, i, h); });
      if (sol) {
        var s = port(el, w, h / 2, "");
        if (key === "principal" && cards.some(function (c) { return alMenu(c.dataset.dibuix); })) {
          s.classList.add("es-estira");
          s.addEventListener("pointerdown", function (e) { estira(e, el, null); });
        }
      } else {
        out.forEach(function (l) {
          var p = port(el, w, l.y1, l.trencat ? " es-trencat" : "");
          if (l.form) {
            p.classList.add("es-estira");
            p.addEventListener("pointerdown", function (e) { estira(e, el, l); });
          }
        });
      }
    });
    visibles.forEach(function (l) {
      var de = targetes[l.de], a = targetes[l.a];
      if (tria && l.de !== tria && l.a !== tria) return;
      if (nomesTrencats && !l.trencat) return;
      var x1 = de.x + l.x1, y1 = de.y + l.y1;
      var x2 = a ? a.x : x1 + 48, y2 = a ? a.y + l.y2 : y1;
      var classes = l.trencat ? " es-trencat" : l.pendent ? " es-pendent" : "";
      if (!l.trencat && nou === l.de + ">" + l.a) classes = " es-nou";
      cami(corba(x1, y1, x2, y2), classes);
      if (a) port(a, 0, l.y2, l.trencat ? " es-trencat" : "");
      else port(mon, x2, y2, " es-trencat"); // no porta enlloc: el cable s'acaba al punt
    });
  }
  function tot() { dibuixa(); escala(); }

  function punt(e) {
    var r = mon.getBoundingClientRect();
    return { x: (e.clientX - r.left) / k, y: (e.clientY - r.top) / k };
  }

  // Estirar un cable: s'enganxa a la targeta on es pot deixar que té més a prop.
  function estira(e, origen, enllac) {
    if (e.button) return;
    e.preventDefault();
    e.stopPropagation();
    var font = e.currentTarget;
    var x1 = origen.x + origen.offsetWidth;
    var y1 = origen.y + parseFloat(font.style.top);
    var destins = cards.filter(function (el) {
      if (el === origen) return false;
      return enllac ? el.dataset.adreca && !el.classList.contains("es-retirada") : alMenu(el.dataset.dibuix);
    });
    destins.forEach(function (el) { el.classList.add("es-desti"); });
    var fi = punt(e), ara = { x: fi.x, y: fi.y }, iman = null, raf = 0;
    var fil = cami("", "");
    var cap = port(mon, x1, y1, " es-estira");
    function pinta() {
      var cal = iman ? { x: iman.x, y: iman.y + iman.offsetHeight / 2 } : fi;
      var f = reduit ? 1 : 0.35; // el ressort del recurs
      ara.x += (cal.x - ara.x) * f;
      ara.y += (cal.y - ara.y) * f;
      fil.setAttribute("d", corba(x1, y1, ara.x, ara.y));
      cap.style.left = ara.x + "px";
      cap.style.top = ara.y + "px";
      raf = Math.abs(cal.x - ara.x) + Math.abs(cal.y - ara.y) > 0.5 ? requestAnimationFrame(pinta) : 0;
    }
    function move(ev) {
      fi = punt(ev);
      var millor = null, dist = IMAN;
      destins.forEach(function (el) {
        var dins = fi.x >= el.x && fi.x <= el.x + el.offsetWidth && fi.y >= el.y && fi.y <= el.y + el.offsetHeight;
        var d = dins ? 0 : Math.hypot(fi.x - el.x, fi.y - el.y - el.offsetHeight / 2);
        if (d < dist) { millor = el; dist = d; }
      });
      iman = millor;
      cap.classList.toggle("es-iman", !!iman);
      if (!raf) pinta();
    }
    function acaba(ev) {
      cancelAnimationFrame(raf);
      document.removeEventListener("pointermove", move);
      document.removeEventListener("pointerup", acaba);
      document.removeEventListener("pointercancel", acaba);
      destins.forEach(function (el) { el.classList.remove("es-desti"); });
      cap.remove();
      if (ev.type === "pointerup" && iman) connecta(origen, enllac, iman);
      else tot();
    }
    document.addEventListener("pointermove", move);
    document.addEventListener("pointerup", acaba);
    document.addEventListener("pointercancel", acaba);
    move(e);
  }

  function connecta(origen, enllac, desti) {
    var de = origen.dataset.dibuix, a = desti.dataset.dibuix;
    if (mapa.hasAttribute("data-mostra")) { // la mostra de la comparació: res no s'envia
      enllacos.push({ de: de, a: a, trencat: false });
      nou = de + ">" + a;
      tot();
      return;
    }
    desat.nou = de + ">" + a;
    recorda();
    if (enllac) {
      enllac.form.querySelector("[name=to]").value = desti.dataset.adreca;
      enllac.form.requestSubmit();
    } else {
      alMenu(a).requestSubmit();
    }
  }

  function desa(el) {
    var url = mapa.dataset.desa;
    if (!url) return;
    var data = new FormData();
    data.append("csrfmiddlewaretoken", mapa.querySelector("[name=csrfmiddlewaretoken]").value);
    data.append("card", el.dataset.dibuix);
    data.append("x", el.x);
    data.append("y", el.y);
    fetch(url, { method: "POST", body: data, credentials: "same-origin" }).then(function (r) {
      if (!r.ok) estat.textContent = estat.dataset.error;
    }, function () { estat.textContent = estat.dataset.error; });
  }

  function triaTargeta(key) {
    tria = tria === key ? "" : key;
    cards.forEach(function (el) { el.setAttribute("aria-pressed", String(el.dataset.dibuix === tria)); });
    estat.textContent = tria ? estat.dataset.tria.replace("%s", targetes[tria].querySelector("strong").textContent) : estat.dataset.totes;
    tot();
  }

  cards.forEach(function (el) {
    el.addEventListener("pointerdown", function (e) {
      if (e.button) return;
      var x = e.clientX, y = e.clientY, x0 = el.x, y0 = el.y, mogut = false;
      el.setPointerCapture(e.pointerId);
      function move(ev) {
        if (!mogut && Math.hypot(ev.clientX - x, ev.clientY - y) < 5) return;
        mogut = true;
        mou(el, x0 + (ev.clientX - x) / k, y0 + (ev.clientY - y) / k);
        tot();
      }
      function acaba(ev) {
        el.removeEventListener("pointermove", move);
        el.removeEventListener("pointerup", acaba);
        el.removeEventListener("pointercancel", acaba);
        if (mogut) desa(el);
        else if (ev.type === "pointerup") triaTargeta(el.dataset.dibuix);
      }
      el.addEventListener("pointermove", move);
      el.addEventListener("pointerup", acaba);
      el.addEventListener("pointercancel", acaba);
    });
    el.addEventListener("keydown", function (e) {
      var pas = { ArrowLeft: [-16, 0], ArrowRight: [16, 0], ArrowUp: [0, -16], ArrowDown: [0, 16] }[e.key];
      if (pas) {
        e.preventDefault();
        mou(el, el.x + pas[0], el.y + pas[1]);
        tot();
        clearTimeout(el.desaAviat); // una espera per targeta: la d'abans també s'ha de desar
        el.desaAviat = setTimeout(function () { desa(el); }, 400);
      } else if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        triaTargeta(el.dataset.dibuix);
      } else if (e.key === "Escape" && tria) {
        triaTargeta(tria);
      }
    });
  });

  function ajusta() {
    k = Math.min(1, Math.max(0.4, llenc.clientWidth / mides().w));
    escala();
  }
  mapa.querySelectorAll("[data-zoom]").forEach(function (b) {
    b.addEventListener("click", function () {
      var pas = +b.dataset.zoom;
      if (!pas) return ajusta();
      k = Math.min(1.5, Math.max(0.4, k + pas * 0.1));
      escala();
    });
  });

  function mostra() {
    // La mostra de la comparació no té taula: es veu a qualsevol amplada.
    var dibuix = (ample.matches || mapa.hasAttribute("data-mostra")) && !enTaula;
    mapa.hidden = !dibuix;
    if (taules) taules.hidden = dibuix;
    if (vista) {
      vista.hidden = !ample.matches;
      vista.textContent = enTaula ? vista.dataset.textDibuix : vista.dataset.textTaula;
    }
    if (trencats) trencats.hidden = !dibuix;
    if (dibuix) {
      if (cards.length && cards[0].x === undefined) colloca();
      tot();
      if (mapa.hasAttribute("data-mostra")) ajusta(); // la mostra, sencera
    }
  }
  if (vista) vista.addEventListener("click", function () {
    enTaula = !enTaula;
    desat.taula = enTaula;
    recorda();
    mostra();
  });
  if (trencats) trencats.addEventListener("click", function () {
    nomesTrencats = !nomesTrencats;
    trencats.setAttribute("aria-pressed", String(nomesTrencats));
    tot();
  });
  ample.addEventListener("change", mostra);
  mostra();
})();
