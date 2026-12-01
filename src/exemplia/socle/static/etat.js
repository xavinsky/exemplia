// Saisies et réponses d'un exemple, gardées le temps de l'onglet du navigateur : on les retrouve en
// revenant sur la page. Les gabarits désignent par data-conserver le formulaire, la zone de réponse
// et l'aperçu d'image. Un traitement encore en cours reprend son attente au retour.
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

  // Traitements demandés dont la réponse n'est pas arrivée.
  const cleTaches = cle + ":taches";
  const lireTaches = () => {
    try {
      return JSON.parse(sessionStorage.getItem(cleTaches)) || [];
    } catch (_) {
      return [];
    }
  };
  const ecrireTaches = (taches) => sessionStorage.setItem(cleTaches, JSON.stringify(taches));
  const oublier = (id) => ecrireTaches(lireTaches().filter((t) => t.id !== id));

  // La réponse précédente s'efface dès la demande : elle ne doit pas passer pour la nouvelle. Une
  // réponse ajoutée à la suite (conversation) ou qui remplace son formulaire n'efface rien.
  const message = (cible, texte, classe) => {
    const contenu = '<p class="' + classe + '">' + texte + "</p>";
    cible.innerHTML = cible.classList.contains("cadre")
      ? contenu
      : '<section class="cadre">' + contenu + "</section>";
  };
  const remplace = (elt) => (elt.getAttribute("hx-swap") || "innerHTML") === "innerHTML";
  document.addEventListener("htmx:beforeRequest", (e) => {
    const { elt, target } = e.detail;
    if (remplace(elt)) message(target, "Traitement en cours…", "detail");
  });
  const echec = (e) => {
    const { elt, target } = e.detail;
    if (e.detail.xhr.status !== 404 && remplace(elt))
      message(target, "Le traitement a échoué : voir le journal du serveur.", "detail");
  };
  document.addEventListener("htmx:responseError", echec);

  document.addEventListener("htmx:configRequest", (e) => {
    e.detail.headers["X-Exemplia-Tache"] = crypto.randomUUID();
  });
  document.addEventListener("htmx:beforeRequest", (e) => {
    const { elt, target, requestConfig } = e.detail;
    const id = requestConfig.headers["X-Exemplia-Tache"];
    if (!id || !target.id) return;
    ecrireTaches([
      ...lireTaches(),
      {
        id,
        cible: target.id,
        mode: elt.getAttribute("hx-swap") || "innerHTML",
        principal: elt.matches("form[data-conserver]"),
      },
    ]);
  });
  // Une requête interrompue par un changement de page n'a pas de statut : elle reste à suivre.
  document.addEventListener("htmx:afterRequest", (e) => {
    if (e.detail.xhr.status) oublier(e.detail.requestConfig.headers["X-Exemplia-Tache"]);
  });

  // Remet le bouton en attente, puis place la réponse comme l'aurait fait la requête.
  function reprendre(tache) {
    const formulaire = tache.principal && document.querySelector("form[data-conserver]");
    if (formulaire) formulaire.classList.add("htmx-request");
    const finir = () => {
      if (formulaire) formulaire.classList.remove("htmx-request");
      oublier(tache.id);
    };
    const attendre = async () => {
      let reponse;
      try {
        reponse = await fetch("/taches/" + tache.id);
      } catch (_) {
        return setTimeout(attendre, 3000);
      }
      if (reponse.status === 202) return setTimeout(attendre, 1500);
      const cible = document.getElementById(tache.cible);
      const html = reponse.ok
        ? await reponse.text()
        : '<div class="msg garde">La réponse du traitement est perdue : relancez-le.</div>';
      finir();
      if (!cible) return;
      if (tache.mode === "beforeend") {
        cible.insertAdjacentHTML("beforeend", html);
        if (formulaire && formulaire.hasAttribute("hx-on::after-request")) formulaire.reset();
      } else if (tache.mode === "outerHTML" && reponse.ok) {
        const parent = cible.parentElement;
        cible.outerHTML = html;
        window.htmx.process(parent);
        return;
      } else cible.innerHTML = html;
      window.htmx.process(cible);
    };
    attendre();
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
    let etat = null;
    try {
      etat = JSON.parse(sessionStorage.getItem(cle));
    } catch (_) {
      // État illisible : la page repart vide.
    }
    elements().forEach((e, i) => {
      if (!etat) return;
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
    lireTaches().forEach(reprendre);
  });

  // Session disparue côté serveur (base réinitialisée) : l'état gardé ne vaut plus rien.
  document.addEventListener("htmx:responseError", (e) => {
    if (e.detail.xhr.status !== 404) return;
    sessionStorage.removeItem(cle);
    location.reload();
  });
})();
