// Comparació de recursos (ENC-162): el gest d'arrossegar, sense desar res.
(function () {
  "use strict";
  var llista = document.querySelector("[data-arrossega-mostra]");
  if (llista && window.Sortable) window.Sortable.create(llista, {
    handle: ".editor-agafa",
    ghostClass: "editor-aqui",
    animation: matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 150,
  });
})();
