# Comment ça marche ?

```
image PNG / JPEG ──► type vérifié à la signature du fichier
                          │
        un appel à un modèle vision-langage : l'image et le schéma attendu
                          │
     { fournisseur, numéro, date, lignes, total HT, TVA, TTC } (Pydantic)
                          │
        le code refait : quantité × prix, somme des lignes, HT + TVA
              tout concorde ─► « cohérente »      un écart ─► « à vérifier »
                          │
        garde sur le texte lu (injection signalée, modération, données sensibles)
```

## Pourquoi des contrôles après le modèle

Une facture mal lue a l'air aussi plausible qu'une facture bien lue. L'arithmétique est la
vérification gratuite que le document porte en lui : un chiffre mal recopié, ou une facture fausse,
fait apparaître un écart. Le modèle a pour consigne de recopier sans corriger, sinon le contrôle ne
verrait plus rien.

## Briques

| Brique | Rôle |
|---|---|
| Ollama, `qwen3.5:9b` | Lecture de l'image et remplissage du schéma, un appel |
| Pydantic + `response_format` | Champs typés |
| Code Python | Type du fichier, contrôles arithmétiques en `Decimal`, statut |
| MLflow | Une trace par facture |
