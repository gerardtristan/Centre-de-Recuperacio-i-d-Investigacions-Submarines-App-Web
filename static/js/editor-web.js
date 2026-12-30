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
      draggable: "li:not([data-niat])", // els de dins d'una columna es mouen a la vista prèvia o amb «Mou a»
      onEnd: function (event) {
        if (event.oldIndex === event.newIndex) return;
        var order = Array.prototype.map.call(list.querySelectorAll("[data-index]:not([data-niat])"), function (item) {
          return item.getAttribute("data-index");
        });
        form.querySelector("[name=order]").value = order.join(",");
        form.requestSubmit(); // amb l'esdeveniment «submit»: s'envia sense recarregar
      },
    });
  }
  // Dreceres, també amb el focus a la vista prèvia: Ctrl+Z i Ctrl+Maj+Z, desfer i refer; Ctrl+C
  // i Ctrl+V, copiar el bloc triat i enganxar el copiat.
  function keys(event) {
    var key = (event.ctrlKey || event.metaKey) && event.key.toLowerCase();
    var id = { z: event.shiftKey ? "editor-refes" : "editor-desfes", c: "editor-copia", v: "editor-enganxa" }[key];
    // Dins d'un camp o d'un text de la pàgina (ENC-159), les seves.
    if (!id || event.target.closest("input, textarea, select") || event.target.isContentEditable) return;
    // Amb Maj o amb text triat, les del navegador.
    if (key !== "z" && (event.shiftKey || String((event.view || window).getSelection()))) return;
    var button = document.getElementById(id);
    if (button && !button.disabled && !button.closest("[hidden]")) {
      event.preventDefault();
      button.click();
    }
  }
  document.addEventListener("keydown", keys);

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
  var lost = document.querySelector("[data-avis-connexio]");
  var OFFLINE = {}; // la petició no ha arribat al servidor
  var waiting = null; // l'acció que s'enviarà quan torni la connexió
  var busy = false; // una tria o una acció en curs: la següent espera el resultat
  var later = null; // un formulari dels altres, enviat amb una acció en curs
  // Escriure sobre la pàgina (escriu-web.js, ENC-159); si no s'ha carregat, queda el formulari.
  var inline = preview && window.escriuWeb && window.escriuWeb(preview, function () { return dirty; });
  var unsent = document.querySelector("[data-avis-no-enviat]");
  var refused = false; // el servidor no ha volgut l'últim desat automàtic: no es repeteix tot sol
  // Límit tècnic: una petició penjada 30 s compta com a connexió perduda, i es torna a provar.
  function limit() { return AbortSignal.timeout ? AbortSignal.timeout(30000) : undefined; }
  document.addEventListener("input", function (event) {
    if (event.target.closest("[data-desat-auto]")) { dirty = true; refused = false; }
  });
  function apply(result, saving) {
    var json = result[1];
    lost.hidden = true;
    notice.hidden = !json.others.length;
    notice.querySelector("[data-avis-noms]").textContent = json.others.join(", ");
    if (!saving) return true;
    // Un 400 o un 409: el text continua sense desar (una acció o sortir de la pàgina ho tenen en
    // compte), però el mateix error no es repeteix a cada interval.
    if (!result[0]) { status.textContent = json.error; dirty = refused = true; return; }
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
    patch(new DOMParser().parseFromString(json.previa, "text/html"), true);
    return true;
  }
  // `poll`: només qui més té la pàgina oberta, sense desar.
  function tick(poll) {
    if (pending) return pending;
    var saving = !poll && dirty && editorForm;
    var data = saving ? new FormData(editorForm) : new FormData();
    if (!saving) data.append("csrfmiddlewaretoken", page.getAttribute("data-csrf"));
    if (!poll) dirty = false;
    pending = fetch(page.getAttribute("data-desa"), {
      method: "POST", body: data, credentials: "same-origin", signal: limit(),
    })
      .catch(function () { throw OFFLINE; })
      .then(function (response) {
        if ((response.headers.get("Content-Type") || "").indexOf("json") < 0) throw new Error();
        return response.json().then(function (json) { return [response.ok, json]; });
      })
      .then(function (result) { return apply(result, saving); })
      .catch(function (error) {
        dirty = dirty || saving; // es tornarà a provar
        if (error === OFFLINE) lost.hidden = false;
        else if (status) status.textContent = status.getAttribute("data-error");
        if (error === OFFLINE && saving) return OFFLINE; // l'acció que ho esperava, també
        return !saving; // sense res per desar, una acció no s'atura per això
      })
      .then(function (ok) { pending = null; return ok; });
    return pending;
  }
  // Cada interval i quan torna la connexió: l'acció que esperava o, si no n'hi ha, el desat.
  function retry() {
    if (inline && inline.composing(retry)) return;
    var go = waiting;
    waiting = null;
    if (go) go(); else if (!busy) tick(refused);
  }
  if (page) window.setInterval(retry, Number(page.getAttribute("data-interval")));
  window.addEventListener("online", retry);
  window.addEventListener("beforeunload", function (event) {
    if (dirty || pending || waiting || Object.keys(chosen).length) { event.preventDefault(); event.returnValue = ""; }
  });

  // Aspecte de tota la pàgina (ENC-177): es veu de seguida a la vista prèvia i es desa al cap d'un
  // moment (amb les fletxes es passa per unes quantes opcions). `chosen`: el que encara no s'ha enviat.
  var LOOK = { accent: "pagina-accent-", font_pair: "pagina-lletra-", corners: "pagina-cantons-" };
  var chosen = {};
  var lookTimer = null;
  function paint() {
    var look = document.querySelector("[data-aspecte]");
    var root = preview && preview.contentDocument && preview.contentDocument.querySelector("[data-blocs]");
    if (!look || !root) return;
    Object.keys(LOOK).forEach(function (name) {
      var value = chosen[name] || look.elements.namedItem(name).value;
      Array.prototype.slice.call(root.classList).forEach(function (old) {
        if (old.indexOf(LOOK[name]) === 0) root.classList.remove(old);
      });
      root.classList.add(LOOK[name] + value);
    });
  }
  function sendLook() {
    if (busy) { lookTimer = window.setTimeout(sendLook, 200); return; }
    var look = document.querySelector("[data-aspecte]"); // el servidor pot haver-lo repintat
    Object.keys(chosen).forEach(function (name) { look.elements.namedItem(name).value = chosen[name]; });
    chosen = {};
    look.requestSubmit();
  }
  document.addEventListener("change", function (event) {
    if (!event.target.closest("[data-aspecte]")) return;
    chosen[event.target.name] = event.target.value;
    paint();
    window.clearTimeout(lookTimer);
    lookTimer = window.setTimeout(sendLook, 400);
  });

  // Obre els textos del bloc triat a la vista prèvia. Amb una acció en curs, no (vegeu `act`).
  function write() { if (inline) inline.open(); }

  // A la vista prèvia, el bloc triat porta `data-triat`.
  function mark() {
    var current = document.querySelector("[data-editor-blocs] [aria-current]");
    var index = current && current.getAttribute("data-index");
    if (!preview || !preview.contentDocument || !preview.contentWindow.llocDe) return;
    preview.contentDocument.querySelectorAll("[data-bloc], [data-dins]").forEach(function (node) {
      node.toggleAttribute("data-triat", preview.contentWindow.llocDe(node) === index);
    });
    if (!busy) write();
  }
  function wire() { // a cada càrrega de la vista prèvia: la marca, les dreceres i l'aspecte triat
    mark();
    paint();
    if (preview && preview.contentDocument) preview.contentDocument.addEventListener("keydown", keys);
  }
  if (preview) preview.addEventListener("load", wire);

  // Vista prèvia sense tornar-la a carregar: els blocs que ja hi eren (`data-de`) només canvien de
  // lloc i de número; els nous o canviats venen pintats del servidor. `same`: ve de desar el bloc
  // triat; si s'hi està escrivint, no es toca.
  function patch(answer, same) {
    var parts = answer.querySelector("template[data-previa]");
    var root = preview && preview.contentDocument && preview.contentDocument.querySelector("[data-blocs]");
    if (parts && root) {
      // Un bloc amb guió (carrusel, vídeo) només arrenca quan la vista prèvia es carrega.
      if (parts.content.querySelector("script")) { preview.contentWindow.location.reload(); return; }
      var old = {};
      var kept = [];
      root.querySelectorAll(":scope > [data-bloc]").forEach(function (node) {
        old[node.getAttribute("data-bloc")] = node;
      });
      Array.prototype.forEach.call(parts.content.children, function (part) {
        var node = part.hasAttribute("data-de") ? old[part.getAttribute("data-de")] : part.firstElementChild;
        var was = same && old[part.getAttribute("data-num")];
        if (was && was !== node && inline && inline.keeps(was, node)) node = was;
        if (!node) return; // amagat o apagat: no es pinta
        node.setAttribute("data-bloc", part.getAttribute("data-num"));
        kept.push(node);
      });
      Object.keys(old).forEach(function (key) {
        if (kept.indexOf(old[key]) < 0) old[key].remove();
      });
      // Un bloc tret d'una columna arrossegant-lo: el de debò ja ve pintat (ENC-162).
      root.querySelectorAll(":scope > [data-dins]").forEach(function (node) { node.remove(); });
      // El que ja és al seu lloc no es mou: perdria el cursor.
      var place = root.querySelector(":scope > [data-bloc]");
      kept.forEach(function (node) {
        if (node === place) place = node.nextElementSibling;
        else root.insertBefore(node, place);
      });
    }
    paint();
    mark();
  }

  // La resposta del servidor: cada tros substitueix el contingut del seu, sense moure la posició
  // ni perdre el focus. `ok`: l'acció s'ha fet; `own`: era «Desa el bloc»; `invalid`: un 400.
  // Torna si el formulari que esperava («Publica») pot sortir.
  function show(html, ok, own, invalid) {
    var answer = new DOMParser().parseFromString(html, "text/html").querySelector("[data-editor-resposta]");
    if (!answer) throw new Error(); // la sessió ha caducat, un error del servidor o la pàgina no hi és
    hold(false); // abans de mirar on és el focus i de tornar-lo a posar
    var active = document.activeElement.closest("[data-tros] :is(a, button, input, textarea, select)");
    var caret = active && active.selectionStart;
    // La pestanya oberta del panell es conserva si el bloc triat és el mateix.
    var open = document.querySelector("[data-pestanyes] [aria-selected=true]");
    var kept = open && new URLSearchParams(location.search).get("bloc") === answer.getAttribute("data-triat") && open.id;
    var again = active && '[data-tros="' + active.closest("[data-tros]").getAttribute("data-tros") + '"] ' +
      (active.id ? '[id="' + active.id + '"]' : active.value ? '[value="' + active.value + '"]' :
        '[href="' + active.getAttribute("href") + '"]') + ":not(:disabled)";
    // Si s'escrivia en un camp i el panell passa a ser el d'un altre bloc (una tria que esperava la
    // connexió), el cursor va a la llista: el que s'escriu no ha d'anar a parar a l'altre bloc.
    var current = document.querySelector("[data-editor-blocs] [aria-current]");
    var next = answer.getAttribute("data-triat");
    var parts = answer.querySelector("template[data-previa]");
    var part = parts && parts.content.querySelector('[data-num="' + next + '"]');
    var from = part && part.getAttribute("data-de") || next; // el lloc que tenia abans
    // Un 409 a «Desa el bloc», també: el bloc que ara té aquest número pot ser un altre.
    var other = active && active.closest('[data-tros="panell"]') &&
      (own && !ok && !invalid || !(current && current.getAttribute("data-index") === from));
    // «Desa el bloc» puja la revisió d'un en un. Si ha pujat més, algú altre ha desat mentrestant:
    // el que esperava no surt sense que es vegi què ha canviat.
    var alone = !own || answer.getAttribute("data-revision") - document.querySelector("[name=revision]").value === 1;
    // El que s'ha escrit mentre «Desa el bloc» era en camí es queda al panell, i `dirty`, perquè
    // es desi després: del panell nou només se'n pren l'empremta del que s'ha desat (amb un 400,
    // res: no s'ha desat) o l'error. Amb un 409 no: l'empremta seria la del canvi d'una altra
    // persona, que es trepitjaria. Si el bloc ja no hi és, el text també es queda, per copiar-lo.
    var base = answer.querySelector('[data-tros="panell"] [name=base]');
    var typed = own && (dirty && (ok || invalid) || !ok && !base);
    answer.querySelectorAll("[data-tros]").forEach(function (piece) {
      var old = document.querySelector('[data-tros="' + piece.getAttribute("data-tros") + '"]');
      if (typed && old.contains(editorForm)) {
        var errors = piece.querySelector("[data-errata]");
        if (ok && base) editorForm.querySelector("[name=base]").value = base.value;
        if (errors) status.textContent = errors.textContent.replace(/\s+/g, " ").trim();
        return;
      }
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
    patch(answer, own && ok);
    // L'adreça diu el bloc triat: si es torna a carregar la pàgina, s'obre el mateix.
    var chosen = answer.getAttribute("data-triat");
    var params = new URLSearchParams(location.search);
    if (chosen) params.set("bloc", chosen); else params.delete("bloc");
    history.replaceState(null, "", location.pathname + (String(params) ? "?" + params : ""));
    var theme = document.querySelector("[data-tema]");
    params.set("tema", theme.getAttribute("data-tema"));
    theme.href = "?" + params;
    if (!typed) document.querySelectorAll("[data-selector-fotos], [data-pestanyes]").forEach(tabs);
    if (!typed && kept && document.getElementById(kept)) document.getElementById(kept).click();
    // El focus: amb errors al formulari, al resum (com errata.js en carregar una pàgina); si no,
    // on era (el botó, l'enllaç o el camp, amb el cursor al mateix lloc) o al bloc triat.
    var errata = !ok && !typed && document.querySelector('[data-tros="panell"] [data-errata]');
    var target = errata || (active && (!other && document.querySelector(again) ||
      document.querySelector("[data-editor-blocs] [aria-current] a") || document.querySelector("[data-editor-blocs] a")));
    if (target) target.focus({ preventScroll: !errata });
    if (target && target !== active && target.setSelectionRange && typeof caret === "number") {
      target.setSelectionRange(caret, caret);
    }
    return ok && alone;
  }
  function ask(url, options, own) {
    options.credentials = "same-origin";
    // La revisió que té la pantalla: si en triar un bloc ja no és la de l'esborrany, el servidor
    // no en tria cap i torna l'esborrany tal com és (409).
    options.headers = { "X-Editor": "1", "X-Editor-Revision": document.querySelector("[name=revision]").value };
    options.signal = limit();
    return fetch(url, options)
      .then(function (response) { return response.text().then(function (html) { return [html, response]; }); })
      .catch(function () { throw OFFLINE; })
      .then(function (got) { return show(got[0], got[1].ok, own, got[1].status === 400); });
  }

  // Una tria o una acció: una sola alhora i, abans, es desa el que s'estava escrivint, perquè el
  // panell es tornarà a pintar. Si el desat falla, no es fa (l'error ja es veu al formulari).
  // `own`: és «Desa el bloc», que ja ho envia tot; si no arriba, el desat automàtic hi tornarà.
  // Sense connexió, l'acció no es perd: es queda esperant (i no se'n fa cap més) fins que torna.
  // El formulari que esperava no surt, i es diu: el clic no desapareix en silenci.
  function drop() {
    unsent.hidden = !later;
    later = null;
  }
  // Mentre dura, el panell no agafa res del que s'hi escrigui: es tornarà a pintar i es perdria. Si
  // s'hi estava escrivint (l'acció esperava la connexió), el cursor torna on era. «Desa el bloc» no
  // ho necessita: `show` conserva el que s'escriu mentre és en camí.
  var held = null;
  function hold(on) {
    var panel = document.querySelector('[data-tros="panell"]');
    if (on) held = panel.contains(document.activeElement) ? document.activeElement : null;
    panel.inert = on;
    if (on) return;
    if (held && document.activeElement === document.body) held.focus({ preventScroll: true });
    held = null;
  }
  function act(job, own) {
    if (busy) return;
    busy = true;
    if (!own) hold(true);
    if (inline && !own) inline.stop(); // el panell es tornarà a pintar: el que s'hi escrigués es perdria
    // Els de l'acció d'abans. El contenidor no s'amaga mai: el lector de pantalla hi ha de veure entrar els nous.
    document.querySelector('[data-tros="missatges"]').replaceChildren();
    unsent.hidden = true;
    (pending || Promise.resolve(true))
      .then(function (ok) { return dirty && !own ? tick() : ok; })
      .then(function (ok) {
        if (ok === OFFLINE) throw OFFLINE;
        if (own) dirty = false;
        return (own || ok) && job();
      })
      // Si l'acció no s'ha fet (un 409, un error) o algú altre ha desat mentrestant, el formulari
      // que esperava («Publica») no surt: enviaria el que ha desat una altra persona sense
      // haver-ho vist.
      .then(function (done) { lost.hidden = true; if (!done) drop(); }, function (error) {
        if (error !== OFFLINE) {
          // Inesperat (la sessió ha caducat, un error del servidor): el que digui el servidor.
          // Amb «Desa el bloc» no: el text es queda a la pantalla, amb l'error, i s'hi tornarà.
          drop();
          // Fins que arriba la pàgina nova, res no es torna a obrir: el que s'hi escrigués es perdria.
          if (!own) { location.reload(); return new Promise(function () {}); }
          dirty = true;
          refused = false; // un error del servidor no és cap rebuig: el desat automàtic hi torna
          if (status) status.textContent = status.getAttribute("data-error");
          return;
        }
        lost.hidden = false;
        dirty = dirty || own;
        waiting = function () { busy = false; act(job, own); };
      })
      .then(function () {
        var go = later;
        hold(false);
        if (waiting) return;
        busy = false;
        later = null;
        write();
        if (go) go();
      });
  }
  // `reach`: des d'un avís del revisor, el bloc queda a la vista, a la llista i a la vista prèvia.
  function select(index, reach) {
    act(function () {
      var params = new URLSearchParams(location.search);
      params.set("bloc", index);
      return ask(location.pathname + "?" + params, {}).then(function (done) {
        var link = document.querySelector("[data-editor-blocs] [aria-current] a");
        var node = preview && preview.contentDocument && preview.contentDocument.querySelector("[data-triat]");
        if (reach && link) link.focus();
        if (reach && node) node.scrollIntoView({ block: "center" });
        return done;
      });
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
      return ask(sent.getAttribute("action"), { method: "POST", body: data }, sent.matches("[data-desat-auto]"));
    }, sent.matches("[data-desat-auto]"));
  });
  document.addEventListener("click", function (event) {
    var link = event.target.closest("[data-editor-blocs] a, a[data-porta-a]");
    var to = link && link.getAttribute("data-porta-a"); // un avís del revisor
    if (!link || event.ctrlKey || event.metaKey) return; // amb Ctrl, en una altra pestanya
    event.preventDefault();
    select(to || link.closest("[data-index]").getAttribute("data-index"), to);
  });
  // Els enllaços del resum d'errors que arriba sense recarregar (errata.js només els lliga en
  // carregar la pàgina): al camp, amb la seva pestanya oberta.
  document.addEventListener("click", function (event) {
    var link = event.target.closest('[data-tros] [data-errata] a[href^="#"]');
    var field = link && document.getElementById(link.getAttribute("href").slice(1));
    var panel = field && field.closest("[role=tabpanel][hidden]");
    if (!field) return;
    event.preventDefault();
    if (panel) document.getElementById(panel.getAttribute("aria-labelledby")).click();
    field.focus();
  });
  // Un bloc arrossegat a la vista prèvia (ENC-162): el mou el servidor. Si no el pot moure, o hi ha
  // una altra acció en curs, la vista prèvia es torna a carregar: ha de dir el que hi ha de debò.
  function reload() { preview.contentWindow.location.reload(); }
  function move(from, to) {
    if (busy) { reload(); return; }
    var bar = document.querySelector('[data-tros="barra"]');
    act(function () {
      var data = new FormData();
      data.append("csrfmiddlewaretoken", page.getAttribute("data-csrf"));
      data.append("revision", document.querySelector("[name=revision]").value);
      data.append("action", "move");
      data.append("index", from);
      data.append("to", to);
      return ask(bar.getAttribute("action"), { method: "POST", body: data }).then(function (done) {
        if (!done) reload();
        return done;
      });
    });
  }
  // Clic a un bloc de la vista prèvia (previa-web.js): el tria, després de desar el que hi hagi
  // pendent.
  window.addEventListener("message", function (event) {
    if (event.origin !== location.origin) return;
    if (typeof event.data.bloc === "string") select(event.data.bloc);
    else if (Array.isArray(event.data.mou)) move(event.data.mou[0], event.data.mou[1]);
  });

  // Pestanyes amb el patró ARIA (fletxes, Inici i Fi): les del panell («Contingut» i «Aspecte»)
  // i les del selector de fotos (T-M07-30), que s'obre on hi ha la foto triada. Sense JS, es veu
  // tot.
  function tabs(root) {
    var all = Array.prototype.filter.call(root.querySelectorAll("[role=tab]"), function (tab) {
      return tab.closest("[data-selector-fotos], [data-pestanyes]") === root; // no les de dins
    });
    function choose(tab, focus) {
      all.forEach(function (other) {
        var active = other === tab;
        other.setAttribute("aria-selected", String(active));
        other.tabIndex = active ? 0 : -1;
        document.getElementById(other.getAttribute("aria-controls")).hidden = !active;
      });
      if (focus) tab.focus();
    }
    all.forEach(function (tab, i) {
      tab.addEventListener("click", function () { choose(tab); });
      tab.addEventListener("keydown", function (event) {
        var j = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: all.length - 1 }[event.key];
        if (j === undefined) return;
        event.preventDefault();
        choose(all[(j + all.length) % all.length], true);
      });
    });
    var checked = root.querySelector("[role=tabpanel] input:checked");
    var panel = checked && checked.closest("[role=tabpanel]");
    var first = panel && document.getElementById(panel.getAttribute("aria-labelledby"));
    choose(all.indexOf(first) < 0 ? all[0] : first);
  }
  document.querySelectorAll("[data-selector-fotos], [data-pestanyes]").forEach(tabs);
  wire();
})();
