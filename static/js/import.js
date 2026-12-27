/* Camps d'import (ENC-163). En sortir del camp, «45» passa a «45,00» i «1234,5» a «1.234,50».
   Només dona format: qui llegeix i valida l'import és el servidor (apps/core/money.py). El que no
   s'entén es queda com s'ha escrit. Mentre s'escriu no es toca res: el cursor no es mou. */
(function () {
  'use strict';
  var AMOUNT = /^(?:([1-9]\d{0,2}(?:(?:\.\d{3})+|(?:[ \u00a0\u202f]\d{3})+)|\d+)(?:,(\d{1,2}))?|(\d+)\.(\d{1,2}))$/;

  function format(text) {
    var compact = text.replace(/^[€\s]+|[€\s]+$/g, '');  // només a les puntes
    var sign = /^[-−]/.test(compact) ? '-' : '';
    var match = AMOUNT.exec(compact.slice(sign.length).trimStart());
    if (!match) return text;
    var units = (match[1] || match[3]).replace(/[.\s]/g, '').replace(/^0+(?=\d)/, '');
    var cents = ((match[2] || match[4] || '') + '00').slice(0, 2);
    return sign + units.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + ',' + cents;
  }

  // Delegat al document: també val per als camps que porta l'HTMX.
  document.addEventListener('change', function (event) {
    var field = event.target;
    if (field.matches && field.matches('input[data-import]')) field.value = format(field.value);
  });
})();
