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
| etalon | 133 | 0 | 29 | 82,6 % |
| validation | 120 | 0 | 10 | 92,3 % |
| validation2 | 168 | 0 | 40 | 80,8 % |
| validation3 | 168 | 0 | 56 | 75,1 % |
| validation4 | 192 | 0 | 96 | 66,7 % |
| validation5 (noms en minuscules) | 64 | 1 | 8 | 88,7 % |

Étapes sur l'étalon :

| Méthode | Rappel base | Rappel libre | Précision | Masqués à tort | Noms manqués |
|---|---|---|---|---|---|
| Modèle spaCy seul | 95,9 % | 84,5 % | 66,1 % | 61 | 15 |
| + filtre sur les mots porteurs | 95,9 % | 84,5 % | 79,9 % | 30 | 15 |
| + lexique : rejet des mots communs | 95,9 % | 85,7 % | 82,1 % | 26 | 14 |
| + lexique : prénoms, noms et mots inconnus | 98,0 % | 100 % | 77,6 % | 39 | 1 |
| + texte de l'application retiré | 100 % | 100 % | 78,2 % | 37 | 0 |
| **Retenue : + base clients** | **100 %** | **100 %** | **78,9 %** | **37** | **0** |

Sur les 40 traces enregistrées les plus récentes, avec la fonction de production (valeurs seules, clés
et attributs `mlflow.` exclus), le masquage retire en moyenne 0,23 passage distinct par trace : quatre
mots au total (« Alpha », « Fournisseur Alpha », deux fragments d'une consigne anglaise).

## Faux positifs

Ils ne sont pas des noms de personne. Dans les jeux de mesure :

| Catégorie | Exemples |
|---|---|
| Titres de services ou d'équipes | Service Client, Service Achats, Billing Team, Équipe Commerciale |
| Noms de sociétés | Orion SARL, Société Orion, Delta, Axelle SA |
| Noms communs écrits avec une capitale | Colis, Livraison, Invoice, Sujet, Bon de Commande, Point Relais |
| Prénoms du dictionnaire employés autrement | « Pierre, papier, ciseaux », « jean paul et marie » |

Les noms de lieux (Paris, Tour Eiffel, Bastille, Quai, Pont Neuf) ne sont pas des faux positifs à
réduire : un lieu peut faire partie d'une adresse, donc d'une donnée personnelle, et on le masque par
défaut quand on le détecte. Les jeux de noms les comptent encore « à tort » faute d'étiquette dédiée.

On réduit les autres dans cet ordre :
1. **Des règles qui ne laissent pas passer de nom** : texte de l'application retiré, orthographe
   britannique, règles de voisinage inactives quand le voisin est un mot anglais, identifiants exclus.
2. **En dernier recours, la liste de mots acceptés** : `src/exemplia/garde/mots_acceptes.txt`, complétée
   par `EXEMPLIA_MASQUAGE_MOTS_ACCEPTES`. Un passage n'est écarté que si tous ses mots y figurent
   (« Madame, Monsieur » oui ; « Madame Dupont » reste masqué). Elle contient des civilités, des
   salutations, du vocabulaire de gabarits et de contrats. On n'y met jamais un prénom ni un nom de
   famille. Un mot s'y ajoute quand il est très fréquent dans les gabarits ou qu'il est très probable
   qu'il soit injecté pour une raison propre au projet.
3. Au-delà d'un certain taux, le reste est toléré.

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
5. **Noms en minuscules** (« marie dupont ») :
   - un mot dont la forme capitalisée est un prénom ou un nom de famille du dictionnaire est retenu
     s'il n'est pas aussi un mot courant (« lukas ») ;
   - un mot en minuscules absent des dictionnaires (français, avec ou sans accents et formes
     fléchies, et anglais) n'est pas un mot : il est masqué comme un nom propre probable (« mbeki »),
     sauf s'il fait partie d'un identifiant, d'un chemin ou d'un code ;
   - un candidat qui est aussi un mot courant, collé à un nom retenu ou à un autre candidat, en fait
     partie (« emma muller », « brun louis », « pierre petrov », « karim de bonnefoy »).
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
- **Noms sans majuscule** : sur `validation5`, un nom sur 64 passe : un nom de famille isolé qui est
  aussi un mot courant (« marchand »). Rien ne le distingue du nom commun sans contexte.
- **Les jeux sont synthétiques** : « 0 nom qui passe » vaut pour eux. Un chiffre indépendant demande
  de vrais textes annotés.

## Adresses postales

`garde/adresses.py` détecte les adresses par règles, sans modèle ; elles deviennent `<ADRESSE_n>` :

- numéro, type de voie, nom de la voie (`12 rue Victor Hugo`, `3 bis avenue de la République`, en
  minuscules ou non) ; les types de voie (rue, avenue, boulevard, impasse…) forment une classe fermée ;
- type de voie et nom avec capitale, sans numéro (`rue de la Paix`) ; pour les types qui sont aussi des
  mots courants (cours, place, route, passage, square…), un code postal doit suivre : « le cours Python »
  et « la place de la commande » ne sont pas des adresses ;
- code postal suivi d'une ville (`69003 Lyon`, `75008 PARIS CEDEX 08`), la ville en minuscules n'étant
  retenue que si c'est un lieu connu du dictionnaire ou si le code suit une voie ; un nombre suivi d'une
  unité (`12345 EUR`, `20000 requêtes`) n'est pas un code postal.

Deux jeux (`evaluation/masquage/adresses.jsonl`, `adresses2.jsonl`, 140 et 112 textes, 152 et 128
adresses, dont des textes pleins de nombres, de « place », de « cours » et de « route » sans adresse) :
**aucune adresse manquée, aucun faux positif**. `uv run python evaluation/masquage/adresses.py`
régénère et mesure. Limites : une adresse sans numéro ni code postal (« chez Marie, rue du Port »,
écrit sans capitale), un lieu-dit, une boîte postale.

## Contrôle des traces enregistrées

`make controle-traces` parcourt les traces stockées et signale toute donnée personnelle restante :
motifs (e-mail, téléphone, IBAN, carte) et noms de la base clients.
