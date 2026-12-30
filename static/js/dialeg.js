/* Finestra comuna (ENC-169; sistema de disseny §6.39). Dues capes com a màxim: en obrir la segona,
   la primera s'enfonsa. El <dialog> natiu reté el focus i Esc tanca només la de dalt; en tancar,
   el focus torna a qui l'ha obert. Dues maneres d'obrir-la:
   - <a href="…" data-dialeg>: hi porta el tros [data-dialeg-contingut] de la pàgina de confirmació.
   - <details data-dialeg="La pregunta?">: hi porta el que hi ha plegat, i el torna en tancar.
   Sense JavaScript, l'enllaç hi navega i el plegable es desplega. La finestra no és cap control:
   tot ho comprova el servidor. Fitxer propi, cap codi en línia (066). */
(function () {
  'use strict';
  var layers = document.querySelectorAll('dialog.dialeg-comu');
  if (layers.length < 2 || typeof layers[0].showModal !== 'function') return;
  var loading = false;

  // El navegador avisa que una finestra s'ha tancat una mica més tard; si abans se n'obre una altra,
  // la neteja es fa llavors, i l'avís que arriba tard no la buida.
  var pending = new Map();
  function finish(dialog) {
    var end = pending.get(dialog);
    pending.delete(dialog);
    if (end) end();
  }

  function freeLayer() {
    var dialog = !layers[0].open ? layers[0] : !layers[1].open ? layers[1] : null;
    if (dialog) finish(dialog);
    return dialog;
  }

  // Només es perd el que s'ha canviat en una finestra vinguda d'un enllaç: el d'un plegable torna a la
  // pàgina. Es recorda el canvi a la finestra: comparar amb els valors inicials no veu desplegables ni
  // caselles, ni el que el servidor torna a pintar amb el que s'havia escrit.
  function hasTyped(dialog) {
    return dialog.dataset.deEnllac && dialog.dataset.canvis;
  }

  function leave(dialog) {
    var text = dialog.dataset;
    if (!hasTyped(dialog) || !window.crisPregunta(text.sortirPregunta, text.sortirText, text.sortirSi, text.sortirNo,
      function () { dialog.close(); })) dialog.close();
  }

  Array.prototype.forEach.call(layers, function (dialog) {
    dialog.addEventListener('close', function () { if (!dialog.open) finish(dialog); });
    ['input', 'change'].forEach(function (type) {
      dialog.addEventListener(type, function () { dialog.dataset.canvis = 'si'; });
    });
    dialog.addEventListener('cancel', function (event) {
      if (!event.cancelable || !hasTyped(dialog)) return;
      event.preventDefault();
      leave(dialog);
    });
  });

  function show(dialog, opener, restore) {
    var body = dialog.firstElementChild;
    var title = body.querySelector('[data-dialeg-titol], h1, h2, h3');
    if (title) {
      title.id = title.id || 'dialeg-titol-' + dialog.dataset.capa;
      dialog.setAttribute('aria-labelledby', title.id);
    }
    var stay = body.querySelector('[data-tanca]');
    if (!stay) {
      stay = document.createElement('button');
      stay.type = 'button';
      stay.className = 'boto';
      stay.setAttribute('data-tanca', '');
      stay.textContent = dialog.dataset.tancaText;
      body.appendChild(stay);
    }
    stay.hidden = false;
    delete dialog.dataset.enviat;
    delete dialog.dataset.deEnllac;
    delete dialog.dataset.canvis;
    if (dialog === layers[1]) layers[0].classList.add('dialeg-enfonsat');
    pending.set(dialog, function () {
      layers[0].classList.remove('dialeg-enfonsat');
      if (restore) restore();
      body.textContent = '';
      opener.focus();
    });
    dialog.showModal();
    // Un formulari curt comença pel primer camp; amb una acció destructiva, pel botó que no fa res
    // (Retorn en un camp l'enviaria). L'acció destructiva mai no té el focus en obrir.
    var field = !body.querySelector('.boto-perill') &&
      body.querySelector('select, textarea, input:not([type=hidden]):not([type=checkbox]):not([type=radio])');
    (field || stay).focus();
  }

  // Un contingut dins un <template> es posa a la pàgina el primer cop que s'obre
  document.querySelectorAll('details[data-dialeg][hidden]').forEach(function (details) {
    if (details.querySelector(':scope > template')) details.hidden = false;
  });

  function fromDetails(dialog, summary) {
    var details = summary.parentElement;
    var body = dialog.firstElementChild;
    var model = details.querySelector(':scope > template');
    if (model) model.replaceWith(model.content);
    var moved = Array.prototype.filter.call(details.children, function (node) { return node !== summary; });
    var title = document.createElement('h2');
    title.textContent = details.getAttribute('data-dialeg');
    body.appendChild(title);
    moved.forEach(function (node) { body.appendChild(node); });
    show(dialog, summary, function () {
      moved.forEach(function (node) {
        var stay = node.querySelector('[data-tanca]');
        if (stay) stay.hidden = true;
        details.appendChild(node);
      });
    });
  }

  function fromLink(link) {
    if (loading) return;
    loading = true;
    link.setAttribute('aria-busy', 'true');
    fetch(link.href)
      .then(function (response) {
        // Sessió caducada (redirecció), «no trobat» o error: la pàgina ja ho explica.
        if (!response.ok || response.redirected) throw new Error('page');
        return response.text();
      })
      .then(function (html) {
        var part = new DOMParser().parseFromString(html, 'text/html').querySelector('[data-dialeg-contingut]');
        if (!part) throw new Error('part');
        var dialog = freeLayer();  // mentre es carregava se n'ha pogut obrir una altra
        if (!dialog) throw new Error('layer');
        var body = dialog.firstElementChild;
        body.appendChild(document.adoptNode(part));
        part.querySelectorAll('form').forEach(function (form) {
          // Sense acció pròpia, s'enviaria a la pàgina de sota i no a la de confirmació.
          if (!form.getAttribute('action')) form.setAttribute('action', link.href);
        });
        if (window.htmx) window.htmx.process(body);
        show(dialog, link);
        dialog.dataset.deEnllac = 'si';
      })
      .catch(function () { window.location.assign(link.href); })
      .then(function () {
        loading = false;
        link.removeAttribute('aria-busy');
      });
  }

  document.addEventListener('click', function (event) {
    var stay = event.target.closest('dialog.dialeg-comu [data-tanca]');
    if (stay) {
      event.preventDefault();
      leave(stay.closest('dialog'));
      return;
    }
    if (event.defaultPrevented || event.button || event.ctrlKey || event.metaKey || event.shiftKey) return;
    var link = event.target.closest('a[data-dialeg]');
    var summary = event.target.closest('details[data-dialeg] > summary');
    var dialog = (link || summary) && freeLayer();
    if (!dialog) return;
    event.preventDefault();
    if (summary) fromDetails(dialog, summary);
    else fromLink(link);
  });

  // Una pregunta des d'un altre guió (per exemple, tancar una pestanya amb canvis sense desar):
  // retorna fals si no hi pot haver finestra, i qui la crida decideix.
  window.crisPregunta = function (question, text, yes, no, confirmed) {
    var opener = document.activeElement;  // abans de la neteja de freeLayer, que mou el focus
    var dialog = freeLayer();
    if (!dialog) return false;
    var body = dialog.firstElementChild;
    function add(parent, tag, content, className) {
      var node = document.createElement(tag);
      if (content) node.textContent = content;
      if (className) node.className = className;
      return parent.appendChild(node);
    }
    add(body, 'h2', question);
    add(body, 'p', text);
    var actions = add(body, 'div', '', 'accions');
    var stay = add(actions, 'button', no, 'boto');
    stay.type = 'button';
    stay.setAttribute('data-tanca', '');
    var go = add(actions, 'button', yes, 'boto boto-perill');
    go.type = 'button';
    go.addEventListener('click', function () { dialog.close(); confirmed(); }, { once: true });
    show(dialog, opener);
    return true;
  };

  // Dos clics seguits fan una sola acció.
  document.addEventListener('submit', function (event) {
    var dialog = event.target.closest('dialog.dialeg-comu');
    if (!dialog) return;
    if (dialog.dataset.enviat) event.preventDefault();
    else dialog.dataset.enviat = 'si';
  });
})();
