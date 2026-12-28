// Probador a l'editor de la web (T-DX-114, design-system §6.28): els botons de dispositiu pinten la
// vista prèvia a l'amplada del mòbil, la tauleta o l'escriptori i l'escalen perquè càpiga al marc.
// Només presentació: la vista prèvia la fa el servidor. Sense JavaScript, els botons no surten.
(function () {
  "use strict";
  var grup = document.querySelector("[data-probador-dispositius]");
  var vista = document.querySelector("[data-probador-vista]");
  if (!grup || !vista) return;
  grup.hidden = false;
  // ENC-159: si l'escriptori s'hagués d'encongir a menys de la meitat no es pot llegir ni escriure-hi;
  // llavors es comença pel mòbil.
  if (vista.clientWidth < 640) {
    var mobil = grup.querySelector('input[value="390"]');
    if (mobil) mobil.checked = true;
  }

  function aplica() {
    var triat = grup.querySelector("input:checked");
    var amplada = Number(triat ? triat.value : 1280);
    var escala = Math.min(1, vista.clientWidth / amplada);
    vista.style.setProperty("--probador-amplada", amplada + "px");
    vista.style.setProperty("--probador-escala", String(escala));
    vista.toggleAttribute("data-escalat", escala < 1);
  }

  grup.addEventListener("change", aplica);
  if ("ResizeObserver" in window) new ResizeObserver(aplica).observe(vista);
  else window.addEventListener("resize", aplica);
  aplica();
})();
