# Garde

![Capture de la page Garde](../../../captures/garde.png)

Filtres appliqués avant l'envoi au LLM (entrée) et avant l'envoi à l'utilisateur (sortie). Testables seuls sur la page `/garde`.

## Couverture

Deux profils partagent les mêmes contrôles de sortie (fuite du prompt, IBAN et numéros de carte).

| Profil | Entrée | Conduite |
|---|---|---|
| Message (`garde_standard`) : un texte qui s'adresse à l'IA | longueur (4 000 caractères), injection, données personnelles masquées, modération | l'injection bloque |
| Document (`garde_document`) : un texte que l'on étudie | longueur, injection, modération par tranches ; pas de masquage | l'injection est signalée au relecteur, la modération bloque |

| Exemple | Entrée | Sortie |
|---|---|---|
| Service client | message | contrôles communs et LLM juge |
| RAG | message sans masquage | contrôles communs et LLM juge |
| Analyse de données | message sans masquage | contrôles communs, sur la synthèse et les lignes affichées |
| Workflow d'agents | message sans masquage, sur l'email | contrôles communs, sur le brouillon |
| Conformité, Synthèse, Traduction | document | contrôles communs, sur ce qui est affiché |
| Extraction | document, appliqué au texte lu dans l'image | contrôles communs, sur les champs lus |
| Tri des tickets | document sans modération | aucun : la réponse est une catégorie d'une liste fermée |

La variante cloud `vertex_gemini`, en ligne de commande, n'utilise pas la garde. Une image n'est
pas contrôlée avant sa lecture par le modèle. Certains exemples ont en plus leurs propres
vérifications (citations, nombres, termes, calculs, validation humaine).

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
