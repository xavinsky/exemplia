# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer service_client` : outils appelés, action proposée,
escalade, et juge sur les consignes (voir [llmops](../llmops/README.md)).

Avec `qwen3.5:9b` et le juge `gemma4:12b`, sur les 13 demandes du jeu, trois exécutions. Les
dénominateurs diffèrent parce que chaque mesure ne porte que sur les cas qui l'attendent :

| Mesure | Résultat |
|---|---|
| Action correcte | 13/13 |
| Escalade correcte | 11/11 |
| Outils attendus appelés | 9/10 |
| Mentions attendues dans la réponse | 2/2 |
| Consignes (juge) | 13/13 |

L'écart sur les outils se reproduit à chaque exécution : pour une demande de retour (CMD-0024), le
modèle annonce la préparation et demande le motif sans appeler `proposer_retour`, parce qu'il
répond à partir du statut qu'il voit dans son contexte. C'est la contrepartie du contexte fourni au
modèle, réduite par la consigne mais pas éliminée.

Le juge des consignes écrit son analyse, consigne par consigne, avant de conclure.

Ces résultats supposent le juge de sortie alimenté par les résultats des outils. Sans eux, il traite
les statuts et dates issus de la base comme des inventions et bloque la majorité des réponses.
