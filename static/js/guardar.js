// ENC-167 (RN-M02-72): guardar una activitat. El gest del Marcador: la cinta cau i es queda.
// Amb compte personal es desa al servidor (204); sense compte, el navegador recorda només els
// identificadors, i en entrar passen al compte.
(function () {
  "use strict";
  var CLAU = 'cris-guardades';

  function llegeix() {
    try {
      var llista = JSON.parse(localStorage.getItem(CLAU) || "[]");
      return Array.isArray(llista) ? llista.filter(function (id) { return /^\d{1,12}$/.test(id); }) : [];
    } catch (error) {
      return [];
    }
  }

  function desa(llista) {
    try {
      if (llista.length) localStorage.setItem(CLAU, JSON.stringify(llista));
      else localStorage.removeItem(CLAU);
    } catch (error) { /* sense emmagatzematge (mode privat): no es recorda */ }
  }

  function pinta(peca, guardada, anima) {
    var boto = peca.querySelector("button");
    peca.classList.toggle("es-guardada", guardada);
    boto.querySelector("[data-text]").textContent = guardada ? boto.dataset.treu : boto.dataset.posa;
    var accio = peca.querySelector("[name=accio]");
    if (accio) accio.value = guardada ? "treu" : "guarda";
    if (anima) {
      var estat = peca.querySelector("[role=status]");
      if (estat) estat.textContent = guardada ? estat.dataset.guardada : estat.dataset.treta;
    }
  }

  // Sense compte: el botó només existeix amb JavaScript.
  function locals() {
    var llista = llegeix();
    document.querySelectorAll("[data-guarda-local]").forEach(function (peca) {
      peca.hidden = false;
      pinta(peca, llista.indexOf(peca.dataset.guardaLocal) > -1, false);
    });
    document.querySelectorAll("[data-guardades-oferta]").forEach(function (oferta) {
      oferta.hidden = !llista.length;
    });
  }

  document.addEventListener("click", function (event) {
    var boto = event.target.closest && event.target.closest("[data-guarda-local] button, [data-guarda-mostra] button");
    if (!boto) return;
    var peca = boto.closest("[data-guarda-local], [data-guarda-mostra]");
    if (peca.hasAttribute("data-guarda-mostra")) { // la comparació: res no es desa
      pinta(peca, !peca.classList.contains("es-guardada"), true);
      return;
    }
    var id = peca.dataset.guardaLocal;
    var llista = llegeix();
    var guardada = llista.indexOf(id) === -1;
    desa(guardada ? llista.concat(id) : llista.filter(function (altre) { return altre !== id; }));
    pinta(peca, guardada, true);
    document.querySelectorAll("[data-guardades-oferta]").forEach(function (oferta) {
      oferta.hidden = !llegeix().length;
    });
  });

  // Amb compte: el mateix formulari, sense recarregar. Si no respon 204, s'envia com sempre.
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!form.matches("form[data-guarda]") || !window.fetch) return;
    event.preventDefault();
    if (form.dataset.enviant) return;
    form.dataset.enviant = "1";
    var guardada = form.querySelector("[name=accio]").value === "guarda";
    fetch(form.action, { method: "POST", body: new FormData(form), headers: { "HX-Request": "true" } })
      .then(function (resposta) {
        if (resposta.status !== 204) throw new Error("" + resposta.status);
        delete form.dataset.enviant;
        pinta(form, guardada, true);
      })
      .catch(function () {
        delete form.dataset.enviant; // si es torna enrere, el botó ha de continuar viu
        form.submit();
      });
  });

  // En entrar amb el compte personal: les del navegador passen al compte i, només amb el 204, s'esborren.
  var url = document.body.dataset.guardadesPassa;
  var pendents = url ? llegeix() : [];
  if (pendents.length) {
    var dades = new URLSearchParams();
    pendents.forEach(function (id) { dades.append("id", id); });
    fetch(url, {
      method: "POST",
      body: dades,
      headers: JSON.parse(document.body.getAttribute("hx-headers") || "{}"),
    }).then(function (resposta) {
      if (resposta.status === 204) desa([]);
    }).catch(function () { /* es queden al navegador i es torna a provar */ });
  }

  locals();
})();
