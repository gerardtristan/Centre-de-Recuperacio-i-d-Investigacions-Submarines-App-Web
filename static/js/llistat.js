/* Llistats de l'administració (ENC-120; sistema de disseny §6.37): si la llista no es pot carregar,
   surt l'avís amb «Torna-ho a provar» i la taula que hi havia es queda. La cerca, els filtres,
   l'ordre i les pàgines els fa l'HTMX i, sense JavaScript, el mateix formulari. */
(function () {
  'use strict';
  function avisa(hiHaError) {
    return function (event) {
      if (event.target.id === 'llistat-form') {
        document.getElementById('llistat-error').hidden = !hiHaError;
      }
    };
  }
  document.addEventListener('htmx:beforeRequest', avisa(false));
  document.addEventListener('htmx:responseError', avisa(true));
  document.addEventListener('htmx:sendError', avisa(true));
})();
