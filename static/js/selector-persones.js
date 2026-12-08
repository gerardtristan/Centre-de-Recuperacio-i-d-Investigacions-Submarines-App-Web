// Selector de persones amb cerca (T-DX-205, P-880 = B, decisió 112; design-system §6.32). Cerca per POST (T-M02-62).
// Només és la interfície: el mínim de 3 lletres o el número, els 10 resultats i el permís els aplica el servidor.
// Aquí no se cerca res abans de 3 lletres o d'un número, perquè no surti cap llista abans d'escriure.
(function () {
  'use strict';
  var MINIM = 3;
  var ESPERA = 300; // ms després de l'última tecla

  function prou(text) { return /^\d+$/.test(text) || text.length >= MINIM; }

  // El testimoni CSRF del formulari que conté el selector; si no n'hi ha, la galeta de Django.
  function testimoni(sel) {
    var form = sel.closest('form');
    var camp = form && form.querySelector('input[name="csrfmiddlewaretoken"]');
    if (camp) return camp.value;
    var galeta = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return galeta ? decodeURIComponent(galeta[1]) : '';
  }

  document.querySelectorAll('[data-selector-persones]').forEach(function (sel) {
    var consulta = sel.querySelector('[data-sp-consulta]');
    var resultats = sel.querySelector('[data-sp-resultats]');
    var valor = sel.querySelector('[data-sp-valor]');
    var triada = sel.querySelector('[data-sp-triada]');
    var cerca = sel.querySelector('[data-sp-cerca]');
    var drecera = sel.querySelector('[data-sp-drecera]');
    var treu = sel.querySelector('[data-sp-treu]');
    var temps = null;
    var ctrl = null;

    function estat(nom) {
      resultats.replaceChildren(sel.querySelector('template[data-sp-estat="' + nom + '"]').content.cloneNode(true));
    }

    function atura() {
      clearTimeout(temps);
      if (ctrl) ctrl.abort();
      ctrl = null;
    }

    function busca() {
      atura();
      var text = consulta.value.trim();
      if (!prou(text)) { resultats.replaceChildren(); return; }
      var aquest = ctrl = new AbortController();
      estat('carregant');
      // POST amb CSRF (P-895, decisió 113): el text no queda a l'adreça ni als registres d'accés
      fetch(sel.dataset.url, {
        method: 'POST', body: new URLSearchParams({ q: text }),
        credentials: 'same-origin', redirect: 'manual', signal: aquest.signal,
        headers: { 'X-Requested-With': 'fetch', 'X-CSRFToken': testimoni(sel) }
      }).then(function (r) {
        if (ctrl !== aquest) return; // una cerca més nova ja ha començat
        if (r.type === 'opaqueredirect' || r.status === 401) return estat('sessio');
        if (r.status === 403) return estat('denegat');
        if (!r.ok) return estat('error');
        return r.text().then(function (html) { if (ctrl === aquest) resultats.innerHTML = html; }); // fragment del nostre servidor, ja escapat
      }).catch(function (e) {
        if (e.name !== 'AbortError' && ctrl === aquest) estat('error');
      });
    }

    function tria(id, nom, numero) {
      atura();
      valor.value = id;
      sel.querySelector('[data-sp-nom]').textContent = nom;
      sel.querySelector('[data-sp-numero]').textContent = numero || '';
      sel.querySelector('[data-sp-treu-nom]').textContent = ' ' + nom;
      triada.hidden = false;
      cerca.hidden = true;
      if (drecera) drecera.hidden = true;
      resultats.replaceChildren();
      treu.focus();
    }

    consulta.addEventListener('input', function () {
      atura();
      temps = setTimeout(busca, ESPERA);
    });
    consulta.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { e.preventDefault(); busca(); } // Enter busca, no envia el formulari
    });
    resultats.addEventListener('click', function (e) {
      var b = e.target.closest('[data-sp-tria]');
      if (b) tria(b.dataset.id, b.dataset.nom, b.dataset.numero);
    });
    if (drecera) {
      drecera.addEventListener('click', function (e) {
        var b = e.target.closest('[data-sp-jo]');
        if (b) tria(b.dataset.id, b.dataset.nom, b.dataset.numero);
      });
    }
    treu.addEventListener('click', function () {
      valor.value = '';
      triada.hidden = true;
      cerca.hidden = false;
      if (drecera) drecera.hidden = false;
      consulta.value = '';
      resultats.replaceChildren();
      consulta.focus();
    });
  });
})();
