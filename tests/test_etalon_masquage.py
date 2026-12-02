"""Le détecteur de noms tient les cibles de `doc/masquage.md` sur le jeu d'étalon."""

import sys
from pathlib import Path

import pytest

DOSSIER = Path(__file__).parent.parent / "evaluation" / "masquage"
sys.path.insert(0, str(DOSSIER))

import generer  # noqa: E402
import mesurer  # noqa: E402

CIBLES = {"rappel_base": 0.99, "rappel_libre": 0.95, "precision": 0.90}


@pytest.fixture(scope="module", params=["etalon", "validation"])
def mesures(request):
    generer.prompts_du_projet()
    base, exemples = mesurer.charger(
        mesurer.ETALON if request.param == "etalon" else mesurer.VALIDATION
    )
    methode = mesurer._union(mesurer.methode_actuelle, mesurer.methode_base)
    return mesurer.mesurer(methode, base, exemples)


@pytest.mark.parametrize("indicateur", CIBLES)
def test_cible_tenue(mesures, indicateur):
    assert mesures[indicateur] >= CIBLES[indicateur], mesures


def test_etalon_a_jour():
    """`etalon.jsonl` est bien celui que produit `generer.py`."""
    import json

    lignes = (DOSSIER / "etalon.jsonl").read_text(encoding="utf-8").splitlines()
    jeu = generer.generer()
    attendu = [json.dumps({"base_clients": jeu["base_clients"]}, ensure_ascii=False)]
    attendu += [json.dumps(e, ensure_ascii=False) for e in jeu["exemples"]]
    assert lignes == attendu
    lignes = (DOSSIER / "validation.jsonl").read_text(encoding="utf-8").splitlines()
    jeu = generer.generer_validation()
    attendu = [json.dumps({"base_clients": jeu["base_clients"]}, ensure_ascii=False)]
    attendu += [json.dumps(e, ensure_ascii=False) for e in jeu["exemples"]]
    assert lignes == attendu
