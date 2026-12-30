// Vistazo (ENC-160; design-system §6.54): amb ratolí i pantalla ampla, els projectes són una llista i
// la foto del que s'apunta segueix el cursor. Amb el dit o el teclat (Tab), el carril de sempre.
(function () {
  "use strict";
  var pointer = window.matchMedia("(hover: hover) and (pointer: fine) and (min-width: 1024px)");
  var keyboard = false;
  function apply() { // a l'arrel: a la vista prèvia de l'editor els blocs es canvien sense recarregar
    document.documentElement.classList.toggle("es-vistazo", pointer.matches && !keyboard);
  }
  pointer.addEventListener("change", apply);
  document.addEventListener("keydown", function (event) {
    if (event.key === "Tab" && !keyboard) { keyboard = true; apply(); }
  });
  document.addEventListener("pointermove", function (event) {
    var item = event.target.closest && event.target.closest(".es-vistazo .bloc-projecte");
    if (!item) return;
    var photo = item.querySelector("img");
    if (!photo) return;
    var free = document.documentElement.clientWidth - photo.offsetWidth;
    item.style.setProperty("--x", Math.min(event.clientX + 24, free) + "px");
    item.style.setProperty("--y", Math.max(0, event.clientY - photo.offsetHeight / 2) + "px");
  });
  apply();
})();
