# Comment ça marche ?

```
document ──► détection d'injection (le document est une donnée, pas une consigne)
                         │
             découpage en blocs de paragraphes
                         │
     pour chaque bloc, un appel : { phrase citée, point à retenir }
                         │
     la phrase figure-t-elle mot pour mot dans le document ?
          oui ─► point gardé        non ─► point écarté, et affiché comme tel
                         │
     un appel : résumé rédigé à partir des seuls points gardés
                         │
     nombres du résumé absents du document ─► alerte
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
