from datetime import UTC, datetime

import mlflow
import pytest
from sqlalchemy import create_engine, select, update

from exemplia.socle import masquage
from exemplia.socle.config import parametres
from exemplia.socle.demasquer import reconstituer

NOM, EMAIL, TEL = "Marie Dupont", "marie.dupont@exemple.test", "06 12 34 56 78"
TEXTE = f"Bonjour, je suis {NOM} ({EMAIL}, {TEL}), pour la commande CMD-0021 du client C03."


@pytest.fixture
def coffre(mlflow_isole, tmp_path):
    masqueur = masquage.Masqueur(create_engine(f"sqlite:///{tmp_path}/coffre.db"))
    mlflow.create_experiment("m", artifact_location=(mlflow_isole / "a").as_uri())
    mlflow.set_experiment("m")
    mlflow.tracing.enable()
    mlflow.tracing.configure(span_processors=[masqueur.processeur])
    yield masqueur
    mlflow.tracing.reset()


def _trace():
    mlflow.flush_trace_async_logging()
    return mlflow.get_trace(mlflow.get_last_active_trace_id())


def _echange():
    with pytest.raises(ValueError), mlflow.start_span("exemple") as span:
        span.set_inputs({"texte": TEXTE})
        span.set_attribute("note", f"rappeler {NOM}")
        with mlflow.start_span("modele") as enfant:
            enfant.set_inputs([{"role": "user", "content": TEXTE}])
            enfant.set_outputs(f"Merci {NOM}, nous écrivons à {EMAIL}.")
        raise ValueError(f"échec pour {EMAIL}")
    return _trace()


def test_aucune_valeur_sensible_dans_la_trace(coffre):
    contenu = _echange().to_json()
    for valeur in (NOM, EMAIL, TEL, "marie.dupont"):
        assert valeur not in contenu
    assert "CMD-0021" in contenu and "C03" in contenu and "EMAIL_1" in contenu


def test_reconstitution_puis_expiration(coffre):
    trace = _echange()
    valeurs = coffre.valeurs(trace.info.trace_id)
    assert {NOM, EMAIL} <= set(valeurs.values())
    texte = reconstituer(trace, valeurs)
    assert EMAIL in texte and NOM in texte
    with coffre._ouvrir().begin() as cx:
        cx.execute(update(masquage.coffre).values(expire_a=datetime(2000, 1, 1, tzinfo=UTC)))
    assert coffre.valeurs(trace.info.trace_id) == {}
    coffre.purger()
    with coffre._ouvrir().connect() as cx:
        assert cx.execute(select(masquage.coffre)).first() is None


def test_duree_nulle_ne_garde_rien(coffre, monkeypatch):
    monkeypatch.setattr(parametres(), "debug_valeurs_heures", 0)
    trace = _echange()
    assert coffre.valeurs(trace.info.trace_id) == {} and EMAIL not in trace.to_json()


def test_masquage_en_echec_retire_le_contenu(coffre, monkeypatch):
    def panne(texte):
        raise RuntimeError("détecteur indisponible")

    monkeypatch.setattr(masquage, "_reperer", panne)
    with mlflow.start_span("exemple") as span:
        span.set_inputs({"texte": TEXTE})
    contenu = _trace().to_json()
    assert EMAIL not in contenu and "masquage impossible" in contenu


def test_image_non_conservee(coffre):
    image = "data:image/png;base64," + "QUJD" * 50
    assert "QUJD" not in masquage.masquer({"url": image}, masquage.Jetons())["url"]


def test_nom_deja_vu_masque_partout():
    jetons = masquage.Jetons()
    masquage.masquer(f"Je suis {NOM}.", jetons)
    texte = masquage.masquer("Interrupt(value='Bonjour Madame Dupont,\\n\\nmerci')", jetons)
    assert "Dupont" not in texte


def test_octets_non_conserves():
    image = b"\x89PNG\r\n\x1a\n" + bytes(64)
    jetons = masquage.Jetons()
    for objet in (image, repr(image)):
        assert masquage.masquer({"image": objet}, jetons) == {"image": masquage.FICHIER}


def test_identifiant_technique_non_masque():
    assert masquage.masquer("entites: EMAIL_ADDRESS", masquage.Jetons()).endswith("EMAIL_ADDRESS")


@pytest.mark.parametrize("mot", ["Bonjour", "Livraison", "Transfère", "chatcmpl-11", "CMD-0053"])
def test_mot_courant_ou_identifiant_non_masque(mot):
    assert masquage._est_un_nom(mot) is False


def test_nom_precede_d_un_titre_masque():
    assert masquage._est_un_nom("Madame Dupont") and not masquage._est_un_nom("Madame")
    assert masquage._est_un_nom("Marie Dupont")
