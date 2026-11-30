# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer rag` : rappel des documents attendus, absence de fuite
d'accès, citations présentes (ou absentes pour une question sans réponse), et `Correctness` du juge
sur les faits attendus.

Avec `qwen3-embedding:0.6b`, `qwen3.5:9b` et le reranker Jina, sur 13 questions : rappel des
documents 11/11 (les questions qui attendent un document), aucune fuite d'accès 13/13, citations
13/13, exactitude (juge) 12/13, soit un intervalle à 95 % de 0,67 à 0,99 — le point manquant est
une réponse correcte mais incomplète, qui omet un des faits attendus.

## Recherche seule

Les 13 questions ci-dessus ne départagent pas deux rerankers : le bon document figure presque
toujours parmi les passages retenus. `evaluation/rag_recherche.jsonl` pose 48 questions reformulées
et vise un passage précis :

```bash
uv run python -m exemplia.rag.comparer_rerankers   # un ou plusieurs modèles en arguments
```

Il compare la fusion seule et chaque reranker : bon passage en tête, dans les 5 premiers, et MRR.
Aucune réponse n'est générée.
