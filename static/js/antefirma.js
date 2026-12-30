/* Signatures de correu (ENC-168; design-system §6.53), adaptació d'Antefirma: la signatura s'arma al
   navegador i es copia. Res no s'envia ni es desa. Els estils en línia són només al text copiat,
   per als programes de correu; la pàgina es pinta amb classes. */
(() => {
  'use strict';
  const root = document.querySelector('[data-antefirma]');
  if (!root) return;
  const card = root.querySelector('[data-af-signatura]');
  const box = root.querySelector('[data-af-linies]');
  const status = root.querySelector('[data-af-estat]');
  const codeButton = root.querySelector('[data-af-codi]');
  const codeBlock = root.querySelector('#af-codi');
  const codeText = codeBlock.querySelector('textarea');
  const field = (key) => root.querySelector(`[data-af="${key}"]`);
  const value = (key) => field(key).value.replace(/\s+/g, ' ').trim();
  const chosen = (name) => root.querySelector(`input[name="${name}"]:checked`).value;
  const escape = (text) => text.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
  let shown = null; // claus de les línies pintades; null: encara no s'ha pintat

  // Les línies, en ordre: [clau, [[text, enllaç], …]]. Una línia sense text no hi és.
  function lines() {
    const email = value('correu');
    const who = [['nom', value('nom')], ['carrec', value('carrec')]];
    const area = [value('area'), 'C.R.I.S.'].filter(Boolean).join(' · ');
    const contact = [[email, email && `mailto:${email}`], [value('telefon')],
      [root.dataset.web, `https://${root.dataset.web}`]].filter(([text]) => text);
    const all = chosen('plantilla') === 'compacta'
      ? [['nom', [[[...who.map(([, t]) => t), area].filter(Boolean).join(' · ')]]]]
      : [...who.map(([key, text]) => [key, [[text]]]), ['area', [[area]]]];
    all.push(['contacte', contact], ['adreca', [[value('adreca')]]]);
    return all.filter(([, parts]) => parts.some(([text]) => text));
  }

  const plain = () => lines().map(([, parts]) => parts.map(([text]) => text).join(' · ')).join('\n');

  function html() {
    const token = chosen('color') === 'accent' ? '--llauto' : '--posidonia';
    const color = getComputedStyle(document.documentElement).getPropertyValue(token).trim();
    const template = chosen('plantilla');
    const side = template === 'compacta' ? 40 : 72;
    const styles = { nom: 'font-weight:bold;', carrec: 'font-weight:bold;', contacte: 'font-size:12px;', adreca: 'font-size:12px;' };
    const rows = lines().map(([key, parts]) => `<div style="${styles[key] || ''}">${parts.map(([text, href]) => (
      href ? `<a href="${escape(href)}">${escape(text)}</a>` : escape(text))).join(' · ')}</div>`).join('');
    const table = template === 'classica' ? `border-top:3px solid ${color};` : '';
    const cell = template === 'linia' ? `border-left:3px solid ${color};` : '';
    // Sense color de lletra: la del programa de correu es llegeix en clar i en fosc.
    return `<table cellpadding="0" cellspacing="0" role="presentation" style="border-collapse:collapse;font-family:Arial,sans-serif;font-size:13px;line-height:1.5;${table}"><tr>`
      + `<td style="padding:8px 12px 0 0;vertical-align:middle;"><img src="${escape(root.dataset.logo)}" width="${side}" height="${side}" alt="${escape(root.dataset.alt)}"></td>`
      + `<td style="padding:8px 0 0 12px;vertical-align:middle;${cell}">${rows}</td></tr></table>`;
  }

  // Torna a fer l'animació d'una classe: el gest passa una sola vegada per canvi.
  function play(element, name) {
    element.classList.remove(name);
    void element.offsetWidth;
    element.classList.add(name);
  }

  function paint(changedLook) {
    const now = lines();
    box.replaceChildren(...now.map(([key, parts]) => {
      const line = document.createElement('p');
      line.className = `antefirma-${key}`;
      line.textContent = parts.map(([text]) => text).join(' · ');
      if (shown && !shown.includes(key)) line.classList.add('antefirma-nova'); // s'escriu
      return line;
    }));
    shown = now.map(([key]) => key);
    card.dataset.plantilla = chosen('plantilla');
    card.dataset.color = chosen('color');
    card.classList.remove('antefirma-signada');
    if (changedLook) play(card, 'antefirma-entra');
    status.textContent = '';
    if (!codeBlock.hidden) codeText.value = html();
  }

  function showCode(open) {
    codeBlock.hidden = !open;
    codeButton.setAttribute('aria-expanded', String(open));
    if (open) codeText.value = html();
  }

  async function copy(mode) {
    if (!field('correu').checkValidity()) {
      status.textContent = root.dataset.correu;
      field('correu').focus();
      return;
    }
    const text = plain();
    try {
      if (mode === 'format') {
        await navigator.clipboard.write([new ClipboardItem({
          'text/html': new Blob([html()], { type: 'text/html' }),
          'text/plain': new Blob([text], { type: 'text/plain' }),
        })]);
      } else {
        await navigator.clipboard.writeText(text);
      }
    } catch (error) {
      showCode(true);
      status.textContent = root.dataset.error;
      codeText.select();
      return;
    }
    status.textContent = root.dataset[mode];
    play(card, 'antefirma-signada'); // la rúbrica
  }

  root.addEventListener('input', (event) => paint(event.target.type === 'radio'));
  root.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button) return;
    if (button.dataset.afCopia) copy(button.dataset.afCopia);
    else if (button === codeButton) showCode(codeBlock.hidden);
  });
  paint(false);
})();
