# Exemplia — site

Site statique publié sur https://tekio.org/exemplia/ : présentation des exemples, leur documentation,
l'architecture et l'installation. Le texte n'est pas écrit pour le site : chaque page lit un fichier
Markdown du dépôt (README des modules, `comment-ca-marche.md`, `doc/*.md`), qui reste la seule source
et se lit aussi bien sur GitHub. La compilation est faite par
[moteur-publication](https://github.com/xavinsky/moteur-publication), avec le groupe de publication
`groupe-tekio` : une page HTML par section, avec son contenu et un plan du site en vrais liens,
`www/data/content.js` (plan du site : onglets et menus) et `www/data/search.js` (texte de la recherche,
chargé à la demande). Une adresse `#section` mène à la page de la section. L'affichage (gabarit,
JavaScript, style) appartient au moteur et ne se modifie pas ici.

```bash
make site                 # depuis la racine du dépôt : build, puis ouvrir site/www/index.html
```

Publication : `.github/workflows/site.yml` construit le site et le déploie sur GitHub Pages à chaque
push sur `main`.

| Élément | Rôle |
|---|---|
| `content/site.yml` | Onglets, groupes du menu, pour un groupe la liste des modules de `src/exemplia/` publiés, et les autres projets IA de tekio.org listés dans le menu de l'Accueil |
| `content/<onglet>/<groupe>/<NN>-<slug>.md` | Une section : texte propre au site, ou renvoi vers un fichier du dépôt (`source: doc/installation.md`), le texte du fichier s'ajoutant alors à la fin |
| `content/lexique.md` | Un terme par titre `## Terme`, avec un lien vers la section qui le détaille |
| `content/site.yml`, clé `moteur` | Réglages du site pour le moteur : adresse, titres, marque, extensions, scripts |
| `build/build.py` | Appel du moteur |
| `requirements.txt` | Versions du moteur et du groupe de publication |
| `www/` | Produit par le build, non versionné |

## Pages d'un module

Pour chaque module listé dans `site.yml` :

| Page | Id | Source |
|---|---|---|
| Présentation | `<module>` (`_` remplacé par `-`) | `src/exemplia/<module>/README.md`, titre de premier niveau retiré |
| Comment ça marche ? | `<module>-fonctionnement` | `comment-ca-marche.md` (texte affiché par l'application) puis `fonctionnement.md` (schéma de composants, choix techniques) |
| Comment utiliser ? | `<module>-utilisation` | `utilisation.md` : commandes, scénarios de démonstration, fichiers du module |
| Évaluation | `<module>-evaluation` | `evaluation.md` : commande, jeu de test, résultats, comparaisons de modèles |

Chaque fichier est facultatif : une page sans fichier n'est pas publiée. Les pages s'ouvrent sur un lien vers le répertoire du module sur GitHub. Le bandeau du site porte
le lien vers la racine du dépôt.

Chaque schéma d'ensemble qui ouvre `comment-ca-marche.md` est un bloc ```` ```schema ```` : une description YAML
(composants placés, flux numérotés et leur légende, format en tête de `src/exemplia/socle/schema.py`),
dessinée en SVG par ce module dans l'application comme sur le site.

Le schéma de composants de chaque exemple, dans la section « Composants de l'exemple » de son
`fonctionnement.md`, est aussi un bloc ```` ```schema ```` : composants placés à la main, colorés selon leur
nature (`code` pour le processus Python, `gpu` pour ce qui calcule sur la carte, `disque` pour les
stockages, `externe` pour les services hors machine), flux portant les numéros des étapes expliquées
sous le schéma, et tableau des liaisons. Le build échoue si un flux passe sous un composant.

## Liens et images

- Un lien vers un fichier Markdown publié devient un lien interne (`#id`, ou `#id--titre` pour une
  ancre) ; le build échoue si la cible n'existe pas.
- Un lien vers un autre fichier du dépôt mène à ce fichier sur GitHub.
- Les images sont copiées dans `www/media/` ; une image seule dans son paragraphe devient une
  capture cliquable, avec son texte alternatif pour légende.
