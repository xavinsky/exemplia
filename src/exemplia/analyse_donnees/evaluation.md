# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer analyse_donnees` : chaque question du jeu a une
requête de référence ; le scorer compare les valeurs obtenues, indépendamment de l'ordre des lignes
et des colonnes et du type numérique.

Avec `qwen3.5:9b`, sur les 10 questions (mesure du 01/12/2026) : requête exécutée 10/10, résultat
identique à la référence 8/10. Les deux écarts tiennent aux colonnes rendues : l'identifiant du
produit à la place de son libellé, et une colonne de plus que demandé. Le scorer compare toutes les
valeurs, et les compte comme des échecs.
