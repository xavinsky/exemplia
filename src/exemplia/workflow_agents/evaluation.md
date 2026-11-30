# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer workflow` exécute chaque email avec les deux
architectures jusqu'à la validation humaine : action proposée, escalade, nombre d'appels LLM et juge
sur le brouillon.

Avec `qwen3.5:9b`, sur les 7 emails d'exemple, trois exécutions :

| | Workflow déterministe | Agent orchestrateur |
|---|---|---|
| Action correcte | 7/7 | 7/7 |
| Escalade correcte | 7/7 | 7/7 |
| Consignes du brouillon (juge) | 6/6 à 7/7 | 6/6 |
| Appels LLM par email | 2,1 | 4,7 |

Sur 7 emails, 7/7 a un intervalle à 95 % de 0,65 à 1. Un cas sort du dénominateur quand le juge ne
rend pas d'avis exploitable.

Même résultat métier, pour 2,2 fois plus d'appels au modèle côté orchestrateur : c'est le compromis
coût contre souplesse. Sur ces demandes, dont le déroulé est connu, le workflow déterministe est le
bon choix ; l'orchestrateur garde l'avantage sur des demandes qu'on ne peut pas figer.
