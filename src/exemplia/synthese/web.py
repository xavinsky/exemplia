"""Interface de la synthèse de documents."""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request

from exemplia.garde.chaine import garde_document
from exemplia.socle.config import RACINE
from exemplia.socle.documents import charger_documents
from exemplia.socle.llm import ClientLLM
from exemplia.socle.web import dep_client_llm, gabarits, mesurer
from exemplia.synthese.resume import Synthetiseur

routeur = APIRouter(prefix="/synthese")
DOSSIER = RACINE / "data" / "entreprise" / "comptes-rendus"
# Une page de démonstration n'envoie pas au modèle un texte de taille quelconque.
MAX_CARACTERES = 20_000


@routeur.get("")
def page(request: Request):
    return gabarits().TemplateResponse(
        request,
        "synthese/index.html",
        {"actif": "synthese", "documents": charger_documents(DOSSIER)},
    )


@routeur.post("/resumer")
def resumer(
    request: Request,
    client_llm: Annotated[ClientLLM, Depends(dep_client_llm)],
    texte: Annotated[str, Form()] = "",
):
    contenu = texte.strip()
    synthese = mesure = erreur = None
    if not contenu:
        erreur = "Aucun texte à résumer."
    elif len(contenu) > MAX_CARACTERES:
        erreur = f"Texte trop long pour la démonstration ({MAX_CARACTERES} caractères au plus)."
    else:
        with mesurer(client_llm) as (client, mesure):
            synthese = Synthetiseur(client, garde=garde_document(client)).synthetiser(contenu)
    return gabarits().TemplateResponse(
        request,
        "synthese/resultat.html",
        {"synthese": synthese, "mesure": mesure, "erreur": erreur},
    )
