# Comment utiliser ?

## Lancer

`make start`, puis http://127.0.0.1:8000/analyse ([lancer les exemples](../../../doc/installation.md#lancer-les-exemples)).

La page propose des questions d'exemple. La base est interrogée avec
`EXEMPLIA_DATABASE_URL_LECTURE` (rôle `lecteur`).

## Fichiers

| Fichier | Contenu |
|---|---|
| `sql.py` | Validation du SQL généré |
| `analyste.py` | Schéma documenté, génération, correction, exécution, synthèse |
| `web.py`, `templates/` | Interface |
