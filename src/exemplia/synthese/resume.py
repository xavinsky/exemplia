"""Synthèse d'un document en deux temps : relever, puis rédiger.

1. Le document est découpé en blocs qui tiennent dans le prompt ; pour chacun, le modèle relève des
   points, chacun avec la phrase du document qui l'appuie.
2. Le code vérifie chaque citation mot pour mot. Seuls les points vérifiés servent à rédiger le
   résumé : ce que le document ne dit pas n'entre pas dans la rédaction.

Deux contrôles restent ensuite possibles sans modèle : les citations vérifiées, et les nombres du
résumé qui ne figurent pas dans le document.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import mlflow
from mlflow.entities import SpanType
from pydantic import BaseModel, Field

from exemplia.conformite.analyse import citation_presente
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
from exemplia.socle.llm import ClientLLM

AUCUN_POINT = "Aucun point vérifiable n'a été relevé dans ce document."


class Point(BaseModel):
    citation: str = Field(description="Extrait copié mot pour mot du document")
    point: str = Field(
        description="Une phrase complète qui dit l'information, avec ses dates et ses chiffres"
    )


class Releve(BaseModel):
    points: list[Point] = Field(description="Décisions, actions, échéances, chiffres et réserves")


class Resume(BaseModel):
    resume: str


@dataclass(frozen=True)
class PointVerifie:
    point: str
    citation: str
    verifie: bool


@dataclass
class Synthese:
    resume: str
    points: list[PointVerifie]
    blocs: int
    nombres_absents: list[str] = field(default_factory=list)
    alertes: list[str] = field(default_factory=list)
    verdicts: list[Verdict] = field(default_factory=list)
    blocage: str = ""


PROMPT_RELEVE = f"""Tu relèves ce qu'il faut retenir d'un document de travail, en privilégiant les
décisions, puis les actions et leurs échéances, les chiffres et les questions restées ouvertes. Au
plus huit points. Pour chacun :
- citation : la phrase du document qui l'appuie, copiée exactement ;
- point : une phrase complète qui dit qui fait ou décide quoi, avec les dates et les montants.
  Jamais un simple nom de catégorie comme « Décision » ou « Chiffres ».
N'ajoute rien qui ne soit pas écrit.

{CONSIGNE_CONTENU_NON_FIABLE}"""

PROMPT_RESUME = f"""Voici, entre balises <points>, la liste des points relevés dans un document de
travail. Rédige en français, à partir de cette seule liste, un résumé du document : un paragraphe de
cinq phrases au plus, les décisions et les échéances d'abord, avec leurs dates et leurs chiffres.
N'ajoute aucune information, aucun chiffre et aucune interprétation absents de la liste.

{CONSIGNE_CONTENU_NON_FIABLE}"""


def decouper_blocs(texte: str, max_caracteres: int) -> list[str]:
    """Regroupe les paragraphes en blocs d'au plus `max_caracteres` (un paragraphe plus long reste
    entier)."""
    blocs: list[str] = []
    for paragraphe in re.split(r"\n\s*\n", texte.strip()):
        if blocs and len(blocs[-1]) + len(paragraphe) + 2 <= max_caracteres:
            blocs[-1] += "\n\n" + paragraphe
        else:
            blocs.append(paragraphe)
    return blocs


def _nombres(texte: str) -> set[str]:
    """Nombres d'un texte, sans séparateur de milliers (« 2 000 » et « 2000 » sont égaux)."""
    colle = re.sub(r"(?<=\d)[   ](?=\d{3}\b)", "", texte)
    return {n.replace(",", ".") for n in re.findall(r"\d+(?:[.,]\d+)?", colle)}


def nombres_absents(resume: str, document: str) -> list[str]:
    return sorted(_nombres(resume) - _nombres(document))


class Synthetiseur:
    def __init__(
        self, client_llm: ClientLLM, max_caracteres: int = 4000, garde: Garde | None = None
    ) -> None:
        self.llm = client_llm
        self.garde = garde or garde_document()
        # Environ 1 000 jetons de document : prompt et réponse tiennent dans 4 096 jetons.
        self.max_caracteres = max_caracteres

    @mlflow.trace(name="synthese.synthetiser", span_type=SpanType.CHAIN)
    def synthetiser(self, document: str) -> Synthese:
        tracage.decrire_trace(tags={"exemple": "synthese"})
        entree = self.garde.verifier_entree(document)
        if entree.bloque:
            return Synthese("", [], 0, verdicts=entree.verdicts, blocage=MESSAGE_DOCUMENT_BLOQUE)
        alertes = alertes_injection(entree, "Le document")
        blocs = decouper_blocs(document, self.max_caracteres)
        points = [p for bloc in blocs for p in self._relever(bloc, document)]
        retenus = [p for p in points if p.verifie]
        resume = self._rediger(retenus) if retenus else AUCUN_POINT
        sortie = self.garde.verifier_sortie(
            "\n".join([resume, *(f"{p.point} {p.citation}" for p in points)]),
            {"prompt_systeme": PROMPT_RESUME},
        )
        verdicts = entree.verdicts + sortie.verdicts
        if sortie.bloque:
            return Synthese("", [], len(blocs), [], alertes, verdicts, MESSAGE_RESULTAT_RETENU)
        return Synthese(
            resume, points, len(blocs), nombres_absents(resume, document), alertes, verdicts
        )

    def _relever(self, bloc: str, document: str) -> list[PointVerifie]:
        releve = self.llm.extraire(
            [
                {"role": "system", "content": PROMPT_RELEVE},
                {"role": "user", "content": delimiter("document", bloc)},
            ],
            Releve,
        )
        return [
            PointVerifie(p.point, p.citation, citation_presente(p.citation, document))
            for p in releve.points
        ]

    def _rediger(self, points: list[PointVerifie]) -> str:
        liste = "\n".join(f"- {p.point}" for p in points)
        return self.llm.extraire(
            [
                {"role": "system", "content": PROMPT_RESUME},
                {"role": "user", "content": delimiter("points", liste)},
            ],
            Resume,
        ).resume.strip()
