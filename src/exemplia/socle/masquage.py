"""Masquage des données personnelles dans les traces, et coffre temporaire pour déboguer.

Chaque span passe par `processeur` avant d'être enregistré : noms, emails, téléphones, IBAN et
numéros de carte deviennent des jetons (`<EMAIL_1>`), stables à l'intérieur d'une trace. Les
identifiants métier (client, commande, produit) restent lisibles. Les valeurs retirées vont dans une
table à part, avec une date d'expiration, que le rôle de lecture ne voit pas ; `socle/demasquer.py`
les replace à la demande tant qu'elles n'ont pas expiré.
"""

from __future__ import annotations

import json
import logging
import re
import sys
import threading
import time
from collections import OrderedDict
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from types import SimpleNamespace

from mlflow.entities.span_status import SpanStatus
from opentelemetry.sdk.trace import Event
from sqlalchemy import Column, DateTime, Engine, MetaData, String, Table, Text, delete, select

from exemplia.garde.adresses import detecter_adresses
from exemplia.garde.controles import ENTITES_PAR_DEFAUT, detecter_donnees_personnelles
from exemplia.socle import base_donnees
from exemplia.socle.config import parametres

journal = logging.getLogger(__name__)

MAX_TRACES = 200
DUREE_DICTIONNAIRE = 300  # secondes entre deux lectures de la table des clients
RETIRE = "<contenu retiré : masquage impossible>"
FICHIER = "<fichier non conservé dans la trace>"
BINAIRE = re.compile(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+")
# Les consignes, schémas et gabarits que l'application écrit elle-même ne contiennent pas de donnée
# personnelle : ils sont retirés du texte avant la détection des noms, que le modèle de langue
# confondrait sinon avec des noms propres (« Traduis », « Verdicts »). Seules les données qui s'y
# ajoutent sont analysées.
TEXTE_STATIQUE = re.compile(r"(PROMPT|CONSIGNE)", re.IGNORECASE)
PLACEHOLDER = re.compile(r"\{[^{}]*\}")
LONGUEUR_FRAGMENT = 20

metadata = MetaData()
# Hors du schéma de l'entreprise : ni dans ses données, ni dans les droits du rôle `lecteur`.
coffre = Table(
    "coffre_traces",
    metadata,
    Column("trace_id", String(64), primary_key=True),
    Column("jeton", String(40), primary_key=True),
    Column("valeur", Text, nullable=False),
    Column("expire_a", DateTime(timezone=True), nullable=False, index=True),
)


class Jetons:
    """Jetons d'une trace : une même valeur garde le même jeton d'une étape à l'autre."""

    def __init__(self, connus: re.Pattern | None = None) -> None:
        self.par_valeur: dict[tuple[str, str], str] = {}
        self.nouveaux: list[tuple[str, str]] = []
        self.connus = connus

    def pour(self, type_: str, valeur: str) -> str:
        cle = (type_, valeur)
        if cle not in self.par_valeur:
            rang = sum(1 for t, _ in self.par_valeur if t == type_) + 1
            self.par_valeur[cle] = f"<{type_}_{rang}>"
            self.nouveaux.append((self.par_valeur[cle], valeur))
        return self.par_valeur[cle]


def gabarits_statiques() -> list[str]:
    """Textes écrits par l'application : constantes `PROMPT*` et `CONSIGNE*` de ses modules."""
    trouves = []
    for nom, module in list(sys.modules.items()):
        if module is None or not nom.startswith("exemplia."):
            continue
        for cle, valeur in vars(module).items():
            if isinstance(valeur, str) and TEXTE_STATIQUE.search(cle) and cle.isupper():
                trouves.append(valeur)
            elif isinstance(valeur, (tuple, list)) and TEXTE_STATIQUE.search(cle):
                trouves.extend(v for v in valeur if isinstance(v, str))
    return trouves


@lru_cache(maxsize=8)
def _fragments_statiques(nombre_modules: int) -> tuple[str, ...]:
    """Morceaux fixes des gabarits (ce qui précède, sépare et suit leurs champs `{...}`)."""
    morceaux = {
        m.strip()
        for gabarit in gabarits_statiques()
        for m in PLACEHOLDER.split(gabarit)
        if len(m.strip()) >= LONGUEUR_FRAGMENT
    }
    return tuple(sorted(morceaux, key=len, reverse=True))


def _sans_texte_statique(texte: str) -> str:
    """Le texte où les fragments fixes des gabarits sont remplacés par des espaces (positions
    conservées)."""
    nombre = sum(1 for nom in sys.modules if nom.startswith("exemplia."))
    for fragment in _fragments_statiques(nombre):
        if fragment in texte:
            texte = texte.replace(fragment, " " * len(fragment))
    return texte


def _est_un_nom(valeur: str) -> bool:
    """Écarte ce qui n'a pas la forme d'un nom : un nom ne contient ni chiffre ni séparateur
    technique (`EMAIL_ADDRESS`, `CMD-0021`, `a/b`)."""
    return bool(valeur.strip()) and not any(c.isdigit() or c in "#_/:@" for c in valeur)


@lru_cache(maxsize=2048)
def _reperer(texte: str) -> tuple[tuple[int, int, str], ...]:
    """Passages à masquer, sans recouvrement. Les mêmes textes reviennent d'un span à l'autre."""
    types = {
        "EMAIL_ADDRESS": "EMAIL",
        "PHONE_NUMBER": "TELEPHONE",
        "PERSON": "PERSONNE",
        "IBAN_CODE": "IBAN",
        "CREDIT_CARD": "CARTE",
    }
    # Dans une chaîne issue d'un `repr`, « \\n » colle les mots et fait manquer des noms : remplacé par
    # deux espaces, les positions ne bougent pas.
    lisible = _sans_texte_statique(texte).replace("\\n", "  ").replace("\\t", "  ")
    adresses = [
        SimpleNamespace(start=debut, end=fin, entity_type="ADRESSE")
        for debut, fin in detecter_adresses(lisible)
    ]
    trouves = sorted(
        [*detecter_donnees_personnelles(lisible, ENTITES_PAR_DEFAUT), *adresses],
        key=lambda r: (r.start, -r.end),
    )
    retenus, fin = [], 0
    for r in trouves:
        # Un identifiant technique (`EMAIL_ADDRESS`) n'est pas un nom.
        if r.start >= fin and (r.entity_type != "PERSON" or _est_un_nom(lisible[r.start : r.end])):
            retenus.append((r.start, r.end, types.get(r.entity_type, r.entity_type)))
            fin = r.end
    return tuple(retenus)


def motif_noms(noms) -> re.Pattern | None:
    """Motif des noms de la base : un nom complet, sans chiffre ni séparateur technique."""
    valides = sorted({n.strip() for n in noms if n and _est_un_nom(n)}, key=len, reverse=True)
    if not valides:
        return None
    return re.compile(
        r"(?<!\w)(?:" + "|".join(re.escape(n) for n in valides) + r")(?!\w)", re.IGNORECASE
    )


def _passages(texte: str, connus: re.Pattern | None) -> list[tuple[int, int, str]]:
    """Passages à masquer : les noms de la base d'abord (correspondance exacte, sans modèle), puis ce
    que le détecteur repère ailleurs."""
    base = [(m.start(), m.end(), "PERSONNE") for m in connus.finditer(texte)] if connus else []
    reste = [p for p in _reperer(texte) if not any(p[0] < f and d < p[1] for d, f, _ in base)]
    return sorted(base + reste)


def _noms_deja_vus(texte: str, jetons: Jetons) -> str:
    """Un nom repéré une fois dans la trace est masqué partout, nom de famille seul compris : le
    détecteur le manque selon la phrase."""
    noms = [valeur for type_, valeur in jetons.par_valeur if type_ == "PERSONNE"]
    parties = {
        m for nom in noms if " " in nom for m in nom.split() if len(m) > 2 and m[0].isupper()
    }
    parties -= {"Madame", "Monsieur", "Mme"}
    for nom in sorted({*noms, *parties}, key=len, reverse=True):
        motif = rf"(?<![\w<]){re.escape(nom)}(?![\w>])"
        if re.search(motif, texte):
            jeton = jetons.pour("PERSONNE", nom)
            texte = re.sub(motif, jeton, texte)
    return texte


def masquer(objet, jetons: Jetons):
    """Copie de l'objet dont toutes les chaînes sont masquées ; les clés restent."""
    if isinstance(objet, (bytes, bytearray)):
        return FICHIER
    if isinstance(objet, str):
        # Octets passés par `repr` : l'image d'une facture, par exemple.
        if objet.startswith(("b'", 'b"')) and "\\x" in objet:
            return FICHIER
        texte = BINAIRE.sub(FICHIER, objet)
        for debut, fin, type_ in reversed(_passages(texte, jetons.connus)):
            texte = texte[:debut] + jetons.pour(type_, texte[debut:fin]) + texte[fin:]
        return _noms_deja_vus(texte, jetons)
    if isinstance(objet, dict):
        return {cle: masquer(valeur, jetons) for cle, valeur in objet.items()}
    if isinstance(objet, (list, tuple)):
        # Les vecteurs d'embeddings ne contiennent que des nombres.
        if objet and isinstance(objet[0], (int, float)):
            return objet
        return [masquer(valeur, jetons) for valeur in objet]
    if objet is None or isinstance(objet, (bool, int, float)):
        return objet
    # Objet quelconque : sa forme enregistrée, puis masquée.
    return masquer(json.loads(json.dumps(objet, default=str)), jetons)


class Masqueur:
    def __init__(self, moteur: Engine | None = None) -> None:
        self._moteur = moteur
        self._pret = False
        self._traces: OrderedDict[str, Jetons] = OrderedDict()
        self._verrou = threading.RLock()
        self._connus: re.Pattern | None = None
        self._connus_a = float("-inf")

    def noms_connus(self) -> re.Pattern | None:
        """Motif des noms de la table des clients, relu toutes les cinq minutes."""
        maintenant = time.monotonic()
        if maintenant - self._connus_a >= DUREE_DICTIONNAIRE:
            self._connus_a = maintenant
            try:
                with self._ouvrir().connect() as cx:
                    lignes = cx.execute(select(base_donnees.clients.c.nom)).scalars().all()
                self._connus = motif_noms(lignes)
            except Exception as erreur:  # noqa: BLE001 - sans base, la détection seule reste active
                journal.warning("Noms de la base indisponibles : %s", type(erreur).__name__)
        return self._connus

    def jetons(self, trace_id: str) -> Jetons:
        with self._verrou:
            if trace_id not in self._traces:
                self._traces[trace_id] = Jetons(self.noms_connus())
            jetons = self._traces[trace_id]
            self._traces.move_to_end(trace_id)
            while len(self._traces) > MAX_TRACES:
                self._traces.popitem(last=False)
            return jetons

    def processeur(self, span) -> None:
        """Masque un span avant son enregistrement. En cas d'échec, le contenu est retiré : MLflow
        enregistrerait sinon le texte en clair."""
        try:
            self._masquer_span(span)
        except Exception:  # noqa: BLE001
            journal.exception("Masquage impossible : contenu du span retiré")
            span.set_inputs(RETIRE)
            span.set_outputs(RETIRE)
            for cle in list(span.attributes):
                if not cle.startswith("mlflow."):
                    span.set_attribute(cle, RETIRE)
            span._span._events.clear() if hasattr(span._span._events, "clear") else None

    def _masquer_span(self, span) -> None:
        with self._verrou:
            jetons = self.jetons(span.trace_id)
            if span.inputs is not None:
                span.set_inputs(masquer(span.inputs, jetons))
            if span.outputs is not None:
                span.set_outputs(masquer(span.outputs, jetons))
            for cle, valeur in list(span.attributes.items()):
                if not cle.startswith("mlflow."):
                    span.set_attribute(cle, masquer(valeur, jetons))
            if span.status.description:
                span.set_status(
                    SpanStatus(span.status.status_code, masquer(span.status.description, jetons))
                )
            # MLflow n'offre pas d'écriture des événements (message et pile d'une exception) : on
            # remplace ceux du span OpenTelemetry sous-jacent, encore ouvert à ce stade.
            evenements = span._span._events
            for i, e in enumerate(list(evenements)):
                evenements._dq[i] = Event(e.name, masquer(dict(e.attributes), jetons), e.timestamp)
            self.ranger(span.trace_id, jetons)

    def ranger(self, trace_id: str, jetons: Jetons) -> None:
        """Ajoute au coffre les valeurs nouvelles, et en retire les valeurs expirées."""
        nouveaux, jetons.nouveaux = jetons.nouveaux, []
        heures = parametres().debug_valeurs_heures
        try:
            moteur = self._ouvrir()
            expire_a = datetime.now(UTC) + timedelta(hours=heures)
            with moteur.begin() as cx:
                cx.execute(delete(coffre).where(coffre.c.expire_a <= datetime.now(UTC)))
                if heures > 0 and nouveaux:
                    cx.execute(
                        coffre.insert(),
                        [
                            {"trace_id": trace_id, "jeton": j, "valeur": v, "expire_a": expire_a}
                            for j, v in nouveaux
                        ],
                    )
        except Exception as erreur:  # noqa: BLE001 - la trace reste masquée sans coffre
            journal.warning("Coffre de débogage indisponible : %s", type(erreur).__name__)

    def purger(self) -> None:
        self.ranger("", Jetons())

    def valeurs(self, trace_id: str) -> dict[str, str]:
        """Valeurs non expirées d'une trace, par jeton."""
        with self._ouvrir().connect() as cx:
            lignes = cx.execute(
                select(coffre.c.jeton, coffre.c.valeur).where(
                    coffre.c.trace_id == trace_id, coffre.c.expire_a > datetime.now(UTC)
                )
            )
            return dict(lignes.all())

    def _ouvrir(self) -> Engine:
        if self._moteur is None:
            self._moteur = base_donnees.moteur()
        if not self._pret:
            metadata.create_all(self._moteur)
            self._pret = True
        return self._moteur


masqueur = Masqueur()
