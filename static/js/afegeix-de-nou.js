/* «Afegeix-ne un de nou» als desplegables de catàleg (ENC-126; apps/core/quick_add.py).
   L'enllaç de sota del desplegable passa a ser-ne l'última opció, que obre la finestra comuna. En
   tancar, dialeg.js torna el focus a l'enllaç, i l'enllaç el passa al desplegable. */
(function () {
  'use strict';
  if (window.crisAfegeix) return;  // cada desplegable de la pàgina demana aquest fitxer
  window.crisAfegeix = true;
  var ADD = '__afegeix';
  var opener = null;  // l'enllaç del desplegable que ha obert la finestra

  function selectOf(link) { return link.parentElement.previousElementSibling; }

  function dress(link) {
    if (link.hasAttribute('data-dialeg')) return;  // ja ho és
    var select = selectOf(link);
    var chosen = select.value;
    var moving = false;  // amb la llista tancada, les fletxes canvien el valor: no obren res
    link.href = link.dataset.afegeix;
    link.setAttribute('data-dialeg', '');
    link.tabIndex = -1;
    link.parentElement.classList.add('visualment-amagat');
    link.addEventListener('focus', function () { select.focus(); });
    link.addEventListener('click', function () { opener = link; });
    select.appendChild(document.createElement('hr'));
    select.add(new Option('+ ' + link.textContent, ADD));
    select.addEventListener('focus', function () { chosen = select.value; });
    select.addEventListener('keydown', function (event) {
      moving = /^(Arrow|Page|End)/.test(event.key);
      setTimeout(function () { moving = false; });
    });
    select.addEventListener('keyup', function () { moving = false; });  // el rellotge pot anar tard
    // En captura: si l'opció és la d'afegir, ningú més (l'HTMX del formulari) no veu cap canvi.
    select.addEventListener('change', function (event) {
      if (select.value !== ADD) {
        chosen = select.value;
        return;
      }
      event.stopImmediatePropagation();
      select.value = chosen;
      if (!moving) link.click();
    }, true);
  }

  function dressAll() { document.querySelectorAll('a[data-afegeix]').forEach(dress); }
  dressAll();
  document.addEventListener('htmx:load', dressAll);  // i els que porti l'HTMX

  // Si la finestra no es pot carregar o la sessió caduca en desar, la pàgina marxaria i es perdria
  // el que s'ha escrit al formulari: el navegador ho pregunta abans.
  window.addEventListener('beforeunload', function (event) {
    if (document.querySelector('a[data-afegeix][aria-busy], dialog[open] #dialeg-afegeix-titol')) event.preventDefault();
  });

  function choose(item, from) {
    var dialog = from.closest('dialog');
    if (!dialog || !opener) {  // la pàgina sola, sense cap desplegable a sota
      window.location.assign(item.cataleg);
      return;
    }
    // També als altres desplegables del mateix catàleg: l'element nou ja s'hi pot triar.
    document.querySelectorAll('a[data-afegeix]').forEach(function (link) {
      var select = selectOf(link);
      var there = Array.prototype.some.call(select.options, function (o) { return o.value === item.id; });
      if (link.href === opener.href && !there) {
        select.insertBefore(new Option(item.nom, item.id), select.querySelector('hr'));
      }
    });
    var target = selectOf(opener);
    target.value = item.id;
    target.dispatchEvent(new Event('change', { bubbles: true }));
    dialog.close();
  }

  document.addEventListener('cataleg-afegit', function (event) { choose(event.detail, event.target); });
  document.addEventListener('click', function (event) {
    var button = event.target.closest('[data-afegeix-tria]');
    if (button) choose(button.dataset, button);
  });
})();
