# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer analyse_donnees` : chaque question du jeu a une
requête de référence ; le scorer compare les valeurs obtenues, indépendamment de l'ordre des lignes
et des colonnes et du type numérique, et admet des colonnes en plus.

Avec `qwen3.5:9b`, sur les 10 questions (mesure du 02/12/2026, trois exécutions identiques) : requête
exécutée 10/10, résultat identique à la référence 9/10. Le résultat attendu doit se retrouver dans
le résultat obtenu : une colonne de contexte en plus (le type du produit à côté de son libellé) n'est
pas une erreur, des valeurs différentes en sont une. L'échec porte sur « Combien de clients n'ont
passé aucune commande ? » : le modèle écrit une requête qui compare des types incompatibles
(`EXCEPT` entre un entier et une chaîne), la correction automatique ne la répare pas, et la
réponse est « Je n'ai pas réussi à construire une requête valide ».
