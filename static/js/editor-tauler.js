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
  var inside = false; // dins d'una columna no hi pot anar una altra secció (ENC-162)

  function plain(text) { return text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
  function filter() {
    var words = plain(search.value).split(/\s+/).filter(Boolean);
    panel.querySelectorAll("[data-paraules]").forEach(function (button) {
      var text = plain(button.getAttribute("data-paraules"));
      button.hidden = inside && button.value === "section" ||
        !words.every(function (word) { return text.indexOf(word) >= 0; });
    });
    panel.querySelectorAll("[data-tauler-grup]").forEach(function (group) {
      group.hidden = !group.querySelector("[data-paraules]:not([hidden])");
    });
    panel.querySelector("[data-tauler-res]").hidden = !!panel.querySelector("[data-paraules]:not([hidden])");
  }
  function open(index) { // un número, o el lloc dins d'una columna («2.1.0»)
    inside = String(index).indexOf(".") >= 0;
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

  // Els «+» de la vista prèvia: al peu de cada bloc i, al primer, també a dalt. Dins d'una secció,
  // a cada columna (ENC-162). I la nansa per arrossegar (previa-web.js), que és de ratolí i dit:
  // amb el teclat, «Amunt», «Avall» i «Mou a».
  function plus(page, extra) {
    var button = page.createElement("button");
    button.type = "button";
    button.className = "editor-mes" + extra;
    button.textContent = "+";
    button.title = panel.getAttribute("data-etiqueta-mes");
    button.setAttribute("aria-label", button.title);
    return button;
  }
  // `list`: l'arrel o una columna; `selector`: els seus blocs.
  function fill(list, selector, column) {
    var page = list.ownerDocument;
    var nodes = list.querySelectorAll(":scope > " + selector);
    var empty = list.querySelector(":scope > .editor-mes-buit");
    if (nodes.length && empty) empty.remove();
    if (!nodes.length && !empty) {
      empty = list.appendChild(page.createElement("div"));
      empty.className = "editor-mes-buit";
      empty.appendChild(plus(page, column ? " es-abans" : ""));
    }
    nodes.forEach(function (node, i) {
      var before = node.querySelector(":scope > .es-abans");
      if (i && before) before.remove();
      if (!i && !before) node.prepend(plus(page, " es-abans"));
      if (!node.querySelector(":scope > .editor-agafa")) {
        var grip = node.appendChild(page.createElement("span"));
        grip.className = "editor-agafa";
        grip.textContent = "⠿";
        grip.setAttribute("aria-hidden", "true");
      }
      if (node.querySelector(":scope > .editor-mes:not(.es-abans)")) return;
      node.appendChild(plus(page, ""));
      if (adding) { node.classList.add("editor-cau"); adding = false; }
    });
  }
  function decorate(root) {
    fill(root, "[data-bloc]");
    root.querySelectorAll(".bloc-columna[data-columna]").forEach(function (column) {
      fill(column, "[data-dins]", true);
    });
  }
  // On va el que s'afegeix des d'un «+».
  function spot(button) {
    var column = button.closest(".bloc-columna");
    var top = button.classList.contains("es-abans");
    if (column && top) {
      return column.closest("[data-bloc]").getAttribute("data-bloc") + "." + column.getAttribute("data-columna") + ".-1";
    }
    var node = button.closest("[data-dins], [data-bloc]");
    return node && !top ? preview.contentWindow.llocDe(node) : "-1";
  }
  function wire() {
    var page = preview.contentDocument;
    var root = page && page.querySelector("[data-blocs]");
    if (!root || root.hasAttribute("data-tauler-fet") || !preview.contentWindow.llocDe) return;
    root.setAttribute("data-tauler-fet", "");
    decorate(root);
    new preview.contentWindow.MutationObserver(function () { decorate(root); })
      .observe(root, { childList: true, subtree: true });
    page.addEventListener("click", function (event) { // abans que previa-web.js triï el bloc
      var button = event.target.closest && event.target.closest(".editor-mes");
      if (!button) return;
      event.preventDefault();
      event.stopPropagation();
      open(spot(button));
    }, true);
  }
  if (preview) {
    preview.addEventListener("load", wire);
    wire();
  }
})();
