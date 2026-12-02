"""Le détecteur de noms ne laisse passer aucun nom des jeux d'étalon et de validation (doc/masquage.md)."""

import json
import sys
from pathlib import Path

import pytest

DOSSIER = Path(__file__).parent.parent / "evaluation" / "masquage"
sys.path.insert(0, str(DOSSIER))

import generer  # noqa: E402
import mesurer  # noqa: E402

from exemplia.garde.lexique import lexique  # noqa: E402

pytestmark = pytest.mark.skipif(not lexique().disponible, reason="dictionnaire Hunspell absent")

JEUX = list(generer.tous())
STRICTS = [j for j in JEUX if j != "validation5"]  # validation5 : noms saisis en minuscules
PRECISION_MIN = 0.60  # les faux positifs sont tolérés, pas au point de rendre une trace illisible


@pytest.fixture(scope="module")
def mesures():
    generer.prompts_du_projet()
    methode = mesurer._union(mesurer.methode_actuelle, mesurer.methode_base)
    resultats = {}
    for nom in JEUX:
        base, exemples = mesurer.charger(mesurer.jeu(nom))
        resultats[nom] = mesurer.mesurer(methode, base, exemples)
    return resultats


@pytest.mark.parametrize("nom", STRICTS)
def test_aucun_nom_ne_passe(mesures, nom):
    assert mesures[nom]["noms_manques"] == 0, mesures[nom]


def test_noms_en_minuscules_en_partie_masques(mesures):
    """Limite connue : un nom de famille isolé qui est aussi un mot courant (« marchand »), en minuscules, ne se détecte pas (doc/masquage.md)."""
    assert mesures["validation5"]["rappel_libre"] >= 0.95, mesures["validation5"]


@pytest.mark.parametrize("nom", JEUX)
def test_precision_acceptable(mesures, nom):
    assert mesures[nom]["precision"] >= PRECISION_MIN, mesures[nom]


@pytest.mark.parametrize("nom", JEUX)
def test_jeu_a_jour(nom):
    """Chaque fichier `.jsonl` est bien celui que produit `generer.py`."""
    jeu = generer.tous()[nom]()
    attendu = [json.dumps({"base_clients": jeu["base_clients"]}, ensure_ascii=False)]
    attendu += [json.dumps(e, ensure_ascii=False) for e in jeu["exemples"]]
    lignes = (DOSSIER / f"{nom}.jsonl").read_text(encoding="utf-8").splitlines()
    assert lignes == attendu
