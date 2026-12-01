# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer extraction` : part des champs lus à l'identique (numéro,
date, nombre de lignes, trois totaux, dans `evaluation/extraction.jsonl`) et statut attendu. Aucun
juge LLM.

Avec `qwen3.5:9b`, sur les trois factures d'exemple (mesure du 01/12/2026) : champs corrects 18/18,
statut correct 3/3, dont les deux factures fausses (total TTC, total HT) signalées. Trois images
nettes montrent que la chaîne fonctionne, pas le taux d'erreur sur de vrais scans.
