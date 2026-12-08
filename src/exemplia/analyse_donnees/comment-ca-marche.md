# Comment ça marche ?

```schema
size: [775, 230]
nodes:
  question: {label: "Question", sub: "langage naturel", external: true, x: 20, y: 20, w: 150}
  entree: {label: "Garde d'entrée", x: 215, y: 20, w: 150}
  llm: {label: "LLM", sub: "schéma documenté", x: 410, y: 20, w: 150}
  validation: {label: "Validation", sub: "sqlglot", focus: true, x: 605, y: 20, w: 150}
  execution: {label: "Exécution", sub: "rôle lecteur", x: 605, y: 150, w: 150}
  synthese: {label: "Synthèse", sub: "LLM", x: 410, y: 150, w: 150}
  sortie: {label: "Garde de sortie", x: 215, y: 150, w: 150}
  affichage: {label: "Affichage", sub: "résultat et SQL", external: true, x: 20, y: 150, w: 150}
flows:
  - {from: question, to: entree, text: "La question passe la garde d'entrée."}
  - {from: entree, to: llm, text: "Le modèle la reçoit avec le schéma documenté : tables, types, clés étrangères, commentaires."}
  - {from: llm, to: validation, offset: -14, text: "Il propose une requête SQL, précédée de son raisonnement."}
  - {from: validation, to: llm, offset: 14, control: true, text: "Une requête refusée, ou en erreur à l'exécution, lui revient avec le message : il a une tentative pour corriger."}
  - {from: validation, to: execution, text: "Seul passe un SELECT unique, sur les tables, colonnes et fonctions autorisées, avec une limite de lignes."}
  - {from: execution, to: synthese, text: "PostgreSQL l'exécute avec un rôle en lecture seule, 5 s au plus, et le modèle rédige à partir du résultat."}
  - {from: synthese, to: sortie, text: "La synthèse et les lignes passent la garde de sortie."}
  - {from: sortie, to: affichage, text: "Le résultat s'affiche à côté de la requête exécutée, pour être vérifié."}
```

## Deux protections indépendantes

La validation filtre ce qui est prévu, mais peut avoir des angles morts. Le rôle `lecteur` interdit
toute écriture et ne lit que les tables et colonnes autorisées, quelle que soit la requête.

**Le modèle ne calcule jamais** : il écrit la requête, PostgreSQL produit les chiffres, et le modèle
rédige la synthèse à partir du résultat, affiché à côté pour être vérifiable.

## Briques

| Brique | Rôle |
|---|---|
| sqlglot | Analyse syntaxique du SQL généré et application des règles |
| PostgreSQL, rôle `lecteur` | Exécution en lecture seule des seules colonnes autorisées, `statement_timeout` de 5 s |
| SQLAlchemy | Schéma documenté envoyé au modèle, construit depuis les métadonnées |
| Ollama, `qwen3.5:9b` | Génération de la requête et rédaction de la synthèse |
