# Traduction avec glossaire

![Capture de la page Traduction avec glossaire](../../../captures/traduction.png)

Traduction d'un texte client du français vers l'anglais avec les termes de l'entreprise imposés, et
contrôle des termes et des nombres par le code.

## Besoin

Les mêmes objets doivent porter les mêmes noms d'un email à l'autre, et un montant ou un délai ne
doit pas changer en route. Le modèle traduit, le code vérifie ce qui est vérifiable, une personne
relit.

## Limites

- Seuls les termes et les nombres sont contrôlés : ni le sens, ni le ton, ni la grammaire.
- Un terme est reconnu au singulier et au pluriel réguliers ; une autre flexion (« avoirs
  commerciaux ») échappe au contrôle.
- Le contrôle voit que la traduction imposée est présente, pas qu'elle l'est à chaque occurrence.
- Un nombre écrit en toutes lettres d'un côté et en chiffres de l'autre est signalé à tort ; une
  date réécrite dans un autre ordre garde les mêmes nombres et passe.
- Une seule direction (français vers anglais) et 3 000 caractères au plus.

La suite : [Comment ça marche ?](comment-ca-marche.md) · [Comment utiliser ?](utilisation.md) · [Évaluation](evaluation.md).
