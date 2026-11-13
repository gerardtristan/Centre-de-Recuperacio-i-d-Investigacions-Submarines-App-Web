/* Passar llista sense cobertura (T-M02-16; CA-M02-17).

   Cada marca és un POST petit que HTMX envia sol. Si la petició no arriba al servidor (sense
   cobertura), la fila mostra «Pendent d'enviar» i la marca es torna a enviar sola quan torna la
   connexió, i cada pocs segons mentrestant. Només es guarda l'última marca de cada persona, i el
   servidor és idempotent: reenviar-la no duplica res.

   Res no es desa al dispositiu: la cua viu a la memòria de la pàgina. Si es tanca la pàgina amb
   marques pendents, el navegador avisa. */
(function () {
  'use strict';

  var zona = document.querySelector('[data-passar-llista]');
  if (!zona || !window.htmx) { return; }

  var text = zona.getAttribute('data-pendent');
  var pendents = {};  /* id de la inscripció -> { url, valors, desti } */
  var REINTENT_MS = 8000;

  function marcaPendent(fila) {
    var cel = fila.querySelector('[data-estat-marca]');
    if (!cel) { return; }
    cel.innerHTML = '';
    var estat = document.createElement('span');
    estat.className = 'estat estat-avis';
    estat.setAttribute('role', 'status');
    estat.setAttribute('data-pendent-enviar', '');
    var icona = document.createElement('span');
    icona.setAttribute('aria-hidden', 'true');
    icona.textContent = '!';
    estat.appendChild(icona);
    estat.appendChild(document.createTextNode(' ' + text));
    cel.appendChild(estat);
  }

  function valorsDe(detall) {
    var valors = {};
    var parametres = detall.requestConfig && detall.requestConfig.parameters;
    if (parametres) {
      Object.keys(parametres).forEach(function (clau) { valors[clau] = parametres[clau]; });
    }
    return valors;
  }

  document.body.addEventListener('htmx:sendError', function (e) {
    var formulari = e.detail.elt && e.detail.elt.closest('form[data-marca]');
    if (!formulari) { return; }
    var id = formulari.getAttribute('data-marca');
    pendents[id] = {
      url: formulari.getAttribute('hx-post'),
      valors: valorsDe(e.detail),
      desti: '#fila-' + id
    };
    marcaPendent(document.getElementById('fila-' + id));
  });

  /* Una marca que sí que arriba deixa de ser pendent (la fila nova ja ve del servidor). */
  document.body.addEventListener('htmx:afterRequest', function (e) {
    var desti = e.detail.target;
    if (e.detail.successful && desti && desti.id && desti.id.indexOf('fila-') === 0) {
      delete pendents[desti.id.slice(5)];
    }
  });

  function reenvia() {
    Object.keys(pendents).forEach(function (id) {
      var marca = pendents[id];
      window.htmx.ajax('POST', marca.url, {
        target: marca.desti,
        swap: 'outerHTML',
        values: marca.valors
      }).then(function () {
        if (!document.querySelector(marca.desti + ' [data-pendent-enviar]')) {
          delete pendents[id];
        }
      }, function () { /* encara sense cobertura: es tornarà a provar */ });
    });
  }

  window.addEventListener('online', reenvia);
  window.setInterval(function () {
    if (Object.keys(pendents).length) { reenvia(); }
  }, REINTENT_MS);

  window.addEventListener('beforeunload', function (e) {
    if (Object.keys(pendents).length) { e.preventDefault(); e.returnValue = ''; }
  });
}());
