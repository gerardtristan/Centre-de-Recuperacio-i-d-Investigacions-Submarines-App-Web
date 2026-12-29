/* El calendari del camp de data (ENC-170; apps/core/dates.py). dialeg.js obre la finestra amb
   l'enllaç «Obre el calendari»; aquí es tria el dia. Teclat, com a la graella de dates de l'ARIA APG:
   fletxes (un dia o una setmana), Inici i Fi (la setmana), Re Pàg i Av Pàg (el mes) i Retorn. */
(function () {
  'use strict';
  if (window.crisCalendari) return;  // cada camp de la pàgina demana aquest fitxer
  window.crisCalendari = true;
  var opener = null;  // l'enllaç que ha obert la finestra
  var opening = false;
  var picking = false;  // el calendari escriu el dia, i l'hora encara no l'ha triada ningú
  var leaving = false;  // la sessió ha caducat i HTMX és a punt de marxar cap a l'entrada
  var stayed = false;  // ja ho ha preguntat, i qui omple el formulari s'hi ha quedat
  var loading = null;  // el mes que hi ha mentre se'n demana un altre: encara no s'hi pot triar
  var STEPS = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 };

  function part() { return document.querySelector('dialog[open] #calendari-mes'); }
  function field(link) { return document.getElementById(link.dataset.calendari); }

  function unset(input) { return document.getElementById(input.id + '_sense_hora'); }
  function busy() { return loading && loading === part(); }

  // El títol diu per a quin camp és la data.
  function nameField() { part().querySelector('[data-camp]').textContent = opener.dataset.nom + ' · '; }

  function focusDay(day) {
    var now = part().querySelector('[data-dia][tabindex="0"]');
    day = day || now;
    now.tabIndex = -1;
    now.classList.remove('boto-principal');
    day.tabIndex = 0;
    day.classList.add('boto-principal');
    day.focus();
  }

  function load(url, done) {
    var asked = loading = part();
    window.htmx.ajax('GET', url, { source: asked, target: asked, select: '#calendari-mes', swap: 'outerHTML' })
      .catch(function () {})  // sense xarxa: el mes que hi havia es queda
      .then(function () {
        if (loading !== asked) return;
        loading = null;
        if (part()) { nameField(); done(); }
      });
  }

  // El text de sota del camp: la data en paraules, si és festiu i, en un termini, els dies que falten.
  function tell(input) {
    var note = document.getElementById(input.id + '_nota');
    if (!note) return;
    if (input.validity.badInput) {  // només l'hora, o mitja data: el navegador en dona un valor buit
      note.textContent = note.dataset.mitges;
      return;
    }
    var start = document.getElementById(note.dataset.inici);
    window.htmx.ajax('GET', note.dataset.nota, {
      source: note, target: note, swap: 'innerHTML',
      values: { data: input.value, inici: start ? start.value : '', sense_hora: unset(input) ? unset(input).value : '' }
    });
  }

  // Al mòbil, el camp ja obre el selector del telèfon. També als camps que porti l'HTMX.
  function onlyPhonePicker() {
    if (!window.matchMedia('(pointer: coarse)').matches) return;
    document.querySelectorAll('a[data-calendari]').forEach(function (link) { link.parentElement.remove(); });
  }
  onlyPhonePicker();
  document.addEventListener('htmx:load', onlyPhonePicker);

  document.addEventListener('change', function (event) {
    if (unset(event.target)) unset(event.target).value = picking ? '1' : '';
    tell(event.target);
    document.querySelectorAll('[data-nota][data-inici="' + event.target.id + '"]').forEach(function (note) {
      tell(document.getElementById(note.id.replace(/_nota$/, '')));
    });
  });

  // Abans que dialeg.js: el mes del dia que hi ha ara al camp.
  document.addEventListener('click', function (event) {
    var link = event.target.closest('a[data-calendari]');
    if (!link || document.querySelector('a[data-calendari][aria-busy]')) return;
    // En una finestra estreta (o molt ampliada) la graella no hi cap: l'enllaç obre el mes, per consultar-lo.
    var wide = window.matchMedia('(min-width: 36rem)').matches;
    link.toggleAttribute('data-dialeg', wide);
    link.search = (wide ? '?tria=1&data=' : '?data=') + field(link).value.slice(0, 10);
    if (!wide) return;
    if (field(link).validity.badInput) {  // triar un dia n'esborraria l'hora
      event.preventDefault();
      tell(field(link));
      field(link).focus();
      return;
    }
    opener = link;
    opening = true;
  }, true);

  document.addEventListener('focusin', function () {
    if (!opening || !part()) return;
    opening = false;
    nameField();
    setTimeout(function () { focusDay(); });  // dialeg.js encara ha de posar el focus al seu botó
  });

  document.addEventListener('click', function (event) {
    var month = event.target.closest('dialog a[data-mes]');
    var day = event.target.closest('dialog [data-dia]');
    if (month) {
      event.preventDefault();
      if (!busy()) load(month.href, function () { document.getElementById(month.id).focus(); });
    } else if (day && !busy()) {
      var input = field(opener);
      var hour = input.value.split('T')[1];
      picking = !!unset(input) && (!hour || !!unset(input).value);
      input.value = day.dataset.dia + (unset(input) ? 'T' + (hour || '00:00') : '');
      input.dispatchEvent(new Event('change', { bubbles: true }));
      picking = false;
      day.closest('dialog').close();
    }
  });

  document.addEventListener('keydown', function (event) {
    var button = event.target.closest('dialog [data-dia]');
    if (!button || event.ctrlKey || event.altKey || event.metaKey) return;
    if (busy()) {
      if (event.key !== 'Tab' && event.key !== 'Escape') event.preventDefault();
      return;
    }
    var row = button.closest('tr').querySelectorAll('[data-dia]');
    if (event.key in STEPS) {
      var day = new Date(button.dataset.dia + 'T00:00Z');  // en UTC: cap canvi d'hora no salta un dia
      day.setUTCDate(day.getUTCDate() + STEPS[event.key]);
      var iso = day.toISOString().slice(0, 10);
      var there = part().querySelector('[data-dia="' + iso + '"]');
      if (there) focusDay(there);
      else load(opener.pathname + '?tria=1&data=' + iso, focusDay);
    } else if (event.key === 'Home') focusDay(row[0]);
    else if (event.key === 'End') focusDay(row[row.length - 1]);
    else if (event.key === 'PageUp' || event.key === 'PageDown') {
      load(document.getElementById(event.key === 'PageUp' ? 'calendari-abans' : 'calendari-despres').href, focusDay);
    } else return;
    event.preventDefault();
  });

  document.addEventListener('htmx:beforeOnLoad', function (event) {
    if (!event.target.matches('[data-nota], #calendari-mes') || !event.detail.xhr.getResponseHeader('HX-Redirect')) return;
    if (event.target.matches('[data-nota]')) event.target.textContent = '';  // deia el dia d'abans
    if (stayed) event.preventDefault();
    else leaving = true;
  });

  // Si la finestra no es pot carregar o la sessió ha caducat, la pàgina marxaria i es perdria el que s'ha escrit.
  window.addEventListener('beforeunload', function (event) {
    if (leaving || document.querySelector('a[data-calendari][aria-busy]')) event.preventDefault();
    stayed = stayed || leaving;
    leaving = false;
  });
})();
