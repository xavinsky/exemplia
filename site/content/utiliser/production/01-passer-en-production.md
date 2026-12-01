---
id: passer-en-production
nav: Passer en production
title: Ce qui manque entre un exemple et un service
description: "Authentification, données personnelles, secrets, modèles, exploitation : ce qu'il reste à faire avant de mettre en service un exemple d'Exemplia."
---

Les exemples montrent l'architecture, pas un service exploitable tel quel. Ils tournent sur une machine, pour un utilisateur.

## Identité et accès

- **Authentification** : le client du service client se choisit dans un menu, le niveau d'accès du RAG dans la page. En production, les deux viennent de l'identité authentifiée.
- **Application web** : pas de protection CSRF, pas de limitation de débit, pas de HTTPS.
- **Expéditeur d'un email** (workflow) : une adresse se falsifie ; la validation humaine reste nécessaire avant toute action.

## Données personnelles

- Les traces sont masquées, avec une détection imparfaite : en restreindre l'accès et fixer leur durée de conservation. Le coffre de débogage garde les valeurs en clair, sans chiffrement : mettre `EXEMPLIA_DEBUG_VALEURS_HEURES=0`, ou le protéger comme la base la plus sensible.
- Dire à l'utilisateur qu'il parle à une IA, et tenir le registre des traitements (voir [MemorIA ▸ AI Act et RGPD](https://tekio.org/memoria/#aisec-ai-act-rgpd)).

L'inventaire complet : [Conformité de l'application](#conformite-application).

## Secrets et services

- Les mots de passe PostgreSQL (`exemplia`, `lecteur`) sont écrits dans le dépôt : les remplacer et les sortir du code.
- PostgreSQL, Qdrant et MLflow n'écoutent que sur la machine locale et n'ont pas d'authentification sérieuse : en ajouter une avant de les ouvrir à un réseau.

## Modèles

- **Servir plusieurs utilisateurs** : Ollama est fait pour un poste ; un moteur comme vLLM sert des requêtes en parallèle (`EXEMPLIA_LLM_BASE_URL` change l'adresse du serveur).
- **Licences** : vérifier celle de chaque modèle ; le reranker par défaut n'autorise pas l'usage commercial (voir [Installation](#installation)).
- **Versions** : épingler les poids chargés du Hub, et refaire les [évaluations](#evaluation) à chaque changement de modèle.

## Exploitation

- Les jeux d'évaluation sont petits : les remplacer par des cas tirés de son propre trafic.
- Surveiller un échantillon des traces (`make surveillance`), le coût et la latence par requête.
