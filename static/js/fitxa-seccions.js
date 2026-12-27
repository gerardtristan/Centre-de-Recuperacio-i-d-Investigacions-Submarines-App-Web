/* Seccions de la fitxa del soci (ENC-123; sistema de disseny §6.37 c): si «Carrega'n més» falla, surt
   l'avís de la secció i les files que hi havia es queden. La càrrega la fa l'HTMX i, sense
   JavaScript, l'enllaç. */
(function () {
  'use strict';
  function avisa(hiHaError) {
    return function (event) {
      var clau = event.target.dataset && event.target.dataset.seccioMes;
      if (clau) { document.getElementById(clau + '-error').hidden = !hiHaError; }
    };
  }
  document.addEventListener('htmx:beforeRequest', avisa(false));
  document.addEventListener('htmx:responseError', avisa(true));
  document.addEventListener('htmx:sendError', avisa(true));
})();
