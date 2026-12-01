# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer conformite` : part des verdicts corrects (plusieurs
verdicts acceptés quand la règle est discutable) et part des citations vérifiées.

Avec `qwen3.5:9b`, sur les trois contrats (mesure du 01/12/2026, trois exécutions identiques) :
verdicts corrects 20/21 (intervalle à 95 % : 0,77 à 0,99), citations vérifiées 20/21, en moins de
trois minutes. Quatre des 21 verdicts acceptent deux réponses ; en n'acceptant que la première, le
score est de 19/21.

Le verdict faux porte sur R2 (données personnelles) du contrat d'emailing : le modèle répond « à
vérifier » là où la clause manque ou n'est pas conforme. La citation non vérifiée porte sur R6
(responsabilité) du contrat de maintenance. C'est la raison pour laquelle la décision finale reste
humaine.
