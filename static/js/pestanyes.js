/* Pestanyes d'enllaços (T-DX-115; design-system §5.3, «Pestanyes»): si la tira no hi cap (a 320 px,
   els panells del dashboard), en obrir la pàgina es desplaça fins a la pestanya actual, perquè es
   vegi on s'és. Només mou la tira, no la pàgina. Sense JavaScript, la tira comença per l'esquerra. */
(function () {
  'use strict';
  document.querySelectorAll('nav.pestanyes').forEach(function (tira) {
    var actual = tira.querySelector('[aria-current="page"]');
    if (!actual || tira.scrollWidth <= tira.clientWidth) return;
    var t = tira.getBoundingClientRect(), a = actual.getBoundingClientRect();
    tira.scrollLeft += (a.left - t.left) - (t.width - a.width) / 2;
  });
})();
