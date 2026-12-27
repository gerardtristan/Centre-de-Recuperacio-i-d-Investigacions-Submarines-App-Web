/* Llista emergent «Exporta» del llistat de socis (T-M01-15). Millora progressiva d'un <details>
   natiu: sense JavaScript, s'obre i es tanca amb el botó, com fins ara. Amb JavaScript, també es
   tanca amb Esc (el focus torna a «Exporta»), amb un clic fora i quan el focus en surt amb Tab o
   Maj+Tab. Escolta el document: també val per a un menú que ha posat l'HTMX (ENC-120). Fitxer
   propi, cap codi en línia ni cap petició externa. */
(function () {
  'use strict';
  var OBERT = 'details.menu-exporta[open]';

  document.addEventListener('keydown', function (event) {
    var menu = event.key === 'Escape' && event.target.closest(OBERT);
    if (!menu) return;
    event.preventDefault();
    menu.open = false;
    menu.querySelector('summary').focus();
  });

  // El focus surt de la llista (Tab, Maj+Tab o un clic en un altre element): es tanca.
  document.addEventListener('focusout', function (event) {
    var menu = event.target.closest(OBERT);
    if (menu && event.relatedTarget && !menu.contains(event.relatedTarget)) menu.open = false;
  });

  // Un clic fora (també en una zona que no pot rebre el focus): es tanca.
  document.addEventListener('click', function (event) {
    document.querySelectorAll(OBERT).forEach(function (menu) {
      if (!menu.contains(event.target)) menu.open = false;
    });
  });
})();
