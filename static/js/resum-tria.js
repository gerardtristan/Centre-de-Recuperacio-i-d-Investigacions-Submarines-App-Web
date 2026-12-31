/* El resum de la inscripció s'omple mentre es tria (P-1421 C, decisió 142; design-system §6.47): cada
   material amb resposta, amb les paraules del resum final. No calcula cap import ni envia res: el que
   val és el formulari. Sense JavaScript, el resum surt com sempre. */
(function () {
  'use strict';
  document.querySelectorAll('[data-resum-tria]').forEach(function (resum) {
    var form = resum.closest('form');
    var d = resum.dataset;
    var abans = null; // el que s'hi veu: només es mou la fila que hi entra

    function mida(id) {
      var talla = form.elements['size_' + id];
      var camp = talla || form.elements['litres_' + id];
      var valor = camp ? camp.value.trim() : '';
      return valor && ' · ' + (talla ? d.talla : d.litres).replace('%s', function () { return valor; });
    }
    function fila(nom, text, nova) {
      var div = document.createElement('div');
      var dt = document.createElement('dt'), dd = document.createElement('dd');
      if (nova) div.className = 'es-nova';
      dt.textContent = nom;
      dd.textContent = text;
      div.append(dt, dd);
      return div;
    }
    function omple() {
      var ara = {}, files = [];
      form.querySelectorAll('input[name^="need_"]:checked, input[name="opcional"]:checked').forEach(function (tria) {
        var opcional = tria.name === 'opcional';
        var id = opcional ? tria.value : tria.name.slice(5);
        ara[id] = d[opcional ? 'vol' : tria.value] + mida(id);
        files.push(fila(tria.dataset.nom, ara[id], abans && !(id in abans)));
      });
      if (abans && JSON.stringify(ara) === JSON.stringify(abans)) return; // «input» i «change» arriben junts
      resum.replaceChildren.apply(resum, files);
      abans = ara;
    }
    form.addEventListener('input', omple);
    form.addEventListener('change', omple); // «Ho porto tot» només envia aquest
    omple();
  });
})();
