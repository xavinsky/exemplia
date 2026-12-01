# Fonctionnement

## Détail du fonctionnement

| Choix | Raison |
|---|---|
| Seuls les termes présents sont envoyés | Un glossaire d'entreprise ne tient pas en entier dans le prompt |
| Contrôle des termes par expression régulière | Gratuit, reproductible, explicable à la personne qui relit |
| Nombres comparés avec les conventions de chaque langue | « 1 500 » et « 4,90 » deviennent « 1,500 » et « 4.90 » sans être des écarts |
| Une seule relance | Le modèle corrige un oubli signalé ; insister davantage coûte sans garantir |
| Écarts affichés | Une traduction non conforme ne doit pas passer pour conforme |

Le code est dans `traducteur.py` : `Traducteur.traduire` sélectionne les termes (`termes_du_texte`),
appelle `extraire` avec le schéma `Traduction`, puis `ecarts`. Le glossaire et les textes d'exemple
sont dans `data/entreprise/traduction/`. Seule la génération tourne sur le GPU.

Le texte passe la [garde du profil document](../garde/README.md#couverture) avant la traduction (injection signalée, modération
bloquante) ; la traduction passe les contrôles de sortie, qui peuvent la retenir.
