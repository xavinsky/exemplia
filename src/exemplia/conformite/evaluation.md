# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer conformite` : part des verdicts corrects (plusieurs
verdicts acceptés quand la règle est discutable) et part des citations vérifiées.

Avec `qwen3.5:9b`, sur les trois contrats : verdicts corrects 19/21 (intervalle à 95 % : 0,71 à
0,97), citations vérifiées 20/21, pour une minute de traitement. Quatre des 21 verdicts acceptent
deux réponses ; en n'acceptant que la première, le score est de 18/21.

Les deux erreurs se reproduisent à chaque exécution. Sur R6 (responsabilité), le contrat conforme
plafonne la responsabilité à « 150 % du montant facturé au cours des 12 derniers mois », qu'il faut
rapprocher du « montant annuel du contrat » de la règle : le modèle le juge non conforme. Sur R3, il
répond « à vérifier » là où le contrat est non conforme. C'est la raison pour laquelle la décision
finale reste humaine.
