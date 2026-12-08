# Comment ça marche ?

```schema
size: [775, 230]
nodes:
  texte: {label: "Texte français", external: true, x: 20, y: 20, w: 150}
  entree: {label: "Garde d'entrée", x: 215, y: 20, w: 150}
  glossaire: {label: "Glossaire", sub: "termes présents", x: 410, y: 20, w: 150}
  llm: {label: "LLM", sub: "qwen3.5:9b", x: 605, y: 20, w: 150}
  controle: {label: "Contrôle", sub: "termes, nombres", focus: true, x: 605, y: 150, w: 150}
  sortie: {label: "Garde de sortie", x: 410, y: 150, w: 150}
  traduction: {label: "Traduction", sub: "en anglais", external: true, x: 215, y: 150, w: 150}
flows:
  - {from: texte, to: entree, text: "Le texte passe la garde d'entrée."}
  - {from: entree, to: glossaire, text: "Le code retient les termes du glossaire présents dans le texte."}
  - {from: glossaire, to: llm, text: "Un appel au modèle : consignes, termes imposés, texte traité comme une donnée."}
  - {from: llm, to: controle, offset: -30, text: "Le code vérifie que les termes imposés sont employés et que les nombres sont identiques."}
  - {from: controle, to: llm, offset: 30, control: true, text: "En cas d'écart, un second appel reçoit leur liste, puis le contrôle recommence."}
  - {from: controle, to: sortie, text: "Les écarts qui restent sont affichés avec la traduction."}
  - {from: sortie, to: traduction, text: "La traduction s'affiche après la garde de sortie."}
```

## Pourquoi contrôler après le modèle

Une traduction fluide peut employer « package » là où l'entreprise dit « parcel », ou transformer un
montant. Ces deux points se vérifient par du code, sans second modèle. Le sens, le ton et la
grammaire ne se vérifient pas ainsi : ils se relisent.

## Briques

| Brique | Rôle |
|---|---|
| Ollama, `qwen3.5:9b` | Traduction, un appel, deux en cas d'écart |
| Glossaire CSV | Traductions imposées, éditable sans toucher au code |
| Code Python | Sélection des termes, contrôle des termes et des nombres |
| MLflow | Une trace par traduction |
