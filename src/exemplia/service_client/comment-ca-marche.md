# Comment ça marche ?

```schema
size: [775, 230]
nodes:
  message: {label: "Message", sub: "du client", external: true, x: 20, y: 20, w: 150}
  entree: {label: "Garde d'entrée", x: 215, y: 20, w: 150}
  llm: {label: "LLM", sub: "qwen3.5:9b", focus: true, x: 410, y: 20, w: 150}
  outils: {label: "Outils", sub: "code, PostgreSQL", x: 605, y: 20, w: 150}
  sortie: {label: "Garde de sortie", sub: "LLM juge", x: 410, y: 150, w: 150}
  reponse: {label: "Réponse", sub: "et « Confirmer »", external: true, x: 215, y: 150, w: 150}
  execution: {label: "Exécution", sub: "de l'action", x: 20, y: 150, w: 150}
flows:
  - {from: message, to: entree, text: "Le message passe la garde d'entrée : longueur, injection, données personnelles masquées, modération."}
  - {from: entree, to: llm, text: "Le modèle le reçoit, sauf menace de recours : le code transfère alors à un conseiller."}
  - {from: llm, to: outils, offset: -14, text: "Il demande un outil : lecture, proposition d'action ou transfert."}
  - {from: outils, to: llm, offset: 14, text: "Le code répond pour le seul client connecté et vérifie l'éligibilité ; une action reste en attente."}
  - {from: llm, to: sortie, text: "Le texte final passe la garde de sortie ; un blocage transfère à un conseiller."}
  - {from: sortie, to: reponse, text: "La réponse s'affiche, avec un bouton « Confirmer » si une action attend."}
  - {from: reponse, to: execution, text: "L'action n'est exécutée qu'après le clic du client, une seule fois."}
```

**Les traces sont masquées elles aussi** : MLflow enregistre des jetons (`<EMAIL_1>`) à la place des
données personnelles détectées ; les valeurs restent 24 heures à part, pour déboguer.

## Ce que fait le code, jamais le modèle

- **L'identité du client** vient de la session ; le modèle ne choisit jamais l'identifiant, donc un
  outil ne peut pas lire les commandes de quelqu'un d'autre.
- **L'éligibilité** d'une annulation (statut `en_preparation`) ou d'un retour (livrée depuis 30 jours
  au plus, au moins un produit physique) est vérifiée en Python.
- **L'exécution** n'a lieu qu'après le clic du client, avec une clé d'idempotence en base.
- **L'escalade** sur menace de recours (plainte, avocat, association de consommateurs) est détectée
  par une expression régulière, avant même d'appeler le modèle.

## Briques

| Brique | Rôle |
|---|---|
| Ollama, `qwen3.5:9b` | Conversation et appels d'outils, API compatible OpenAI |
| Ollama, `gemma4:12b` | LLM juge de la garde de sortie |
| Ollama, `llama-guard3:8b` | Modération du message entrant |
| Presidio + spaCy `fr_core_news_md` | Masquage des données personnelles |
| PostgreSQL | Commandes, journal d'audit, sessions de conversation |
| MLflow | Traces : appels au modèle, outils, verdicts de garde |
| FastAPI + HTMX | Interface et rafraîchissement du fil sans JavaScript applicatif |
