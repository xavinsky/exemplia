# Comment ça marche ?

```schema
size: [770, 320]
nodes:
  docs: {label: Documents, sub: Markdown, external: true, x: 20, y: 20, w: 150}
  index: {label: Index, sub: Qdrant, x: 20, y: 240, w: 150}
  question: {label: Question, external: true, x: 220, y: 20, w: 160}
  entree: {label: Garde d'entrée, x: 220, y: 130, w: 160}
  recherche: {label: Recherche hybride, sub: "dense + BM25, RRF", focus: true, x: 220, y: 240, w: 160}
  rerank: {label: Reranker, sub: "optionnel, CPU", x: 426, y: 240, w: 136}
  llm: {label: LLM, sub: "qwen3.5:9b", x: 610, y: 240, w: 140}
  sortie: {label: Garde de sortie, sub: LLM juge, x: 610, y: 130, w: 140}
  reponse: {label: Réponse citée, external: true, x: 610, y: 20, w: 140}
flows:
  - {from: docs, to: index, text: "Hors ligne, un script découpe les documents par section et indexe chaque passage deux fois, par son sens (embeddings) et par ses mots (BM25), avec son niveau d'accès."}
  - {from: question, to: entree, text: "La question passe la garde d'entrée : longueur, injection, modération."}
  - {from: entree, to: recherche, text: "Elle est recherchée par le sens et par les mots."}
  - {from: index, to: recherche, text: "Qdrant écarte les passages hors du niveau d'accès et fusionne les deux classements (RRF)."}
  - {from: recherche, to: rerank, text: "Un cross-encoder multilingue peut reclasser les candidats."}
  - {from: rerank, to: llm, text: "Les meilleurs passages sont numérotés, délimités et placés dans le prompt."}
  - {from: llm, to: sortie, text: "Le modèle rédige avec des citations [n] ; le code retire celles qui n'existent pas."}
  - {from: sortie, to: reponse, text: "La réponse n'est affichée que si la garde de sortie l'accepte."}
```

## Points clés

- **Le filtre d'accès est dans la requête Qdrant**, pas après.
- **Recherche hybride** : sens des phrases (dense) et termes exacts (BM25).
- **Indexation incrémentale** : seuls les passages modifiés sont revectorisés.
- **Réponse honnête** : sans passage pertinent, le modèle répond qu'il ne trouve pas.

## Briques

| Brique | Rôle |
|---|---|
| Qdrant | Index hybride : vecteurs denses et sparses, filtre par niveau d'accès |
| Ollama, `qwen3-embedding:0.6b` | Vecteurs denses des passages et des questions |
| fastembed (ONNX, CPU) | BM25 et reranker `bge-reranker-v2-m3` |
| Ollama, `qwen3.5:9b` | Rédaction de la réponse citée |
| MLflow | Spans typés : `RETRIEVER`, `RERANKER`, garde |
