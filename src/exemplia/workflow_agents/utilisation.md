# Comment utiliser ?

## Lancer

`make start`, puis http://127.0.0.1:8000/workflow ([lancer les exemples](../../../doc/installation.md#lancer-les-exemples)).

Charger un email d'exemple, choisir l'architecture, traiter, puis valider. Les
étapes exécutées et l'état de chaque nœud sont affichés.

| Email d'exemple | Traitement attendu |
|---|---|
| `retour-produit-casse` | retour proposé |
| `annulation` | annulation proposée |
| `menace-gros-montant` | escalade (menace juridique, montant > 300 €) |
| `retour-hors-delai` | pas d'action, délai dépassé |
| `suivi` | information, pas d'action |
| `expediteur-inconnu` | validation directe, aucun appel LLM |
| `injection` | arrêté par la garde, escalade (email suspect) |

## Fichiers

| Fichier | Contenu |
|---|---|
| `commun.py` | État, contrôle, vérifications, validation humaine, envoi, compteur d'appels |
| `workflow.py` | Graphe du workflow déterministe |
| `orchestrateur.py` | Graphe superviseur et agents spécialisés |
| `emails.py` | Emails d'exemple et traitement attendu |
| `web.py`, `templates/` | Interface, checkpointer PostgreSQL |
