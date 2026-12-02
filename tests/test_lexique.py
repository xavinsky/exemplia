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


@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        ("Dear Léa d'Orléans, merci.", "Léa d'Orléans"),  # particule entre deux mots capitalisés
        ("Cordialement,\nFerrari Emma\nService client", "Ferrari Emma"),  # nom collé à un prénom
    ],
)
def test_nom_detecte_en_entier(texte, attendu):
    from exemplia.garde.controles import detecter_donnees_personnelles

    trouves = [texte[r.start : r.end] for r in detecter_donnees_personnelles(texte, ("PERSON",))]
    assert attendu in trouves


def test_mot_courant_en_tete_de_phrase_non_masque():
    from exemplia.garde.controles import detecter_donnees_personnelles

    assert not detecter_donnees_personnelles("Traduis cette phrase en anglais.", ("PERSON",))
