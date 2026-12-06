// Claus d'accés (T-M01-55; decisió 108, D.3): entrar i afegir-ne una amb WebAuthn. El servidor
// fa totes les comprovacions; aquí només es passa el repte al dispositiu i la resposta al servidor.
// shortcut: fa servir parse*OptionsFromJSON i toJSON (navegadors del 2025 ençà); amb un de més
// antic surt un avís. Si cal donar-los suport, convertir el base64url a mà.
(() => {
  const supported = Boolean(
    window.PublicKeyCredential && PublicKeyCredential.parseRequestOptionsFromJSON,
  );
  const csrf = () => document.querySelector("[name=csrfmiddlewaretoken]").value;
  const post = async (url, body, isJson) => {
    const headers = { "X-CSRFToken": csrf() };
    if (isJson) headers["Content-Type"] = "application/json";
    const response = await fetch(url, { method: "POST", headers, body, credentials: "same-origin" });
    return { ok: response.ok, data: await response.json() };
  };
  const show = (element, message) => {
    const box = document.getElementById(element.dataset.error);
    box.textContent = message;
    box.hidden = false;
  };
  const finish = (element, result) => {
    if (result.data.redirect) window.location.assign(result.data.redirect);
    else show(element, result.data.error || element.dataset.cancel);
  };

  document.querySelectorAll("[data-clau-entrada]").forEach((button) => {
    button.addEventListener("click", async () => {
      if (!supported) return show(button, button.dataset.noSuportat);
      try {
        const options = await post(button.dataset.opcions, null, false);
        const publicKey = PublicKeyCredential.parseRequestOptionsFromJSON(options.data);
        const credential = await navigator.credentials.get({ publicKey });
        const body = JSON.stringify({ credential: credential.toJSON(), next: button.dataset.next });
        finish(button, await post(button.dataset.url, body, true));
      } catch {
        show(button, button.dataset.cancel);
      }
    });
  });

  document.querySelectorAll("form[data-clau-alta]").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (!supported) return show(form, form.dataset.noSuportat);
      try {
        const options = await post(form.action, new FormData(form), false);
        if (!options.ok) return show(form, options.data.error);
        const publicKey = PublicKeyCredential.parseCreationOptionsFromJSON(options.data);
        const credential = await navigator.credentials.create({ publicKey });
        const body = JSON.stringify({ credential: credential.toJSON(), name: form.elements.name.value });
        finish(form, await post(form.dataset.url, body, true));
      } catch {
        show(form, form.dataset.cancel);
      }
    });
  });
})();
