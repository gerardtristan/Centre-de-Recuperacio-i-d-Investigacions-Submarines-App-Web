/* El calendari del camp de data (ENC-170; apps/core/dates.py). dialeg.js obre la finestra amb
   l'enllaç «Obre el calendari»; aquí es tria el dia. Teclat, com a la graella de dates de l'ARIA APG:
   fletxes (un dia o una setmana), Inici i Fi (la setmana), Re Pàg i Av Pàg (el mes) i Retorn. */
(function () {
  'use strict';
  if (window.crisCalendari) return;  // cada camp de la pàgina demana aquest fitxer
  window.crisCalendari = true;
  var opener = null;  // l'enllaç que ha obert la finestra
  var opening = false;
  var STEPS = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 };

  function part() { return document.querySelector('dialog[open] #calendari-mes'); }
  function field(link) { return document.getElementById(link.dataset.calendari); }

  function focusDay(day) {
    var now = part().querySelector('[data-dia][tabindex="0"]');
    day = day || now;
    now.tabIndex = -1;
    now.classList.remove('boto-principal');
    day.tabIndex = 0;
    day.classList.add('boto-principal');
    day.focus();
  }

  function load(url) {
    return window.htmx.ajax('GET', url, { source: part(), target: part(), select: '#calendari-mes', swap: 'outerHTML' });
  }

  // El text de sota del camp: la data en paraules, si és festiu i, en un termini, els dies que falten.
  function tell(input) {
    var note = document.getElementById(input.id + '_nota');
    if (!note) return;
    var start = document.getElementById(note.dataset.inici);
    window.htmx.ajax('GET', note.dataset.nota, {
      source: note, target: note, swap: 'innerHTML',
      values: { data: input.value, inici: start ? start.value : '' }
    });
  }

  // Al mòbil, el camp ja obre el selector del telèfon.
  if (window.matchMedia('(pointer: coarse)').matches) {
    document.querySelectorAll('a[data-calendari]').forEach(function (link) { link.parentElement.remove(); });
  }

  document.addEventListener('change', function (event) {
    tell(event.target);
    document.querySelectorAll('[data-nota][data-inici="' + event.target.id + '"]').forEach(function (note) {
      tell(document.getElementById(note.id.replace(/_nota$/, '')));
    });
  });

  // Abans que dialeg.js: el mes del dia que hi ha ara al camp.
  document.addEventListener('click', function (event) {
    var link = event.target.closest('a[data-calendari]');
    if (!link) return;
    // En una finestra estreta (o molt ampliada) la graella no hi cap: l'enllaç obre el mes, per consultar-lo.
    var wide = window.matchMedia('(min-width: 36rem)').matches;
    link.toggleAttribute('data-dialeg', wide);
    link.search = (wide ? '?tria=1&data=' : '?data=') + field(link).value.slice(0, 10);
    if (!wide) return;
    opener = link;
    opening = true;
  }, true);

  document.addEventListener('focusin', function () {
    if (!opening || !part()) return;
    opening = false;
    setTimeout(function () { focusDay(); });  // dialeg.js encara ha de posar el focus al seu botó
  });

  document.addEventListener('click', function (event) {
    var month = event.target.closest('dialog a[data-mes]');
    var day = event.target.closest('dialog [data-dia]');
    if (month) {
      event.preventDefault();
      load(month.href).then(function () { document.getElementById(month.id).focus(); });
    } else if (day) {
      var input = field(opener);
      var hour = input.type === 'datetime-local' ? 'T' + (input.value.slice(11) || '00:00') : '';
      input.value = day.dataset.dia + hour;
      input.dispatchEvent(new Event('change', { bubbles: true }));
      day.closest('dialog').close();
    }
  });

  document.addEventListener('keydown', function (event) {
    var button = event.target.closest('dialog [data-dia]');
    if (!button || event.ctrlKey || event.altKey || event.metaKey) return;
    var row = button.closest('tr').querySelectorAll('[data-dia]');
    if (event.key in STEPS) {
      var day = new Date(button.dataset.dia + 'T00:00Z');  // en UTC: cap canvi d'hora no salta un dia
      day.setUTCDate(day.getUTCDate() + STEPS[event.key]);
      var iso = day.toISOString().slice(0, 10);
      var there = part().querySelector('[data-dia="' + iso + '"]');
      if (there) focusDay(there);
      else load(opener.pathname + '?tria=1&data=' + iso).then(function () { focusDay(); });
    } else if (event.key === 'Home') focusDay(row[0]);
    else if (event.key === 'End') focusDay(row[row.length - 1]);
    else if (event.key === 'PageUp' || event.key === 'PageDown') {
      load(document.getElementById(event.key === 'PageUp' ? 'calendari-abans' : 'calendari-despres').href)
        .then(function () { focusDay(); });
    } else return;
    event.preventDefault();
  });

  // Si la finestra no es pot carregar, la pàgina marxaria i es perdria el que s'ha escrit.
  window.addEventListener('beforeunload', function (event) {
    if (document.querySelector('a[data-calendari][aria-busy]')) event.preventDefault();
  });
})();
