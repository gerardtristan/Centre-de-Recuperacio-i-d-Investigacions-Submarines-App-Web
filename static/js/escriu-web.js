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

  // La barra de format, flotant (`popover`): damunt del text i a la dreta, que tapi poc. Si el
  // començament del text no es veu, a la vora del cursor.
  var bar = document.querySelector("[data-barra-text]");
  var form = bar.querySelector("form");
  var address = form.querySelector("input");
  var tools = null; // les del text on és el cursor
  var GAP = 8; // px, com --e-2
  function place() {
    if (!tools) return;
    var frame = preview.getBoundingClientRect();
    var view = preview.parentElement.getBoundingClientRect();
    var scale = frame.width / preview.offsetWidth; // Probador l'encongeix
    var box = tools.box();
    bar.style.left = GAP + "px"; // l'amplada es mesura amb tot el lloc que hi ha
    var top = frame.top + box.text.top * scale - bar.offsetHeight - GAP;
    if (top < 0 || box.text.top < 0) top = frame.top + box.caret.top * scale - bar.offsetHeight - GAP;
    if (top < 0) top = frame.top + box.caret.bottom * scale + GAP;
    var free = document.documentElement.clientWidth - Math.ceil(bar.getBoundingClientRect().width) - GAP;
    bar.style.top = Math.min(top, view.bottom) + "px"; // si el text surt de la pantalla, la barra també
    bar.style.left = Math.max(GAP, Math.min(frame.left + box.text.right * scale - bar.offsetWidth, free)) + "px";
  }
  function show(next) {
    tools = next || null;
    if (!bar.contains(document.activeElement)) form.hidden = true;
    bar.hidden = !tools;
    if (bar.showPopover && bar.matches(":popover-open") !== !!tools) bar.togglePopover();
    if (!tools) return;
    bar.querySelectorAll("[data-format]").forEach(function (button) {
      var active = tools.active[button.getAttribute("data-format")];
      if (active === undefined) return;
      button.setAttribute("aria-pressed", String(active));
      button.querySelector("[data-activa]").hidden = !active;
    });
    form.querySelector("[data-format=unlink]").hidden = !tools.active.link;
    place();
  }
  function left() { // el focus surt del text o de la barra: si no va de l'un a l'altra, s'amaga
    window.setTimeout(function () { if (tools && !within()) show(null); });
  }
  function within() {
    var inner = document.activeElement === preview && preview.contentDocument.activeElement;
    return bar.contains(document.activeElement) || !!(live && inner && live.node.contains(inner) && inner.isContentEditable);
  }
  function enter(link) {
    if (link) {
      form.hidden = false;
      address.value = tools.href;
      address.setCustomValidity("");
      place();
      address.focus();
      address.select();
    } else bar.querySelector("button").focus();
    return true;
  }
  bar.addEventListener("mousedown", function (event) { // el cursor es queda al text
    if (event.target.closest("button")) event.preventDefault();
  });
  bar.addEventListener("click", function (event) {
    var button = event.target.closest("[data-format]");
    var name = button && button.getAttribute("data-format");
    if (name === "link") enter(true);
    else if (name) { form.hidden = true; tools.run(name); }
  });
  bar.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    form.hidden = true;
    tools.focus();
  });
  bar.addEventListener("focusout", left);
  address.addEventListener("input", function () { address.setCustomValidity(""); });
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    event.stopPropagation(); // no és cap formulari de l'editor (editor-web.js)
    var href = address.value.trim();
    if (!/^(https:\/\/|mailto:|tel:|\/(?!\/))\S+$|^\/$/i.test(href)) { // com al servidor, que és qui ho decideix
      address.setCustomValidity(form.getAttribute("data-error"));
      address.reportValidity();
      return;
    }
    form.hidden = true;
    tools.run("link", href);
  });
  window.addEventListener("scroll", place, { passive: true, capture: true });
  window.addEventListener("resize", place);

  function close() {
    var was = live;
    show(null);
    live = null;
    if (!was || !was.node.isConnected) return; // o el servidor ja l'ha tornat a pintar
    // El número pot haver canviat; un bloc de dins d'una columna (ENC-162) no en porta.
    if (was.node.hasAttribute("data-bloc")) was.copy.setAttribute("data-bloc", was.node.getAttribute("data-bloc"));
    was.copy.toggleAttribute("data-triat", was.node.hasAttribute("data-triat"));
    was.node.replaceWith(was.copy);
  }
  // Fins que es torna a obrir, no s'hi pot escriure ni donar format. `stale`: el formulari ja diu
  // una altra cosa.
  function stop(stale) {
    if (!live) return;
    show(null);
    live.old = true;
    live.stale = live.stale || stale;
    live.text.stop();
  }
  // Si s'escriu al formulari, el que es veu a la pàgina ja és vell, fins que el servidor la torna a
  // pintar (en desar-se sol o en clicar-hi).
  document.addEventListener("input", function (event) {
    if (!writing && event.target.closest("[data-desat-auto]")) stop(true);
  });

  return {
    stop: function () { stop(false); },
    // Després de cada canvi de la vista prèvia: el bloc triat, obert; el d'abans, tancat.
    open: function () {
      var page = preview.contentDocument;
      var node = page && page.querySelector("[data-triat]");
      if (live && live.node === node && (!live.old || dirty())) {
        // L'acció que l'havia aturat no s'ha fet (el servidor ha rebutjat el text): es continua.
        if (live.old && !live.stale) { live.old = false; live.text.resume(); }
        return;
      }
      close();
      node = page && page.querySelector("[data-triat]");
      if (!node || dirty() || !preview.contentWindow.escriuText) return;
      var copy = node.cloneNode(true);
      page.addEventListener("scroll", place, { passive: true });
      live = { node: node, copy: copy };
      live.text = preview.contentWindow.escriuText(node, { field: field, write: write, bar: show, left: left, enter: enter,
        add: function () { window.taulerBlocs(preview.contentWindow.llocDe(node)); } });
    },
    // El bloc que s'està escrivint no es torna a pintar en desar-se: es perdria el cursor.
    keeps: function (node, painted) {
      if (!live || live.old || !painted || !node.contains(live.node)) return false;
      // ENC-162: si s'escriu dins d'una columna, el servidor torna a pintar tota la secció.
      var copy = live.node === node ? painted : painted.querySelector('[data-dins="' + live.node.getAttribute("data-dins") + '"]');
      if (!copy) return false;
      live.copy = copy;
      return dirty() || within();
    },
    // Amb una lletra a mig compondre (accents, teclat del mòbil) no es desa: es fa en acabar.
    composing: function (after) {
      if (!live || !live.text.composing()) return false;
      preview.contentDocument.addEventListener("compositionend", function () { window.setTimeout(after, 50); }, { once: true });
      return true;
    },
  };
};
