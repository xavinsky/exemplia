# Comment utiliser ?

## Lancer

`make start`, puis http://127.0.0.1:8000/traduction ([lancer les exemples](../../../doc/installation.md#lancer-les-exemples)).

« Essayer » place un texte de l'entreprise dans la saisie, où l'on peut aussi coller un texte en français.

## Fichiers

| Fichier | Contenu |
|---|---|
| `traducteur.py` | Glossaire, appel au modèle, contrôles, relance |
| `web.py`, `templates/` | Interface |
| `data/entreprise/traduction/glossaire.csv` | Termes et traductions imposées |
