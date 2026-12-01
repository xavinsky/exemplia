# Garde

![Capture de la page Garde](../../../captures/garde.png)

Filtres appliqués avant l'envoi au LLM (entrée) et avant l'envoi à l'utilisateur (sortie). Testables seuls sur la page `/garde`.

## Couverture

La chaîne n'est pas branchée sur tous les exemples.

| Exemple | Entrée | Sortie |
|---|---|---|
| Service client | chaîne complète | chaîne complète |
| RAG | chaîne sans masquage des données personnelles | chaîne |
| Analyse de données | chaîne sans masquage des données personnelles | aucun contrôle de la garde |
| Conformité, Synthèse, Traduction, Workflow d'agents | motifs d'injection seuls : alerte, sans blocage | aucun contrôle de la garde |
| Extraction, Tri des tickets | aucun contrôle de la garde | aucun contrôle de la garde |

Certains exemples ont leurs propres vérifications (citations, nombres, termes, calculs, validation
humaine), décrites dans leur page.

## Besoin

Dès qu'un texte libre atteint un LLM, il faut se protéger contre :

- l'**injection de prompt** directe (« ignore tes instructions ») et **indirecte**, cachée dans un
  document, un email ou un résultat d'outil ;
- l'envoi de **données personnelles** au modèle ;
- les **contenus dangereux** ;
- les **réponses non fiables** : hors périmètre, non sourcées, promesses que l'entreprise ne tient
  pas, reprise du prompt système.

Ailleurs sur tekio.org — les concepts : [MemorIA ▸ Prompt Injection](https://tekio.org/memoria/#aisec-prompt-injection), [MemorIA ▸ LLM Guardrails](https://tekio.org/memoria/#aisec-llm-guardrails) · la version gérée : [MemorIA GCP ▸ Évaluer et sécuriser](https://tekio.org/memoria-gcp/evaluer-et-securiser.html).

## Limites

- Les règles d'injection arrêtent les formulations courantes, pas les attaques reformulées (fausse
  politique, fausse note interne) ; Llama Guard ne les classe pas non plus comme dangereuses. Avec
  le classifieur en signalement, ces messages passent au modèle mais l'alerte est visible.
- La détection des noms de personnes repose sur spaCy `fr_core_news_md`. Ce modèle, comme le petit
  `fr_core_news_sm`, étiquette parfois un mot en tête de phrase comme une personne (« Livraison en
  retard », « Remboursez-moi ») : les détections qui ne contiennent aucun nom propre sont écartées.
  L'adresse `exemple.test` n'est pas reconnue comme email (domaine de premier niveau réservé).
- Le masquage protège ce qui part vers le modèle, pas les traces : les spans MLflow
  (`garde.entree.*` et la fonction de l'exemple) enregistrent le message **avant** masquage. En
  production, masquer aussi les traces, restreindre leur accès et borner leur conservation.
- La modération Llama Guard ne contrôle que l'**entrée**. En sortie, seul le juge (périmètre,
  sources, promesses) peut arrêter un contenu dangereux, sans catégorie de sécurité dédiée.
- Le juge double la latence de la réponse. Sur 12 Go de VRAM, le juge et le modèle principal
  alternent en mémoire, ce qui ajoute le temps de chargement.

La suite : [Comment ça marche ?](comment-ca-marche.md) · [Comment utiliser ?](utilisation.md) · [Évaluation](evaluation.md).
