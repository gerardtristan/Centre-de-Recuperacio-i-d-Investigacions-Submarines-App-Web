// Escriure sobre la pàgina (ENC-159, decisió 134), dins de la vista prèvia de l'editor: els textos,
// els títols i els botons del bloc triat s'editen on són, amb ProseMirror (static/vendor/prosemirror). El que s'escriu va al
// camp del formulari de l'editor, en el Markdown de `blocks.render_markdown`: es desa, es valida i
// es desfà pel mateix camí de sempre (escriu-web.js). Sense aquesta peça, el formulari fa el mateix.
(function () {
  "use strict";
  var PM = window.ProseMirror;
  if (!PM) return;
  var LINK = /^(https:|mailto:|tel:|\/(?!\/))/i; // com `blocks._allowed_link`; decideix el servidor

  // El format permès (RN-M07-10): tot el que s'enganxa i no hi és es queda en text.
  // Una llista copiada d'aquí porta un `<p>` a cada element, també si és sense espais: ho diu ella.
  function tight(dom) { return dom.hasAttribute("data-junta") || !dom.querySelector(":scope > li > p"); }
  function joined(node) { return node.attrs.tight ? { "data-junta": "" } : {}; }
  var schema = new PM.Schema({
    nodes: {
      doc: { content: "block+" },
      paragraph: {
        content: "inline*", group: "block", parseDOM: [{ tag: "p" }],
        toDOM: function () { return ["p", 0]; },
      },
      heading: {
        attrs: { level: { default: 2 } }, content: "text*", group: "block", defining: true,
        parseDOM: [1, 2, 3, 4, 5, 6].map(function (n) {
          return { tag: "h" + n, attrs: { level: n < 3 ? 2 : 3 } };
        }),
        toDOM: function (node) { return [node.attrs.level === 3 ? "h3" : "h2", 0]; },
      },
      bullet_list: {
        attrs: { tight: { default: true } }, content: "list_item+", group: "block",
        parseDOM: [{ tag: "ul", getAttrs: function (dom) { return { tight: tight(dom) }; } }],
        toDOM: function (node) { return ["ul", joined(node), 0]; },
      },
      ordered_list: {
        attrs: { order: { default: 1 }, tight: { default: true } }, content: "list_item+", group: "block",
        parseDOM: [{ tag: "ol", getAttrs: function (dom) { return { order: dom.start, tight: tight(dom) }; } }],
        toDOM: function (node) { return ["ol", Object.assign({ start: Math.trunc(node.attrs.order) || 1 }, joined(node)), 0]; },
      },
      list_item: {
        content: "paragraph block*", defining: true, parseDOM: [{ tag: "li" }],
        toDOM: function () { return ["li", 0]; },
      },
      text: { group: "inline" },
      hard_break: {
        inline: true, group: "inline", selectable: false, parseDOM: [{ tag: "br" }],
        toDOM: function () { return ["br"]; },
      },
    },
    marks: {
      link: {
        attrs: { href: {}, title: { default: null } }, inclusive: false,
        parseDOM: [{ tag: "a[href]", getAttrs: function (dom) {
          var href = dom.getAttribute("href");
          return LINK.test(href) && { href: href, title: dom.getAttribute("title") };
        } }],
        toDOM: function (mark) { return ["a", mark.attrs, 0]; },
      },
      strong: {
        parseDOM: [{ tag: "strong" }, { tag: "b" }], toDOM: function () { return ["strong", 0]; },
      },
      em: {
        parseDOM: [{ tag: "em" }, { tag: "i" }], toDOM: function () { return ["em", 0]; },
      },
    },
  });
  var nodes = schema.nodes;
  var marks = schema.marks;

  // ---- De ProseMirror a Markdown ----
  function escape(text, linked) {
    text = text.replace(/\s*\n\s*/g, " ").replace(/[\\*]/g, "\\$&")
      .replace(/(?<![\p{L}\p{N}])_|_(?![\p{L}\p{N}])/gu, "\\_"); // «nom_cognom» no és cap cursiva
    return linked || text.indexOf("](") >= 0 ? text.replace(/[[\]]/g, "\\$&") : text;
  }
  // `**` només obre o tanca bé si no toca un espai ni, amb una lletra a fora, un signe: els de la
  // vora surten de la negreta («**Nota:**text» seria text amb asteriscos).
  function wrap(delimiter, inner, before, after) {
    var lead = "";
    var tail = "";
    var found;
    function letter(char) { return char && !/[\s\p{P}\p{S}]/u.test(char); }
    while ((found = /^\s+/.exec(inner) || (letter(lead.slice(-1) || before) && /^(?!\*)\\?[\p{P}\p{S}]/u.exec(inner)))) {
      lead += found[0];
      inner = inner.slice(found[0].length);
    }
    while ((found = /\s+$/.exec(inner) || (letter(tail[0] || after) && /(\\[\p{P}\p{S}]|(?!\*)[\p{P}\p{S}])$/u.exec(inner)))) {
      tail = found[0] + tail;
      inner = inner.slice(0, -found[0].length);
    }
    return lead + (inner && delimiter + inner + delimiter) + tail;
  }
  // shortcut: una negreta i una cursiva encavalcades i enganxades sense cap espai entremig poden
  // sortir amb algun asterisc a la vista; si passa de debò, escriure la cursiva amb «_».
  // `runs`: trossos de text amb les seves marques. A cada volta, de la negreta i la cursiva, la que
  // arriba més lluny agrupa els seus.
  function join(runs, kinds, before, after) {
    var out = "";
    for (var i = 0; i < runs.length;) {
      var kind = null;
      var end = i;
      kinds.forEach(function (one) {
        var to = i;
        while (to < runs.length && one.isInSet(runs[to].marks)) to++;
        if (to > end) { kind = one; end = to; }
      });
      if (!kind) { out += runs[i++].text; continue; }
      // Els veïns de debò: el que hi ha més enllà dels asteriscos del costat.
      var prev = out.replace(/\*+$/, "").slice(-1) || before;
      var next = end < runs.length ? runs[end].text[0] : after;
      var rest = kinds.filter(function (one) { return one !== kind; });
      out += wrap(kind === marks.strong ? "**" : "*", join(runs.slice(i, end), rest, prev, next), prev, next);
      i = end;
    }
    return out;
  }
  function inline(node) {
    var parts = []; // { link, runs }: l'enllaç, sempre per fora de la negreta i la cursiva
    node.forEach(function (child) {
      var link = marks.link.isInSet(child.marks);
      var last = parts[parts.length - 1];
      if (!last || (link ? !last.link || !link.eq(last.link) : last.link)) parts.push(last = { link: link, runs: [] });
      last.runs.push({ text: child.isText ? escape(child.text, link) : "  \n", marks: child.marks });
    });
    return parts.map(function (part) {
      var text = join(part.runs, [marks.strong, marks.em], "", "");
      if (!part.link) return text;
      var href = part.link.attrs.href.replace(/[\s()<>\\]/g, function (c) { return "%" + c.charCodeAt(0).toString(16).padStart(2, "0"); });
      var title = part.link.attrs.title;
      return "[" + text + "](" + href + (title ? ' "' + title.replace(/[\\"]/g, "\\$&") + '"' : "") + ")";
    }).join("")
      .replace(/[ \t]*\n\s*/g, "  \n").trim()
      .replace(/^(#{1,6}|[-+]|\d{1,9}[.)])(?=\s|$)/gm, function (mark) { // seria un títol o una llista
        return mark.slice(0, -1) + "\\" + mark.slice(-1);
      });
  }
  // `prev`: el text d'abans. Dues llistes seguides s'han de marcar diferent o serien una de sola.
  function block(node, prev) {
    if (node.type === nodes.paragraph) return inline(node);
    if (node.type === nodes.heading) {
      var title = inline(node).replace(/(\s)(#+)$/, "$1\\$2"); // «## a #» en trauria el final
      return title && "#".repeat(node.attrs.level) + " " + title;
    }
    var ordered = node.type === nodes.ordered_list;
    var number = ordered ? node.attrs.order : 0;
    var sign = ordered ? (/^\s*\d+\./.test(prev) ? ")" : ".") : /^\s*-/.test(prev) ? "*" : "-";
    var loose = !node.attrs.tight;
    var items = [];
    node.forEach(function (item) {
      var parts = [];
      item.forEach(function (child, _offset, i) {
        var text = block(child, parts[parts.length - 1] || "");
        if (text) parts.push(text);
        loose = loose || (i > 0 && (child.type === nodes.paragraph || child.attrs.order > 1));
      });
      if (parts.length) items.push([(ordered ? number++ : "") + sign + " ", parts]);
    });
    return items.map(function (item) {
      return item[0] + item[1].join(loose ? "\n\n" : "\n").replace(/\n(?=[^\n])/g, "\n" + " ".repeat(item[0].length));
    }).join(loose ? "\n\n" : "\n");
  }
  // El que no s'ha tocat surt amb el Markdown que ja tenia (`chunks`, un per fill de `first`).
  function markdown(doc, first, chunks) {
    if (doc.eq(first)) return chunks.join("");
    var out = "";
    var prev = "";
    var last = -1;
    doc.forEach(function (node) {
      var i = last + 1;
      if (i < 0 || i >= chunks.length || !first.child(i).eq(node)) {
        for (i = chunks.length - 1; i >= 0 && !first.child(i).eq(node);) i--;
      }
      var text = i < 0 ? block(node, prev) : chunks[i];
      if (!text) return; // un paràgraf buit
      if (out && (i < 0 || i !== last + 1)) out = out.replace(/\s+$/, "") + "\n\n";
      out += text;
      prev = text;
      last = i < 0 ? -2 : i;
    });
    return out;
  }

  // El que s'enganxa d'un altre programa. L'esquema de dalt ja en deixa fora tot el que no hi és;
  // aquí es llegeix el que porten els estils (la política de la pàgina no els deixa aplicar): la
  // negreta i la cursiva, i les llistes del Word, que arriben com a paràgrafs amb el punt a dins.
  // shortcut: les de més d'un nivell queden en un de sol; si cal, llegir `level<n>` de `mso-list`.
  function pasted(html) {
    var page = new DOMParser().parseFromString(html, "text/html");
    // Els atributs que hi posa ProseMirror en copiar no passen per l'esquema, i poden venir de fora.
    page.querySelectorAll("[data-pm-slice]").forEach(function (part) { part.removeAttribute("data-pm-slice"); });
    page.querySelectorAll('b[style*="font-weight:normal"]').forEach(function (b) { b.replaceWith.apply(b, b.childNodes); });
    [["strong", /font-weight:\s*(bold|[7-9]00)/i], ["em", /font-style:\s*italic/i]].forEach(function (rule) {
      page.querySelectorAll("[style]").forEach(function (element) {
        if (!rule[1].test(element.getAttribute("style"))) return;
        var mark = page.createElement(rule[0]);
        mark.append.apply(mark, element.childNodes);
        element.append(mark);
      });
    });
    page.querySelectorAll('p[style*="mso-list"]').forEach(function (line) {
      var sign = line.querySelector('[style*="mso-list"]');
      var tag = sign && /^\s*\w+[.)]/.test(sign.textContent) ? "ol" : "ul";
      var list = line.previousElementSibling;
      if (sign) sign.remove();
      if (!list || !list.hasAttribute("data-word") || list.localName !== tag) {
        list = page.createElement(tag);
        list.setAttribute("data-word", "");
        line.before(list);
      }
      var item = list.appendChild(page.createElement("li"));
      item.append.apply(item, line.childNodes);
      line.remove();
    });
    return page.body.innerHTML;
  }

  function newline(state, dispatch) {
    if (state.selection.$from.parent.type === nodes.heading) return true;
    if (dispatch) dispatch(state.tr.replaceSelectionWith(nodes.hard_break.create()).scrollIntoView());
    return true;
  }
  var KEYS = {
    "Mod-z": PM.undo, "Shift-Mod-z": PM.redo, "Mod-y": PM.redo, "Shift-Enter": newline,
    "Mod-b": PM.toggleMark(marks.strong), "Mod-i": PM.toggleMark(marks.em),
    Enter: PM.splitListItem(nodes.list_item),
  };
  // En una llista sense espais, el paràgraf es pinta com el servidor: sense marge.
  function paragraph(_node, view, getPos) {
    var place = view.state.doc.resolve(getPos());
    var inside = place.parent.type === nodes.list_item && place.node(-1).attrs.tight;
    var dom = document.createElement(inside ? "div" : "p");
    return { dom: dom, contentDOM: dom };
  }

  // El que tenen en comú un text i un títol. `read(doc)`: el que en va al camp del formulari.
  function mount(element, field, doc, keys, read, panel, props) {
    var name = element.getAttribute("data-camp");
    var view = new PM.EditorView({ mount: element }, Object.assign({
      state: PM.EditorState.create({ doc: doc, plugins: [PM.history(), PM.keymap(keys), PM.keymap(PM.baseKeymap)] }),
      attributes: {
        role: "textbox", "aria-multiline": String(!!props.nodeViews), "aria-label": field.labels[0].textContent.trim(),
      },
      dispatchTransaction: function (change) {
        view.updateState(view.state.apply(change));
        if (change.docChanged) panel.write(name, read(view.state.doc));
        if (view.hasFocus()) panel.bar(props.nodeViews && tools(view));
      },
      handleDOMEvents: {
        focus: function () { panel.bar(props.nodeViews && tools(view)); },
        blur: function () { panel.left(); },
        click: function (_view, event) { // clicar-hi és per escriure, no per plegar-lo
          if (element.localName === "summary") event.preventDefault();
        },
      },
    }, props));
    return view;
  }
  // Un camp de text en Markdown. Res si el que es veu no és el que hi ha al formulari.
  function text(element, field, panel) {
    var chunks = Array.prototype.map.call(element.children, function (child) { return child.getAttribute("data-md"); });
    var first = PM.DOMParser.fromSchema(schema).parse(element);
    if (chunks.join("").trim() !== field.value.trim() || (chunks.length && chunks.length !== first.childCount)) return null;
    var keys = Object.assign({
      "Mod-k": function () { return panel.enter(true); }, "Alt-F10": function () { return panel.enter(); },
      Escape: function () { panel.bar(null); return true; }, // la barra pot tapar el bloc de sobre
      "/": function (state) { // en una línia buida, el tauler per afegir un bloc (ENC-160)
        if (state.selection.$from.parent.content.size) return false;
        panel.add();
        return true;
      },
    }, KEYS);
    return mount(element, field, first, keys, function (doc) { return markdown(doc, first, chunks); }, panel,
      { nodeViews: { paragraph: paragraph }, transformPastedHTML: pasted });
  }
  // Un títol, una xifra o el text d'un botó: una sola línia, sense format.
  var plain = new PM.Schema({ nodes: { doc: { content: "text*" }, text: {} } });
  function line(element, field, panel) {
    if (element.textContent.trim() !== field.value.trim()) return null;
    var first = plain.node("doc", null, field.value ? plain.text(field.value) : null);
    function flat(value) { return value.replace(/\s+/g, " "); }
    var keys = { "Mod-z": PM.undo, "Shift-Mod-z": PM.redo, "Mod-y": PM.redo };
    return mount(element, field, first, keys, function (doc) { return flat(doc.textContent); }, panel, {
      handleKeyDown: function (view, event) {
        if (event.key !== " " || element.localName !== "summary") return event.key === "Enter";
        view.dispatch(view.state.tr.insertText(" ")); // el navegador no l'escriu: hi plega el desplegable
        return true;
      },
      handlePaste: function (view, event) {
        view.dispatch(view.state.tr.insertText(flat(event.clipboardData.getData("text/plain"))));
        return true;
      },
      handleDrop: function () { return true; },
    });
  }

  // La barra de format (escriu-web.js): què hi ha on és el cursor i què fa cada botó.
  function tools(view) {
    var state = view.state;
    var at = state.selection.$from;
    var link = null; // l'enllaç on és el cursor, sencer
    at.parent.forEach(function (child, offset) {
      var mark = marks.link.isInSet(child.marks);
      var from = at.start() + offset;
      if (mark && link && link.to === from && link.mark.eq(mark)) link.to += child.nodeSize;
      else if (mark && (!link || link.to < at.pos)) link = { mark: mark, from: from, to: from + child.nodeSize };
    });
    if (link && (at.pos < link.from || at.pos > link.to)) link = null;
    var listed = at.depth > 1 && at.node(-1).type === nodes.list_item;
    function has(type) {
      if (state.selection.empty) return !!type.isInSet(state.storedMarks || at.marks());
      return state.doc.rangeHasMark(state.selection.from, state.selection.to, type);
    }
    return {
      focus: function () { view.focus(); },
      active: { strong: has(marks.strong), em: has(marks.em), link: !!link, list: listed },
      href: link ? link.mark.attrs.href : "",
      box: function () { return { text: view.dom.getBoundingClientRect(), caret: view.coordsAtPos(at.pos) }; },
      run: function (name, href) {
        if (name === "link" || name === "unlink") {
          var range = state.selection.empty && link ? link : state.selection;
          var change = state.tr;
          var to = range.to;
          if (href && range.from === to) { change.insertText(href, to); to += href.length; }
          change.removeMark(range.from, to, marks.link);
          if (href) change.addMark(range.from, to, marks.link.create({ href: href }));
          view.dispatch(change);
        } else {
          (name === "list" ? (listed ? PM.liftListItem(nodes.list_item) : PM.wrapInList(nodes.bullet_list)) :
            PM.toggleMark(marks[name]))(state, view.dispatch);
        }
        view.focus();
      },
    };
  }

  // On s'ha clicat: triar el bloc demana el formulari al servidor i, quan arriba, el cursor hi va.
  // Entremig el d'abans es desa i es pot tornar a pintar: per això es mira el número del bloc.
  var clicked = null;
  document.addEventListener("click", function (event) {
    var place = event.target.closest("[data-camp]");
    clicked = place && {
      block: window.llocDe(place.closest("[data-dins], [data-bloc]")), name: place.getAttribute("data-camp"), left: event.clientX, top: event.clientY,
    };
  }, true);

  // Obre els textos del bloc `node`. `panel.field(nom)`: el camp del formulari; `panel.write(nom,
  // valor)`: el que s'hi ha escrit; `bar`, `left` i `enter`: la barra de format.
  window.escriuText = function (node, panel) {
    var views = [];
    node.querySelectorAll("[data-camp]").forEach(function (element) {
      // ENC-162: d'una secció triada, els textos dels blocs de dins no són seus.
      if (element.closest("[data-dins], [data-bloc]") !== node) return;
      var name = element.getAttribute("data-camp");
      var field = panel.field(name);
      if (!field) return;
      var details = element.closest("details");
      if (details) details.open = true;
      var view = (field.localName === "textarea" ? text : line)(element, field, panel);
      if (view) views.push(view);
    });
    node.toggleAttribute("data-escriu", views.length > 0);
    var mine = clicked && clicked.block === window.llocDe(node);
    var view = mine && document.hasFocus() && views.find(function (one) { return one.dom.getAttribute("data-camp") === clicked.name; });
    var at = view && view.posAtCoords(clicked);
    if (at) view.dispatch(view.state.tr.setSelection(PM.TextSelection.near(view.state.doc.resolve(at.pos))));
    if (view) view.focus();
    if (mine) clicked = null;
    function editable(on) {
      views.forEach(function (one) { one.setProps({ editable: function () { return on; } }); });
      node.toggleAttribute("data-escriu", on && views.length > 0);
    }
    return {
      composing: function () { return views.some(function (one) { return one.composing; }); },
      stop: function () { editable(false); },
      resume: function () { editable(true); },
    };
  };
})();
