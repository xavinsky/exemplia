# Comment utiliser ?

## Fichiers

| Fichier | Rôle |
|---|---|
| `config.py` | Paramètres `EXEMPLIA_*` lus depuis l'environnement et `.env` (modèles, URL des services) |
| `llm.py` | Client LLM : `discuter` (conversation et appels d'outils), `extraire` (sortie structurée Pydantic), `vectoriser` (embeddings) |
| `base_donnees.py` | Schéma SQLAlchemy Core de l'Entreprise Exemple, moteur applicatif et moteur en lecture seule |
| `entreprise.py` | Génération déterministe des données et chargement (`uv run exemplia-donnees`) |
| `documents.py` | Lecture des documents Markdown et de leur niveau d'accès |
| `tracage.py` | Activation des traces MLflow |
| `web.py`, `templates/`, `static/` | Gabarit HTML, feuille de style, catalogue des exemples, dépendances FastAPI |
| `explications.py` | Section « Comment ça marche ? » de chaque exemple, rendue depuis son Markdown |
| `schema.py` | Dessin des blocs ```` ```schema ```` de la documentation en SVG, pour l'application et le site |
| `taches.py` | Garde la réponse d'un traitement pour une page quittée avant son arrivée : au retour, le bouton reste en attente puis la réponse s'affiche (`static/etat.js`, qui conserve aussi les saisies) |

## Charger les données

```bash
uv run exemplia-donnees                          # recharge les données de l'Entreprise Exemple
uv run exemplia-donnees --reference 2026-01-15   # dates calculées par rapport à ce jour
```

Les paramètres `EXEMPLIA_*` se posent dans l'environnement ou dans `.env` (modèle `.env.example`).

## Traces

Les données personnelles détectées (noms, emails, téléphones, IBAN, cartes) sont remplacées par des
jetons avant que la trace soit enregistrée : `<PERSONNE_1>`, `<EMAIL_1>`. Une même valeur garde son
jeton d'une étape à l'autre, et les identifiants (client, commande) restent lisibles. Un fichier
envoyé au modèle, comme l'image d'une facture, n'est pas conservé dans la trace.

Pour déboguer, les valeurs retirées restent dans la table `coffre_traces` pendant
`EXEMPLIA_DEBUG_VALEURS_HEURES` heures (24 par défaut, 0 pour n'en garder aucune) :

```bash
make demasquer TRACE=tr-…   # identifiant affiché par MLflow
```

La commande affiche la trace reconstituée dans le terminal, sans rien réécrire dans MLflow. Le rôle
PostgreSQL `lecteur` n'a pas accès à la table. Les valeurs expirées ne sont plus affichées, et sont
supprimées au démarrage de l'application et à chaque nouvelle écriture. La table n'est pas chiffrée.

La détection est imparfaite : un nom non reconnu reste dans la trace. Les traces enregistrées sans
masquage gardent leur contenu ; les supprimer dans MLflow si elles contiennent des données réelles.
