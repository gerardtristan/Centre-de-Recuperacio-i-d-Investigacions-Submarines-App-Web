// Editor de la web (T-M07-06a i 06b): arrossegar (SortableJS), Ctrl+Z, triar un bloc des de la vista
// prèvia, desat automàtic i avís d'edició simultània. Sense JS, els botons fan el mateix.
// ENC-158: triar un bloc, moure'l, duplicar-lo, amagar-lo, treure'l, desfer i refer no recarreguen
// la pàgina: el servidor torna només els trossos de l'editor i els blocs que han canviat.
(function () {
  "use strict";
  var list = document.querySelector("[data-editor-blocs]");
  var form = document.getElementById("editor-ordre");
  if (list && form && window.Sortable) {
    window.Sortable.create(list, {
      handle: "[data-nansa]",
      onEnd: function (event) {
        if (event.oldIndex === event.newIndex) return;
        var order = Array.prototype.map.call(list.querySelectorAll("[data-index]"), function (item) {
          return item.getAttribute("data-index");
        });
        form.querySelector("[name=order]").value = order.join(",");
        form.requestSubmit(); // amb l'esdeveniment «submit»: s'envia sense recarregar
      },
    });
  }
  document.addEventListener("keydown", function (event) {
    if (!(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== "z") return;
    if (event.target.closest("input, textarea, select")) return; // dins d'un camp, el del navegador
    var button = document.getElementById(event.shiftKey ? "editor-refes" : "editor-desfes");
    if (button && !button.disabled) {
      event.preventDefault();
      button.click();
    }
  });

  // Desat automàtic cada `website.autosave_seconds` (RN-M07-16) i, si no hi ha res a desar, avís
  // de qui més té la pàgina oberta (CA-M07-32). Tot ho decideix el servidor; una sola petició
  // alhora, i res es perd en sortir: abans de navegar es desa o el navegador avisa.
  var editorForm = document.querySelector("[data-desat-auto]");
  var page = document.querySelector("[data-editor-pagina]");
  var status = document.querySelector("[data-desat-estat]");
  var notice = document.querySelector("[data-avis-edicio]");
  var preview = document.querySelector("[data-vista-previa]");
  var dirty = false;
  var pending = null; // el desat automàtic en curs
  var busy = false; // una tria o una acció en curs: la següent espera el resultat
  var later = null; // un formulari dels altres, enviat amb una acció en curs
  document.addEventListener("input", function (event) {
    if (event.target.closest("[data-desat-auto]")) dirty = true;
  });
  function apply(result, saving) {
    var json = result[1];
    notice.hidden = !json.others.length;
    notice.querySelector("[data-avis-noms]").textContent = json.others.join(", ");
    if (!saving) return true;
    if (!result[0]) { status.textContent = json.error; return; }
    editorForm.querySelector("[name=base]").value = json.base;
    // Sense revisió nova, algú altre ha desat: les accions de la llista donaran 409 (i la pantalla
    // rebrà l'esborrany tal com és).
    if (json.revision !== null) {
      document.querySelectorAll("[name=revision]").forEach(function (field) {
        field.value = json.revision;
      });
    }
    status.textContent = status.getAttribute("data-desat");
    var undo = document.getElementById("editor-desfes");
    undo.disabled = false;
    undo.removeAttribute("aria-disabled");
    document.querySelectorAll("[data-nom-triat], [data-editor-blocs] [aria-current] [data-nom]").forEach(function (name) {
      name.textContent = json.name;
    });
    patch(new DOMParser().parseFromString(json.previa, "text/html"));
    return true;
  }
  function tick() {
    if (pending) return pending;
    var saving = dirty && editorForm;
    var data = saving ? new FormData(editorForm) : new FormData();
    if (!saving) data.append("csrfmiddlewaretoken", page.getAttribute("data-csrf"));
    dirty = false;
    pending = fetch(page.getAttribute("data-desa"), {
      method: "POST", body: data, credentials: "same-origin",
    })
      .then(function (response) {
        if ((response.headers.get("Content-Type") || "").indexOf("json") < 0) throw new Error();
        return response.json().then(function (json) { return [response.ok, json]; });
      })
      .then(function (result) { return apply(result, saving); })
      .catch(function () {
        dirty = dirty || saving; // es tornarà a provar
        if (status) status.textContent = status.getAttribute("data-error");
        return !saving; // sense res per desar, una acció no s'atura per això
      })
      .then(function (ok) { pending = null; return ok; });
    return pending;
  }
  if (page) window.setInterval(function () { if (!busy) tick(); }, Number(page.getAttribute("data-interval")));
  window.addEventListener("beforeunload", function (event) {
    if (dirty || pending) { event.preventDefault(); event.returnValue = ""; }
  });

  // A la vista prèvia, el bloc triat porta `data-triat`.
  function mark() {
    var current = document.querySelector("[data-editor-blocs] [aria-current]");
    var index = current && current.getAttribute("data-index");
    if (!preview || !preview.contentDocument) return;
    preview.contentDocument.querySelectorAll("[data-bloc]").forEach(function (node) {
      node.toggleAttribute("data-triat", node.getAttribute("data-bloc") === index);
    });
  }
  if (preview) preview.addEventListener("load", mark);

  // Vista prèvia sense tornar-la a carregar: els blocs que ja hi eren (`data-de`) només canvien de
  // lloc i de número; els nous o canviats venen pintats del servidor.
  function patch(answer) {
    var parts = answer.querySelector("template[data-previa]");
    var root = preview && preview.contentDocument && preview.contentDocument.querySelector("[data-blocs]");
    if (parts && root) {
      var old = {};
      var kept = [];
      root.querySelectorAll(":scope > [data-bloc]").forEach(function (node) {
        old[node.getAttribute("data-bloc")] = node;
      });
      Array.prototype.forEach.call(parts.content.children, function (part) {
        var node = part.hasAttribute("data-de") ? old[part.getAttribute("data-de")] : part.firstElementChild;
        if (!node) return; // amagat o apagat: no es pinta
        node.setAttribute("data-bloc", part.getAttribute("data-num"));
        root.appendChild(node);
        kept.push(node);
      });
      Object.keys(old).forEach(function (key) {
        if (kept.indexOf(old[key]) < 0) old[key].remove();
      });
    }
    mark();
  }

  // La resposta del servidor: cada tros substitueix el contingut del seu, sense moure la posició
  // ni perdre el focus.
  function show(html) {
    var answer = new DOMParser().parseFromString(html, "text/html").querySelector("[data-editor-resposta]");
    if (!answer) { location.reload(); return; } // la sessió ha caducat o la pàgina ja no hi és
    var active = document.activeElement.closest("[data-tros] a, [data-tros] button");
    var again = active && '[data-tros="' + active.closest("[data-tros]").getAttribute("data-tros") + '"] ' +
      (active.value ? '[value="' + active.value + '"]' : '[href="' + active.getAttribute("href") + '"]');
    answer.querySelectorAll("[data-tros]").forEach(function (piece) {
      var old = document.querySelector('[data-tros="' + piece.getAttribute("data-tros") + '"]');
      old.hidden = piece.hidden;
      old.replaceChildren.apply(old, piece.childNodes);
    });
    editorForm = document.querySelector("[data-desat-auto]");
    status = document.querySelector("[data-desat-estat]");
    document.querySelectorAll("[name=revision]").forEach(function (field) {
      field.value = answer.getAttribute("data-revision");
    });
    document.querySelectorAll("[data-index-triat]").forEach(function (field) {
      field.value = answer.getAttribute("data-index");
    });
    patch(answer);
    // L'adreça diu el bloc triat: si es torna a carregar la pàgina, s'obre el mateix.
    var chosen = answer.getAttribute("data-triat");
    var params = new URLSearchParams(location.search);
    if (chosen) params.set("bloc", chosen); else params.delete("bloc");
    history.replaceState(null, "", location.pathname + (String(params) ? "?" + params : ""));
    var theme = document.querySelector("[data-tema]");
    params.set("tema", theme.getAttribute("data-tema"));
    theme.href = "?" + params;
    document.querySelectorAll("[data-selector-fotos]").forEach(photoTabs);
    var target = active && (document.querySelector(again) ||
      document.querySelector("[data-editor-blocs] [aria-current] a") || document.querySelector("[data-editor-blocs] a"));
    if (target) target.focus({ preventScroll: true });
  }
  function ask(url, options) {
    options.credentials = "same-origin";
    options.headers = { "X-Editor": "1" };
    return fetch(url, options).then(function (response) { return response.text(); }).then(show);
  }

  // Una tria o una acció: una sola alhora i, abans, es desa el que s'estava escrivint, perquè el
  // panell es tornarà a pintar. Si el desat falla, no es fa (l'error ja es veu al formulari).
  // `own`: és «Desa el bloc», que ja ho envia tot; si no arriba, el desat automàtic hi tornarà.
  function act(job, own) {
    var failed = document.querySelector("[data-avis-connexio]");
    if (busy) return;
    busy = true;
    document.querySelector('[data-tros="missatges"]').hidden = true; // els de l'acció d'abans
    (pending || Promise.resolve(true))
      .then(function (ok) { return dirty && !own ? tick() : ok; })
      .then(function (ok) { if (own) dirty = false; return (own || ok) && job(); })
      .then(function () { failed.hidden = true; }, function () { failed.hidden = false; dirty = dirty || own; })
      .then(function () {
        var go = later;
        busy = false;
        later = null;
        if (go) go();
      });
  }
  function select(index) {
    act(function () {
      var params = new URLSearchParams(location.search);
      params.set("bloc", index);
      return ask(location.pathname + "?" + params, {});
    });
  }
  document.addEventListener("submit", function (event) {
    var sent = event.target;
    var button = event.submitter;
    var piece = sent.closest("[data-tros]");
    var place = piece && Array.prototype.indexOf.call(piece.querySelectorAll("form"), sent);
    if (!sent.matches("[data-sense-recarregar]")) {
      // «Publica» i els altres formularis: amb una acció en curs, esperen que acabi (portarien la
      // revisió d'abans). Si el seu tros s'ha tornat a pintar, s'envia el nou amb el que s'hi
      // havia escrit, si el botó encara hi és. Els del panell no: el bloc triat pot ser un altre.
      if (!busy) return;
      event.preventDefault();
      if (sent.closest('[data-tros="panell"]')) return;
      later = function () {
        var now = piece ? piece.querySelectorAll("form")[place] : sent;
        var again = now && now.getAttribute("action") === sent.getAttribute("action") &&
          now.querySelector("[type=submit]:not(:disabled)");
        if (!again) return;
        Array.prototype.forEach.call(sent.elements, function (field) {
          var same = field.name && field.type !== "hidden" && now.elements.namedItem(field.name);
          if (same) same.value = field.value;
        });
        now.requestSubmit(again);
      };
      return;
    }
    event.preventDefault();
    act(function () {
      var data = new FormData(sent); // ara, amb la revisió que hagi deixat el desat automàtic
      if (button && button.name) data.append(button.name, button.value);
      // `sent.action` seria el camp «action», no l'adreça.
      return ask(sent.getAttribute("action"), { method: "POST", body: data });
    }, sent.matches("[data-desat-auto]"));
  });
  document.addEventListener("click", function (event) {
    var item = event.target.closest("[data-editor-blocs] a") && event.target.closest("[data-index]");
    if (!item || event.ctrlKey || event.metaKey) return; // amb Ctrl, en una altra pestanya
    event.preventDefault();
    select(item.getAttribute("data-index"));
  });
  // Clic a un bloc de la vista prèvia (previa-web.js): el tria, després de desar el que hi hagi
  // pendent.
  window.addEventListener("message", function (event) {
    if (event.origin !== location.origin || typeof event.data.bloc !== "number") return;
    select(event.data.bloc);
  });

  // Selector de fotos (T-M07-30): les dues pestanyes amb el patró ARIA (fletxes, Inici i Fi).
  // S'obre la pestanya on hi ha la foto triada. Sense JS, es veuen les dues llistes.
  function photoTabs(root) {
    var tabs = Array.prototype.slice.call(root.querySelectorAll("[role=tab]"));
    function choose(tab, focus) {
      tabs.forEach(function (other) {
        var active = other === tab;
        other.setAttribute("aria-selected", String(active));
        other.tabIndex = active ? 0 : -1;
        document.getElementById(other.getAttribute("aria-controls")).hidden = !active;
      });
      if (focus) tab.focus();
    }
    tabs.forEach(function (tab, i) {
      tab.addEventListener("click", function () { choose(tab); });
      tab.addEventListener("keydown", function (event) {
        var j = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[event.key];
        if (j === undefined) return;
        event.preventDefault();
        choose(tabs[(j + tabs.length) % tabs.length], true);
      });
    });
    var checked = root.querySelector("[role=tabpanel] input:checked");
    var panel = checked && checked.closest("[role=tabpanel]");
    choose(panel ? document.getElementById(panel.getAttribute("aria-labelledby")) : tabs[0]);
  }
  document.querySelectorAll("[data-selector-fotos]").forEach(photoTabs);
  mark();
})();
