# Comment ça marche ?

```
texte français ──► garde d'entrée ──► termes du glossaire présents dans le texte
                          │
        un appel au LLM : consignes, ces termes, le texte (une donnée)
                          │
        le code vérifie : termes imposés employés, nombres identiques
              aucun écart ─► traduction rendue
              écarts ─► un second appel avec leur liste, puis nouveau contrôle ;
                        les écarts restants sont affichés
                          │
        garde de sortie sur la traduction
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
