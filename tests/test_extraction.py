import pytest

from exemplia.extraction.facture import Extracteur, Facture, Ligne, date_iso, type_image
from exemplia.extraction.web import DOSSIER
from exemplia.socle.llm import FauxClientLLM

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 10


def facture(total_ht="100.00", ttc="120.00", montant="100.00"):
    return Facture(
        fournisseur="Alpha",
        numero="1",
        date="2026-03-12",
        lignes=[Ligne(designation="x", quantite=4, prix_unitaire_ht="25", montant_ht=montant)],
        total_ht=total_ht,
        montant_tva="20.00",
        total_ttc=ttc,
    )


def extraire(reponse):
    return Extracteur(FauxClientLLM([reponse])).extraire(PNG)


def test_facture_coherente():
    assert extraire(facture()).statut == "coherente"


@pytest.mark.parametrize(
    "arguments", [{"ttc": "150.00"}, {"total_ht": "110.00"}, {"montant": "90.00"}]
)
def test_ecart_signale(arguments):
    extraction = extraire(facture(**arguments))
    assert extraction.statut == "a_verifier"
    assert any(not c.ok for c in extraction.controles)


def test_arrondi_tolere():
    assert extraire(facture(ttc="120.01")).statut == "coherente"


def test_date_normalisee():
    assert date_iso("12/03/2026") == "2026-03-12"
    assert date_iso("31/02/2026") == "31/02/2026"
    assert date_iso("12 mars 2026") == "12 mars 2026"


def test_image_envoyee_au_modele():
    client = FauxClientLLM([facture()])
    Extracteur(client).extraire(PNG)
    parties = client.appels[0]["messages"][-1]["content"]
    assert parties[1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_type_reconnu_a_la_signature():
    assert type_image((DOSSIER / "facture-alpha.png").read_bytes()) == "image/png"
    with pytest.raises(ValueError):
        type_image(b"<svg></svg>")


def test_page_et_extraction(client_http, faux_llm):
    assert "Extraction de factures" in client_http.get("/extraction").text
    assert client_http.get("/extraction/image/facture-alpha").status_code == 200
    assert client_http.get("/extraction/image/..%2F..%2FREADME").status_code == 404
    faux_llm.scenario += [facture(ttc="150.00"), "safe"]
    page = client_http.post("/extraction/extraire", data={"nom": "facture-beta"}).text
    assert "a_verifier" in page and "écart" in page and "[image]" in page


def test_fichier_refuse(client_http):
    fichiers = {"fichier": ("a.png", b"pas une image", "image/png")}
    page = client_http.post("/extraction/extraire", files=fichiers).text
    assert "Image PNG ou JPEG attendue" in page
