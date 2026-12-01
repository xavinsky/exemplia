# Fonctionnement

## Détail du fonctionnement

| Choix | Raison |
|---|---|
| Relever puis rédiger | La rédaction ne voit que des points appuyés par une phrase retrouvée dans le document |
| Citation avant le point dans le schéma | Le modèle copie la phrase avant de la reformuler |
| Blocs de 4 000 caractères au plus | Le prompt et la réponse tiennent dans un contexte de 4 096 jetons ; un document plus long donne plus d'appels |
| Nombres comparés au document | Un montant ou une date en chiffres absent du texte est signalé, sans modèle |
| Document délimité et détection d'instructions | Un email peut contenir une consigne adressée à une IA : elle est signalée et traitée comme une donnée |

Le code est dans `resume.py` : `Synthetiseur.synthetiser` enchaîne `decouper_blocs`, un appel
`extraire` par bloc avec le schéma `Releve`, `citation_presente`, un appel de rédaction avec le
schéma `Resume`, puis `nombres_absents`. Sans aucun point vérifié, la rédaction n'a pas lieu.

Les deux documents d'exemple sont dans `data/entreprise/comptes-rendus/` ; ils ne sont pas indexés
par le RAG. Seule la génération par le modèle tourne sur le GPU, une fois par bloc et une fois pour
la rédaction.

Le document passe la [garde du profil document](../garde/README.md#couverture) : injection signalée, modération bloquante.
Le résumé et les points passent les contrôles de sortie, qui peuvent retenir le résultat.
