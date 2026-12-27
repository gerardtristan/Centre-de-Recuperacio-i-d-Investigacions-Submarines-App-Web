// Escriure sobre la pàgina (ENC-159, decisió 134), des de la finestra de l'editor: obre els textos
// del bloc triat a la vista prèvia (escriu-text.js) i posa el que s'hi escriu al camp del formulari.
// A partir d'aquí, tot és d'editor-web.js: desat automàtic, conflictes i connexió perduda.
window.escriuWeb = function (preview, dirty) {
  "use strict";
  var live = null; // { node, text, copy, old }: el bloc obert i com el pinta el servidor
  var writing = false;

  function field(name) {
    var form = document.querySelector("[data-desat-auto]");
    return form && form.elements.namedItem(name);
  }
  function write(name, value) {
    field(name).value = value;
    writing = true;
    field(name).dispatchEvent(new Event("input", { bubbles: true })); // queda pendent de desar
    writing = false;
  }
  function close() {
    var was = live;
    live = null;
    if (!was || !was.node.isConnected) return; // o el servidor ja l'ha tornat a pintar
    was.copy.setAttribute("data-bloc", was.node.getAttribute("data-bloc"));
    was.copy.toggleAttribute("data-triat", was.node.hasAttribute("data-triat"));
    was.node.replaceWith(was.copy);
  }
  // Fins que es torna a obrir, no s'hi pot escriure.
  function stop() {
    if (!live) return;
    live.old = true;
    live.text.stop();
  }
  // Si s'escriu al formulari, el que es veu a la pàgina ja és vell, fins que el servidor la torna a
  // pintar (en desar-se sol o en clicar-hi).
  document.addEventListener("input", function (event) {
    if (!writing && event.target.closest("[data-desat-auto]")) stop();
  });

  return {
    stop: stop,
    // Després de cada canvi de la vista prèvia: el bloc triat, obert; el d'abans, tancat.
    open: function () {
      var page = preview.contentDocument;
      var node = page && page.querySelector("[data-triat]");
      if (live && live.node === node && (!live.old || dirty())) return;
      close();
      node = page && page.querySelector("[data-triat]");
      if (!node || dirty() || !preview.contentWindow.escriuText) return;
      var copy = node.cloneNode(true);
      live = { node: node, copy: copy, text: preview.contentWindow.escriuText(node, { field: field, write: write }) };
    },
    // El bloc que s'està escrivint no es torna a pintar en desar-se: es perdria el cursor.
    keeps: function (node, painted) {
      if (!live || live.node !== node || live.old || !painted) return false;
      live.copy = painted;
      return dirty() || (document.activeElement === preview && node.contains(preview.contentDocument.activeElement));
    },
    // Amb una lletra a mig compondre (accents, teclat del mòbil) no es desa: es fa en acabar.
    composing: function (after) {
      if (!live || !live.text.composing()) return false;
      preview.contentDocument.addEventListener("compositionend", function () { window.setTimeout(after, 50); }, { once: true });
      return true;
    },
  };
};
