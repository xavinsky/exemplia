// Saisies et réponses d'un exemple, gardées le temps de l'onglet du navigateur : on les retrouve en
// revenant sur la page. Les gabarits désignent par data-conserver le formulaire, la zone de réponse
// et l'aperçu d'image.
(function () {
  const cle = "exemplia:" + location.pathname + location.search;
  const champs = (racine) =>
    racine.querySelectorAll("input:not([type=file]), textarea, select");
  const elements = () => document.querySelectorAll("[data-conserver]");

  // La valeur courante d'un champ est reportée dans le HTML, pour qu'elle suive la zone enregistrée.
  function figer(champ) {
    if (champ.type === "checkbox") champ.toggleAttribute("checked", champ.checked);
    else if (champ.tagName === "TEXTAREA") champ.textContent = champ.value;
    else if (champ.tagName === "SELECT")
      for (const o of champ.options) o.toggleAttribute("selected", o.selected);
    else champ.setAttribute("value", champ.value);
  }

  window.addEventListener("pagehide", () => {
    const etat = Array.from(elements(), (e) => {
      if (e.tagName === "FORM")
        return Array.from(champs(e), (c) => (c.type === "checkbox" ? c.checked : c.value));
      if (e.tagName === "IMG") return e.getAttribute("src");
      champs(e).forEach(figer);
      return e.innerHTML;
    });
    try {
      sessionStorage.setItem(cle, JSON.stringify(etat));
    } catch (_) {
      // Stockage plein ou refusé : la page repart vide.
    }
  });

  document.addEventListener("DOMContentLoaded", () => {
    let etat;
    try {
      etat = JSON.parse(sessionStorage.getItem(cle));
    } catch (_) {
      return;
    }
    if (!etat) return;
    elements().forEach((e, i) => {
      const garde = etat[i];
      if (garde === undefined || garde === null) return;
      if (e.tagName === "FORM") {
        champs(e).forEach((c, k) => {
          if (garde[k] === undefined) return;
          if (c.type === "checkbox") c.checked = garde[k];
          else c.value = garde[k];
          if (c.tagName === "SELECT") c.dispatchEvent(new Event("change", { bubbles: true }));
        });
      } else if (e.tagName === "IMG") {
        e.src = garde;
        e.hidden = false;
      } else {
        e.innerHTML = garde;
        if (window.htmx) window.htmx.process(e);
      }
    });
  });

  // Session disparue côté serveur (base réinitialisée) : l'état gardé ne vaut plus rien.
  document.addEventListener("htmx:responseError", (e) => {
    if (e.detail.xhr.status !== 404) return;
    sessionStorage.removeItem(cle);
    location.reload();
  });
})();
