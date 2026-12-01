"""Réponses des traitements gardées pour une page qui les a quittés.

Le serveur termine un traitement même si le navigateur change de page avant la réponse. La page
nomme sa demande par l'en-tête `X-Exemplia-Tache` ; au retour, elle réclame la réponse à
`GET /taches/{id}`. Les réponses restent en mémoire, les plus anciennes sont oubliées.
"""

from __future__ import annotations

import re
from collections import OrderedDict

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, Response

ENTETE = b"x-exemplia-tache"
IDENTIFIANT = re.compile(r"[0-9a-f-]{36}")
MAX_TACHES = 50


class Taches:
    """Middleware ASGI : copie la réponse des requêtes qui portent un identifiant de tâche."""

    def __init__(self, app, memoire: OrderedDict | None = None) -> None:
        self.app = app
        self.memoire = memoire if memoire is not None else OrderedDict()

    async def __call__(self, scope, receive, send):
        identifiant = ""
        if scope["type"] == "http" and scope["method"] == "POST":
            identifiant = dict(scope["headers"]).get(ENTETE, b"").decode("latin-1")
        if not IDENTIFIANT.fullmatch(identifiant):
            return await self.app(scope, receive, send)

        self.memoire[identifiant] = None  # en cours
        while len(self.memoire) > MAX_TACHES:
            self.memoire.popitem(last=False)
        statut, morceaux = 500, []

        async def copier(message):
            nonlocal statut
            if message["type"] == "http.response.start":
                statut = message["status"]
            elif message["type"] == "http.response.body":
                morceaux.append(message.get("body", b""))
                if not message.get("more_body"):
                    self.memoire[identifiant] = (statut, b"".join(morceaux))
            await send(message)

        try:
            await self.app(scope, receive, copier)
        finally:
            if self.memoire.get(identifiant, ...) is None:  # arrêté sans réponse
                del self.memoire[identifiant]


def routeur_taches(memoire: OrderedDict) -> APIRouter:
    routeur = APIRouter()

    @routeur.get("/taches/{identifiant}")
    def tache(identifiant: str) -> Response:
        if identifiant not in memoire:
            return Response(status_code=404)
        if memoire[identifiant] is None:
            return Response(status_code=202)
        statut, corps = memoire[identifiant]
        if statut != 200:
            return Response(status_code=410)
        return HTMLResponse(corps)

    return routeur
