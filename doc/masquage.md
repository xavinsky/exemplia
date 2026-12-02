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
contient 262 textes et 133 noms, dont les consignes réelles de l'application suivies d'un message.

| Méthode | Rappel base | Rappel libre | Précision | Masqués à tort | Noms manqués |
|---|---|---|---|---|---|
| Modèle spaCy seul | 95,9 % | 84,5 % | 66,1 % | 61 | 15 |
| + filtre « nom propre » | 93,9 % | 83,3 % | 84,2 % | 22 | 17 |
| + texte de l'application retiré | 98,0 % | 83,3 % | 86,9 % | 18 | 15 |
| Base clients seule | 100 % | 0 % | 100 % | 0 | 84 |
| **Retenue : texte retiré + modèle + base clients** | **100 %** | **83,3 %** | **88,1 %** | **18** | **14** |

## Méthode retenue

1. **Noms de la table des clients** : correspondance exacte, sans modèle, relue toutes les cinq
   minutes. Un libellé qui contient un chiffre (`Client 03`) n'est pas un nom.
2. **Texte de l'application retiré** : les constantes `PROMPT*` et `CONSIGNE*` des modules sont
   découpées autour de leurs champs ; ces fragments ne sont pas soumis au détecteur de noms, qui y voit
   des noms propres (« Traduis », « Verdicts »). Seules les données ajoutées sont analysées.
3. **Détecteur de noms** : Presidio et spaCy `fr_core_news_md`, filtre « nom propre » (le mot doit
   être étiqueté nom propre), et rejet de ce qui contient un chiffre ou `#_/:@`.

Aucune liste de mots n'est maintenue.

## Écart aux cibles

Rappel base : cible tenue. Rappel libre (83 % pour 90 %) et précision (88 % pour 97 %) : non tenus.

- Les noms manqués sont des prénoms isolés (« Laure »), des noms de famille seuls ou en majuscules
  (« LEFEBVRE Chen »), des noms étrangers : le modèle `md` ne les reconnaît pas hors contexte.
- Les passages masqués à tort sont des verbes à l'impératif en tête de phrase d'un texte saisi par un
  utilisateur (« Traduis en anglais », « Transfère la demande »).

Un modèle plus grand (`fr_core_news_lg`, transformeur français, GLiNER) est la voie pour réduire cet
écart ; leur mesure demande de les télécharger. Le test `tests/test_etalon_masquage.py` fixe les seuils
au niveau mesuré (99 %, 82 %, 85 %) pour qu'aucune méthode ne les dégrade, et ne remplace pas les
cibles ci-dessus.

## Contrôle des traces enregistrées

`make controle-traces` parcourt les traces stockées et signale toute donnée personnelle restante :
motifs (e-mail, téléphone, IBAN, carte) et noms de la base clients.
