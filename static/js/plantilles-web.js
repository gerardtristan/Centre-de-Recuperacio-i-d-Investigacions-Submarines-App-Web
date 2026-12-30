// Les plantilles de «Pàgina nova» en gran (ENC-177, Probador; design-system §6.55). Només presentació:
// la tria és el botó d'opció del formulari, i el servidor torna a comprovar el permís en crear.
(function () {
  "use strict";
  var panel = document.querySelector("[data-plantilla-dialeg]");
  if (!panel || !panel.showModal) return;
  var frame = panel.querySelector("iframe");
  var chosen = null;
  document.querySelectorAll("[data-plantilla-gran]").forEach(function (button) {
    button.hidden = false;
    button.addEventListener("click", function () {
      chosen = button.getAttribute("data-valor");
      panel.querySelector("h2").textContent = button.getAttribute("data-nom");
      frame.src = button.getAttribute("data-plantilla-gran");
      panel.returnValue = "";
      panel.showModal();
    });
  });
  panel.addEventListener("close", function () {
    var radio = panel.returnValue === "tria" && document.getElementById("plantilla-" + chosen);
    if (radio) { radio.checked = true; radio.focus(); }
  });
})();
