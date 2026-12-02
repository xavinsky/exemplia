# Masquage des noms de personne

Les traces MLflow ne doivent pas contenir de nom de personne. Les adresses e-mail, téléphones, IBAN et
cartes sont trouvés par des motifs vérifiables ; les noms demandent un modèle statistique, donc une
mesure.

## Exigence

Mesurée sur les jeux d'étalon et de validation (`evaluation/masquage/*.jsonl`), au niveau de la mention
(un passage est trouvé s'il recouvre au moins la moitié du nom annoté) :

| Indicateur | Exigence |
|---|---|
| Noms qui passent sans être masqués | **0** sur chaque jeu, hors noms saisis en minuscules |
| Précision (passages masqués à raison) | Tolérée tant que la trace reste lisible : ≥ 60 % par jeu |

Un nom non masqué est une fuite ; un passage masqué à tort ne dégrade que la lisibilité de la trace. Le
rappel prime donc sur la précision.

## Jeux de mesure

`evaluation/masquage/generer.py` produit les jeux de façon déterministe. Ils ne dépendent pas du
détecteur : les noms viennent de listes (prénoms, noms de famille dont des noms qui sont aussi des mots
courants, noms composés, à particule, en majuscules, étrangers), insérés dans des gabarits qui reprennent
les textes du projet et d'autres formes (JSON, tableaux, citations, e-mails, titres). Les positions sont
connues par construction. Chaque jeu contient aussi des textes sans nom, pleins de mots capitalisés.

| Jeu | Contenu |
|---|---|
| `etalon` | 262 textes, 133 noms, dont les consignes réelles de l'application suivies d'un message |
| `validation` | 192 textes, 120 noms, autres gabarits et autres tirages |
| `validation2`, `validation3`, `validation4` | 280 textes chacun (168, 168 et 192 noms), nouveaux gabarits et nouveaux noms |
| `validation5` | 128 textes, 64 noms, tous saisis en minuscules |

Une règle ajoutée à la méthode se vérifie sur des jeux qu'elle n'a pas motivés : un jeu regardé sert à
corriger, puis on en écrit un neuf. Une erreur constatée en usage s'ajoute à un jeu (un gabarit ou un
nom), jamais au détecteur sous forme d'exception. `make mesure-masquage` régénère les jeux et mesure
chaque méthode ; `tests/test_etalon_masquage.py` échoue si un nom passe sur l'un d'eux.

## Mesure

Méthode retenue :

| Jeu | Noms | Noms qui passent | Passages masqués à tort | Précision |
|---|---|---|---|---|
| etalon | 133 | 0 | 33 | 80,7 % |
| validation | 120 | 0 | 10 | 92,3 % |
| validation2 | 168 | 0 | 48 | 77,8 % |
| validation3 | 168 | 0 | 72 | 70,6 % |
| validation4 | 192 | 0 | 112 | 63,2 % |
| validation5 (noms en minuscules) | 64 | 17 | 8 | 87,3 % |

Étapes sur l'étalon :

| Méthode | Rappel base | Rappel libre | Précision | Masqués à tort | Noms manqués |
|---|---|---|---|---|---|
| Modèle spaCy seul | 95,9 % | 84,5 % | 66,1 % | 61 | 15 |
| + filtre sur les mots porteurs | 95,9 % | 84,5 % | 79,9 % | 30 | 15 |
| + lexique : rejet des mots communs | 95,9 % | 85,7 % | 82,1 % | 26 | 14 |
| + lexique : prénoms, noms et mots inconnus | 98,0 % | 100 % | 77,6 % | 39 | 1 |
| + texte de l'application retiré | 100 % | 100 % | 78,2 % | 37 | 0 |
| **Retenue : + base clients** | **100 %** | **100 %** | **78,9 %** | **37** | **0** |

Sur les 40 traces enregistrées les plus récentes (620 000 caractères), la méthode masque en moyenne
13,2 passages par trace, surtout des termes de contrat écrits avec une capitale (« Plafond »,
« Montant Annuel », « Fournisseur Alpha »).

## Méthode retenue

1. **Noms de la table des clients** : correspondance exacte, sans modèle, relue toutes les cinq
   minutes. Un libellé qui contient un chiffre (`Client 03`) n'est pas un nom.
2. **Texte de l'application retiré** : les constantes `PROMPT*` et `CONSIGNE*` des modules sont
   découpées autour de leurs champs ; ces fragments ne sont pas soumis au détecteur de noms.
3. **Détecteur de noms** : Presidio et spaCy `fr_core_news_md`. Une « personne » est réduite à ses mots
   capitalisés porteurs d'information (nom propre, ou majuscule hors tête de phrase).
4. **Lexique** (`garde/lexique.py`), à partir des dictionnaires Hunspell français et anglais et de
   leurs règles de flexion (« traduis » est une forme de « traduire ») :
   - une « personne » dont aucun mot n'est un nom ou un mot inconnu du dictionnaire est écartée, sauf
     si elle porte une majuscule hors tête de phrase ;
   - un mot capitalisé qui est un prénom ou un nom de famille du dictionnaire est ajouté ;
   - un mot capitalisé absent des deux dictionnaires est ajouté : un mot qui n'est pas dans le
     dictionnaire des mots courants est probablement un nom propre ;
   - un mot courant que le modèle étiquette nom propre, écrit avec une capitale hors tête de phrase,
     est ajouté (« Retour de Poirier ») ;
   - un mot composé n'est un nom que si toutes ses parties le sont.
5. **Noms en minuscules** (« marie dupont ») : un mot est candidat si sa forme capitalisée est un
   prénom ou un nom de famille du dictionnaire ; il est retenu s'il n'est pas aussi un mot courant, ou
   s'il est collé à un autre candidat. Un mot qui n'est ni mot-outil ni verbe, collé à un prénom, en est
   le nom de famille.
6. **Rattachement** : un mot capitalisé collé à un nom reconnu en fait partie (« Ferrari Emma »,
   « BLANC Sarah », « Saint-Cyr Lukas »), de même qu'un mot capitalisé après une particule
   (« Léa d'Orléans »).
7. Rejet de ce qui contient un chiffre ou `#_/:@`.

Aucune liste de mots n'est maintenue (les particules forment une classe fermée de mots
grammaticaux). Les dictionnaires viennent du système (`apt install hunspell-fr hunspell-en-us`,
dossier `/usr/share/hunspell`, ou `EXEMPLIA_DICTIONNAIRES`) ; sans eux, le lexique est désactivé et la
détection retombe sur le modèle seul.

## Limites

- **Faux positifs** : titres de service, termes de contrat, noms de sociétés et de lieux écrits avec
  une capitale sont masqués comme des noms (« Service Client », « Orion SARL », « Plafond »). La trace
  reste exploitable, mais une consigne ou une citation contenant ces mots y apparaît sous la forme
  `<PERSONNE_n>`.
- **Noms sans majuscule** : sur `validation5`, 17 noms sur 64 passent. Ce sont des noms dont aucun
  mot n'est dans le dictionnaire (« mbeki », « kofi », « raj »), des noms isolés (« lacroix »), ou des
  noms à particule ou à trait d'union en minuscules. Un mot inconnu en minuscules ne se distingue pas
  d'une faute de frappe ou d'une abréviation : sans majuscule, sans voisin connu, le détecteur n'a
  aucun indice.
- **Les jeux sont synthétiques** : « 0 nom qui passe » vaut pour eux. Un chiffre indépendant demande
  de vrais textes annotés.

## Contrôle des traces enregistrées

`make controle-traces` parcourt les traces stockées et signale toute donnée personnelle restante :
motifs (e-mail, téléphone, IBAN, carte) et noms de la base clients.
