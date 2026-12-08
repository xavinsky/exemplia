# Fonctionnement

## Détail du fonctionnement

| Choix | Raison |
|---|---|
| Seuls les termes présents sont envoyés | Un glossaire d'entreprise ne tient pas en entier dans le prompt |
| Contrôle des termes par expression régulière | Gratuit, reproductible, explicable à la personne qui relit |
| Nombres comparés avec les conventions de chaque langue | « 1 500 » et « 4,90 » deviennent « 1,500 » et « 4.90 » sans être des écarts |
| Une seule relance | Le modèle corrige un oubli signalé ; insister davantage coûte sans garantir |
| Écarts affichés | Une traduction non conforme ne doit pas passer pour conforme |

Le code est dans `traducteur.py` : `Traducteur.traduire` sélectionne les termes (`termes_du_texte`),
appelle `extraire` avec le schéma `Traduction`, puis `ecarts`. Le glossaire et les textes d'exemple
sont dans `data/entreprise/traduction/`.

Le texte passe la [garde du profil document](../garde/README.md#couverture) avant la traduction (injection signalée, modération
bloquante) ; la traduction passe les contrôles de sortie, qui peuvent la retenir.

## Composants de l'exemple

```schema
size: [910, 540]
zones:
  - {id: py, label: "Processus Python : uv run exemplia", x: 200, y: 110, w: 460, h: 420, bas: true}
nodes:
  nav: {label: "Navigateur", lines: ["page /traduction", "HTMX"], x: 220, y: 10, w: 170, h: 62}
  web: {label: "web.py", lines: ["GET /traduction", "POST .../traduire"], kind: code, x: 220, y: 140, w: 170, h: 76}
  fichiers: {label: "Glossaire", lines: ["data/entreprise/", "traduction/", "glossaire.csv"], kind: disque, x: 730, y: 140, w: 170, h: 76}
  coeur: {label: "traducteur.py", lines: ["Traducteur.traduire"], kind: code, focus: true, x: 220, y: 270, w: 170, h: 76}
  outils: {label: "traducteur.py", lines: ["termes_du_texte", "ecarts"], kind: code, x: 470, y: 270, w: 170, h: 76}
  garde: {label: "garde/chaine.py", lines: ["garde_document", "entrée et sortie"], kind: code, x: 220, y: 420, w: 170, h: 76}
  llm: {label: "socle/llm.py", lines: ["ClientJournal", "...Compatible.extraire"], kind: code, x: 470, y: 420, w: 170, h: 76}
  ollama: {label: "Ollama (hôte)", lines: ["qwen3.5:9b", "llama-guard3:8b"], kind: gpu, x: 730, y: 420, w: 170, h: 76}
  mlflow: {label: "MLflow", lines: ["conteneur Docker"], kind: disque, x: 10, y: 270, w: 150, h: 76}
flows:
  - {from: nav, to: web, steps: [1, 2], label: HTTP, offset: -35, detail: "HTTP : GET de la page (1), puis POST du texte (2)"}
  - {from: web, to: nav, steps: [11], offset: 35, detail: "fragment HTML resultat.html"}
  - {from: web, to: fichiers, steps: [1, 3], detail: "lecture des textes d'exemple et du glossaire"}
  - {from: web, to: coeur, steps: [3], detail: "appel Python : traduire"}
  - {from: coeur, to: garde, steps: [4, 9], detail: "appel Python : verifier_entree (4), verifier_sortie (9)"}
  - {from: garde, to: llm, steps: [4], offset: 14, detail: "appel Python : modération"}
  - {from: coeur, to: outils, steps: [5, 7], detail: "appel Python : termes présents (5), écarts (7)"}
  - {from: coeur, to: llm, steps: [6, 8], from_side: right, to_side: left, from_offset: 20, to_offset: -22, via: 430, detail: "appel Python : extraire Traduction (6), relance (8)"}
  - {from: llm, to: ollama, steps: [4, 6, 8], label: HTTP, detail: "HTTP POST : /v1/chat/completions"}
  - {from: coeur, to: mlflow, steps: [10], label: HTTP, control: true, detail: "HTTP : export de la trace"}
```

L'exemple tourne dans l'application web lancée par `uv run exemplia`. Les modèles et l'adresse du
serveur viennent de `socle/config.py` (`EXEMPLIA_MODELE_CHAT`, `EXEMPLIA_MODELE_GARDE`,
`EXEMPLIA_LLM_BASE_URL`).

- **① Ouverture de la page.** `GET /traduction` lit les textes d'exemple et le glossaire dans
  `data/entreprise/traduction/`.
- **② Envoi du texte.** HTMX l'envoie à `POST /traduction/traduire`, qui refuse un texte vide ou de
  plus de 3 000 caractères.
- **③ Lancement.** `web.py` enveloppe le client LLM dans `ClientJournal` (via `mesurer`) et
  construit un `Traducteur`, qui relit `glossaire.csv`, puis appelle `traduire`.
- **④ Garde d'entrée.** `garde_document` vérifie la longueur, signale une formulation d'injection
  sans bloquer, puis fait modérer le texte ; la modération arrête tout.
- **⑤ Termes.** `termes_du_texte` retient les termes du glossaire présents, au singulier ou au
  pluriel.
- **⑥ Traduction.** Un appel avec les consignes, ces termes et le texte entre balises `<source>`,
  schéma `Traduction`.
- **⑦ Écarts.** `ecarts` signale les termes imposés absents et les nombres perdus ou ajoutés.
- **⑧ Relance.** En cas d'écart, un second appel reçoit leur liste, puis `ecarts` est rejoué.
- **⑨ Garde de sortie.** La traduction passe les contrôles de sortie, qui peuvent la retenir.
- **⑩ Traces.** La trace, avec les appels au modèle, part vers MLflow.
- **⑪ Résultat.** `resultat.html` affiche la traduction, les termes imposés, les écarts restants, le
  nombre d'appels et la durée.

**Ce que fait le GPU.** Seul Ollama calcule sur le GPU : la modération (④) et la traduction (⑥, et ⑧
en cas d'écart). La sélection des termes et les contrôles sont du code Python sur le CPU.
