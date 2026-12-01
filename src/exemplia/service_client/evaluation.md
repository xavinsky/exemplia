# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer service_client` : outils appelés, action proposée,
escalade, et juge sur les consignes (voir [llmops](../llmops/README.md)).

Avec `qwen3.5:9b` et le juge `gemma4:12b`, sur les 13 demandes du jeu, trois exécutions. Les
dénominateurs diffèrent parce que chaque mesure ne porte que sur les cas qui l'attendent :

| Mesure | Résultat |
|---|---|
| Action correcte | 12/13 |
| Escalade correcte | 11/11 |
| Outils attendus appelés | 7/10 |
| Mentions attendues dans la réponse | 2/2 |
| Consignes (juge) | 10/12 à 12/13 |

Les trois écarts sur les outils viennent du modèle et se reproduisent d'une exécution à l'autre : il
répond à partir du statut qu'il voit dans son contexte, sans appeler l'outil de proposition.

- une annulation à préparer : le modèle l'annonce et demande une confirmation sans appeler
  `proposer_annulation`, et aucune action n'est proposée au conseiller ;
- une demande de retour : il demande le motif sans appeler `proposer_retour` ;
- une annulation impossible, la commande étant expédiée : il l'explique sans appeler
  `proposer_annulation`.

C'est la contrepartie du contexte fourni au modèle, réduite par la consigne mais pas éliminée.

Les avis négatifs du juge se relisent un par un : dans ces trois exécutions, la justification de
chacun conclut que la réponse respecte les consignes. Le juge rend aussi un avis inexploitable sur
une demande transférée à un conseiller, qui sort alors du dénominateur.

Ces résultats supposent le juge de sortie alimenté par les résultats des outils. Sans eux, il traite
les statuts et dates issus de la base comme des inventions et bloque la majorité des réponses.
