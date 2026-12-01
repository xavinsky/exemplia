from collections import OrderedDict

from fastapi import FastAPI
from fastapi.testclient import TestClient

from exemplia.socle.taches import Taches, routeur_taches

ID = "12345678-1234-1234-1234-123456789012"


def _client():
    app = FastAPI()
    memoire: OrderedDict = OrderedDict()
    app.add_middleware(Taches, memoire=memoire)
    app.include_router(routeur_taches(memoire))

    @app.post("/travail")
    def travail():
        return "résultat"

    return TestClient(app), memoire


def test_reponse_rendue_apres_coup():
    client, _ = _client()
    assert client.get(f"/taches/{ID}").status_code == 404
    client.post("/travail", headers={"X-Exemplia-Tache": ID})
    assert "résultat" in client.get(f"/taches/{ID}").content.decode()


def test_tache_en_cours_puis_identifiant_invalide_ignore():
    client, memoire = _client()
    memoire[ID] = None
    assert client.get(f"/taches/{ID}").status_code == 202
    memoire.clear()
    client.post("/travail", headers={"X-Exemplia-Tache": "n'importe quoi"})
    assert not memoire
