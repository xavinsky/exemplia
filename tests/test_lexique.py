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


@pytest.mark.parametrize(
    ("texte", "attendu"),
    [
        ("Avis de Roux : produit conforme.", "Roux"),  # nom de famille qui est un mot courant
        ("Retour de Poirier : article non conforme.", "Poirier"),
        ("Selon Marchand, le colis est arrivé.", "Marchand"),
        ("Merci à BLANC Sarah pour son retour.", "BLANC Sarah"),  # nom en majuscules
        ("Pour Saint-Cyr Lukas : colis à retirer.", "Saint-Cyr Lukas"),  # nom à trait d'union
    ],
)
def test_nom_de_famille_qui_est_un_mot_courant(texte, attendu):
    from exemplia.garde.controles import detecter_donnees_personnelles

    trouves = [texte[r.start : r.end] for r in detecter_donnees_personnelles(texte, ("PERSON",))]
    assert attendu in trouves


def test_orthographe_britannique_est_un_mot():
    assert lexique().est_mot("authorisation") and lexique().est_mot("organisation")
    assert not lexique().est_mot("mbeki")


def test_mots_acceptes_ne_sont_pas_masques():
    from exemplia.garde.controles import detecter_donnees_personnelles

    texte = "Madame, Monsieur, merci. Le Plafond est fixé."
    assert not any(
        texte[r.start : r.end] in ("Madame", "Monsieur")
        for r in detecter_donnees_personnelles(texte, ("PERSON",))
    )


def test_mot_accepte_n_ecarte_pas_un_nom_qui_l_accompagne():
    from exemplia.garde.controles import detecter_donnees_personnelles

    texte = "Merci de transmettre à Madame Dupont le dossier."
    trouves = [texte[r.start : r.end] for r in detecter_donnees_personnelles(texte, ("PERSON",))]
    assert any("Dupont" in t for t in trouves)


def test_anglais_non_traite_comme_du_francais():
    from exemplia.garde.controles import detecter_donnees_personnelles

    texte = "Thank you, and will get back to you soon."
    assert not detecter_donnees_personnelles(texte, ("PERSON",))
