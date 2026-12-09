import sys
from pathlib import Path

import pytest

from exemplia.garde.adresses import detecter_adresses
from exemplia.garde.lexique import lexique
from exemplia.socle import masquage

sys.path.insert(0, str(Path(__file__).parent.parent / "evaluation" / "masquage"))
import adresses as jeux  # noqa: E402

# Sans dictionnaire, toute ville qui suit un code postal est acceptée : les rejets ne se testent pas.
avec_dictionnaire = pytest.mark.skipif(
    not lexique().disponible, reason="dictionnaire Hunspell absent"
)


@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        ("Livrer au 12 rue Victor Hugo, 69003 Lyon.", ["12 rue Victor Hugo", "69003 Lyon"]),
        (
            "3 bis avenue de la République 75011 PARIS CEDEX 08",
            ["3 bis avenue de la République", "75011 PARIS CEDEX 08"],
        ),
        ("j'habite 5 impasse des lilas 33000 bordeaux", ["5 impasse des lilas", "33000 bordeaux"]),
        ("rendez-vous rue de la Paix", ["rue de la Paix"]),
    ],
)
def test_adresse_detectee(texte, attendu):
    assert [texte[d:f] for d, f in detecter_adresses(texte)] == attendu


@avec_dictionnaire
@pytest.mark.parametrize(
    "texte",
    [
        "La place de la commande est vide.",
        "Montant de 12345 EUR payé.",
        "Commande de 20000 requêtes.",
        "Le cours Python commence demain.",  # « cours » sans numéro ni code postal
        "Ticket 40213 ouvert hier.",
        "Facture n° 2026-118 du 14/06.",
    ],
)
def test_pas_une_adresse(texte):
    assert detecter_adresses(texte) == []


def test_adresse_masquee_dans_la_trace():
    texte = masquage.masquer("Livrer au 12 rue Victor Hugo, 69003 Lyon.", masquage.Jetons())
    assert "Victor Hugo" not in texte and "69003" not in texte and "<ADRESSE_" in texte


@avec_dictionnaire
@pytest.mark.parametrize("nom", list(jeux.JEUX))
def test_jeu_d_adresses(nom):
    resultat = jeux.mesurer(jeux.generer(nom), afficher=False)
    assert resultat["manquees"] == 0 and resultat["a_tort"] == 0, resultat
