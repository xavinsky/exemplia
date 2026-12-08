# Comment ça marche ?

```schema
size: [775, 230]
nodes:
  contrat: {label: "Contrat", sub: "texte à étudier", external: true, x: 20, y: 20, w: 150}
  entree: {label: "Garde d'entrée", x: 215, y: 20, w: 150}
  analyse: {label: "Analyse", sub: "LLM, par règle", focus: true, x: 410, y: 20, w: 150}
  citation: {label: "Citation", sub: "vérifiée par code", x: 605, y: 20, w: 150}
  referentiel: {label: "Référentiel", sub: "règles R1 à R7", external: true, x: 215, y: 150, w: 150}
  sortie: {label: "Garde de sortie", x: 605, y: 150, w: 150}
  rapport: {label: "Rapport", sub: "statut et alertes", external: true, x: 410, y: 150, w: 150}
flows:
  - {from: contrat, to: entree, text: "Le contrat passe la garde d'entrée : une formulation d'injection est signalée, la modération bloque."}
  - {from: referentiel, to: analyse, from_side: top, to_side: bottom, text: "Le référentiel des achats fournit les règles à vérifier."}
  - {from: entree, to: analyse, text: "Un appel au modèle par règle, sur le contrat délimité, ou sur les passages utiles s'il est long."}
  - {from: analyse, to: citation, text: "Chaque réponse est structurée : clause citée, raisonnement, verdict."}
  - {from: citation, to: sortie, text: "Une citation absente du contrat fait passer le verdict en « à vérifier »."}
  - {from: sortie, to: rapport, text: "Après la garde de sortie, le rapport donne le statut global, la synthèse et les alertes."}
```

## Pourquoi une question par règle

Une seule question « ce contrat est-il conforme ? » donne un avis global invérifiable. Règle par
règle, chaque verdict est isolé, motivé par une citation, et mesurable dans l'évaluation.

Le contrat peut affirmer sa propre conformité, ou contenir une consigne adressée à une IA : il est
délimité par des balises et signalé si des formulations d'injection y sont détectées.

Au-delà de 6 000 caractères, seuls les passages qui partagent le vocabulaire de la règle sont
envoyés au modèle, et un verdict « absent » obtenu sur des extraits passe en « à vérifier » :
l'absence ne se prouve pas sur une partie du texte.

## Briques

| Brique | Rôle |
|---|---|
| Ollama, `qwen3.5:9b` | Extraction structurée, un appel par règle |
| Pydantic + `response_format` | Verdict contraint à quatre valeurs, réessai si le JSON est invalide |
| Code Python | Vérification littérale des citations, sélection des passages, statut global |
| MLflow | Un span par règle, avec le verdict et l'état de sa citation |
