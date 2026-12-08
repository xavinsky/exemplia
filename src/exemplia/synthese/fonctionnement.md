# Fonctionnement

## Détail du fonctionnement

| Choix | Raison |
|---|---|
| Relever puis rédiger | La rédaction ne voit que des points appuyés par une phrase retrouvée dans le document |
| Citation avant le point dans le schéma | Le modèle copie la phrase avant de la reformuler |
| Blocs de 4 000 caractères au plus | Le prompt et la réponse tiennent dans un contexte de 4 096 jetons ; un document plus long donne plus d'appels |
| Nombres comparés au document | Un montant ou une date en chiffres absent du texte est signalé, sans modèle |
| Document délimité et détection d'instructions | Un email peut contenir une consigne adressée à une IA : elle est signalée et traitée comme une donnée |

Le code est dans `resume.py` : `Synthetiseur.synthetiser` enchaîne `decouper_blocs`, un appel
`extraire` par bloc avec le schéma `Releve`, `citation_presente`, un appel de rédaction avec le
schéma `Resume`, puis `nombres_absents`. Sans aucun point vérifié, la rédaction n'a pas lieu.

Les deux documents d'exemple sont dans `data/entreprise/comptes-rendus/` ; ils ne sont pas indexés
par le RAG.

Le document passe la [garde du profil document](../garde/README.md#couverture) : injection signalée, modération bloquante.
Le résumé et les points passent les contrôles de sortie, qui peuvent retenir le résultat.

## Composants de l'exemple

```schema
size: [910, 540]
zones:
  - {id: py, label: "Processus Python : uv run exemplia", x: 200, y: 110, w: 460, h: 420, bas: true}
nodes:
  nav: {label: "Navigateur", lines: ["page /synthese", "HTMX"], x: 220, y: 10, w: 170, h: 62}
  web: {label: "web.py", lines: ["GET /synthese", "POST .../resumer"], kind: code, x: 220, y: 140, w: 170, h: 76}
  fichiers: {label: "Documents", lines: ["data/entreprise/", "comptes-rendus/"], kind: disque, x: 730, y: 140, w: 170, h: 76}
  coeur: {label: "resume.py", lines: ["Synthetiseur", ".synthetiser"], kind: code, focus: true, x: 220, y: 270, w: 170, h: 76}
  outils: {label: "resume.py", lines: ["decouper_blocs", "citation_presente", "nombres_absents"], kind: code, x: 470, y: 270, w: 170, h: 76}
  garde: {label: "garde/chaine.py", lines: ["garde_document", "entrée et sortie"], kind: code, x: 220, y: 420, w: 170, h: 76}
  llm: {label: "socle/llm.py", lines: ["ClientJournal", "...Compatible.extraire"], kind: code, x: 470, y: 420, w: 170, h: 76}
  ollama: {label: "Ollama (hôte)", lines: ["qwen3.5:9b", "llama-guard3:8b"], kind: gpu, x: 730, y: 420, w: 170, h: 76}
  mlflow: {label: "MLflow", lines: ["conteneur Docker"], kind: disque, x: 10, y: 270, w: 150, h: 76}
flows:
  - {from: nav, to: web, steps: [1, 2], label: HTTP, offset: -35, detail: "HTTP : GET de la page (1), puis POST du texte (2)"}
  - {from: web, to: nav, steps: [12], offset: 35, detail: "fragment HTML resultat.html"}
  - {from: web, to: fichiers, steps: [1], detail: "lecture des documents d'exemple"}
  - {from: web, to: coeur, steps: [3], detail: "appel Python : synthetiser"}
  - {from: coeur, to: garde, steps: [4, 9], detail: "appel Python : verifier_entree (4), verifier_sortie (9)"}
  - {from: garde, to: llm, steps: [4], offset: 14, detail: "appel Python : modération"}
  - {from: coeur, to: outils, steps: [5, 7, 10], detail: "appel Python : découpage (5), citations (7), nombres (10)"}
  - {from: coeur, to: llm, steps: [6, 8], from_side: right, to_side: left, from_offset: 20, to_offset: -22, via: 430, detail: "appel Python : extraire Releve (6), puis Resume (8)"}
  - {from: llm, to: ollama, steps: [4, 6, 8], label: HTTP, detail: "HTTP POST : /v1/chat/completions"}
  - {from: coeur, to: mlflow, steps: [11], label: HTTP, control: true, detail: "HTTP : export de la trace"}
```

L'exemple tourne dans l'application web lancée par `uv run exemplia`. Les modèles et l'adresse du
serveur viennent de `socle/config.py` (`EXEMPLIA_MODELE_CHAT`, `EXEMPLIA_MODELE_GARDE`,
`EXEMPLIA_LLM_BASE_URL`).

- **① Ouverture de la page.** `GET /synthese` lit les documents d'exemple de
  `data/entreprise/comptes-rendus/`, que « Essayer » place dans la saisie.
- **② Envoi du texte.** HTMX l'envoie à `POST /synthese/resumer`, qui refuse un texte vide ou de
  plus de 20 000 caractères.
- **③ Lancement.** `web.py` enveloppe le client LLM dans `ClientJournal` (via `mesurer`) et appelle
  `Synthetiseur.synthetiser`, tracé sous le nom `synthese.synthetiser`.
- **④ Garde d'entrée.** `garde_document` vérifie la longueur, signale une formulation d'injection
  sans bloquer, puis fait modérer le document ; la modération arrête tout.
- **⑤ Découpage.** `decouper_blocs` regroupe les paragraphes en blocs de 4 000 caractères au plus.
- **⑥ Relevé.** Un appel par bloc, avec le schéma `Releve` : des points, chacun précédé de la phrase
  qui l'appuie.
- **⑦ Vérification des citations.** `citation_presente` cherche chaque phrase dans le document.
- **⑧ Rédaction.** Un appel avec les seuls points vérifiés, schéma `Resume`. Sans point vérifié, il
  n'a pas lieu.
- **⑨ Garde de sortie.** Le résumé, les points et les citations passent les contrôles de sortie
  (fuite du prompt, IBAN, numéros de carte), qui peuvent retenir le résultat.
- **⑩ Nombres.** `nombres_absents` liste les nombres du résumé qui ne figurent pas dans le document.
- **⑪ Traces.** La trace, avec les appels au modèle, part vers MLflow.
- **⑫ Résultat.** `resultat.html` affiche le résumé, les points avec l'état de leur citation, les
  alertes, le nombre d'appels et la durée.

**Ce que fait le GPU.** Seul Ollama calcule sur le GPU : la modération (④), un relevé par bloc (⑥)
et la rédaction (⑧). Le découpage et les vérifications sont du code Python sur le CPU.
