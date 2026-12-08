# Comment ça marche ?

```schema
size: [775, 230]
nodes:
  image: {label: "Facture", sub: "image PNG ou JPEG", external: true, x: 20, y: 20, w: 150}
  type: {label: "Type vérifié", sub: "signature", x: 215, y: 20, w: 150}
  vision: {label: "Modèle vision", sub: "qwen3.5:9b", x: 410, y: 20, w: 150}
  controles: {label: "Contrôles", sub: "arithmétique", focus: true, x: 605, y: 20, w: 150}
  garde: {label: "Garde", sub: "sur le texte lu", x: 605, y: 150, w: 150}
  resultat: {label: "Champs", sub: "et statut", external: true, x: 410, y: 150, w: 150}
flows:
  - {from: image, to: type, text: "Le type du fichier est vérifié à sa signature, pas à son nom."}
  - {from: type, to: vision, text: "Un appel au modèle vision-langage, avec l'image et le schéma attendu."}
  - {from: vision, to: controles, text: "Il remplit les champs : fournisseur, numéro, date, lignes, total HT, TVA, TTC."}
  - {from: controles, to: garde, text: "Le code refait quantité × prix, la somme des lignes et HT + TVA : un écart donne « à vérifier »."}
  - {from: garde, to: resultat, text: "Le texte lu passe la garde (injection signalée, modération, données sensibles), puis s'affiche."}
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
