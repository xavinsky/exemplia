# Fonctionnement

## Détail du fonctionnement

| Étape | Choix | Raison |
|---|---|---|
| Découpage | Par section Markdown, puis par paragraphes au-delà de 900 caractères, chevauchement d'un paragraphe | Les sections sont des unités de sens ; le titre du document et de la section est ajouté au texte indexé |
| Identifiant de passage | `document#section#rang-dans-la-section` | Ajouter ou retirer une section ne renomme pas les autres : l'indexation ne retraite que ce qui a changé |
| Recherche hybride | Dense + BM25, fusion RRF dans Qdrant | Le dense trouve les reformulations, le BM25 les termes exacts (« R5 », « article 28 ») |
| Filtre d'accès | Dans la requête Qdrant (`MatchAny` sur `acces`) | Un passage interdit n'est jamais récupéré, donc jamais envoyé au LLM ni tracé |
| Reranking | Cross-encoder multilingue (fastembed, CPU), seuil optionnel | Lit question et passage ensemble : plus précis que la fusion pour ordonner les candidats |
| Génération | Sources numérotées et délimitées, citations `[n]` obligatoires | Vérifiable, et le contenu des documents est traité comme une donnée |
| Citations | Les numéros inexistants sont retirés par le code | Le modèle peut citer une source qui n'existe pas |
| Non-réponse | La phrase imposée par le prompt est exclue du contrôle de fuite | Sans cela, la garde bloque « Je ne trouve pas cette information… », qui est la bonne réponse |

Niveaux d'accès : `public` ⊂ `interne` ⊂ `confidentiel`.

## Composants de l'exemple

```schema
size: [910, 540]
zones:
  - {id: py, label: "Processus Python : uv run exemplia", x: 200, y: 110, w: 460, h: 420, bas: true}
nodes:
  nav: {label: Navigateur, lines: ["page /rag, HTMX"], x: 220, y: 10, w: 170, h: 62}
  idx: {label: indexer.py, lines: ["script d'indexation"], kind: code, x: 470, y: 10, w: 170, h: 62}
  docs: {label: Documents, lines: ["data/entreprise/", "Markdown, en-tête acces"], kind: disque, x: 730, y: 10, w: 170, h: 62}
  web: {label: web.py, lines: ["POST /rag/question"], kind: code, x: 220, y: 140, w: 170, h: 76}
  hub: {label: Hugging Face Hub, lines: ["Qdrant/bm25", "bge-reranker-v2-m3"], kind: externe, x: 730, y: 140, w: 170, h: 76}
  pipe: {label: pipeline.py, lines: ["RAG.repondre"], kind: code, focus: true, x: 220, y: 270, w: 170, h: 76}
  index: {label: index.py, lines: ["IndexHybride", "BM25, reranker (CPU)"], kind: code, x: 470, y: 270, w: 170, h: 76}
  qdrant: {label: Qdrant, lines: ["collection", "documents_entreprise"], kind: disque, x: 730, y: 270, w: 170, h: 76}
  garde: {label: garde/chaine.py, lines: ["garde_standard"], kind: code, x: 220, y: 420, w: 170, h: 76}
  llm: {label: socle/llm.py, lines: ["ClientOpenAI", "Compatible"], kind: code, x: 470, y: 420, w: 170, h: 76}
  ollama: {label: Ollama (hôte), lines: ["qwen3-embedding:0.6b", "qwen3.5:9b, gemma4:12b", "llama-guard3:8b"], kind: gpu, x: 730, y: 420, w: 170, h: 76}
  mlflow: {label: MLflow, lines: ["expérience exemplia"], kind: disque, x: 10, y: 270, w: 150, h: 76}
flows:
  - {from: docs, to: idx, steps: [1], detail: "lecture des fichiers, découpage en passages"}
  - {from: idx, to: index, steps: [2a], detail: "appel Python : synchroniser"}
  - {from: nav, to: web, steps: [3], label: HTTP, detail: "HTTP POST : question, niveau d'accès, rerank"}
  - {from: web, to: pipe, steps: [4], detail: "appel Python : repondre"}
  - {from: pipe, to: index, steps: [6, 8], offset: -20, detail: "appel Python : rechercher, scorer"}
  - {from: pipe, to: garde, steps: [5, 10], detail: "appel Python : garde d'entrée, de sortie"}
  - {from: pipe, to: llm, steps: [9], from_side: right, to_side: left, from_offset: 20, to_offset: -22, detail: "appel Python : discuter, 5 sources"}
  - {from: index, to: llm, steps: [2c, 6], from_offset: 30, to_offset: 30, detail: "appel Python : vectoriser"}
  - {from: garde, to: llm, steps: [5, 10], offset: 14, detail: "appel Python : discuter, extraire"}
  - {from: index, to: qdrant, steps: [2b, 2d, 7], label: REST, detail: "HTTP REST : scroll (2b), upsert et delete (2d), query_points (7)"}
  - {from: hub, to: index, steps: [2c, 8], to_side: right, from_side: left, to_offset: -20, label: HTTPS, control: true, detail: "HTTPS, la première fois : poids ONNX"}
  - {from: llm, to: ollama, steps: [2c, 5, 6, 9, 10], label: HTTP, detail: "HTTP POST : /v1/embeddings, /v1/chat/completions"}
  - {from: py, to: mlflow, steps: [11], from_side: left, to_side: right, from_offset: -12, label: REST, control: true, detail: "HTTP REST : traces et spans"}
```

L'index est construit à part, par `uv run python -m exemplia.rag.indexer`, qui lit les documents
Markdown de `data/entreprise/documents/` (`EXEMPLIA_DOCUMENTS_DIR`). Les questions passent ensuite par
la page `/rag` de l'application `uv run exemplia`. Les modèles sont ceux de `socle/config.py`,
surchargeables par `.env` (`EXEMPLIA_MODELE_EMBEDDINGS`, `EXEMPLIA_MODELE_CHAT`, `EXEMPLIA_MODELE_GARDE`,
`EXEMPLIA_MODELE_JUGE`) ; Qdrant est joint sur `EXEMPLIA_QDRANT_URL`, Ollama sur `EXEMPLIA_LLM_BASE_URL`.

- **① Découpage.** `charger_documents` lit chaque fichier `.md` et son niveau d'accès (en-tête
  `acces`) ; `decouper` produit des passages par section, puis par paragraphes au-delà de 900
  caractères, avec un identifiant `document#section#rang`.
- **②a Synchronisation.** Le script appelle `IndexHybride.synchroniser` avec tous les passages.
- **②b Lecture de l'index.** `scroll` relit les passages déjà présents dans Qdrant, pour repérer les
  nouveaux, les modifiés et les disparus.
- **②c Vectorisation.** Seuls les passages nouveaux ou modifiés sont vectorisés : vecteurs denses
  demandés à Ollama sur `/v1/embeddings` (`qwen3-embedding:0.6b`), vecteurs BM25 calculés par
  fastembed sur le CPU. Au premier usage, fastembed télécharge le modèle `Qdrant/bm25` depuis le
  Hugging Face Hub.
- **②d Écriture.** `upsert` enregistre ces vecteurs, avec le passage en payload, et les passages
  disparus sont supprimés.
- **③ Requête.** Le formulaire HTMX envoie la question, le niveau d'accès (`public`, `interne`,
  `confidentiel`) et la case de reranking ; la réponse revient sous forme de fragment HTML
  (`reponse.html`), avec les passages récupérés et le nombre d'appels au modèle.
- **④ Pipeline.** `web.py` construit la garde, un `IndexHybride` qui partage le client compté par
  `mesurer`, et le reranker si la case est cochée, puis appelle `RAG.repondre`.
- **⑤ Garde d'entrée.** Longueur, injection par règles, puis modération par `llama-guard3:8b` via
  Ollama. Le masquage des données personnelles est désactivé pour cet exemple
  (`masquer_donnees_personnelles=False`). Un blocage renvoie le message de refus sans recherche.
- **⑥ Recherche hybride.** `rechercher` vectorise la question avec Ollama et l'encode en BM25 sur le
  CPU.
- **⑦ Requête Qdrant.** Un seul `query_points` : deux `prefetch` (dense et BM25, 20 candidats
  chacun), tous deux filtrés par `MatchAny` sur le champ `acces`, fusionnés par RRF dans Qdrant. Un
  passage hors du niveau d'accès n'est jamais renvoyé.
- **⑧ Reranking, optionnel.** `RerankerFastembed` note chaque couple question-passage avec le
  cross-encoder `BAAI/bge-reranker-v2-m3` (ONNX, CPU), téléchargé au premier
  usage ; les candidats sont triés par ce score. Les 5 premiers sont retenus.
- **⑨ Génération.** Les 5 passages sont délimités et numérotés, puis envoyés à `qwen3.5:9b` sur
  `/v1/chat/completions` avec la consigne de citer `[n]`. Sans passage, la réponse est la phrase de
  non-réponse, sans appel au modèle. `_nettoyer_citations` retire ensuite les numéros qui ne
  correspondent à aucune source.
- **⑩ Garde de sortie.** Fuite du prompt système (n-grammes communs), IBAN et cartes bancaires par
  Presidio et spaCy (blocage), puis juge `gemma4:12b`, appelé en sortie structurée
  (`response_format` JSON Schema) avec la question et les passages retenus.
- **⑪ Traces.** `tracage.activer("exemplia")`, appelé au démarrage, active l'autolog OpenAI de
  MLflow : chaque appel à Ollama est tracé, ainsi que les spans `rag.repondre`,
  `rag.recherche_hybride` (`RETRIEVER`), `rag.rerank` (`RERANKER`) et un span par contrôle de garde.
  Si MLflow est injoignable au démarrage, le traçage est désactivé sans erreur.

**Ce que fait le GPU.** Seul Ollama calcule sur le GPU : les embeddings `qwen3-embedding:0.6b` à
l'indexation et pour chaque question, la modération `llama-guard3:8b`, la génération
`qwen3.5:9b` et le juge `gemma4:12b`, soit quatre appels de modèle par question qui passe la
garde. BM25 et le reranker (fastembed, ONNX), Presidio et spaCy tournent sur le CPU du processus
Python ; la fusion RRF et le filtre d'accès sont faits par Qdrant.
