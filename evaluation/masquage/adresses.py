"""Jeu de mesure des adresses postales (`adresses.jsonl`) et mesure du détecteur.

uv run python evaluation/masquage/adresses.py            # génère puis mesure
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

GRAINE = 31


def sortie(nom: str) -> Path:
    return Path(__file__).with_name(f"{nom}.jsonl")


SORTIE = sortie("adresses")

TYPES = [
    "rue",
    "avenue",
    "boulevard",
    "impasse",
    "allée",
    "chemin",
    "place",
    "quai",
    "route",
    "cours",
    "passage",
    "square",
    "chaussée",
]
NOMS = [
    "Victor Hugo",
    "de la République",
    "des Lilas",
    "Jean Jaurès",
    "du Général de Gaulle",
    "de la Paix",
    "Pasteur",
    "Saint-Exupéry",
    "des Écoles",
    "de l'Église",
    "Gambetta",
    "Émile Zola",
    "du 8 Mai 1945",
    "de Verdun",
    "Bellecour",
    "des Tilleuls",
    "Nationale",
    "d'Alsace",
    "du Moulin",
    "Jeanne d'Arc",
    "de la Gare",
    "du Maréchal Foch",
    "Voltaire",
    "des Acacias",
    "de Bretagne",
    "Sainte-Catherine",
]
VILLES = [
    ("69003", "Lyon"),
    ("75011", "Paris"),
    ("33000", "Bordeaux"),
    ("13001", "Marseille"),
    ("59000", "Lille"),
    ("31000", "Toulouse"),
    ("44000", "Nantes"),
    ("67000", "Strasbourg"),
    ("42000", "Saint-Étienne"),
    ("72000", "Le Mans"),
    ("94240", "L'Haÿ-les-Roses"),
    ("06000", "Nice"),
    ("35000", "Rennes"),
    ("21000", "Dijon"),
    ("38100", "Grenoble"),
    ("75008", "Paris Cedex 08"),
    ("92100", "Boulogne-Billancourt"),
    ("34070", "Montpellier"),
]
# Gabarits : {R} la voie (numéro compris), {V} le code postal et la ville.
AVEC_ADRESSE = [
    "Livrer au {R}, {V}, merci.",
    "Adresse de livraison : {R}\n{V}",
    "Facture adressée à : {R} {V}",
    "J'habite {R} {V} et je n'ai rien reçu.",
    "Mon adresse a changé : {R}, {V}.",
    "Colis expédié {R} - {V} le 12 mars.",
    "Retour à effectuer : {R}, {V} (bâtiment B).",
    "Rendez-vous au {R}.",
    "Siège social : {R}, {V}.",
    "Merci d'envoyer le dossier à l'adresse suivante : {R} {V}",
]
SANS_ADRESSE = [
    "Le montant de 12345 EUR a été payé le 14/06/2026.",
    "La place de la commande dans la file est la troisième.",
    "Commande CMD-0021 : 20000 requêtes traitées en 3 jours.",
    "Facture n° 2026-118 d'un montant de 89,90 EUR.",
    "Je place une commande de 5 produits P012 et P031.",
    "Le code postal est demandé lors de l'inscription au service.",
    "Le quai de chargement est ouvert de 8 h à 18 h.",
    "Passage en production prévu le 3 mai à 14 h 30.",
    "Le cours de l'action a baissé de 3 % en une semaine.",
    "La route des livraisons passe par trois entrepôts.",
    "Contactez le 06 12 34 56 78 ou écrivez à contact@exemple.test.",
    "Ticket n° 40213 ouvert pour une panne de 48 heures.",
    "Référence 75011 du catalogue : lampe de bureau LED.",
    "Le square de la fonction est calculé pour chaque ligne.",
    "En 2019 nous avons livré 31000 colis dans 12 villes.",
]


AVEC_ADRESSE_2 = [
    "Bonjour, ma commande est à livrer {R} ({V}). Merci d'avance.",
    "Nouvelle adresse client :\n{R}\n{V}\nFrance",
    "Expéditeur : Société Orion, {R}, {V}",
    "Pouvez-vous réexpédier le colis à {R}, {V} ? Je suis absent au premier envoi.",
    "{R} - {V} (digicode 4512)",
    "Point relais choisi : {R}, {V}, ouvert du lundi au samedi.",
    "Le client demande un remboursement ; il réside {R} à {V}.",
    "Justificatif de domicile : {R} {V}",
]
SANS_ADRESSE_2 = [
    "Réponse du service : la livraison est prévue sous 48 heures ouvrées.",
    "Ticket 55120 clos le 3 juillet après 2 relances.",
    "La route nationale est mentionnée dans le contrat de transport, article 4.",
    "Le passage du transporteur est confirmé pour mardi matin.",
    "Place aux nouveaux produits : la gamme P030 à P045 est disponible.",
    "Montant 75008 EUR hors taxes, soit 90010 EUR toutes taxes comprises.",
    "Nous avons 21000 clients actifs et 3500 abonnements en cours.",
    "Le cours Python commence le 12 mars ; le quai de départ est le numéro 4.",
    "Appelez le 04 72 00 11 22 avant 18 h.",
    "Le boulevard des paiements en ligne est géré par un prestataire externe.",
    "Date de livraison : 2026-03-12 ; statut : expédiée ; poids : 12 kg.",
    "Version 4.2 déployée sur 12000 postes en 5 jours.",
]
JEUX = {
    "adresses": (GRAINE, AVEC_ADRESSE, SANS_ADRESSE),
    "adresses2": (37, AVEC_ADRESSE_2, SANS_ADRESSE_2),
}


def _voie(rng: random.Random) -> str:
    numero = f"{rng.randint(1, 180)}" + rng.choice(["", "", "", " bis", " ter"])
    voie = f"{rng.choice(TYPES)} {rng.choice(NOMS)}"
    forme = rng.random()
    if forme < 0.2:
        voie = voie.lower()
    elif forme < 0.3:
        voie = voie.capitalize()
    return f"{numero} {voie}"


def _ville(rng: random.Random) -> str:
    cp, ville = rng.choice(VILLES)
    if rng.random() < 0.2:
        ville = ville.upper()
    elif rng.random() < 0.15:
        ville = ville.lower()
    return f"{cp} {ville}"


def generer(nom: str = "adresses") -> list[dict]:
    graine, avec, sans = JEUX[nom]
    rng = random.Random(graine)
    exemples = []
    for gabarit in avec:
        for _ in range(8):
            texte, golds = "", []
            for morceau in (
                gabarit.replace("{R}", "\\0{R}\\0").replace("{V}", "\\0{V}\\0").split("\\0")
            ):
                if morceau == "{R}":
                    valeur = _voie(rng)
                elif morceau == "{V}":
                    valeur = _ville(rng)
                else:
                    texte += morceau
                    continue
                golds.append([len(texte), len(texte) + len(valeur)])
                texte += valeur
            exemples.append({"texte": texte.replace("\\\\n", "\\n"), "adresses": golds})
    for gabarit in sans:
        exemples.extend({"texte": gabarit, "adresses": []} for _ in range(4))
    rng.shuffle(exemples)
    return exemples


def mesurer(exemples: list[dict], afficher: bool = True) -> dict:
    from exemplia.garde.adresses import detecter_adresses

    trouves = manques = faux = total = 0
    erreurs = []
    for e in exemples:
        detectes = detecter_adresses(e["texte"])
        for d, f in e["adresses"]:
            total += 1
            couvert = sum(max(0, min(f, b) - max(d, a)) for a, b in detectes)
            if couvert * 2 >= f - d:
                trouves += 1
            else:
                manques += 1
                erreurs.append(("manqué", e["texte"][d:f], e["texte"]))
        for a, b in detectes:
            if not any(min(b, f) - max(a, d) > 0 for d, f in e["adresses"]):
                faux += 1
                erreurs.append(("à tort", e["texte"][a:b], e["texte"]))
    if afficher:
        for sens, extrait, texte in erreurs[:20]:
            print(f"  {sens:7} {extrait!r:40} dans {texte[:70]!r}")
    return {"adresses": total, "manquees": manques, "a_tort": faux}


if __name__ == "__main__":
    code = 0
    for nom in JEUX:
        jeu = generer(nom)
        with sortie(nom).open("w", encoding="utf-8") as f:
            for e in jeu:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
        r = mesurer(jeu)
        print(f"{nom} : {len(jeu)} textes, {r}")
        code |= 1 if r["manquees"] else 0
    sys.exit(code)
