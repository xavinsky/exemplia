# Fonctionnement

## Cycle MLOps

![Comparaison des quatre runs dans MLflow](../../../captures/mlflow-comparaison.png)

Page de comparaison de MLflow, atteinte depuis la page `/tri-tickets` : les quatre runs, `approche`
en paramètre, exactitude et latence en métriques. Chaque approche y garde ses artefacts — matrice de
confusion, rapport de classification, modèle enregistré.

## Composants de l'exemple

L'exemple a deux chemins : la prédiction, servie par la page web, et le cycle d'expériences, lancé
en ligne de commande, qui produit les modèles que la page charge.

### Prédiction dans la page web

```schema
size: [910, 580]
zones:
  - {id: py, label: "Processus Python : uv run exemplia", x: 200, y: 110, w: 460, h: 320, bas: true, droite: true}
nodes:
  nav: {label: "Navigateur", lines: ["page /tri-tickets", "HTMX"], x: 220, y: 10, w: 170, h: 62}
  web: {label: "web.py", lines: ["GET /tri-tickets", "POST .../predire"], kind: code, x: 220, y: 140, w: 170, h: 76}
  mlflow: {label: "MLflow", lines: ["conteneur Docker", "runs, registres", "traces"], kind: disque, x: 730, y: 140, w: 170, h: 256}
  mod: {label: "Modèle pyfunc", lines: ["TF-IDF, embeddings,", "LLM ou CamemBERT"], kind: code, focus: true, x: 220, y: 310, w: 170, h: 76}
  torch: {label: "PyTorch", lines: ["transformers", "CamemBERT affiné"], kind: gpu, x: 10, y: 310, w: 150, h: 76}
  ollama: {label: "Ollama (hôte)", lines: ["qwen3.5:9b", "qwen3-embedding:0.6b"], kind: gpu, x: 730, y: 470, w: 170, h: 76}
flows:
  - {from: nav, to: web, steps: [1, 3], label: HTTP, offset: -35, detail: "HTTP : GET de la page (1), puis POST du texte et de l'approche (3)"}
  - {from: web, to: nav, steps: [10], offset: 35, detail: "fragment HTML : catégorie, score, mesure"}
  - {from: web, to: mlflow, steps: [2, 9], label: HTTP, to_offset: -90, detail: "HTTP : API REST des runs et de l'alias champion (2), traces des appels OpenAI (9)"}
  - {from: web, to: mod, steps: [5], detail: "appel Python : predict, client journalisé"}
  - {from: mlflow, to: mod, steps: [4], label: HTTP, from_offset: 60, to_offset: -20, detail: "HTTP, la première fois : artefacts du modèle"}
  - {from: mod, to: mlflow, steps: [7], label: HTTP, from_offset: 22, to_offset: 102, control: true, detail: "HTTP, à la première prédiction : prompt tri-tickets-zero-shot"}
  - {from: mod, to: torch, steps: [6], control: true, detail: "appel Python : pipeline text-classification"}
  - {from: mod, to: ollama, steps: [8], from_side: bottom, to_side: left, label: HTTP, control: true, detail: "HTTP POST : /v1/embeddings ou /v1/chat/completions"}
```

`uv run exemplia` démarre l'application FastAPI ; le routeur de `web.py` sert la page
`/tri-tickets`. Il ne lit ni PostgreSQL ni fichier local : runs, modèles et prompt sont lus dans le
serveur MLflow (`EXEMPLIA_MLFLOW_TRACKING_URI`, `http://localhost:5000` par défaut).

- **① Ouverture de la page.** Le navigateur demande `/tri-tickets` ; la page contient le formulaire
  de prédiction et les tickets d'exemple.
- **② État de MLflow.** `_etat_mlflow` interroge MLflow par son API REST : runs de l'expérience
  `tri-tickets` (`search_runs`, meilleur F1 par approche) et version du modèle `tri-tickets` qui
  porte l'alias `champion`. La page affiche la comparaison et les liens vers MLflow ; la même
  lecture est refaite à chaque prédiction.
- **③ Demande de prédiction.** HTMX envoie le texte du ticket et l'approche choisie : `champion`,
  ou l'identifiant du meilleur run d'une approche.
- **④ Chargement du modèle.** `mlflow.pyfunc.load_model` télécharge les artefacts de
  `models:/tri-tickets@champion` ou `runs:/<run_id>/modele` ; le modèle chargé est gardé en mémoire
  par référence (`lru_cache`).
- **⑤ Prédiction.** Sous `mesurer`, `_brancher_client` donne aux modèles qui appellent un serveur
  (embeddings, LLM) un `ClientJournal` qui compte les appels et retient les échanges, puis
  `predict([texte])` est appelé. Le pipeline TF-IDF calcule tout dans le processus, avec
  scikit-learn.
- **⑥ CamemBERT.** Le modèle enregistré avec `mlflow.transformers` est un pipeline
  `text-classification` exécuté par PyTorch dans le processus ; il renvoie l'étiquette et un score.
- **⑦ Prompt versionné.** `ClassifieurLLM` lit à sa première prédiction le gabarit référencé par
  son URI dans le Prompt Registry (`tri-tickets-zero-shot`), puis le garde en mémoire.
- **⑧ Appel au serveur de modèles.** `ClassifieurEmbeddings` envoie le texte à `/v1/embeddings`
  puis applique sa régression logistique ; `ClassifieurLLM` envoie le prompt, ticket encadré par
  `delimiter`, à `/v1/chat/completions` avec un `response_format` JSON Schema (classe
  `Categorie`), validé par Pydantic. Les noms de modèles sont ceux enregistrés avec le run, lus dans
  la configuration au moment de l'expérience.
- **⑨ Traces.** `tracage.activer("exemplia")`, appelé au démarrage de l'application, active
  l'autolog OpenAI : chaque appel au serveur de modèles part en trace dans l'expérience `exemplia`.
  TF-IDF et CamemBERT n'en produisent aucune.
- **⑩ Réponse.** Le fragment `prediction.html` affiche la catégorie, le score pour CamemBERT, le
  nombre d'appels, la durée et les échanges avec le modèle.

### Cycle d'expériences et fine-tuning

```schema
size: [910, 530]
zones:
  - {id: py, label: "Processus Python : make experiences", x: 200, y: 10, w: 460, h: 410, bas: true, droite: true}
nodes:
  exp: {label: "experiences.py", lines: ["jeu_de_donnees", "lancer_*", "promouvoir_champion"], kind: code, focus: true, x: 220, y: 40, w: 170, h: 76}
  gen: {label: "socle/entreprise.py", lines: ["generer : 300 tickets"], kind: code, x: 470, y: 40, w: 170, h: 76}
  mlflow: {label: "MLflow", lines: ["conteneur Docker", "expérience", "tri-tickets"], kind: disque, x: 10, y: 40, w: 150, h: 76}
  mod: {label: "modeles.py", lines: ["pipeline_tfidf", "Classifieur", "Embeddings, LLM"], kind: code, x: 470, y: 170, w: 170, h: 76}
  ollama: {label: "Ollama (hôte)", lines: ["qwen3.5:9b", "qwen3-embedding:0.6b"], kind: gpu, x: 730, y: 170, w: 170, h: 76}
  ft: {label: "fine_tuning.py", lines: ["Trainer, pipeline"], kind: code, x: 220, y: 320, w: 170, h: 76}
  gpu: {label: "GPU CUDA", lines: ["PyTorch"], kind: gpu, x: 730, y: 320, w: 170, h: 76}
  hub: {label: "Hugging Face Hub", lines: ["almanach/camembert-base"], kind: externe, x: 220, y: 440, w: 170, h: 76}
flows:
  - {from: exp, to: gen, steps: [1], detail: "appel Python : tickets en mémoire"}
  - {from: exp, to: mod, steps: [2], from_side: bottom, to_side: left, from_offset: 35, detail: "appel Python : fit, predict"}
  - {from: mod, to: ollama, steps: [3, 5], label: HTTP, detail: "HTTP POST : /v1/embeddings (3), /v1/chat/completions (5)"}
  - {from: exp, to: mlflow, steps: [4, 6, 7, 13], label: REST, detail: "HTTP, API REST : prompt, runs, modèles, alias champion"}
  - {from: hub, to: ft, steps: [8], label: HTTPS, detail: "HTTPS GET, la première fois : poids, tokenizer"}
  - {from: ft, to: exp, steps: [9, 12], offset: -45, detail: "appel Python : jeu_de_donnees (9), promotion (12)"}
  - {from: ft, to: gpu, steps: [10], detail: "noyaux CUDA : 20 époques, test"}
  - {from: ft, to: mlflow, steps: [11], from_side: left, to_side: bottom, label: HTTP, detail: "HTTP : run camembert-fine-tuning"}
```

`make experiences` lance `uv run python -m exemplia.tri_tickets.experiences` (approches `tfidf`,
`embeddings`, `llm`), puis `uv run python -m exemplia.tri_tickets.fine_tuning --promouvoir`, qui
demande le groupe de dépendances `gpu`. Les deux scripts écrivent dans l'expérience `tri-tickets`
du serveur MLflow ; aucun ne lit PostgreSQL.

- **① Jeu de données.** `jeu_de_donnees` génère les 300 tickets en mémoire (`entreprise.generer`,
  graine fixe) et les sépare avec `StratifiedGroupKFold` : groupes par formulation d'origine,
  strates par catégorie, une part sur cinq en test.
- **② Entraînement et évaluation.** Chaque approche est un run MLflow. Le pipeline TF-IDF et les
  régressions logistiques sont entraînés par scikit-learn ; `_evaluer` prédit le jeu de test et
  mesure F1 macro, exactitude et latence par ticket.
- **③ Embeddings.** `ClassifieurEmbeddings` envoie les tickets d'entraînement, puis ceux de test,
  à `/v1/embeddings` (`EXEMPLIA_MODELE_EMBEDDINGS`, `qwen3-embedding:0.6b` par défaut), en une requête
  par lot.
- **④ Prompt.** Avant le run `llm`, `mlflow.genai.register_prompt` enregistre `PROMPT_ZERO_SHOT`
  sous le nom `tri-tickets-zero-shot` ; l'URI de la version est passée au classifieur.
- **⑤ Classification par le LLM.** `ClassifieurLLM` charge ce prompt depuis le Prompt Registry et
  appelle `/v1/chat/completions` une fois par ticket de test, avec sortie structurée
  (`EXEMPLIA_MODELE_CHAT`, `qwen3.5:9b` par défaut). Aucun entraînement.
- **⑥ Enregistrement des runs.** Pour chaque run : paramètres, métriques, rapport de
  classification, matrice de confusion et modèle (`mlflow.sklearn.log_model` pour TF-IDF,
  `mlflow.pyfunc.log_model` pour les deux autres, sans le client réseau).
- **⑦ Promotion.** `promouvoir_champion` retient les runs à moins d'un point du meilleur F1 macro,
  prend le plus rapide, l'enregistre comme nouvelle version de `tri-tickets` et lui donne l'alias
  `champion` et le tag `approche`. Ici, seuls les runs qui viennent d'être lancés sont comparés.
- **⑧ Modèle de base.** `fine_tuning.py` s'arrête si CUDA est absent, puis charge
  `almanach/camembert-base` (tokenizer et modèle avec une tête de classification à cinq classes),
  téléchargé depuis le Hugging Face Hub au premier lancement.
- **⑨ Même découpage.** Le script reprend `jeu_de_donnees` : le jeu de test est celui des autres
  approches.
- **⑩ Fine-tuning sur le GPU.** Le `Trainer` de transformers entraîne 20 époques (taux 5e-5, lots
  de 16, bf16 si la carte le prend en charge) et évalue à chaque époque ; un pipeline
  `text-classification` sur le GPU prédit ensuite le jeu de test pour mesurer les mêmes métriques.
- **⑪ Run CamemBERT.** Le run `camembert-fine-tuning` enregistre paramètres, métriques et le
  pipeline avec `mlflow.transformers.log_model`.
- **⑫ Promotion sur tous les runs.** Avec `--promouvoir`, `resultats_experience` relit tous les
  runs de l'expérience qui ont des métriques, fine-tuning compris, et applique la même règle.
- **⑬ Nouveau champion.** La règle crée une nouvelle version de `tri-tickets` et déplace l'alias
  `champion` ; la page le charge à la prochaine prédiction sur cet alias, sans redéploiement.

**Ce que fait le GPU.** Ollama sert sur le GPU le modèle d'embeddings et le LLM (⑧ de la prédiction, ③ et
⑤ du cycle d'expériences) : des passes avant, sans entraînement. Le seul entraînement sur le GPU est le
fine-tuning de CamemBERT (⑩), par PyTorch dans le processus du script. TF-IDF, les régressions
logistiques et les métriques tournent sur le CPU. Dans l'application web, le pipeline CamemBERT
rechargé par MLflow est placé sur le GPU quand CUDA est disponible, sinon sur le CPU (variable
`MLFLOW_DEFAULT_PREDICTION_DEVICE` pour forcer un périphérique).

Avant la prédiction, le ticket passe la [garde du profil document](../garde/README.md#couverture), sans modération : longueur et
signalement d'injection. La réponse est une catégorie d'une liste fermée, sans contrôle de sortie.
