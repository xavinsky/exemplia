import pytest

from exemplia.garde.lexique import lexique

pytestmark = pytest.mark.skipif(not lexique().disponible, reason="dictionnaire Hunspell absent")


@pytest.mark.parametrize(
    ("mot", "nature"),
    [
        ("Traduis", "commun"),  # forme conjuguée de « traduire »
        ("Réponds", "commun"),
        ("Livraisons", "commun"),  # pluriel
        ("Remboursez", "commun"),
        ("Laure", "nom"),  # prénom
        ("Dupont", "nom"),  # nom de famille
        ("DUPONT", "nom"),
        ("Marseille", "connu"),  # nom de lieu
        ("Okafor", "inconnu"),
    ],
)
def test_nature_d_un_mot(mot, nature):
    assert lexique().classer(mot) == nature


def test_mot_courant_qui_est_aussi_un_nom_reste_un_nom():
    assert lexique().classer("Martin") == "nom"
