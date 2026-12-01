# Évaluation

## Évaluation

`uv run python -m exemplia.llmops.evaluer traduction` : part des textes rendus sans écart de terme ni
de nombre (`evaluation/traduction.jsonl`).

Avec `qwen3.5:9b`, sur les deux textes d'exemple (mesure du 01/12/2026) : 2/2 sans écart, sans
relance. La qualité de la langue n'est pas mesurée : elle demande des traductions de référence ou la
relecture d'une personne qui lit les deux langues.
