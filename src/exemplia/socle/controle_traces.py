"""Cherche des données personnelles dans les traces déjà enregistrées.

    uv run python -m exemplia.socle.controle_traces [--max 500]

Signale, par trace : adresses e-mail, téléphones, IBAN et cartes restés lisibles, noms de la table
des clients, et noms repérés par le détecteur (candidats, à relire). Code de sortie 1 s'il reste un
motif vérifiable ou un nom de la base : le masquage est alors pris en défaut.
"""

from __future__ import annotations

import argparse
import json
import re
import sys

import mlflow
from sqlalchemy import select

from exemplia.garde.adresses import detecter_adresses
from exemplia.garde.controles import detecter_donnees_personnelles
from exemplia.socle import base_donnees, masquage
from exemplia.socle.config import parametres

JETON = re.compile(r"<[A-Z_]+_\d+>")
MOTIFS = ("EMAIL_ADDRESS", "PHONE_NUMBER", "IBAN_CODE", "CREDIT_CARD")


def noms_de_la_base() -> re.Pattern | None:
    with base_donnees.moteur_lecture().connect() as cx:
        return masquage.motif_noms(cx.execute(select(base_donnees.clients.c.nom)).scalars().all())


def contenu(trace) -> str:
    """Les valeurs que le masquage examine (entrées, sorties, attributs hors `mlflow.`), sans les clés."""
    valeurs = []

    def parcourir(objet) -> None:
        if isinstance(objet, str):
            valeurs.append(objet)
        elif isinstance(objet, dict):
            for v in objet.values():
                parcourir(v)
        elif isinstance(objet, (list, tuple)):
            for v in objet:
                parcourir(v)

    for span in trace.data.spans:
        for valeur in (span.inputs, span.outputs):
            parcourir(json.loads(json.dumps(valeur, default=str)))
        for cle, valeur in span.attributes.items():
            if not cle.startswith("mlflow."):
                parcourir(valeur)
    return JETON.sub(" ", "\n".join(valeurs))


def controler(trace, connus: re.Pattern | None) -> dict[str, list[str]]:
    texte = masquage._sans_texte_statique(contenu(trace))
    trouve: dict[str, list[str]] = {}
    for r in detecter_donnees_personnelles(texte, MOTIFS):
        trouve.setdefault(r.entity_type, []).append(texte[r.start : r.end])
    trouve["ADRESSE"] = [texte[d:f] for d, f in detecter_adresses(texte)]
    if connus:
        trouve["NOM_DE_LA_BASE"] = [m.group() for m in connus.finditer(texte)]
    candidats = [
        texte[r.start : r.end]
        for r in detecter_donnees_personnelles(texte, ("PERSON",))
        if masquage._est_un_nom(texte[r.start : r.end])
    ]
    if candidats:
        trouve["NOM_CANDIDAT"] = candidats
    return {k: v for k, v in trouve.items() if v}


def main() -> int:
    argument = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    argument.add_argument("--max", type=int, default=500, help="traces les plus récentes")
    options = argument.parse_args()
    mlflow.set_tracking_uri(parametres().mlflow_tracking_uri)
    try:
        connus = noms_de_la_base()
    except Exception as erreur:  # noqa: BLE001
        print(f"Table des clients illisible ({type(erreur).__name__}) : noms de la base ignorés.")
        connus = None
    experiences = [e.experiment_id for e in mlflow.search_experiments()]
    traces = mlflow.search_traces(
        locations=experiences, max_results=options.max, return_type="list"
    )
    fuites = 0
    for trace in traces:
        trouve = controler(trace, connus)
        if not trouve:
            continue
        grave = any(k != "NOM_CANDIDAT" for k in trouve)
        fuites += grave
        resume = ", ".join(f"{k} x{len(v)}" for k, v in trouve.items())
        print(f"{'FUITE' if grave else 'à relire':8} {trace.info.trace_id} : {resume}")
    print(f"\n{len(traces)} traces contrôlées, {fuites} avec une donnée lisible.")
    return 1 if fuites else 0


if __name__ == "__main__":
    sys.exit(main())
