/* Compte d'administrador acabat de crear (P-1107, R18-11): la pàgina porta la contrasenya
   temporal, que només es mostra una vegada. Si el navegador la restaura de la memòria d'anada i
   tornada (botó «Enrere»; `pageshow` amb `persisted`), s'hi treu la credencial i el botó de
   copiar abans que ningú la vegi. Fitxer propi, sense codi en línia (066). */
(function () {
  'use strict';
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    document.querySelectorAll('[data-credencial], [data-copia]').forEach(function (element) {
      element.remove();
    });
  });
})();
