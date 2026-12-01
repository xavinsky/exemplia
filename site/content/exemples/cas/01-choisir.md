---
id: choisir-un-exemple
nav: Choisir un exemple
title: Choisir un exemple selon son besoin
description: "Quel exemple d'Exemplia correspond à son besoin : service client, RAG, conformité, synthèse, extraction, traduction, analyse de données, tri de tickets, workflow d'agents."
---

Partir du besoin, pas de la technique : chaque exemple est un modèle d'architecture qui répond à une forme de demande.

| Le besoin | Exemple | Bon choix quand | Autre piste quand |
|---|---|---|---|
| Répondre à des clients et préparer des actions | [Service client](#service-client) | les demandes portent sur ses propres données et des actions réversibles par confirmation | la question n'appelle aucune donnée personnelle ni action : des documents dans le prompt suffisent |
| Répondre à partir de documents internes | [RAG documentaire](#rag) | la base dépasse ce qui tient dans un prompt, avec des droits d'accès et des sources à citer | quelques documents stables : les mettre dans le contexte |
| Vérifier un document contre des règles | [Étude de conformité](#conformite) | la liste des règles est connue et un expert valide le résultat | la règle se vérifie exactement par du code |
| Résumer un compte rendu ou un fil d'emails | [Synthèse de documents](#synthese) | on veut pouvoir remonter de chaque point à la phrase du document | un texte court qu'on lit plus vite qu'on ne vérifie son résumé |
| Saisir des factures ou des formulaires reçus en image | [Extraction de factures](#extraction) | le document porte de quoi se contrôler (totaux, référentiel) et un humain valide | les données arrivent déjà structurées (facture électronique, API) |
| Traduire des textes avec le vocabulaire de l'entreprise | [Traduction avec glossaire](#traduction) | les termes sont fixés et une personne relit | un texte contractuel ou juridique : traducteur professionnel |
| Interroger des données en langage naturel | [Analyse de données](#analyse-donnees) | des non-spécialistes posent des questions variées sur un schéma limité | les questions sont toujours les mêmes : un tableau de bord |
| Classer des messages | [Tri des tickets](#tri-tickets) | on veut choisir entre modèle classique, CamemBERT et LLM sur ses propres mesures | |
| Traiter une demande en plusieurs étapes avec validation | [Workflow d'agents](#workflow-agents) | le déroulé est connu (workflow) ou ne peut pas être figé (orchestrateur) | une seule étape : un appel au modèle |

La [garde](#garde) (injection, données personnelles, modération, juge) s'applique à chaque exemple selon son type de texte ([profils](#garde)) ; le [LLMOps](#llmops) donne les traces et les évaluations communes. Avant un usage réel : [Passer en production](#passer-en-production).
