# Comment ça marche ?

```schema
size: [775, 230]
nodes:
  tickets: {label: "Tickets", sub: "300 étiquetés", external: true, x: 20, y: 20, w: 150}
  approches: {label: "4 approches", sub: "du TF-IDF au LLM", x: 215, y: 20, w: 150}
  runs: {label: "Runs MLflow", sub: "F1, latence", x: 410, y: 20, w: 150}
  promotion: {label: "Promotion", sub: "meilleur compromis", x: 605, y: 20, w: 150}
  registre: {label: "Model Registry", sub: "alias champion", focus: true, x: 605, y: 150, w: 150}
  application: {label: "Application", sub: "page /tri-tickets", x: 410, y: 150, w: 150}
  ticket: {label: "Ticket", sub: "à classer", external: true, x: 215, y: 150, w: 150}
flows:
  - {from: tickets, to: approches, text: "Les tickets sont séparés par formulation : le test ne contient que des tournures absentes de l'entraînement."}
  - {from: approches, to: runs, text: "TF-IDF, embeddings, CamemBERT fine-tuné et LLM sans exemple donnent chacun un run aux mêmes métriques."}
  - {from: runs, to: promotion, text: "Le meilleur F1 macro l'emporte ; à un point près, le plus rapide."}
  - {from: promotion, to: registre, text: "Il devient une nouvelle version du modèle « tri-tickets », qui reçoit l'alias champion."}
  - {from: registre, to: application, text: "L'application charge le champion : en changer ne demande pas de redéploiement."}
  - {from: ticket, to: application, text: "Un ticket saisi est classé par le champion, ou par une autre approche au choix."}
```

## Ce que montre la comparaison

Sur des formulations jamais vues à l'entraînement, le LLM sans exemple classe parfaitement, pour
300 ms par ticket. CamemBERT fine-tuné en quinze secondes atteint 0,935 pour 0,26 ms. Sur un volume
élevé, c'est ce compromis qu'il faut regarder en premier.

Changer de modèle servi ne demande pas de redéploiement : l'alias `champion` se déplace d'une
version à l'autre.

## Briques

| Brique | Rôle |
|---|---|
| scikit-learn | TF-IDF, régression logistique, métriques |
| transformers (GPU) | Fine-tuning de `almanach/camembert-base` |
| Ollama | Embeddings et classification sans exemple |
| MLflow Tracking | Un run par approche, mêmes métriques |
| MLflow Prompt Registry | Prompt de classification versionné, référencé par le modèle |
| MLflow Model Registry | Versions du modèle et alias `champion` |
