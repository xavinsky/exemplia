# Comment ça marche ?

**Workflow déterministe** : le code fixe les étapes.

```schema
size: [775, 230]
nodes:
  email: {label: "Email", sub: "d'un client", external: true, x: 20, y: 20, w: 150}
  controler: {label: "Contrôle", sub: "code et garde", x: 215, y: 20, w: 150}
  classer: {label: "Classer", sub: "LLM", x: 410, y: 20, w: 150}
  extraire: {label: "Extraire", sub: "LLM", x: 605, y: 20, w: 150}
  verifier: {label: "Vérifier", sub: "code", x: 605, y: 150, w: 150}
  rediger: {label: "Rédiger", sub: "LLM puis garde", x: 410, y: 150, w: 150}
  validation: {label: "Validation", sub: "pause, conseiller", focus: true, x: 215, y: 150, w: 150}
  envoyer: {label: "Envoyer", sub: "ou clôturer", external: true, x: 20, y: 150, w: 150}
flows:
  - {from: email, to: controler, text: "Le code identifie le client par l'adresse d'expédition, et la garde contrôle l'email."}
  - {from: controler, to: classer, text: "Le modèle classe la demande."}
  - {from: controler, to: validation, control: true, text: "Un expéditeur inconnu ou un email arrêté va directement au conseiller."}
  - {from: classer, to: extraire, text: "Il en extrait les informations utiles."}
  - {from: extraire, to: verifier, text: "Le code vérifie la commande, l'éligibilité et les motifs d'escalade."}
  - {from: verifier, to: rediger, text: "Le modèle rédige un brouillon, que la garde contrôle."}
  - {from: rediger, to: validation, text: "Le graphe s'arrête : le conseiller relit, corrige, approuve ou rejette, avec ou sans l'action."}
  - {from: validation, to: envoyer, text: "Après sa décision, la réponse est envoyée ou le traitement clos."}
```

**Agent orchestrateur** : le superviseur choisit les étapes.

```schema
size: [775, 230]
nodes:
  email: {label: "Email", sub: "d'un client", external: true, x: 20, y: 20, w: 150}
  controler: {label: "Contrôle", sub: "code et garde", x: 215, y: 20, w: 150}
  superviseur: {label: "Superviseur", sub: "LLM", x: 410, y: 20, w: 150}
  agents: {label: "Agents", sub: "LLM et outils", x: 605, y: 20, w: 150}
  brouillon: {label: "Brouillon", sub: "complété, gardé", x: 410, y: 150, w: 150}
  validation: {label: "Validation", sub: "pause, conseiller", focus: true, x: 215, y: 150, w: 150}
  envoyer: {label: "Envoyer", sub: "ou clôturer", external: true, x: 20, y: 150, w: 150}
flows:
  - {from: email, to: controler, text: "Même contrôle : client identifié par l'adresse, email gardé."}
  - {from: controler, to: superviseur, text: "Le superviseur reçoit la demande."}
  - {from: controler, to: validation, control: true, text: "Un expéditeur inconnu ou un email arrêté va directement au conseiller."}
  - {from: superviseur, to: agents, offset: -14, text: "Il choisit à chaque tour : commandes, documentation, rédaction, action ou escalade."}
  - {from: agents, to: superviseur, offset: 14, text: "Les faits recueillis lui reviennent, dans un nombre d'étapes borné."}
  - {from: superviseur, to: brouillon, text: "Le brouillon est complété par le code puis contrôlé par la garde."}
  - {from: brouillon, to: validation, text: "Le graphe s'arrête : même validation humaine."}
  - {from: validation, to: envoyer, text: "Après la décision, la réponse est envoyée ou le traitement clos."}
```

## La pause avant l'envoi

Les deux graphes s'arrêtent avant tout envoi (`interrupt` de LangGraph) : le conseiller relit,
corrige, approuve ou rejette, et décide d'exécuter ou non l'action. L'état du traitement en pause
est enregistré dans PostgreSQL, donc il survit à un redémarrage de l'application.

La garde contrôle l'email à l'entrée et le brouillon avant la validation. Les autres garde-fous
restent dans le code, quelle que soit l'architecture : identification du client par
l'adresse d'expédition, éligibilité revérifiée, nombre d'étapes borné, escalade automatique sur
menace de recours ou remboursement supérieur à 300 euros.

À justesse égale sur les emails d'exemple, l'orchestrateur consomme plus de deux fois plus d'appels
au LLM : la souplesse se paie.

## Briques

| Brique | Rôle |
|---|---|
| LangGraph | Graphes d'état, pause `interrupt`, reprise après validation |
| `PostgresSaver` | Checkpointer persistant des traitements en pause |
| Ollama, `qwen3.5:9b` | Classification, extraction, rédaction, supervision |
| PostgreSQL | Commandes, éligibilité, journal d'audit |
| MLflow | Autolog LangChain : un span par nœud du graphe |
