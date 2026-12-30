// Vista prèvia de l'editor de la web (T-M07-06b): clicar un bloc el tria a l'editor (la finestra
// de fora, del mateix origen). Dins de la vista prèvia, els enllaços no naveguen.
// ENC-162: els blocs també s'arrosseguen per la nansa, entre columnes i tot. Aquí només es diu d'on
// surt i sota de què cau: el moviment el fa el servidor. Sense arrossegar, «Amunt», «Avall» i «Mou a».
(function () {
  "use strict";
  // El lloc d'un bloc: «2», o «2.1.0» (bloc, columna i posició) dins d'una secció.
  function where(node) {
    var top = node.closest("[data-bloc]").getAttribute("data-bloc");
    var inner = node.getAttribute("data-dins");
    return inner ? top + "." + inner : top;
  }
  function columnTop(column) {
    return column.closest("[data-bloc]").getAttribute("data-bloc") + "." + column.getAttribute("data-columna") + ".-1";
  }
  window.llocDe = where;
  function send(message) {
    if (window.parent !== window) window.parent.postMessage(message, location.origin);
  }
  document.addEventListener("click", function (event) {
    var block = event.target.closest("[data-dins], [data-bloc]");
    if (event.target.closest("a, button")) event.preventDefault();
    if (block && block.hasAttribute("data-escriu")) return; // s'hi escriu (escriu-text.js)
    if (block) send({ bloc: where(block) });
  });

  var root = document.querySelector("[data-blocs]");
  if (!root || !window.Sortable) return;
  var from = null;
  var options = {
    group: {
      name: "blocs",
      // Una secció no pot anar dins d'una columna.
      put: function (to, _from, dragged) { return !(to.el.matches(".bloc-columna") && dragged.querySelector(".bloc-columnes")); },
    },
    draggable: "[data-bloc], [data-dins]",
    handle: ".editor-agafa",
    ghostClass: "editor-aqui", // la línia d'on caurà
    fallbackOnBody: true,
    swapThreshold: 0.65,
    animation: matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 150,
    onStart: function (event) { from = where(event.item); },
    onEnd: function (event) {
      if (event.from === event.to && event.oldIndex === event.newIndex) return;
      var before = event.item.previousElementSibling;
      while (before && !before.matches("[data-bloc], [data-dins]")) before = before.previousElementSibling;
      // Amb els números d'abans de moure'l: el servidor el posa a sota d'aquell.
      var to = before ? where(before) : event.to.matches(".bloc-columna") ? columnTop(event.to) : "-1";
      send({ mou: [from, to] });
    },
  };
  function sortable() { // l'arrel i cada columna, també les que arriben pintades de nou
    [root].concat(Array.prototype.slice.call(root.querySelectorAll(".bloc-columna[data-columna]")))
      .forEach(function (list) { if (!window.Sortable.get(list)) window.Sortable.create(list, options); });
  }
  sortable();
  new MutationObserver(sortable).observe(root, { childList: true, subtree: true });
})();
