/* «Ho porto tot» (ENC-180 e; design-system §6.49): marca tots els obligatoris com a «El porto». No
   toca els opcionals ni envia res, i cada material es pot canviar després. */
(function () {
  'use strict';
  document.querySelectorAll('[data-porto-tot]').forEach(function (bar) {
    var button = bar.querySelector('button');
    var said = bar.querySelector('[role="status"]');
    bar.hidden = false;
    button.addEventListener('click', function () {
      button.form.querySelectorAll('input[name^="need_"][value="own"]').forEach(function (own) {
        if (own.checked) return;
        own.checked = true;
        own.dispatchEvent(new Event('change', { bubbles: true }));
      });
      said.textContent = '';  // buit i, tot seguit, ple: si es torna a prémer, es torna a llegir
      setTimeout(function () { said.textContent = bar.dataset.portoTot; }, 50);
    });
  });
})();
