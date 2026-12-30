// Fotos sense sortir de la pàgina (ENC-161, §6.59): deixar-les anar, substituir-les, retallar-les i
// triar-ne el punt central. Aquí només es demana i s'ensenya: el servidor ho comprova i ho desa tot,
// amb les accions de l'editor (editor-web.js).
(function () {
  "use strict";
  var puja = document.querySelector("[data-puja-foto]");
  var retalla = document.querySelector("[data-retalla-foto]");
  var accio = document.querySelector("[data-foto-accio]");
  var preview = document.querySelector("[data-vista-previa]");
  if (!retalla) return;

  // L'acció passa pel mateix camí que les altres: revisió, «Desfés» i repintat.
  function run(values) {
    if (!accio) return; // la mostra de la comparació no desa res
    Array.prototype.forEach.call(accio.elements, function (input) {
      if (!input.name || input.name === "csrfmiddlewaretoken" || input.name === "revision") return;
      input.disabled = !(input.name in values);
      input.value = values[input.name] === undefined ? "" : values[input.name];
    });
    accio.requestSubmit();
  }
  function chosen() { return document.querySelector("[data-index-triat]").value; }
  function hasFiles(event) {
    return !!event.dataTransfer && Array.prototype.indexOf.call(event.dataTransfer.types, "Files") >= 0;
  }
  // Un fitxer deixat anar fora del lloc no ha d'obrir-se i fer perdre la pàgina.
  ["dragover", "drop"].forEach(function (type) {
    window.addEventListener(type, function (event) { if (hasFiles(event)) event.preventDefault(); });
  });

  // --- Pujar -----------------------------------------------------------------------------------
  var form = puja && puja.querySelector("form");
  var summary = puja && puja.querySelector("[data-foto-errors]");
  var where = null; // on anirà la foto que es puja

  function box(name) {
    var input = form.querySelector('[name="' + name + '"]');
    return input && (input.closest(".camp") || input.closest("label").parentElement);
  }
  function people() {
    var yes = !!form.querySelector('[name=shows_people][value=si]:checked');
    ["people_consent", "shows_minors"].forEach(function (name) { box(name).hidden = !yes; });
  }
  function errors(list) {
    form.querySelectorAll("[data-error-foto]").forEach(function (old) { old.remove(); });
    form.querySelectorAll("[aria-invalid]").forEach(function (input) { input.removeAttribute("aria-invalid"); });
    var names = Object.keys(list);
    summary.hidden = !names.length;
    summary.textContent = names.length ? summary.getAttribute("data-revisa") : "";
    var first = null;
    names.forEach(function (name) {
      var input = form.querySelector('[name="' + name + '"]');
      if (!input) { summary.textContent = list[name].join(" "); return; }
      input.setAttribute("aria-invalid", "true");
      var error = document.createElement("ul");
      error.className = "errorlist";
      error.setAttribute("data-error-foto", "");
      list[name].forEach(function (text) { error.appendChild(document.createElement("li")).textContent = text; });
      box(name).appendChild(error);
      first = first || input;
    });
    if (first) first.focus();
  }
  function upload(to, file) {
    where = to;
    form.reset();
    errors({});
    people();
    if (file) {
      var list = new DataTransfer();
      list.items.add(file);
      form.elements.photo.files = list.files;
    }
    puja.showModal();
    (file ? form.elements.alt_text : form.elements.photo).focus();
  }
  if (form) form.elements.photo.accept = "image/jpeg,image/png,image/webp";
  if (form) form.addEventListener("change", people);
  if (form) form.addEventListener("submit", function (event) {
    event.preventDefault();
    event.stopPropagation(); // editor-web.js no l'ha d'enviar un altre cop
    var button = form.querySelector("[type=submit]");
    if (button.getAttribute("aria-busy") === "true") return;
    button.setAttribute("aria-busy", "true");
    fetch(form.getAttribute("action"), { method: "POST", body: new FormData(form), credentials: "same-origin" })
      .then(function (response) { return response.json().then(function (got) { return [response.status, got]; }); })
      .then(function (got) {
        if (got[0] !== 201) { errors(got[1].errors || {}); return; }
        puja.close();
        var values = { ref: got[1].ref };
        Object.keys(where).forEach(function (key) { values[key] = where[key]; });
        run(values);
      })
      .catch(function () { // sense connexió, sessió caducada o un error del servidor: res no es perd
        summary.hidden = false;
        summary.textContent = summary.getAttribute("data-connexio");
      })
      .then(function () { button.removeAttribute("aria-busy"); });
  });

  // --- Retallar i centrar ------------------------------------------------------------------------
  var cut = retalla.querySelector("form");
  var frame = retalla.querySelector("[data-retall-marc]");
  var photo = frame.querySelector("img");
  var square = frame.querySelector(".retall-quadre");
  var dot = frame.querySelector(".retall-centre");
  var framing = null;

  function paint() {
    var f = cut.elements;
    // El retall no surt de la foto: la mida mana i la posició s'hi adapta.
    f.x.value = Math.min(+f.x.value, 100 - +f.w.value);
    f.y.value = Math.min(+f.y.value, 100 - +f.h.value);
    square.style.left = f.x.value + "%";
    square.style.top = f.y.value + "%";
    square.style.width = f.w.value + "%";
    square.style.height = f.h.value + "%";
    dot.style.left = f.fx.value + "%";
    dot.style.top = f.fy.value + "%";
    cut.querySelectorAll("output").forEach(function (out) { out.textContent = f[out.getAttribute("data-de")].value + " %"; });
  }
  function set(values) {
    Object.keys(values).forEach(function (name) { cut.elements[name].value = values[name]; });
    paint();
  }
  function crop(index, ref, src, current, centre) {
    framing = { index: index, ref: ref };
    var part = (current || "0-0-100-100").split("-");
    var focal = (centre || "50-50").split("-");
    var fixed = ref.indexOf("activitat-") === 0; // les fotos d'activitats no es retallen (P-1379)
    retalla.querySelector("[data-retall-camps]").hidden = fixed;
    retalla.querySelector("[data-retall-fix]").hidden = !fixed;
    square.hidden = fixed;
    photo.src = src.split("?")[0]; // la foto sencera
    set({ x: part[0], y: part[1], w: part[2], h: part[3], fx: focal[0], fy: focal[1] });
    retalla.showModal();
  }
  cut.addEventListener("input", paint);
  cut.addEventListener("submit", function (event) {
    event.preventDefault();
    event.stopPropagation();
    var f = cut.elements;
    var whole = f.x.value === "0" && f.y.value === "0" && f.w.value === "100" && f.h.value === "100";
    retalla.close();
    run({
      action: "frame",
      index: framing.index,
      ref: framing.ref,
      crop: whole || framing.ref.indexOf("activitat-") === 0 ? "" : [f.x.value, f.y.value, f.w.value, f.h.value].join("-"),
      focal: f.fx.value + "-" + f.fy.value,
    });
  });
  retalla.querySelector("[data-sencera]").addEventListener("click", function () { set({ x: 0, y: 0, w: 100, h: 100 }); });
  // Amb el punter: estirar dibuixa el retall; un sol clic posa el centre.
  var from = null;
  function at(event) {
    var rect = photo.getBoundingClientRect();
    function percent(value, size) { return Math.round(Math.min(Math.max(value / size, 0), 1) * 100); }
    return [percent(event.clientX - rect.left, rect.width), percent(event.clientY - rect.top, rect.height)];
  }
  frame.addEventListener("pointerdown", function (event) {
    event.preventDefault();
    from = { point: at(event), drawn: false };
    frame.setPointerCapture(event.pointerId);
  });
  frame.addEventListener("pointermove", function (event) {
    if (!from || square.hidden) return;
    var to = at(event);
    if (!from.drawn && Math.abs(to[0] - from.point[0]) < 3 && Math.abs(to[1] - from.point[1]) < 3) return;
    from.drawn = true;
    var x = Math.min(from.point[0], to[0], 90);
    var y = Math.min(from.point[1], to[1], 90);
    set({ x: x, y: y, w: Math.max(Math.abs(to[0] - from.point[0]), 10), h: Math.max(Math.abs(to[1] - from.point[1]), 10) });
  });
  frame.addEventListener("pointerup", function (event) {
    if (from && !from.drawn) { var point = at(event); set({ fx: point[0], fy: point[1] }); }
    from = null;
  });
  frame.addEventListener("pointercancel", function () { from = null; });

  [puja, retalla].filter(Boolean).forEach(function (dialog) {
    dialog.querySelectorAll("[data-tanca]").forEach(function (button) {
      button.addEventListener("click", function () { dialog.close(); });
    });
  });

  // --- El panell -------------------------------------------------------------------------------
  document.addEventListener("click", function (event) {
    var add = event.target.closest("[data-puja]");
    if (add) upload({ action: "photo", index: chosen(), field: add.getAttribute("data-puja"), position: "" });
    var sample = event.target.closest("[data-retalla-mostra]");
    if (sample) crop("-1", "mostra", sample.getAttribute("data-retalla-mostra"));
    var edit = event.target.closest("[data-retalla]");
    if (!edit) return;
    var picked = edit.closest("[data-selector-fotos]").querySelector("input:checked:not([value=''])");
    if (!picked) return;
    var doc = preview.contentDocument;
    var seen = doc && doc.querySelector('img[data-foto="' + picked.value + '"]');
    crop(chosen(), picked.value, picked.closest("label").querySelector("img").getAttribute("src"),
      seen && seen.getAttribute("data-foto-retall"), seen && seen.getAttribute("data-foto-centre"));
  });

  // --- La vista prèvia -------------------------------------------------------------------------
  function wire() {
    var doc = preview.contentDocument;
    var root = doc && doc.querySelector("[data-blocs]");
    if (!root || doc.documentElement.hasAttribute("data-fotos")) return;
    doc.documentElement.setAttribute("data-fotos", "");
    var place = function (node) { return preview.contentWindow.llocDe(node.closest("[data-dins], [data-bloc]")); };
    var current = null;
    var bar = doc.createElement("div");
    bar.className = "foto-eines";
    bar.hidden = true;
    function tool(label, job) {
      var button = bar.appendChild(doc.createElement("button"));
      button.type = "button";
      button.className = "boto";
      button.textContent = puja.getAttribute(label);
      button.addEventListener("click", function (event) {
        event.stopPropagation(); // no ha de tornar a triar el bloc
        job(current);
      });
    }
    function target(img) {
      return { action: "photo", index: place(img), field: img.getAttribute("data-foto-camp"),
        position: img.getAttribute("data-foto-posicio") };
    }
    tool("data-substitueix", function (img) { upload(target(img)); });
    tool("data-retalla-text", function (img) {
      crop(place(img), img.getAttribute("data-foto"), img.getAttribute("src"),
        img.getAttribute("data-foto-retall"), img.getAttribute("data-foto-centre"));
    });
    function show(img) {
      current = img;
      if (img.nextSibling !== bar) img.after(bar);
      bar.hidden = false;
      bar.style.top = img.offsetTop + img.offsetHeight + "px";
      bar.style.left = img.offsetLeft + "px";
    }
    function reachable() {
      root.querySelectorAll("img[data-foto]").forEach(function (img) { img.tabIndex = 0; });
    }
    reachable();
    new MutationObserver(reachable).observe(root, { childList: true, subtree: true });
    doc.addEventListener("pointerover", function (event) {
      if (event.target.matches("img[data-foto]")) show(event.target);
    });
    doc.addEventListener("focusin", function (event) {
      if (event.target.matches("img[data-foto]")) show(event.target);
      else if (!bar.contains(event.target)) bar.hidden = true;
    });

    // Deixar anar una foto de l'ordinador: damunt d'una altra la substitueix; a la resta, hi va a sota.
    var marked = null;
    function mark(node) {
      if (marked) marked.classList.remove("es-deixa");
      marked = node;
      if (marked) marked.classList.add("es-deixa");
    }
    function spot(event) {
      return event.target.closest("img[data-foto]") || event.target.closest("[data-dins], .bloc-columna, [data-bloc]") || root;
    }
    doc.addEventListener("dragover", function (event) {
      if (!hasFiles(event)) return;
      event.preventDefault();
      mark(spot(event));
    });
    doc.addEventListener("dragleave", function (event) { if (!event.relatedTarget) mark(null); });
    doc.addEventListener("drop", function (event) {
      if (!hasFiles(event)) return;
      event.preventDefault();
      var node = spot(event);
      mark(null);
      var file = event.dataTransfer.files[0];
      if (!file) return;
      if (node.matches("img[data-foto]")) { upload(target(node), file); return; }
      var index;
      if (node.matches(".bloc-columna")) {
        index = node.closest("[data-bloc]").getAttribute("data-bloc") + "." + node.getAttribute("data-columna") + ".-1";
      } else if (node === root) {
        var all = root.querySelectorAll(":scope > [data-bloc]");
        index = all.length ? place(all[all.length - 1]) : "-1";
      } else {
        index = place(node);
      }
      upload({ action: "add", kind: "image", index: index }, file);
    });
  }
  if (!preview || !puja) return;
  preview.addEventListener("load", wire);
  wire();
})();
