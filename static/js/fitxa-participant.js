/* Fitxa resumida d'un participant en un diàleg (R18-03; P-1114). Fitxer propi, cap codi en línia
   (066). HTMX porta el contingut al <dialog> natiu de la llista i aquest fitxer l'obre amb
   showModal(): el diàleg reté el focus i tanca amb Esc. En tancar-lo, el focus torna al nom que
   l'ha obert. Sense JavaScript (o si la petició falla), l'enllaç del nom porta a la mateixa fitxa
   en una pàgina. El permís el comprova el servidor: el diàleg no és cap control. */
(function () {
  'use strict';
  var dialeg = document.getElementById('fitxa-participant');
  var cos = document.getElementById('fitxa-participant-cos');
  if (!dialeg || !cos || typeof dialeg.showModal !== 'function') return;
  var obridor = null;

  document.body.addEventListener('htmx:beforeRequest', function (e) {
    if (e.detail.target === cos) obridor = e.detail.elt;
  });
  document.body.addEventListener('htmx:afterSwap', function (e) {
    if (e.detail.target === cos && !dialeg.open) dialeg.showModal();
  });
  // «No trobat» o error: la pàgina de la fitxa ho explica amb el mateix missatge de sempre.
  document.body.addEventListener('htmx:responseError', function (e) {
    if (e.detail.target === cos && obridor) window.location.href = obridor.href;
  });
  dialeg.addEventListener('click', function (e) {
    // «Tanca» o el fons del diàleg (el <dialog> mateix, no el que té a dins).
    if (e.target === dialeg || e.target.closest('[data-tanca]')) dialeg.close();
  });
  dialeg.addEventListener('close', function () {
    cos.textContent = '';
    if (obridor) obridor.focus();
  });
})();
