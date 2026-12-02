# Coût d'un exemple

Ce qu'une requête demande au serveur de modèles. Mesure du 01/12/2026 sur un GPU de 12 Go (RTX 5070
Ti portable), modèles de l'[installation de référence](installation.md) servis par Ollama, premier
cas de chaque jeu d'évaluation, modèles déjà chargés une première fois :

```bash
uv run python -m exemplia.llmops.couts   # un ou plusieurs exemples en arguments
```

| Exemple | Appels au modèle | Embeddings | Durée |
|---|---|---|---|
| [Conformité](../src/exemplia/conformite/README.md) | 8 | 0 | 51,7 s |
| [RAG](../src/exemplia/rag/README.md) | 3 | 1 | 19,1 s |
| [Service client](../src/exemplia/service_client/README.md) | 4 | 0 | 17,2 s |
| [Synthèse](../src/exemplia/synthese/README.md) | 3 | 0 | 13,9 s |
| [Workflow d'agents](../src/exemplia/workflow_agents/README.md) | 4 | 0 | 12,2 s |
| [Extraction de factures](../src/exemplia/extraction/README.md) | 2 | 0 | 10,2 s |
| [Analyse de données](../src/exemplia/analyse_donnees/README.md) | 3 | 0 | 8,1 s |
| [Traduction](../src/exemplia/traduction/README.md) | 2 | 0 | 8,0 s |
| [Garde](../src/exemplia/garde/README.md), un message | 1 | 0 | moins de 0,1 s |

Les appels comptent ceux de la [garde](../src/exemplia/garde/README.md), dont la modération.

## Lire ces chiffres

- Une durée porte sur **un** cas : elle donne un ordre de grandeur, pas un percentile.
- Le nombre d'appels du service client varie d'une exécution à l'autre (3 ou 4) : le modèle choisit
  lui-même les outils qu'il appelle.
- Le nombre d'appels ne dit pas tout : la longueur des textes envoyés et produits compte autant.
- Sur 12 Go, tous les modèles ne tiennent pas ensemble : quand une requête passe du modèle de
  conversation au juge ou à la modération, Ollama les alterne, et le chargement s'ajoute à la durée.
- La mémoire à prévoir est celle du plus gros modèle chargé : de 4,9 Go (modération) à 7,6 Go (juge)
  pour les poids, plus le contexte. Voir [Installation](installation.md).
- Avec une API facturée au jeton, le coût se calcule sur les jetons, que les traces MLflow donnent
  appel par appel.
