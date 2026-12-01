"""Ce que coûte une requête de chaque exemple : appels au modèle, embeddings et durée.

    uv run python -m exemplia.llmops.couts

Chaque exemple traite le premier cas de son jeu d'évaluation, une fois pour charger les modèles puis
une fois pour la mesure. Nécessite les services (PostgreSQL chargé, Qdrant indexé) et les modèles.
"""

from __future__ import annotations

import argparse
import time

import mlflow

from exemplia.llmops.evaluer import EXEMPLES
from exemplia.socle import llm, tracage
from exemplia.socle.config import parametres


def mesurer_exemple(nom: str) -> dict:
    """Appels et durée du premier cas du jeu, après un premier passage à blanc."""
    construire, jeu = EXEMPLES[nom]
    entree = jeu()[0]["inputs"]
    client = llm.client_par_defaut()
    journal = llm.ClientJournal(client)
    origine = llm.client_par_defaut
    # Les exemples demandent leur client au moment d'être construits.
    llm.client_par_defaut = lambda: journal
    try:
        predire, _ = construire()
        predire(**entree)
        journal.appels = journal.appels_embeddings = 0
        debut = time.perf_counter()
        predire(**entree)
        duree = time.perf_counter() - debut
    finally:
        llm.client_par_defaut = origine
    return {"appels": journal.appels, "embeddings": journal.appels_embeddings, "duree_s": duree}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("exemples", nargs="*", default=sorted(EXEMPLES))
    args = parser.parse_args()
    # Même chemin qu'une requête de l'application : traces envoyées à MLflow, masquées.
    mlflow.set_tracking_uri(parametres().mlflow_tracking_uri)
    mlflow.set_experiment("couts")
    tracage.masquer_traces()
    for nom in args.exemples:
        m = mesurer_exemple(nom)
        print(
            f"{nom:18} appels {m['appels']:2} · embeddings {m['embeddings']} · {m['duree_s']:.1f} s"
        )


if __name__ == "__main__":
    main()
