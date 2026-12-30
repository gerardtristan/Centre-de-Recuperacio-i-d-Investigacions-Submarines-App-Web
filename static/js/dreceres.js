/* Dreceres de l'inici (ENC-154; design-system §6.52): ordenar arrossegant. En deixar anar, s'envia
   l'ordre sencer i el servidor el torna a comprovar. Sense JavaScript (i al tacte) es fa amb els
   botons «Amunt» i «Avall». Fitxer propi, cap codi en línia (066). */
(function () {
  'use strict';
  var formulari = document.querySelector('[data-dreceres-ordre]');
  if (!formulari) return;
  var llista = document.querySelector('.dreceres-llista');
  var arrossegada = null;
  var abans = '';

  function ordre() {
    return Array.prototype.map.call(llista.querySelectorAll('li[data-id]'), function (li) { return li.dataset.id; }).join(',');
  }

  llista.querySelectorAll('li[data-id]').forEach(function (li) { li.draggable = true; });
  llista.addEventListener('dragstart', function (e) {
    arrossegada = e.target.closest('li[data-id]');
    if (!arrossegada) return;
    abans = ordre();
    e.dataTransfer.effectAllowed = 'move';
    e.dataTransfer.setData('text/plain', arrossegada.dataset.id); // el Firefox no arrossega sense dades
    arrossegada.classList.add('es-arrossega');
  });
  llista.addEventListener('dragover', function (e) {
    if (!arrossegada) return;
    e.preventDefault();
    var sobre = e.target.closest('li[data-id]');
    if (!sobre || sobre === arrossegada) return;
    var caixa = sobre.getBoundingClientRect();
    llista.insertBefore(arrossegada, e.clientX > caixa.left + caixa.width / 2 ? sobre.nextSibling : sobre);
  });
  llista.addEventListener('drop', function (e) { if (arrossegada) e.preventDefault(); });
  llista.addEventListener('dragend', function () {
    if (!arrossegada) return;
    arrossegada.classList.remove('es-arrossega');
    arrossegada = null;
    var ara = ordre();
    if (ara === abans) return;
    ara.split(',').forEach(function (id) {
      var camp = document.createElement('input');
      camp.type = 'hidden';
      camp.name = 'id';
      camp.value = id;
      formulari.appendChild(camp);
    });
    formulari.submit();
  });
})();
