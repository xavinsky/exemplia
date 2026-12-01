from exemplia.socle.documents import document
from exemplia.socle.llm import FauxClientLLM
from exemplia.traduction.traducteur import (
    DOSSIER,
    Traducteur,
    Traduction,
    ecarts,
    lire_glossaire,
    termes_du_texte,
)

SOURCE = "Les colis de plus de 1 500 euros paient des frais de port de 4,90 euros."
GLOSSAIRE = {
    "colis": "parcel",
    "frais de port": "shipping costs",
    "avoir commercial": "credit note",
}
BONNE = "Parcels over 1,500 euros incur shipping costs of 4.90 euros."


def test_seuls_les_termes_presents():
    assert set(termes_du_texte(SOURCE, GLOSSAIRE)) == {"colis", "frais de port"}
    assert "avoir commercial" in termes_du_texte(
        "des avoirs commerciaux et un avoir\ncommercial", GLOSSAIRE
    )


def test_controle_des_termes_et_des_nombres():
    termes = termes_du_texte(SOURCE, GLOSSAIRE)
    assert ecarts(SOURCE, BONNE, termes) == []
    constats = ecarts(SOURCE, "Packages over 1500 euros pay shipping costs of 5 euros.", termes)
    assert any("parcel" in c for c in constats)
    assert "nombre 4.90 absent de la traduction" in constats
    assert "nombre 5 ajouté par la traduction" in constats


def test_sans_ecart_un_seul_appel():
    client = FauxClientLLM([Traduction(traduction=BONNE)])
    resultat = Traducteur(client, GLOSSAIRE).traduire(SOURCE)
    assert len(client.appels) == 1 and not resultat.corrige and not resultat.ecarts
    assert "colis → parcel" in client.appels[0]["messages"][0]["content"]


def test_correction_apres_ecart():
    client = FauxClientLLM([Traduction(traduction="Packages."), Traduction(traduction=BONNE)])
    resultat = Traducteur(client, GLOSSAIRE).traduire(SOURCE)
    assert resultat.corrige and resultat.ecarts == []
    assert "Corrige" in client.appels[1]["messages"][-1]["content"]


def test_ecarts_restants_signales():
    client = FauxClientLLM([Traduction(traduction="x"), Traduction(traduction="y")])
    assert Traducteur(client, GLOSSAIRE).traduire(SOURCE).ecarts


def test_glossaire_et_page(client_http, faux_llm):
    assert lire_glossaire()["colis"] == "parcel"
    assert "Traduction avec glossaire" in client_http.get("/traduction").text
    faux_llm.scenario += [
        "safe",
        Traduction(traduction="<i>x</i>"),
        Traduction(traduction="<i>y</i>"),
    ]
    page = client_http.post(
        "/traduction/traduire", data={"texte": document("fiche-retours", DOSSIER).contenu}
    ).text
    assert "Écarts restants" in page and "<i>y</i>" not in page
