/* ENC-178 (Fototeca; design-system §6.61): triar fotos amb un rectangle, amb Maj o amb «Selecciona»,
   i arrossegar-les a una carpeta, on arriben en ventall. Només marca caselles i envia el formulari
   «Mou»: el servidor decideix. Sense JavaScript, les caselles i el desplegable. */
(function () {
  "use strict";
  var reduit = matchMedia("(prefers-reduced-motion: reduce)");
  var estret = matchMedia("(max-width: 599px), (pointer: coarse)");
  var mode = false, ultima = "", gest = null, engolit = false, majEspai = false;

  function app() { return document.querySelector("[data-biblioteca]"); }
  function caselles() {
    var a = app();
    return a ? [].slice.call(a.querySelectorAll('input[name="photos"]')) : [];
  }
  function triades() { return caselles().filter(function (c) { return c.checked; }); }
  function casella(foto) { return foto && foto.querySelector('input[name="photos"]'); }
  function desmarca() { caselles().forEach(function (c) { c.checked = false; }); }

  function pinta() {
    var a = app();
    if (!a) return;
    var n = triades().length;
    var compte = a.querySelector("[data-triades]");
    if (compte) compte.textContent = !n ? "" : n === 1 ? compte.dataset.una : compte.dataset.moltes.replace("%s", n);
    a.classList.toggle("te-triades", n > 0);
    var boto = a.querySelector("[data-desmarca]");
    if (boto) boto.hidden = !n;
    var tria = a.querySelector("[data-selecciona]");
    if (tria) {
      tria.hidden = !estret.matches || !caselles().length;
      tria.setAttribute("aria-pressed", String(mode));
      tria.textContent = mode ? tria.dataset.fet : tria.dataset.text;
    }
    a.classList.toggle("es-sense-caselles", estret.matches && !mode && !n);
    var ajuda = a.querySelector("[data-ajuda-gestos]");
    if (ajuda) ajuda.hidden = estret.matches || !caselles().length;
  }

  // Amb Maj: de l'última que s'ha tocat fins a aquesta.
  function rang(fins, marca) {
    var totes = caselles();
    var i = totes.findIndex(function (c) { return c.value === ultima; });
    var j = totes.indexOf(fins);
    if (i < 0) return;
    totes.slice(Math.min(i, j), Math.max(i, j) + 1).forEach(function (c) { c.checked = marca; });
  }

  document.addEventListener("click", function (e) {
    var maj = e.shiftKey || (majEspai && !e.detail); // MAN-90: només per a un clic fet amb el teclat
    majEspai = false;
    var a = app();
    if (!a || !a.contains(e.target)) return;
    if (engolit) { e.preventDefault(); return; }
    if (e.target.closest("[data-selecciona]")) { mode = !mode; if (!mode) desmarca(); pinta(); return; }
    if (e.target.closest("[data-desmarca]")) { desmarca(); pinta(); return; }
    var foto = e.target.closest(".fototeca-foto");
    var box = casella(foto);
    if (!box) return;
    if (e.target === box) {
      if (maj && ultima) rang(box, box.checked);
    } else if (e.target.closest(".fototeca-imatge")) {
      // La imatge: amb res triat, obre la fitxa; amb alguna de triada, la tria o la treu.
      if (maj && ultima) rang(box, true);
      else if (mode || triades().length || e.ctrlKey || e.metaKey) box.checked = !box.checked;
      else {
        var fitxa = foto.querySelector("a");
        if (fitxa) fitxa.click();
        return;
      }
    } else return;
    ultima = box.value;
    pinta();
  });

  function crea(classe) {
    var el = document.createElement("div");
    el.className = classe;
    el.setAttribute("aria-hidden", "true");
    document.body.appendChild(el);
    return el;
  }

  function comenca() {
    document.body.classList.add("es-gest");
    if (!gest.foto) {
      gest.abans = gest.suma ? triades() : [];
      gest.el = crea("fototeca-rect");
      return;
    }
    var box = casella(gest.foto);
    if (!box.checked) {
      if (!gest.suma) desmarca();
      box.checked = true;
      pinta();
    }
    gest.pila = true;
    gest.el = crea("fototeca-pila");
    var totes = triades();
    totes.slice(0, 4).reverse().forEach(function (c) {
      gest.el.appendChild(c.closest(".fototeca-foto").querySelector(".fototeca-imatge").cloneNode(true));
    });
    var n = document.createElement("b");
    n.textContent = totes.length;
    gest.el.appendChild(n);
  }

  function mouRect(e) {
    var x1 = Math.min(e.clientX, gest.x), x2 = Math.max(e.clientX, gest.x);
    var y1 = Math.min(e.clientY, gest.y), y2 = Math.max(e.clientY, gest.y);
    Object.assign(gest.el.style, { left: x1 + "px", top: y1 + "px", width: x2 - x1 + "px", height: y2 - y1 + "px" });
    caselles().forEach(function (c) {
      var r = c.closest(".fototeca-foto").getBoundingClientRect();
      c.checked = (r.left < x2 && r.right > x1 && r.top < y2 && r.bottom > y1) || gest.abans.indexOf(c) >= 0;
    });
    pinta();
  }

  function mouPila(e) {
    gest.el.style.translate = e.clientX + "px " + e.clientY + "px";
    var sota = document.elementFromPoint(e.clientX, e.clientY);
    var carpeta = sota && sota.closest("[data-carpeta]");
    if (carpeta !== gest.carpeta) {
      if (gest.carpeta) gest.carpeta.classList.remove("es-sobre");
      if (carpeta) carpeta.classList.add("es-sobre");
      gest.carpeta = carpeta;
    }
    gest.el.classList.toggle("es-sobre", !!carpeta);
  }

  function envia(carpeta) {
    var a = app();
    if (a.hasAttribute("data-mostra")) { // la mostra de la comparació: res no s'envia
      var xifra = carpeta.querySelector(".fototeca-n");
      xifra.textContent = +xifra.textContent + triades().length;
      desmarca();
      pinta();
      return;
    }
    var form = document.getElementById("fotos-mou");
    form.querySelector("[name=folder]").value = carpeta.dataset.carpeta;
    form.requestSubmit();
  }

  // El ventall del recurs: cada foto fa el seu arc fins a la carpeta, i llavors s'envia.
  function entrega(pila, carpeta, x, y) {
    var r = carpeta.getBoundingClientRect();
    var dx = r.left + r.width / 2 - x, dy = r.top + r.height / 2 - y;
    var fotos = [].slice.call(pila.querySelectorAll(".fototeca-imatge"));
    pila.querySelector("b").remove();
    var vols = reduit.matches || !pila.animate ? [] : fotos.map(function (f, i) {
      var obre = (i - (fotos.length - 1) / 2) * 56;
      return f.animate(
        [{ transform: "none", opacity: 1 },
          { transform: "translate(" + (dx / 2 + obre) + "px," + (dy / 2 - 48) + "px) scale(.7) rotate(" + obre / 4 + "deg)", opacity: 1 },
          { transform: "translate(" + dx + "px," + dy + "px) scale(.2)", opacity: 0 }],
        { duration: 450, delay: i * 50, easing: "cubic-bezier(.45,0,.25,1)", fill: "forwards" }
      ).finished;
    });
    Promise.all(vols).then(function () { pila.remove(); envia(carpeta); });
  }

  function acaba(e) {
    var g = gest;
    gest = null;
    if (!g || !g.el) return;
    document.body.classList.remove("es-gest");
    engolit = true; // el clic que ve darrere d'un arrossegament no és un clic
    setTimeout(function () { engolit = false; }, 0);
    if (g.carpeta) g.carpeta.classList.remove("es-sobre");
    if (g.pila && g.carpeta && e.type === "pointerup") entrega(g.el, g.carpeta, e.clientX, e.clientY);
    else g.el.remove();
  }

  document.addEventListener("pointerdown", function (e) {
    var a = app();
    if (!a || e.button || e.pointerType === "touch" || !a.contains(e.target) || !caselles().length) return;
    if (!e.target.closest(".fototeca-principal") || e.target.closest("a, button, input, label, select, form, nav")) return;
    e.preventDefault(); // ni el text ni la imatge s'arrosseguen sols
    var imatge = e.target.closest(".fototeca-imatge");
    gest = { x: e.clientX, y: e.clientY, foto: imatge && imatge.closest(".fototeca-foto"), suma: e.shiftKey || e.ctrlKey || e.metaKey };
  });
  document.addEventListener("pointermove", function (e) {
    if (!gest) return;
    if (!gest.el) {
      if (Math.hypot(e.clientX - gest.x, e.clientY - gest.y) < 6) return;
      comenca();
    }
    if (gest.pila) mouPila(e); else mouRect(e);
  });
  document.addEventListener("pointerup", acaba);
  document.addEventListener("pointercancel", acaba);
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && gest) acaba(e);
    // MAN-90: a Firefox, el clic que fa l'espai en una casella no diu que Maj és premuda.
    if (e.key === " ") majEspai = e.shiftKey && e.target.name === "photos";
  });

  estret.addEventListener("change", pinta);
  document.addEventListener("htmx:afterSettle", function () { mode = false; pinta(); });
  window.addEventListener("pageshow", pinta);
  pinta();
})();
