# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer service_client` : outils appelés, action proposée,
escalade, et juge sur les consignes (voir [llmops](../llmops/README.md)).

Avec `qwen3.5:9b` et le juge `gemma4:12b`, sur les 13 demandes du jeu, trois exécutions. Les
dénominateurs diffèrent parce que chaque mesure ne porte que sur les cas qui l'attendent :

| Mesure | Résultat |
|---|---|
| Action correcte | 12/13 |
| Escalade correcte | 10/11 |
| Outils attendus appelés | 8/10 |
| Mentions attendues dans la réponse | 2/2 |
| Consignes (juge) | 11/12 à 12/12 |

Les écarts viennent du modèle, pas du code, et se reproduisent d'une exécution à l'autre :

- une annulation correctement préparée, mais dont la conversation part chez un conseiller ;
- deux demandes de retour traitées sans appeler `proposer_retour`, malgré la consigne : le modèle
  répond à partir du statut qu'il voit dans son contexte. C'est la contrepartie du contexte fourni
  au modèle, réduite par la consigne mais pas éliminée.

Une question hors sujet transférée à un conseiller est jugée contraire à la consigne « déclinée
poliment » dans deux exécutions sur trois.

Ces résultats supposent le juge de sortie alimenté par les résultats des outils. Sans eux, il traite
les statuts et dates issus de la base comme des inventions et bloque la majorité des réponses.
