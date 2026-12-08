# Comment ça marche ?

```schema
size: [775, 230]
nodes:
  document: {label: "Document", sub: "ou fil d'emails", external: true, x: 20, y: 20, w: 150}
  entree: {label: "Garde d'entrée", x: 215, y: 20, w: 150}
  decoupage: {label: "Découpage", sub: "blocs", x: 410, y: 20, w: 150}
  releve: {label: "Relevé", sub: "LLM, par bloc", x: 605, y: 20, w: 150}
  citation: {label: "Citation", sub: "vérifiée par code", focus: true, x: 605, y: 150, w: 150}
  redaction: {label: "Rédaction", sub: "LLM", x: 410, y: 150, w: 150}
  sortie: {label: "Nombres, garde", sub: "de sortie", x: 215, y: 150, w: 150}
  resume: {label: "Résumé", sub: "point par point", external: true, x: 20, y: 150, w: 150}
flows:
  - {from: document, to: entree, text: "Le document passe la garde d'entrée : injection signalée, modération."}
  - {from: entree, to: decoupage, text: "Il est découpé en blocs de paragraphes, ce qui permet de dépasser le contexte du modèle."}
  - {from: decoupage, to: releve, text: "Un appel par bloc relève des points, chacun avec la phrase qui le justifie."}
  - {from: releve, to: citation, text: "Le code cherche chaque phrase mot pour mot dans le document."}
  - {from: citation, to: redaction, text: "La rédaction ne reçoit que les points retrouvés ; les autres sont écartés et affichés comme tels."}
  - {from: redaction, to: sortie, text: "Un nombre du résumé absent du document déclenche une alerte."}
  - {from: sortie, to: resume, text: "Le résumé et ses points s'affichent après la garde de sortie."}
```

## Pourquoi en deux temps

Un modèle à qui l'on demande directement « résume » peut ajouter un détail plausible que rien ne
permet de repérer. Ici, chaque information passe par une phrase du document que le code sait
retrouver, et la rédaction ne voit que ce qui a passé ce filtre. Le découpage permet aussi de
traiter un document plus long que le contexte du modèle.

## Briques

| Brique | Rôle |
|---|---|
| Ollama, `qwen3.5:9b` | Un appel par bloc pour relever, un appel pour rédiger |
| Pydantic + `response_format` | Points et résumé au format attendu, réessai si le JSON est invalide |
| Code Python | Découpage, vérification des citations et des nombres |
| MLflow | Une trace par synthèse |
