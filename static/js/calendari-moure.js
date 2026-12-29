/* ENC-165 (c): arrossegar una activitat a un altre dia obre el mateix que «Canvia de data», amb el dia
   ja triat. No desa res. En pantalla tàctil o sense JavaScript, hi ha l'enllaç. Fitxer propi (066). */
(function () {
  'use strict';
  document.querySelectorAll('.cartelera').forEach(function (month) {
    var card = null;
    function receiver(event) {
      var day = card && event.target.closest('[data-dia]');
      return day && !day.contains(card) ? day : null;
    }
    function light(day) {
      month.querySelectorAll('.es-receptor').forEach(function (other) { other.classList.remove('es-receptor'); });
      if (day) day.classList.add('es-receptor');
    }
    month.addEventListener('dragstart', function (event) {
      card = event.target.closest('[data-moure]');
      if (card) event.dataTransfer.setData('text/plain', '');  // el Firefox no arrossega sense dades
    });
    month.addEventListener('dragover', function (event) {
      var day = receiver(event);
      light(day);
      if (day) event.preventDefault();
    });
    month.addEventListener('drop', function (event) {
      var day = receiver(event);
      if (!day) return;
      event.preventDefault();
      var link = card.querySelector('.cartelera-moure');
      var href = link.getAttribute('href');
      var url = new URL(href, window.location.href);
      url.searchParams.set('data', day.dataset.dia);
      link.href = url.href;
      link.click();  // la finestra comuna (dialeg.js) llegeix l'adreça en aquest moment
      link.setAttribute('href', href);
    });
    month.addEventListener('dragend', function () { light(null); card = null; });
  });
})();
