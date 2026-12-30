# Gemini sur Gemini platform

Appel minimal d'un modèle Gemini sur Gemini platform (anciens noms : Gemini Enterprise Agent Platform, Vertex AI) : une génération simple et une sortie structurée.

## Quand utiliser un modèle cloud

| Besoin | Local | Cloud |
|---|---|---|
| Données qui ne doivent pas quitter l'infrastructure | oui | selon le contrat et la région |
| Qualité maximale, raisonnement long, grands contextes | limité par la VRAM | oui |
| Coût prévisible à fort volume | oui (matériel amorti) | paiement à l'usage |
| Démarrage sans matériel | non | oui |

Les exemples locaux parlent à leur modèle par une API compatible OpenAI (`socle/llm.py`) ; cet
appel utilise le SDK `google-genai`, avec son propre format de messages et d'appel. Les schémas
Pydantic et les règles de garde, eux, se réutilisent tels quels.

Ailleurs sur tekio.org — appels et authentification : [MemorIA GCP ▸ Appeler Gemini](https://tekio.org/memoria-gcp/appeler-gemini.html), [MemorIA GCP ▸ Authentification dans le code](https://tekio.org/memoria-gcp/authentification-code.html).

La suite : [Comment ça marche ?](fonctionnement.md) · [Comment utiliser ?](utilisation.md).
