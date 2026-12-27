/* «Afegeix-ne un de nou» als desplegables de catàleg (ENC-126; apps/core/quick_add.py).
   L'enllaç de sota del desplegable passa a ser-ne l'última opció. Triar-la no canvia el valor: obre
   la finestra comuna (dialeg.js) i, en desar, l'element nou queda triat i la resta del formulari no
   es toca. En tancar, dialeg.js torna el focus a l'enllaç, i l'enllaç el passa al desplegable.
   Sense JavaScript, l'enllaç porta al catàleg. Fitxer propi, cap codi en línia (066). */
(function () {
  'use strict';
  if (window.crisAfegeix) return;  // cada desplegable de la pàgina demana aquest fitxer
  window.crisAfegeix = true;
  var ADD = '__afegeix';
  var links = Array.prototype.slice.call(document.querySelectorAll('a[data-afegeix]'));
  var opener = null;  // l'enllaç del desplegable que ha obert la finestra

  function selectOf(link) { return link.parentElement.previousElementSibling; }

  links.forEach(function (link) {
    var select = selectOf(link);
    var chosen = select.value;
    link.href = link.dataset.afegeix;
    link.setAttribute('data-dialeg', '');
    link.tabIndex = -1;
    link.parentElement.classList.add('visualment-amagat');
    link.addEventListener('focus', function () { select.focus(); });
    select.appendChild(document.createElement('hr'));
    select.add(new Option('+ ' + link.textContent, ADD));
    select.addEventListener('focus', function () { chosen = select.value; });
    select.addEventListener('change', function () {
      if (select.value !== ADD) {
        chosen = select.value;
        return;
      }
      select.value = chosen;
      opener = link;
      link.click();
    });
  });

  function choose(item, from) {
    var dialog = from.closest('dialog');
    if (!dialog || !opener) {  // la pàgina sola, sense cap desplegable a sota
      window.location.assign(item.cataleg);
      return;
    }
    // També als altres desplegables del mateix catàleg: l'element nou ja s'hi pot triar.
    links.forEach(function (link) {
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
