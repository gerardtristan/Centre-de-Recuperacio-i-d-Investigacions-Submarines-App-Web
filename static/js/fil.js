/* Comentaris i fitxers (ENC-146, design-system §6.46): «Adjunta fitxers» com a botó al costat de
   «Publica», amb els noms triats a sota. El camp de fitxer de debò continua a sobre, transparent
   (`zm-tria-fitxer`, T-DX-120): el clic, el teclat i el nom accessible són els seus. Sense
   JavaScript, el camp natiu. Fitxer propi (066). */
(function () {
  'use strict';
  document.querySelectorAll('[data-tria-fitxers]').forEach(function (form) {
    var input = form.querySelector('input[type="file"]');
    var names = form.querySelector('[data-tria-noms]');
    form.querySelector('[data-tria-boto]').hidden = false;
    input.parentElement.classList.add('zm-tria-fitxer');
    input.labels[0].classList.add('visualment-amagat');  // el botó ja ho diu a la vista
    input.addEventListener('change', function () {
      names.textContent = Array.prototype.map.call(input.files, function (file) { return file.name; }).join('\n');
    });
  });
})();
