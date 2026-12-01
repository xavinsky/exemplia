# Extraction de factures

![Capture de la page Extraction de factures](../../../captures/extraction.png)

Lecture d'une facture en image vers des champs structurés, avec les calculs refaits par le code.

## Besoin

Ressaisir des factures, bons de commande ou formulaires reçus en image est lent et source
d'erreurs. Le modèle remplit le formulaire ; la personne ne regarde de près que les documents
signalés, et valide.

## Limites

- Images PNG ou JPEG d'une page : pas de PDF (à convertir en image au préalable) ni de document de
  plusieurs pages.
- Les contrôles portent sur l'arithmétique : un fournisseur, un numéro ou une date mal lus ne sont
  pas détectés. Un rapprochement avec la commande et le référentiel fournisseurs les couvrirait.
- Deux erreurs de lecture qui se compensent passent les contrôles.
- Les factures d'exemple sont nettes et générées : un scan de travers, une photo ou de l'écriture
  manuscrite se mesurent à part, sur ses propres documents.
- Une facture contient des données personnelles et commerciales : l'image envoyée au modèle est
  aussi enregistrée dans les traces MLflow.

La suite : [Comment ça marche ?](comment-ca-marche.md) · [Comment utiliser ?](utilisation.md) · [Évaluation](evaluation.md).
