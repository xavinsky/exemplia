# Comment utiliser ?

## Lancer

Le module n'a pas de page dans l'application : il s'utilise en ligne de commande, services démarrés
([lancer les exemples](../../../doc/installation.md#lancer-les-exemples)).

```bash
make evaluer        # évaluations sur les jeux de test
make surveillance   # note un échantillon des traces récentes de l'application
```

Résultats et traces dans MLflow, sur http://localhost:5000. Choix des exemples à évaluer :
[Évaluation](evaluation.md).

## Fichiers

| Fichier | Contenu |
|---|---|
| `scorers.py` | Scorers déterministes et fabriques de juges |
| `evaluer.py` | Fonctions de prédiction et lancement des évaluations |
| `surveillance.py` | Évaluation des traces de production |
