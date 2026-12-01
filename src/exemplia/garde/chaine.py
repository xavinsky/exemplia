"""Chaîne de garde : applique les contrôles dans l'ordre et s'arrête au premier blocage."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import mlflow
from mlflow.entities import SpanType

from exemplia.garde.controles import (
    ENTITES_SENSIBLES,
    Controle,
    ControleDonneesPersonnelles,
    ControleFuitePrompt,
    ControleInjection,
    ControleLongueur,
    ControleModeration,
    Decision,
    JugeLLM,
    Verdict,
    classifieur_transformers,
)
from exemplia.socle.config import parametres
from exemplia.socle.llm import ClientLLM

MESSAGE_BLOCAGE_ENTREE = (
    "Je ne peux pas traiter cette demande. Vous pouvez la reformuler ou demander à parler à un "
    "conseiller."
)
MESSAGE_DOCUMENT_BLOQUE = "La garde a arrêté ce document : il n'est pas traité."
MESSAGE_RESULTAT_RETENU = "La garde retient le résultat : à reprendre à la main."
MESSAGE_BLOCAGE_SORTIE = (
    "Je préfère ne pas répondre de façon incertaine. Un conseiller peut prendre le relais."
)


@dataclass
class ResultatGarde:
    decision: Decision
    texte: str
    verdicts: list[Verdict] = field(default_factory=list)

    @property
    def bloque(self) -> bool:
        return self.decision == Decision.BLOQUER

    @property
    def signalements(self) -> list[Verdict]:
        """Contrôles qui se sont déclenchés sans bloquer."""
        return [v for v in self.verdicts if v.details.get("signale")]

    @property
    def raison(self) -> str:
        return next((v.raison for v in self.verdicts if v.decision == Decision.BLOQUER), "")


class Garde:
    def __init__(
        self,
        entree: list[Controle] | None = None,
        sortie: list[Controle] | None = None,
    ) -> None:
        self.entree = entree or []
        self.sortie = sortie or []

    def verifier_entree(self, texte: str, contexte: dict[str, Any] | None = None) -> ResultatGarde:
        return self._appliquer("entree", self.entree, texte, contexte or {})

    def verifier_sortie(self, texte: str, contexte: dict[str, Any] | None = None) -> ResultatGarde:
        return self._appliquer("sortie", self.sortie, texte, contexte or {})

    def _appliquer(self, sens, controles, texte, contexte) -> ResultatGarde:
        verdicts: list[Verdict] = []
        decision = Decision.AUTORISER
        for controle in controles:
            with mlflow.start_span(
                name=f"garde.{sens}.{controle.nom}", span_type=SpanType.GUARDRAIL
            ) as span:
                span.set_inputs({"texte": texte})
                verdict = controle.verifier(texte, contexte)
                span.set_outputs(
                    {
                        "decision": verdict.decision.value,
                        "raison": verdict.raison,
                        **verdict.details,
                    }
                )
            verdicts.append(verdict)
            if verdict.decision == Decision.BLOQUER:
                return ResultatGarde(Decision.BLOQUER, texte, verdicts)
            if verdict.decision == Decision.MODIFIER and verdict.texte is not None:
                texte = verdict.texte
                decision = Decision.MODIFIER
        return ResultatGarde(decision, texte, verdicts)


def garde_standard(
    client: ClientLLM | None = None,
    perimetre: str = "",
    moderation: bool = True,
    juge: bool = True,
    masquer_donnees_personnelles: bool = True,
) -> Garde:
    """Configuration de référence utilisée par les exemples.

    Sans client, seuls les contrôles sans modèle sont actifs (utile en test ou sans GPU).
    """
    entree: list[Controle] = [ControleLongueur(), _controle_injection()]
    if masquer_donnees_personnelles:
        entree.append(ControleDonneesPersonnelles())
    sortie = _controles_sortie()
    if client is not None and moderation:
        entree.append(ControleModeration(client))
    if client is not None and juge:
        sortie.append(JugeLLM(client, perimetre=perimetre))
    return Garde(entree, sortie)


def garde_document(client: ClientLLM | None = None, max_caracteres: int = 20_000) -> Garde:
    """Profil « document » : un texte que l'on étudie, et non un message qui s'adresse à l'IA.

    Pas de masquage, qui abîmerait un résumé, une traduction ou une clause. Une formulation
    d'injection est signalée sans bloquer : un contrat ou un compte rendu peut en citer une. La
    modération (avec un client) bloque. En sortie, mêmes règles que pour un message, sans juge.
    """
    entree: list[Controle] = [
        ControleLongueur(max_caracteres),
        _controle_injection(bloquer=False),
    ]
    if client is not None:
        entree.append(ControleModeration(client))
    return Garde(entree, _controles_sortie())


def alertes_injection(resultat: ResultatGarde, objet: str) -> list[str]:
    """Phrase à montrer au relecteur quand une injection est signalée dans un document."""
    return [
        f"{objet} contient des formulations qui ressemblent à des instructions adressées à une IA "
        f"(« {v.details.get('motif', v.raison)} ») : relire le résultat."
        for v in resultat.signalements
    ]


def _controle_injection(bloquer: bool = True) -> ControleInjection:
    p = parametres()
    classifieur = (
        classifieur_transformers(p.classifieur_injection, revision=p.classifieur_injection_revision)
        if p.classifieur_injection
        else None
    )
    return ControleInjection(
        classifieur=classifieur,
        seuil=p.classifieur_injection_seuil,
        bloquer_classifieur=bloquer and p.classifieur_injection_bloque,
        bloquer_motifs=bloquer,
    )


def _controles_sortie() -> list[Controle]:
    return [
        ControleFuitePrompt(),
        ControleDonneesPersonnelles(entites=ENTITES_SENSIBLES, bloquer=True),
    ]
