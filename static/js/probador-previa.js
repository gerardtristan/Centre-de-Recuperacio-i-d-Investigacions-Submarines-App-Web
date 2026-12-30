// Probador a l'editor de la web (T-DX-114, design-system §6.28): la vista prèvia es pinta a l'amplada
// triada (mòbil, tauleta, ordinador o qualsevol amb el regle o estirant la vora, ENC-177) i s'escala
// per cabre al marc. Només presentació: la vista prèvia la fa el servidor. Sense JavaScript, res.
(function () {
  "use strict";
  var grup = document.querySelector("[data-probador-dispositius]");
  var vista = document.querySelector("[data-probador-vista]");
  if (!grup || !vista) return;
  grup.hidden = false;
  var regle = document.querySelector("[data-probador-regle]");
  var rang = regle.querySelector("input");
  var sortida = regle.querySelector("output");
  var nansa = vista.querySelector("[data-probador-nansa]");
  regle.hidden = nansa.hidden = false;
  var escala = 1;

  function aplica() {
    var amplada = Number(rang.value);
    escala = Math.min(1, vista.clientWidth / amplada);
    vista.style.setProperty("--probador-amplada", amplada + "px");
    vista.style.setProperty("--probador-escala", String(escala));
    vista.toggleAttribute("data-escalat", escala < 1);
    // On canvia la composició dels blocs: 600 i 1024 px.
    var nom = sortida.getAttribute(amplada < 600 ? "data-mobil" : amplada < 1024 ? "data-tauleta" : "data-escriptori");
    sortida.textContent = amplada + " px · " + nom;
    rang.setAttribute("aria-valuetext", sortida.textContent);
    // La nansa, a la vora dreta de la finestra pintada (centrada al marc).
    vista.style.setProperty("--probador-vora", (vista.clientWidth + amplada * escala) / 2 + "px");
    grup.querySelectorAll("input").forEach(function (opcio) { opcio.checked = Number(opcio.value) === amplada; });
  }
  function posa(amplada, anima) {
    vista.toggleAttribute("data-anima", !!anima); // Reflujo: les peces es recol·loquen de mica en mica
    rang.value = amplada;
    aplica();
  }

  grup.addEventListener("change", function (event) { posa(event.target.value, true); });
  rang.addEventListener("input", function () { posa(rang.value, false); });
  rang.addEventListener("keydown", function (event) { // passos de 10 px (100 amb Re Pàg i Av Pàg)
    var pas = { ArrowLeft: -10, ArrowDown: -10, ArrowRight: 10, ArrowUp: 10, PageDown: -100, PageUp: 100 }[event.key];
    if (!pas) return;
    event.preventDefault();
    posa(Number(rang.value) + pas, false);
  });
  nansa.addEventListener("pointerdown", function (event) {
    var x = event.clientX;
    var inicial = Number(rang.value);
    var factor = 2 / escala; // la finestra és centrada: creix pels dos costats
    nansa.setPointerCapture(event.pointerId);
    function mou(e) { posa(inicial + (e.clientX - x) * factor, false); }
    nansa.addEventListener("pointermove", mou);
    nansa.addEventListener("lostpointercapture", function () {
      nansa.removeEventListener("pointermove", mou);
    }, { once: true });
  });
  if ("ResizeObserver" in window) new ResizeObserver(aplica).observe(vista);
  else window.addEventListener("resize", aplica);
  aplica();
})();
