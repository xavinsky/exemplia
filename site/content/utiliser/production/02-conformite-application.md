---
id: conformite-application
nav: Conformité
title: "Conformité de l'application : ce qui est fait, ce qui manque"
description: "Données personnelles, accès, validation humaine, traces et conservation : les protections présentes dans Exemplia et ce qu'il manque avant un usage réel."
---

Les exemples travaillent sur des données fictives. Avec de vraies données, le **RGPD** s'applique à chaque endroit où elles passent, et l'**AI Act** à l'usage qui en est fait : voir [MemorIA ▸ AI Act et RGPD](https://tekio.org/memoria/#aisec-ai-act-rgpd). Cette page est un inventaire technique, pas un avis juridique.

## Ce que les exemples font

| Protection | Où | Portée |
|---|---|---|
| Masquage des données personnelles avant le modèle (Presidio) | [Service client](#service-client), page [Garde](#garde) | Nom, email, téléphone, IBAN, carte dans le message entrant ; détection imparfaite |
| Blocage des IBAN et cartes bancaires en sortie | Service client, page Garde | La réponse n'est pas envoyée |
| Filtre d'accès appliqué par le moteur de recherche | [RAG](#rag) | Un passage hors du niveau demandé n'est pas renvoyé |
| Lecture seule, tables et colonnes autorisées | [Analyse de données](#analyse-donnees) | Rôle PostgreSQL dédié et validation du SQL |
| Action confirmée par une personne | Service client (le client), [Workflow d'agents](#workflow-agents) (le conseiller) | Rien n'est annulé, retourné ou envoyé sans clic |
| Verdict vérifiable, décision laissée à un humain | [Étude de conformité](#conformite) | La citation renvoyée par le modèle est contrôlée par le code |
| Modèles de langage exécutés sur la machine | Tous, sauf [Gemini sur Gemini platform](#vertex-gemini) | Gemini sur Gemini platform envoie ses requêtes à Google Cloud |
| Services à l'écoute de la machine locale seulement | PostgreSQL, Qdrant, MLflow | Pas d'accès depuis le réseau |

## Où les données restent en clair

- **Coffre de débogage** : les valeurs retirées des traces restent en clair 24 heures dans PostgreSQL (`EXEMPLIA_DEBUG_VALEURS_HEURES`, 0 pour n'en garder aucune).
- **Traces MLflow** : seules les données personnelles détectées sont masquées ; le reste des prompts, résultats d'outils et réponses est lisible, comme un nom que la détection manque.
- **Les traces contournent le filtre d'accès** : un prompt du RAG contient les passages retrouvés, y compris confidentiels, lisibles par quiconque lit les traces.
- **Vers le modèle, pas de masquage hors du service client et de la page Garde** : les autres exemples lisent le texte d'origine, par choix pour les documents.
- **PostgreSQL** conserve les conversations du service client, le journal des actions et l'état des traitements du workflow, sans durée de conservation ni purge.

`EXEMPLIA_TRACAGE_ACTIF=false` désactive les traces, au prix de l'observabilité.

## Ce qui manque avant un usage réel

| Sujet | À faire |
|---|---|
| Identité | Authentifier l'utilisateur et en déduire son client et son niveau d'accès, au lieu de les choisir dans la page |
| Traces | Restreindre la lecture, fixer une durée de conservation, vérifier la détection sur les données réelles |
| Conservation | Une durée et une purge pour chaque stockage, y compris les sauvegardes |
| Droits des personnes | Retrouver, exporter et effacer les données d'une personne dans les tables, les traces et l'index |
| Transparence | Dire à l'utilisateur, avant le premier échange, qu'il parle à une IA ; les pages ne portent pas cette mention |
| Dossier | Registre des traitements, base légale, analyse d'impact si le risque est élevé, classement de l'usage au sens de l'AI Act |
| Sous-traitants | Avec un modèle cloud : contrat, région de traitement, transferts |

Les autres manques (secrets, charge, exploitation) sont dans [Passer en production](#passer-en-production).
