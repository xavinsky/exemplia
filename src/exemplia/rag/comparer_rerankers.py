"""Mesure la recherche seule, sans génération : rang du bon passage, avec et sans reranker.

    uv run python -m exemplia.rag.comparer_rerankers
    uv run python -m exemplia.rag.comparer_rerankers jinaai/jina-reranker-v2-base-multilingual

Le jeu `evaluation/rag_recherche.jsonl` pose des questions reformulées, qui partagent peu de mots
avec le passage attendu. L'index est construit en mémoire : seul le serveur d'embeddings est requis.
"""

from __future__ import annotations

import argparse

from qdrant_client import QdrantClient

from exemplia.llmops.evaluer import charger_jeu
from exemplia.rag.decoupage import Passage, decouper
from exemplia.rag.index import (
    RERANKER_PAR_DEFAUT,
    Bm25Fastembed,
    IndexHybride,
    Reranker,
    RerankerFastembed,
)
from exemplia.socle.documents import charger_documents
from exemplia.socle.llm import client_par_defaut


def cle(passage: Passage) -> str:
    """Document et section, sans le numéro du morceau."""
    return passage.id.rsplit("#", 1)[0]


def reordonner(reranker: Reranker, question: str, candidats: list[Passage]) -> list[Passage]:
    scores = reranker.scorer(question, [p.texte_indexe for p in candidats])
    paires = sorted(zip(scores, candidats, strict=True), key=lambda c: c[0], reverse=True)
    return [p for _, p in paires]


def mesurer(jeu: list[dict], classements: list[list[Passage]]) -> dict[str, float]:
    """Nombre de bons passages en tête et dans les 5 premiers, et MRR (0 si absent)."""
    rangs = [
        next((i for i, p in enumerate(c, 1) if cle(p) in cas["passages_attendus"]), None)
        for cas, c in zip(jeu, classements, strict=True)
    ]
    return {
        "en_tete": sum(r == 1 for r in rangs),
        "top_5": sum(r is not None and r <= 5 for r in rangs),
        "mrr": sum(1 / r for r in rangs if r) / len(rangs),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("modeles", nargs="*", default=[RERANKER_PAR_DEFAUT])
    args = parser.parse_args()

    index = IndexHybride(QdrantClient(":memory:"), client_par_defaut(), Bm25Fastembed())
    index.indexer([p for d in charger_documents() for p in decouper(d)])
    jeu = charger_jeu("rag_recherche")
    candidats = [
        [p for p, _ in index.rechercher(cas["question"], "confidentiel", 20)] for cas in jeu
    ]

    resultats = {"fusion seule": mesurer(jeu, candidats)}
    for modele in args.modeles:
        reranker = RerankerFastembed(modele)
        resultats[modele] = mesurer(
            jeu,
            [
                reordonner(reranker, cas["question"], c)
                for cas, c in zip(jeu, candidats, strict=True)
            ],
        )
    n = len(jeu)
    for nom, r in resultats.items():
        print(f"{nom:45} en tête {r['en_tete']}/{n} · top 5 {r['top_5']}/{n} · MRR {r['mrr']:.2f}")


if __name__ == "__main__":
    main()
