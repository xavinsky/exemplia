"""Interface de l'extraction de factures."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, Response

from exemplia.extraction.facture import Extracteur, type_image
from exemplia.garde.chaine import garde_document
from exemplia.socle.config import RACINE
from exemplia.socle.llm import ClientLLM
from exemplia.socle.web import dep_client_llm, gabarits, mesurer

routeur = APIRouter(prefix="/extraction")
DOSSIER = RACINE / "data" / "entreprise" / "factures"
TAILLE_MAX = 2_000_000

# Ce que chaque facture d'exemple donne à voir.
RESUMES = {
    "facture-alpha": "Montants cohérents.",
    "facture-beta": "Total TTC imprimé faux.",
    "facture-gamma": "Total HT différent de la somme des lignes.",
}


def exemples() -> dict:
    return {f.stem: f for f in sorted(DOSSIER.glob("*.png"))}


@routeur.get("")
def page(request: Request):
    return gabarits().TemplateResponse(
        request,
        "extraction/index.html",
        {"actif": "extraction", "factures": list(exemples()), "resumes": RESUMES},
    )


@routeur.get("/image/{nom}")
def image(nom: str):
    chemin = exemples().get(nom)
    return FileResponse(chemin) if chemin else Response(status_code=404)


@routeur.post("/extraire")
def extraire(
    request: Request,
    client_llm: Annotated[ClientLLM, Depends(dep_client_llm)],
    nom: Annotated[str, Form()] = "",
    fichier: Annotated[UploadFile | None, File()] = None,
):
    contenu = fichier.file.read(TAILLE_MAX + 1) if fichier and fichier.filename else b""
    if not contenu and nom in exemples():
        contenu = exemples()[nom].read_bytes()
    extraction = mesure = erreur = None
    try:
        if not contenu:
            raise ValueError("Aucune image à lire.")
        if len(contenu) > TAILLE_MAX:
            raise ValueError("Image trop lourde (2 Mo au plus).")
        type_image(contenu)  # refuse ce qui n'est ni PNG ni JPEG avant d'appeler le modèle
        with mesurer(client_llm) as (client, mesure):
            extraction = Extracteur(client, garde=garde_document(client)).extraire(contenu)
    except ValueError as probleme:
        erreur = str(probleme)
    return gabarits().TemplateResponse(
        request,
        "extraction/resultat.html",
        {"extraction": extraction, "mesure": mesure, "erreur": erreur},
    )
