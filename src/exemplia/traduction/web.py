"""Interface de la traduction avec glossaire."""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request

from exemplia.socle.documents import charger_documents, document
from exemplia.socle.llm import ClientLLM
from exemplia.socle.web import dep_client_llm, gabarits, mesurer
from exemplia.traduction.traducteur import DOSSIER, Traducteur, lire_glossaire

routeur = APIRouter(prefix="/traduction")
# La traduction tient en un appel : texte et réponse dans le contexte du modèle.
MAX_CARACTERES = 3000


@routeur.get("")
def page(request: Request):
    return gabarits().TemplateResponse(
        request,
        "traduction/index.html",
        {
            "actif": "traduction",
            "documents": charger_documents(DOSSIER),
            "glossaire": lire_glossaire(),
        },
    )


@routeur.post("/traduire")
def traduire(
    request: Request,
    client_llm: Annotated[ClientLLM, Depends(dep_client_llm)],
    nom: Annotated[str, Form()] = "",
    texte: Annotated[str, Form()] = "",
):
    connus = {d.nom for d in charger_documents(DOSSIER)}
    source = texte.strip() or (document(nom, DOSSIER).contenu if nom in connus else "")
    resultat = mesure = erreur = None
    if not source:
        erreur = "Aucun texte à traduire."
    elif len(source) > MAX_CARACTERES:
        erreur = f"Texte trop long pour la démonstration ({MAX_CARACTERES} caractères au plus)."
    else:
        with mesurer(client_llm) as (client, mesure):
            resultat = Traducteur(client).traduire(source)
    return gabarits().TemplateResponse(
        request,
        "traduction/resultat.html",
        {"resultat": resultat, "source": source, "mesure": mesure, "erreur": erreur},
    )
