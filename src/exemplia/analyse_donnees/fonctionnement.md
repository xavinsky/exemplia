# Fonctionnement

## Détail du fonctionnement

| Protection | Ce qu'elle empêche | Où |
|---|---|---|
| Une seule instruction, arbre de type requête | `DROP`, `UPDATE`, requêtes enchaînées, CTE contenant un `DELETE` | `sql.valider_sql` |
| Liste de tables autorisées | Lecture de `journal_actions`, `information_schema`, catalogues système | `sql.valider_sql` |
| Colonnes interdites, `SELECT *` interdit sur `clients` | Lecture des emails | `sql.valider_sql` |
| Fonctions interdites (`pg_*`, `dblink`, `set_config`...) | Lecture de fichiers, attente volontaire, changement de paramètres | `sql.valider_sql` |
| `LIMIT` imposé (200) | Résultats énormes | `sql.valider_sql` |
| Rôle `lecteur` en lecture seule, `statement_timeout` de 5 s | Toute écriture, requêtes trop coûteuses, y compris si la validation a un angle mort | `docker/postgres/init.sql` |
| Droits `SELECT` du rôle, table par table et colonne par colonne | Lecture des emails et des autres tables, y compris par une référence de ligne (`SELECT c FROM clients c`) que la validation laisse passer | `socle.base_donnees.DROITS_LECTURE` |

Les deux niveaux se complètent : le rôle borne ce qui peut être lu ou écrit, quelle que soit la
forme de la requête ; la validation ajoute les règles qu'un droit SQL n'exprime pas (une seule
requête, `LIMIT`, fonctions interdites) et peut avoir des angles morts. Les droits de lecture sont
posés au chargement des données (`exemplia-donnees`), après la création des tables.

**Le LLM ne calcule jamais.** Il écrit la requête puis rédige la synthèse à partir du résultat, qui
est affiché avec la requête exécutée. Le schéma envoyé au LLM est construit depuis les métadonnées
SQLAlchemy (types, clés étrangères, commentaires des colonnes) et n'inclut pas les colonnes
interdites.

## Composants de l'exemple

```schema
size: [910, 540]
zones:
  - {id: py, label: "Processus Python : uv run exemplia", x: 200, y: 110, w: 460, h: 420, bas: true}
nodes:
  nav: {label: "Navigateur", lines: ["page /analyse, HTMX"], x: 220, y: 10, w: 170, h: 62}
  web: {label: "web.py", lines: ["POST /analyse/question"], kind: code, x: 220, y: 140, w: 170, h: 76}
  sql: {label: "sql.py", lines: ["valider_sql, sqlglot"], kind: code, x: 470, y: 140, w: 170, h: 76}
  ana: {label: "analyste.py", lines: ["Analyste.repondre", "schema_documente"], kind: code, focus: true, x: 220, y: 270, w: 170, h: 76}
  pg: {label: "PostgreSQL", lines: ["conteneur Docker", "rôle lecteur"], kind: disque, x: 730, y: 270, w: 170, h: 76}
  garde: {label: "garde/chaine.py", lines: ["verifier_entree", "longueur, injection,", "modération"], kind: code, x: 220, y: 420, w: 170, h: 76}
  llm: {label: "socle/llm.py", lines: ["ClientJournal", "ClientOpenAI", "Compatible"], kind: code, x: 470, y: 420, w: 170, h: 76}
  ollama: {label: "Ollama (hôte)", lines: ["qwen3.5:9b", "llama-guard3:8b"], kind: gpu, x: 730, y: 420, w: 170, h: 76}
  mlflow: {label: "MLflow", lines: ["conteneur Docker"], kind: disque, x: 10, y: 270, w: 150, h: 76}
flows:
  - {from: nav, to: web, steps: [1], label: HTTP, offset: -35, detail: "HTTP POST : question"}
  - {from: web, to: nav, steps: [13], offset: 35, detail: "HTTP : fragment HTML resultat.html"}
  - {from: web, to: ana, steps: [2], detail: "appel Python : repondre"}
  - {from: ana, to: garde, steps: [3], detail: "appel Python : la question"}
  - {from: garde, to: llm, steps: [4], offset: 14, detail: "appel Python : discuter, modèle de garde"}
  - {from: llm, to: ollama, steps: [5, 7, 11], label: HTTP, detail: "HTTP POST : /v1/chat/completions"}
  - {from: ana, to: llm, steps: [6, "6'", 10], from_side: right, to_side: left, from_offset: 20, to_offset: -22, via: 430, detail: "appel Python : extraire RequeteSQL, correction après erreur, synthèse"}
  - {from: ana, to: sql, steps: [8], from_side: right, to_side: left, from_offset: -20, via: 430, detail: "appel Python : SQL généré"}
  - {from: ana, to: pg, steps: [9], label: SQL, detail: "SQL SELECT : SQLAlchemy, psycopg"}
  - {from: ana, to: mlflow, steps: [12], label: HTTP, control: true, detail: "HTTP : export de la trace"}
```

L'exemple tourne dans l'application web lancée par `uv run exemplia` (`app.py`, FastAPI et
uvicorn). Il lit les tables `produits`, `clients`, `commandes`, `lignes_commande` et `tickets` de la
base `entreprise`, avec la connexion `EXEMPLIA_DATABASE_URL_LECTURE`. Les modèles et l'adresse du
serveur viennent de `socle/config.py` (`EXEMPLIA_MODELE_CHAT`, `EXEMPLIA_MODELE_GARDE`,
`EXEMPLIA_LLM_BASE_URL`).

- **① Envoi de la question.** La page `/analyse` envoie la question par HTMX à
  `POST /analyse/question`.
- **② Construction de l'analyste.** `web.py` enveloppe le client LLM dans `ClientJournal` (via
  `mesurer`), construit la garde avec `garde_standard(juge=False, masquer_donnees_personnelles=False)`
  et appelle `Analyste.repondre`, tracé dans MLflow sous le nom `analyse.repondre`. Le dialecte SQL
  est déduit du moteur SQLAlchemy de lecture.
- **③ Garde d'entrée.** `verifier_entree` applique dans l'ordre le contrôle de longueur, les
  expressions régulières d'injection, puis la modération ; chaque contrôle est un span MLflow. Un
  blocage arrête tout et renvoie `MESSAGE_BLOCAGE_ENTREE`.
- **④ ⑤ Modération.** `ControleModeration` envoie la question seule au modèle `llama-guard3:8b`,
  qui répond `safe` ou `unsafe` suivi des catégories.
- **⑥ ⑦ Génération de la requête.** Le prompt système contient le schéma documenté, construit
  depuis les métadonnées SQLAlchemy des cinq tables autorisées, sans la colonne `email`.
  `extraire` demande à `qwen3.5:9b` une sortie `RequeteSQL` (raisonnement, requête), contrainte par
  un `response_format` de type `json_schema`.
- **⑧ Validation.** `valider_sql` analyse la requête avec sqlglot : une seule requête, tables
  autorisées, ni colonne `email` ni `SELECT *` sur `clients`, pas de fonctions `pg_*`, `dblink`,
  `set_config`..., et `LIMIT 200` imposé si la limite est absente ou plus grande.
- **⑨ Exécution.** La requête validée est exécutée avec le rôle PostgreSQL `lecteur`, en lecture
  seule et avec un `statement_timeout` de 5 s (`docker/postgres/init.sql`), dans un span
  `analyse.execution_sql`.
- **⑥' Correction.** Si la validation ou l'exécution échoue, le message d'erreur est ajouté à la
  conversation et le modèle propose une nouvelle requête ; `tentatives=2` donne un seul essai de
  correction, après quoi la réponse indique qu'aucune requête valide n'a été construite.
- **⑩ ⑪ Synthèse.** La question, la requête entre balises `<requete>` et au plus 50 lignes du
  résultat entre balises `<resultat>` sont envoyées à `qwen3.5:9b`, avec la consigne de n'utiliser
  que les chiffres présents.
- **Garde de sortie.** La synthèse et les lignes affichées passent `verifier_sortie` (fuite du
  prompt, IBAN, numéros de carte) ; un blocage retire la synthèse et le tableau.
- **⑫ Traces.** À la fin de `repondre`, la trace (spans de garde, d'exécution SQL et appels au
  client OpenAI tracés par `mlflow.openai.autolog`) part vers le serveur MLflow de
  `EXEMPLIA_MLFLOW_TRACKING_URI`. Si le traçage est désactivé ou le serveur injoignable au démarrage,
  rien n'est envoyé.
- **⑬ Résultat.** `resultat.html` affiche la synthèse, la requête exécutée, le tableau du résultat,
  les erreurs de génération éventuelles et les échanges avec le modèle.

**Ce que fait le GPU.** Ollama fait tourner sur le GPU `llama-guard3:8b` pour la modération (⑤)
et `qwen3.5:9b` pour la requête et la synthèse (⑦, ⑪) : trois appels par question, plus un par
correction. Si `EXEMPLIA_CLASSIFIEUR_INJECTION` est renseigné, le classifieur d'injection de la garde
tourne aussi en local, avec transformers. La validation sqlglot, l'exécution SQL dans PostgreSQL et
la mise en forme sont sur le CPU : les chiffres affichés ne passent jamais par le modèle.
