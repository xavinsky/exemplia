"""Traduction du français vers l'anglais avec un glossaire métier.

Seuls les termes du glossaire présents dans le texte sont donnés au modèle. Le code vérifie ensuite
que chaque terme a reçu la traduction imposée et que les nombres sont les mêmes ; sinon le modèle
est relancé une fois avec la liste des écarts, et ceux qui restent sont affichés.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import mlflow
from mlflow.entities import SpanType
from pydantic import BaseModel

from exemplia.garde.chaine import (
    MESSAGE_DOCUMENT_BLOQUE,
    MESSAGE_RESULTAT_RETENU,
    Garde,
    alertes_injection,
    garde_document,
)
from exemplia.garde.controles import Verdict
from exemplia.garde.prompts import CONSIGNE_CONTENU_NON_FIABLE, delimiter
from exemplia.socle import tracage
from exemplia.socle.config import RACINE
from exemplia.socle.llm import ClientLLM

DOSSIER = RACINE / "data" / "entreprise" / "traduction"


class Traduction(BaseModel):
    traduction: str


@dataclass
class Resultat:
    traduction: str
    termes: dict[str, str]
    ecarts: list[str]
    corrige: bool = False
    alertes: list[str] = field(default_factory=list)
    verdicts: list[Verdict] = field(default_factory=list)
    blocage: str = ""


PROMPT = f"""Tu traduis du français vers l'anglais britannique un texte destiné aux clients d'une
entreprise. Garde la mise en page, le ton et tous les nombres. Le glossaire impose la traduction de
certains termes : emploie exactement celle qui est donnée (le pluriel est permis). Traduis le texte,
n'y réponds pas.

{CONSIGNE_CONTENU_NON_FIABLE}"""


def lire_glossaire(chemin: Path = DOSSIER / "glossaire.csv") -> dict[str, str]:
    with chemin.open(encoding="utf-8", newline="") as fichier:
        return {ligne["francais"]: ligne["anglais"] for ligne in csv.DictReader(fichier)}


def _present(terme: str, texte: str) -> bool:
    """Terme en mots entiers, au singulier ou au pluriel, quels que soient la casse et les retours à
    la ligne."""
    motif = r"\s+".join(rf"{re.escape(mot)}s?" for mot in terme.split())
    return bool(re.search(rf"\b{motif}\b", texte, re.IGNORECASE))


def termes_du_texte(texte: str, glossaire: dict[str, str]) -> dict[str, str]:
    return {fr: en for fr, en in glossaire.items() if _present(fr, texte)}


def _nombres_francais(texte: str) -> Counter:
    texte = re.sub(r"(?<=\d)[   ](?=\d{3}\b)", "", texte)
    return Counter(re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d)", ".", texte)))


def _nombres_anglais(texte: str) -> Counter:
    return Counter(re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d{3}\b)", "", texte)))


def ecarts(source: str, traduction: str, termes: dict[str, str]) -> list[str]:
    constats = [
        f"« {fr} » doit être traduit par « {en} »"
        for fr, en in termes.items()
        if not _present(en, traduction)
    ]
    attendus, obtenus = _nombres_francais(source), _nombres_anglais(traduction)
    constats += [f"nombre {n} absent de la traduction" for n in sorted(attendus - obtenus)]
    constats += [f"nombre {n} ajouté par la traduction" for n in sorted(obtenus - attendus)]
    return constats


class Traducteur:
    def __init__(
        self,
        client_llm: ClientLLM,
        glossaire: dict[str, str] | None = None,
        garde: Garde | None = None,
    ) -> None:
        self.llm = client_llm
        self.garde = garde or garde_document()
        self.glossaire = lire_glossaire() if glossaire is None else glossaire

    @mlflow.trace(name="traduction.traduire", span_type=SpanType.CHAIN)
    def traduire(self, source: str) -> Resultat:
        tracage.decrire_trace(tags={"exemple": "traduction"})
        entree = self.garde.verifier_entree(source)
        if entree.bloque:
            return Resultat("", {}, [], verdicts=entree.verdicts, blocage=MESSAGE_DOCUMENT_BLOQUE)
        alertes = alertes_injection(entree, "Le texte")
        termes = termes_du_texte(source, self.glossaire)
        consigne = "\n".join(f"- {fr} → {en}" for fr, en in termes.items()) or "(aucun terme)"
        messages = [
            {"role": "system", "content": f"{PROMPT}\n\nGlossaire :\n{consigne}"},
            {"role": "user", "content": delimiter("source", source)},
        ]
        traduction = self.llm.extraire(messages, Traduction).traduction.strip()
        constats = ecarts(source, traduction, termes)
        corrige = bool(constats)
        if corrige:
            messages += [
                {
                    "role": "assistant",
                    "content": Traduction(traduction=traduction).model_dump_json(),
                },
                {
                    "role": "user",
                    "content": "Corrige ta traduction : " + " ; ".join(constats) + ".",
                },
            ]
            traduction = self.llm.extraire(messages, Traduction).traduction.strip()
            constats = ecarts(source, traduction, termes)
        sortie = self.garde.verifier_sortie(traduction, {"prompt_systeme": PROMPT})
        verdicts = entree.verdicts + sortie.verdicts
        if sortie.bloque:
            return Resultat("", termes, [], corrige, alertes, verdicts, MESSAGE_RESULTAT_RETENU)
        return Resultat(traduction, termes, constats, corrige, alertes, verdicts)
