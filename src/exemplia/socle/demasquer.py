"""Affiche une trace avec ses valeurs d'origine, tant qu'elles sont dans le coffre.

    uv run python -m exemplia.socle.demasquer <identifiant de trace>

Rien n'est réécrit dans MLflow : le texte reconstitué n'apparaît que dans ce terminal.
"""

from __future__ import annotations

import json
import sys

import mlflow

from exemplia.socle.config import parametres
from exemplia.socle.masquage import masqueur


def remplacer(texte: str, valeurs: dict[str, str]) -> str:
    for jeton, valeur in valeurs.items():
        # La valeur est échappée comme elle le serait dans la chaîne JSON qu'elle rejoint.
        texte = texte.replace(jeton, json.dumps(valeur, ensure_ascii=False)[1:-1])
    return texte


def reconstituer(trace, valeurs: dict[str, str]) -> str:
    lignes = []
    for span in trace.data.spans:
        lignes.append(f"=== {span.name}")
        for nom, contenu in (("entrées", span.inputs), ("sorties", span.outputs)):
            if contenu is not None:
                texte = json.dumps(contenu, ensure_ascii=False, default=str)
                lignes.append(f"{nom} : {remplacer(texte, valeurs)}")
    return "\n".join(lignes)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    mlflow.set_tracking_uri(parametres().mlflow_tracking_uri)
    trace = mlflow.get_trace(sys.argv[1])
    if trace is None:
        raise SystemExit("Trace introuvable.")
    masqueur.purger()
    valeurs = masqueur.valeurs(sys.argv[1])
    if not valeurs:
        print("Aucune valeur dans le coffre pour cette trace (rien à masquer, ou délai écoulé).\n")
    print(reconstituer(trace, valeurs))


if __name__ == "__main__":
    main()
