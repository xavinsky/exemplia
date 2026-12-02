# Masquage des noms de personne

Les traces MLflow ne doivent pas contenir de nom de personne. Les adresses e-mail, téléphones, IBAN et
cartes sont trouvés par des motifs vérifiables ; les noms demandent un modèle statistique, donc une
mesure.

## Exigence

Mesurée sur le jeu d'étalon `evaluation/masquage/etalon.jsonl`, au niveau de la mention (un passage
est trouvé s'il recouvre au moins la moitié du nom annoté) :

| Indicateur | Cible |
|---|---|
| Rappel, noms présents dans la base clients | ≥ 99 % |
| Rappel, noms saisis librement (absents de la base) | ≥ 90 % |
| Précision, tous passages masqués | ≥ 97 % |

Un nom non masqué est une fuite ; un passage masqué à tort ne dégrade que la lisibilité de la trace.
Le rappel prime donc sur la précision.

## Jeu d'étalon

`evaluation/masquage/generer.py` produit `etalon.jsonl` de façon déterministe. Il ne dépend pas du
détecteur : les noms viennent de listes (prénoms, noms de famille, dont des noms qui sont aussi des mots
courants, des noms composés, à particule, étrangers), insérés dans des gabarits qui reprennent les
textes réels du projet (messages de clients, signatures, consignes, schémas, journaux). Les positions
sont connues par construction. Le jeu contient aussi des textes sans aucun nom : salutations, titres
de produits, identifiants, consignes pleines de mots capitalisés.

Une erreur constatée en usage s'ajoute au jeu (un gabarit ou un nom), jamais au détecteur sous forme
d'exception.

## Mesure

`make mesure-masquage` régénère le jeu et calcule rappel et précision de chaque méthode. Le jeu
d'étalon contient 262 textes et 133 noms, dont les consignes réelles de l'application suivies d'un
message. Un second jeu, `validation.jsonl` (192 textes, 120 noms, autres gabarits et autres tirages),
vérifie qu'une règle ne tient pas qu'aux exemples qui l'ont motivée : `mesurer.py --validation`.

| Méthode | Rappel base | Rappel libre | Précision | Masqués à tort | Noms manqués |
|---|---|---|---|---|---|
| Modèle spaCy seul | 95,9 % | 84,5 % | 66,1 % | 61 | 15 |
| + filtre « nom propre » | 93,9 % | 83,3 % | 84,2 % | 22 | 17 |
| + lexique : rejet des mots communs | 93,9 % | 83,3 % | 100 % | 0 | 17 |
| + lexique : prénoms et noms du dictionnaire | 95,9 % | 97,6 % | 91,0 % | 13 | 4 |
| + lexique : mots inconnus capitalisés | 95,9 % | 98,8 % | 91,1 % | 13 | 3 |
| + texte de l'application retiré | 100 % | 98,8 % | 91,0 % | 13 | 1 |
| **Retenue : tout ce qui précède + base clients** | **100 %** | **98,8 %** | **91,8 %** | **13** | **1** |
| *Même méthode sur le jeu de validation* | 100 % | 96,7 % | 93,7 % | 8 | 2 |

## Méthode retenue

1. **Noms de la table des clients** : correspondance exacte, sans modèle, relue toutes les cinq
   minutes. Un libellé qui contient un chiffre (`Client 03`) n'est pas un nom.
2. **Texte de l'application retiré** : les constantes `PROMPT*` et `CONSIGNE*` des modules sont
   découpées autour de leurs champs ; ces fragments ne sont pas soumis au détecteur de noms.
3. **Détecteur de noms** : Presidio et spaCy `fr_core_news_md`, filtre « nom propre ».
4. **Lexique** (`garde/lexique.py`), à partir des dictionnaires Hunspell français et anglais et de
   leurs règles de flexion (« traduis » est une forme de « traduire ») :
   - une « personne » dont aucun mot n'est un nom ou un mot inconnu du dictionnaire est écartée ;
   - un mot écrit avec une capitale qui est un prénom ou un nom de famille du dictionnaire est ajouté ;
   - un mot écrit avec une capitale qui est absent des deux dictionnaires est ajouté : un mot qui
     n'est pas dans le dictionnaire des mots courants est probablement un nom propre ;
   - un mot composé n'est un nom que si toutes ses parties le sont (« Jean-Pierre » oui,
     « Saint-Martin-de-Ré » non).
5. Un mot capitalisé collé à un nom reconnu en fait partie (« Ferrari Emma »), de même qu'un mot
   capitalisé qui suit une particule (« Léa d'Orléans »). Une « personne » dont tous les mots sont
   courants est écartée, sauf si elle porte une majuscule ailleurs qu'en tête de phrase.
6. Rejet de ce qui contient un chiffre ou `#_/:@`.

Aucune liste de mots n'est maintenue (les particules forment une classe fermée de mots
grammaticaux). Les dictionnaires viennent du système (`apt install hunspell-fr hunspell-en-us`,
dossier `/usr/share/hunspell`, ou `EXEMPLIA_DICTIONNAIRES`) ; sans eux, le lexique est désactivé et la
détection retombe sur le modèle seul.

## Écart aux cibles

Rappels (base 100 %, libre 98,8 % et 96,7 %) : cibles tenues. Précision : 91,8 % et 93,7 % pour 97 %.

- Les passages masqués à tort sont des mots du dictionnaire qui sont des prénoms et que le texte
  emploie autrement (« Pierre, papier, ciseaux », « Maison Blanche », une société « Axelle »), et un
  mot courant capitalisé au milieu d'une phrase (« service Livraison »). Seul le contexte les départage.
- Les noms qui passent sont des noms de famille qui sont aussi des mots courants, isolés
  (« Roux », « Marchand », « Poirier »). Un indice de contexte (préposition, titre) les départagerait ;
  la règle n'est pas retenue sans vrais textes pour la mesurer.

`tests/test_etalon_masquage.py` fixe des seuils sur les deux jeux.

## Contrôle des traces enregistrées

`make controle-traces` parcourt les traces stockées et signale toute donnée personnelle restante :
motifs (e-mail, téléphone, IBAN, carte) et noms de la base clients.
