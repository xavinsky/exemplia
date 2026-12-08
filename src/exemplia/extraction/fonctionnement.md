# Fonctionnement

## Détail du fonctionnement

| Choix | Raison |
|---|---|
| Modèle vision-langage, sans OCR séparé | Un seul composant lit et structure ; les tableaux gardent leur mise en page |
| Consigne « recopier sans calculer » | Un modèle qui corrige un total rendrait le contrôle aveugle |
| Montants en nombres dans le schéma, calculs en `Decimal` | Le décodage contraint d'Ollama refuse le schéma d'un `Decimal` ; l'arithmétique reste exacte |
| Date convertie par le code | Le modèle recopie la date imprimée, `date_iso` la met au format AAAA-MM-JJ |
| Type reconnu à la signature du fichier | Le nom et le type annoncés par le navigateur ne prouvent rien |

Le code est dans `facture.py` : `Extracteur.extraire` envoie l'image en `data:` URL avec le schéma
`Facture`, puis `controler` compare chaque montant calculé au montant lu, à 2 centimes près.

L'image passe dans le message envoyé à `/v1/chat/completions` ; le serveur doit servir un modèle qui
lit les images (`qwen3.5:9b` le fait). Les factures d'exemple sont dans `data/entreprise/factures/`.

Une image ne passe pas par les contrôles de texte. Ce que le modèle y a lu (fournisseur, numéro,
date, désignations) passe la [garde du profil document](../garde/README.md#couverture) et les contrôles de sortie : une injection
est signalée, la modération ou une donnée sensible retient le résultat.

## Composants de l'exemple

```schema
size: [910, 540]
zones:
  - {id: py, label: "Processus Python : uv run exemplia", x: 200, y: 110, w: 460, h: 420, bas: true}
nodes:
  nav: {label: "Navigateur", lines: ["page /extraction", "HTMX"], x: 220, y: 10, w: 170, h: 62}
  web: {label: "web.py", lines: ["GET .../image/{nom}", "POST .../extraire"], kind: code, x: 220, y: 140, w: 170, h: 76}
  fichiers: {label: "Factures", lines: ["data/entreprise/", "factures/*.png"], kind: disque, x: 730, y: 10, w: 170, h: 62}
  coeur: {label: "facture.py", lines: ["Extracteur.extraire"], kind: code, focus: true, x: 220, y: 270, w: 170, h: 76}
  outils: {label: "facture.py", lines: ["type_image", "date_iso, controler"], kind: code, x: 470, y: 270, w: 170, h: 76}
  garde: {label: "garde/chaine.py", lines: ["garde_document", "entrée et sortie"], kind: code, x: 220, y: 420, w: 170, h: 76}
  llm: {label: "socle/llm.py", lines: ["ClientJournal", "...Compatible.extraire"], kind: code, x: 470, y: 420, w: 170, h: 76}
  ollama: {label: "Ollama (hôte)", lines: ["qwen3.5:9b", "llama-guard3:8b"], kind: gpu, x: 730, y: 420, w: 170, h: 76}
  mlflow: {label: "MLflow", lines: ["conteneur Docker"], kind: disque, x: 10, y: 270, w: 150, h: 76}
flows:
  - {from: nav, to: web, steps: [1], label: HTTP, offset: -35, detail: "HTTP POST : nom d'une facture d'exemple, ou fichier"}
  - {from: web, to: nav, steps: [10], offset: 35, detail: "fragment HTML resultat.html"}
  - {from: web, to: fichiers, steps: [2], from_side: right, to_side: bottom, from_offset: -22, detail: "lecture de la facture d'exemple"}
  - {from: web, to: outils, steps: [3], from_side: right, to_side: top, from_offset: 10, detail: "appel Python : type_image"}
  - {from: web, to: coeur, steps: [4], detail: "appel Python : extraire"}
  - {from: coeur, to: llm, steps: [5], from_side: right, to_side: left, from_offset: 20, to_offset: -22, via: 430, detail: "appel Python : extraire, schéma Facture, image en data URL"}
  - {from: coeur, to: outils, steps: [6, 8], detail: "appel Python : date (6), contrôles arithmétiques (8)"}
  - {from: coeur, to: garde, steps: [7], detail: "appel Python : verifier_entree, verifier_sortie sur le texte lu"}
  - {from: garde, to: llm, steps: [7], offset: 14, detail: "appel Python : modération"}
  - {from: llm, to: ollama, steps: [5, 7], label: HTTP, detail: "HTTP POST : /v1/chat/completions"}
  - {from: coeur, to: mlflow, steps: [9], label: HTTP, control: true, detail: "HTTP : export de la trace"}
```

L'exemple tourne dans l'application web lancée par `uv run exemplia`. Les modèles et l'adresse du
serveur viennent de `socle/config.py` (`EXEMPLIA_MODELE_CHAT`, `EXEMPLIA_MODELE_GARDE`,
`EXEMPLIA_LLM_BASE_URL`).

- **① Envoi.** HTMX envoie à `POST /extraction/extraire` le nom d'une facture d'exemple ou un
  fichier de 2 Mo au plus.
- **② Lecture de l'exemple.** Sans fichier envoyé, `web.py` lit l'image dans
  `data/entreprise/factures/` ; la page l'affiche par `GET /extraction/image/{nom}`.
- **③ Type du fichier.** `type_image` reconnaît PNG ou JPEG à la signature, avant tout appel au
  modèle.
- **④ Lancement.** `web.py` enveloppe le client LLM dans `ClientJournal` (via `mesurer`) et appelle
  `Extracteur.extraire`, tracé sous le nom `extraction.extraire`.
- **⑤ Lecture par le modèle.** L'image part en `data:` URL avec le schéma `Facture` : le modèle
  vision-langage recopie les champs.
- **⑥ Date.** `date_iso` met la date imprimée au format AAAA-MM-JJ.
- **⑦ Garde sur le texte lu.** Fournisseur, numéro, date et désignations passent `garde_document` :
  injection signalée, modération, puis contrôles de sortie. Un blocage retient le résultat.
- **⑧ Contrôles arithmétiques.** `controler` refait quantité × prix, la somme des lignes et
  HT + TVA, en `Decimal`, à 2 centimes près.
- **⑨ Traces.** La trace part vers MLflow ; l'image n'y est pas conservée.
- **⑩ Résultat.** `resultat.html` affiche les champs, les contrôles, le statut, le nombre d'appels et
  la durée.

**Ce que fait le GPU.** Seul Ollama calcule sur le GPU : la lecture de l'image et la génération des
champs (⑤), puis la modération du texte lu (⑦). La vérification du type et l'arithmétique sont du
code Python sur le CPU.
