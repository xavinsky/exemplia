# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer synthese` : couverture (part des faits attendus présents
dans le résumé, listés dans `evaluation/synthese.jsonl`), absence de nombre inventé et part des
citations vérifiées. Aucun juge LLM.

Avec `qwen3.5:9b`, sur les deux documents (mesure du 01/12/2026) : citations vérifiées 13/13, aucun
nombre absent du document, faits attendus présents 7/7 dans le fil d'emails et 6/8 dans le compte
rendu de réunion. Deux documents ne font pas une mesure de qualité : le jeu sert à repérer une
régression après un changement de prompt ou de modèle.

La fidélité des reformulations n'est pas mesurée : elle se contrôle en lisant chaque point contre sa
citation.
