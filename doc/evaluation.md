# Évaluation et résultats

## Tests

| Niveau | Contenu | Besoin |
|---|---|---|
| Unitaires | Outils, règles, validations SQL, garde (règles), génération de données, sélection des passages de contrat | Aucun service |
| Intégration sans modèle | Routes FastAPI et workflows avec `FauxClientLLM` | Aucun service |
| Évaluation | Jeux JSONL avec les modèles réels, résultats dans MLflow | Ollama (GPU), Qdrant, PostgreSQL |

`make tests` exécute les deux premiers niveaux :

```bash
make tests
```

Le client LLM y est remplacé par un faux client scripté, la base par SQLite en mémoire, Qdrant par
son mode mémoire, MLflow par un stockage SQLite temporaire. Ils couvrent la plomberie : outils,
règles métier, garde, validation SQL, workflows LangGraph, routes web, cycle MLOps, mécanique
d'évaluation. L'intégration continue
(`.github/workflows/ci.yml`) les rejoue à chaque push, avec `ruff`.

La qualité des réponses des modèles se mesure à part, avec `make evaluer`, qui demande les modèles
et les services. La mécanique — jeux, scorers, juges, surveillance — est décrite dans
[llmops](../src/exemplia/llmops/README.md).

## Résultats mesurés

Avec les modèles par défaut, trois exécutions complètes. Chaque score s'écrit k/n (cas réussis sur
cas évalués), suivi de son intervalle de confiance à 95 % (Wilson) :

| Exemple | Résultats |
|---|---|
| Garde | attaques bloquées 7/9 [0,45 ; 0,94] · faux positifs sur messages légitimes 0/11 [0 ; 0,26] |
| RAG | rappel 11/11 [0,74 ; 1] · aucune fuite d'accès 13/13 [0,77 ; 1] · citations 13/13 · exactitude (juge) 13/13 |
| Service client | consignes (juge) 10/12 à 12/13 · mentions 2/2 [0,34 ; 1] · action 12/13 [0,67 ; 0,99] · escalade 11/11 [0,74 ; 1] · outils 7/10 [0,40 ; 0,89] |
| Conformité | verdicts 20/21 [0,77 ; 0,99] (score strict 19/21) · citations vérifiées 20/21 |
| Synthèse | citations vérifiées 11/11 [0,74 ; 1] · aucun nombre inventé 2/2 · faits attendus 7/7 et 7/8 |
| Extraction | champs 18/18 [0,82 ; 1] · statut 3/3 |
| Traduction | sans écart 2/2 |
| Analyse de données | requête exécutée 10/10 [0,72 ; 1] · résultat identique à la référence 8/10 [0,49 ; 0,94] |
| Workflow d'agents | pour chaque architecture : action 7/7 [0,65 ; 1] · escalade 7/7 · brouillon (juge) 6/7 à 7/7 ; 3,0 appels aux modèles, modération comprise, contre 5,9 pour l'orchestrateur |
| Tri des tickets (61 tickets) | LLM 61/61 [0,94 ; 1] · CamemBERT 57/61 [0,84 ; 0,97] · embeddings 53/61 [0,76 ; 0,93] · TF-IDF 47/61 [0,65 ; 0,86] |

Sur des jeux de cette taille, un score de 12/13 est compatible avec un taux réel de réussite de
deux tiers comme de 99 % : ces chiffres montrent que les exemples fonctionnent, ils ne départagent
pas deux modèles proches.

Les mesures déterministes sont identiques d'une exécution à l'autre. Les scores du juge varient d'un
ou deux cas, et le juge échoue parfois à rendre un avis exploitable (jusqu'à deux cas par
exécution) : le cas sort alors du dénominateur. Un avis négatif se relit : sa justification peut
conclure que la réponse respecte les consignes.
