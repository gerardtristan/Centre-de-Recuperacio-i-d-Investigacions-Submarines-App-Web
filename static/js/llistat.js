/* Llistats de l'administració (ENC-120; sistema de disseny §6.37): si la llista no es pot carregar,
   surt l'avís amb «Torna-ho a provar» i la taula que hi havia es queda. El que s'escriu o es tria
   mentre es carrega no es perd, i el teclat no surt de les pàgines. La cerca, els filtres, l'ordre i
   les pàgines els fa l'HTMX i, sense JavaScript, el mateix formulari. */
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

  // La barra nova torna el que s'havia enviat; el que hi ha als camps és això mateix o més recent.
  // shortcut: una data a mig escriure no té valor i es perd; si molesta, no canviar aquell camp.
  document.addEventListener('htmx:oobBeforeSwap', function (event) {
    if (event.target.id !== 'llistat-barra') return;
    event.target.querySelectorAll('input[id], select[id]').forEach(function (camp) {
      var nou = event.detail.fragment.querySelector('#' + camp.id);
      if (!nou) return;
      if (camp.type === 'checkbox') nou.checked = camp.checked;
      else nou.value = camp.value;
    });
  });

  // A l'última pàgina no hi ha «Següent» (ni a la primera, «Anterior»): el focus passa a l'altre
  // botó o, si no n'hi ha cap, al resum.
  var aLaLlista = false;
  document.addEventListener('htmx:beforeSwap', function (event) {
    if (event.target.id === 'llistat') aLaLlista = event.target.contains(document.activeElement);
  });
  // No a l'`afterSwap`: la barra nova encara no la porta l'HTMX, i un Retorn ràpid en sortiria.
  document.addEventListener('htmx:afterSettle', function () {
    if (!aLaLlista || document.activeElement !== document.body) return;
    var resum = document.getElementById('llistat-resum');
    resum.tabIndex = -1;
    (document.querySelector('#llistat-seguent, #llistat-anterior') || resum).focus({ preventScroll: true });
  });
})();
