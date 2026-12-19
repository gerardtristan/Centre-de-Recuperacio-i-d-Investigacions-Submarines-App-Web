// Bloc «Carrusel d'imatges» de la web (R18-13, RN-M07-27): sense biblioteca ni tercers. El marcatge ja és
// una llista de fotos (sense JavaScript surten una sota l'altra); aquí només s'hi afegeix la pista amb
// imant, «Anterior» i «Següent» i els punts. Mai no avança sol (D20): només per ordre de qui el mira.
(function () {
  "use strict";
  if (window.criCarruselWeb) return; // un sol cop encara que hi hagi diversos blocs
  window.criCarruselWeb = true;
  var menysMoviment = window.matchMedia("(prefers-reduced-motion: reduce)");

  function inicia(arrel) {
    var pista = arrel.querySelector("[data-carrusel-pista]");
    var controls = arrel.querySelector("[data-carrusel-controls]");
    if (!pista || !controls) return;
    var punts = arrel.querySelectorAll("[data-carrusel-punt]");
    var estat = arrel.querySelector("[data-carrusel-estat]");
    var total = pista.children.length;
    var actual = 0;
    var enMoviment = false; // mentre el navegador porta la pista a una foto, l'escrit és el destí
    var espera, fi;

    function marca(i) {
      actual = i;
      punts.forEach(function (punt, n) {
        if (n === i) punt.setAttribute("aria-current", "true");
        else punt.removeAttribute("aria-current");
      });
    }

    function acaba() {
      clearTimeout(fi);
      enMoviment = false;
      sincronitza(true);
    }

    function ves(i) {
      i = (i + total) % total; // dona la volta: el focus no es queda en un botó desactivat
      // Suau només d'una foto a la contigua i sense cap altre desplaçament en marxa; un salt (un punt,
      // la volta) o una ordre durant un desplaçament, de seguida: l'imant podia deixar la pista a mig camí.
      var suau = !menysMoviment.matches && !enMoviment && Math.abs(i - actual) === 1;
      pista.scrollTo({ left: i * pista.clientWidth, behavior: suau ? "smooth" : "auto" });
      marca(i);
      clearTimeout(fi);
      enMoviment = suau;
      if (suau) fi = setTimeout(acaba, 800); // per si el navegador no avisa amb `scrollend`
      else sincronitza(true);
    }

    // La foto que es veu (també si algú llisca amb el dit): punts i, un cop quieta, l'avís per als lectors.
    function sincronitza(llegeix) {
      var i = Math.round(Math.abs(pista.scrollLeft) / pista.clientWidth);
      var canvia = i !== actual;
      if (canvia) marca(i);
      if (canvia || llegeix) {
        clearTimeout(espera);
        espera = setTimeout(function () { estat.textContent = punts[i].getAttribute("data-text"); }, 250);
      }
    }

    pista.addEventListener("scroll", function () {
      if (!enMoviment) sincronitza(false);
    });
    // Un `scrollend` endarrerit d'un desplaçament anterior no ha d'acabar el que ara corre: mentre hi ha
    // moviment, només compta el que arriba quan la pista ja és a la foto de destí (`actual`).
    pista.addEventListener("scrollend", function () {
      if (!enMoviment || Math.abs(Math.abs(pista.scrollLeft) - actual * pista.clientWidth) < 2) acaba();
    });
    arrel.querySelector("[data-carrusel-anterior]").addEventListener("click", function () { ves(actual - 1); });
    arrel.querySelector("[data-carrusel-seguent]").addEventListener("click", function () { ves(actual + 1); });
    punts.forEach(function (punt, n) {
      punt.addEventListener("click", function () { ves(n); });
    });
    pista.addEventListener("keydown", function (event) {
      if (event.target !== pista) return;
      if (event.key === "ArrowLeft") { event.preventDefault(); ves(actual - 1); }
      if (event.key === "ArrowRight") { event.preventDefault(); ves(actual + 1); }
    });
    window.addEventListener("resize", function () {
      pista.scrollTo({ left: actual * pista.clientWidth, behavior: "auto" });
    });

    pista.tabIndex = 0; // es pot enfocar per llegir-lo amb les fletxes del teclat
    pista.setAttribute("aria-label", arrel.getAttribute("aria-label"));
    arrel.classList.add("es-actiu");
    controls.hidden = false;
    marca(0);
  }

  document.querySelectorAll("[data-carrusel]").forEach(inicia);
})();
