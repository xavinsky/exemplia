# Fonctionnement

## Détail du fonctionnement

| Choix | Raison |
|---|---|
| Modèle vision-langage, sans OCR séparé | Un seul composant lit et structure ; les tableaux gardent leur mise en page |
| Consigne « recopier sans calculer » | Un modèle qui corrige un total rendrait le contrôle aveugle |
| Montants en nombres dans le schéma, calculs en `Decimal` | Le décodage contraint d'Ollama refuse le schéma d'un `Decimal` ; l'arithmétique reste exacte |
| Date convertie par le code | Le modèle recopie la date imprimée, `date_iso` la met au format AAAA-MM-JJ |
| Type reconnu à la signature du fichier | Le nom et le type annoncés par le navigateur ne prouvent rien |

Le code est dans `facture.py` : `Extracteur.extraire` envoie l'image en `data:` URL avec le schéma
`Facture`, puis `controler` compare chaque montant calculé au montant lu, à 2 centimes près.

L'image passe dans le message envoyé à `/v1/chat/completions` ; le serveur doit servir un modèle qui
lit les images (`qwen3.5:9b` le fait). La lecture de l'image et la génération tournent sur le GPU, un
appel par facture. Les factures d'exemple sont dans `data/entreprise/factures/`.

Une image ne passe pas par les contrôles de texte. Ce que le modèle y a lu (fournisseur, numéro,
date, désignations) passe la [garde du profil document](../garde/README.md#couverture) et les contrôles de sortie : une injection
est signalée, la modération ou une donnée sensible retient le résultat.
