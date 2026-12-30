// El tauler per afegir blocs (ENC-160; design-system §6.54): «+» entre blocs a la vista prèvia, «/»
// en una línia buida o el botó de la columna. El bloc surt on s'ha clicat; l'envia editor-web.js.
(function () {
  "use strict";
  var panel = document.querySelector("[data-tauler]");
  if (!panel || !panel.showModal) return;
  var preview = document.querySelector("[data-vista-previa]");
  var search = panel.querySelector("[data-tauler-cerca]");
  var opener = document.querySelector("[data-obre-tauler]");
  var adding = false; // s'acaba d'afegir: el bloc nou «cau» al seu lloc

  function plain(text) { return text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
  function filter() {
    var words = plain(search.value).split(/\s+/).filter(Boolean);
    panel.querySelectorAll("[data-paraules]").forEach(function (button) {
      var text = plain(button.getAttribute("data-paraules"));
      button.hidden = !words.every(function (word) { return text.indexOf(word) >= 0; });
    });
    panel.querySelectorAll("[data-tauler-grup]").forEach(function (group) {
      group.hidden = !group.querySelector("[data-paraules]:not([hidden])");
    });
    panel.querySelector("[data-tauler-res]").hidden = !!panel.querySelector("[data-paraules]:not([hidden])");
  }
  function open(index) {
    panel.querySelectorAll("[name=index]").forEach(function (field) { field.value = index; });
    search.value = "";
    filter();
    panel.showModal();
    search.focus();
  }
  window.taulerBlocs = open; // «/» en una línia buida (escriu-web.js)
  search.addEventListener("input", filter);
  search.addEventListener("keydown", function (event) {
    var first = panel.querySelector("[data-paraules]:not([hidden])");
    if (event.key !== "Enter" || !first) return;
    event.preventDefault();
    first.click();
  });
  panel.addEventListener("submit", function (event) {
    if (event.target.method === "dialog") return;
    adding = true;
    panel.close();
  });
  if (opener) {
    opener.hidden = false;
    opener.addEventListener("click", function () {
      open(document.querySelector("[data-index-actual]").value);
    });
  }

  // Els «+» de la vista prèvia: al peu de cada bloc i, al primer, també a dalt.
  function plus(page, extra) {
    var button = page.createElement("button");
    button.type = "button";
    button.className = "editor-mes" + extra;
    button.textContent = "+";
    button.title = panel.getAttribute("data-etiqueta-mes");
    button.setAttribute("aria-label", button.title);
    return button;
  }
  function decorate(root) {
    var page = root.ownerDocument;
    var nodes = root.querySelectorAll(":scope > [data-bloc]");
    var empty = root.querySelector(":scope > .editor-mes-buit"); // una pàgina sense cap bloc
    if (nodes.length && empty) empty.remove();
    if (!nodes.length && !empty) {
      empty = root.appendChild(page.createElement("div"));
      empty.className = "editor-mes-buit";
      empty.appendChild(plus(page, ""));
    }
    nodes.forEach(function (node, i) {
      var before = node.querySelector(":scope > .es-abans");
      if (i && before) before.remove();
      if (!i && !before) node.prepend(plus(page, " es-abans"));
      if (node.querySelector(":scope > .editor-mes:not(.es-abans)")) return;
      node.appendChild(plus(page, ""));
      if (adding) { node.classList.add("editor-cau"); adding = false; }
    });
  }
  function wire() {
    var page = preview.contentDocument;
    var root = page && page.querySelector("[data-blocs]");
    if (!root || root.hasAttribute("data-tauler-fet")) return;
    root.setAttribute("data-tauler-fet", "");
    decorate(root);
    new preview.contentWindow.MutationObserver(function () { decorate(root); }).observe(root, { childList: true });
    page.addEventListener("click", function (event) { // abans que previa-web.js triï el bloc
      var button = event.target.closest && event.target.closest(".editor-mes");
      if (!button) return;
      event.preventDefault();
      event.stopPropagation();
      var node = button.closest("[data-bloc]");
      open(node && !button.classList.contains("es-abans") ? Number(node.getAttribute("data-bloc")) : -1);
    }, true);
  }
  if (preview) {
    preview.addEventListener("load", wire);
    wire();
  }
})();
