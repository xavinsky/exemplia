"""Génère le jeu d'étalon du masquage des noms de personne (`etalon.jsonl`), de façon déterministe.

Le jeu ne dépend pas du détecteur : les noms viennent de listes, les positions sont connues par
construction. Une erreur constatée en usage s'ajoute ici (un gabarit ou un nom), pas au détecteur.

    uv run python evaluation/masquage/generer.py
"""

from __future__ import annotations

import importlib
import json
import pkgutil
import random
import re
from pathlib import Path

GRAINE = 20261202
PAR_GABARIT = 4

PRENOMS = [
    "Marie",
    "Jean",
    "Camille",
    "Lucas",
    "Sophie",
    "Thomas",
    "Léa",
    "Nicolas",
    "Julie",
    "Pierre",
    "Claire",
    "Antoine",
    "Emma",
    "Hugo",
    "Chloé",
    "Louis",
    "Inès",
    "Paul",
    "Manon",
    "Arthur",
    "Sarah",
    "Mathieu",
    "Élodie",
    "Romain",
    "Aurélie",
    "Maxime",
    "Laure",
    "Quentin",
    "Océane",
    "Florian",
    "Margaux",
    "Étienne",
    "Zoé",
    "Baptiste",
    "Anaïs",
    "Vincent",
    "Nathalie",
    "Sébastien",
    "Isabelle",
    "François",
    "Yasmine",
    "Karim",
    "Fatima",
    "Mohamed",
    "Aïcha",
    "Ahmed",
    "Samir",
    "Giulia",
    "Marco",
    "Elena",
    "Carlos",
    "Maria",
    "João",
    "Ana",
    "Lukas",
    "Anna",
    "Piotr",
    "Olga",
    "Ivan",
    "Chen",
    "Wei",
    "Yuki",
    "Kenji",
    "Priya",
    "Raj",
    "Amara",
    "Kofi",
    "Ngozi",
    "Jean-Pierre",
    "Marie-Claire",
    "Anne-Sophie",
    "Jean-Baptiste",
    "Pierre-Louis",
    "Marie-Hélène",
]
# Dont des noms qui sont aussi des mots courants.
NOMS = [
    "Dupont",
    "Durand",
    "Lefebvre",
    "Moreau",
    "Laurent",
    "Simon",
    "Michel",
    "Garcia",
    "Roux",
    "Fournier",
    "Girard",
    "Bonnet",
    "Dupuis",
    "Lambert",
    "Fontaine",
    "Rousseau",
    "Vincent",
    "Muller",
    "Faure",
    "André",
    "Mercier",
    "Blanc",
    "Guérin",
    "Boyer",
    "Garnier",
    "Chevalier",
    "François",
    "Legrand",
    "Gauthier",
    "Perrin",
    "Robin",
    "Clément",
    "Morin",
    "Nicolas",
    "Henry",
    "Roussel",
    "Mathieu",
    "Gautier",
    "Masson",
    "Marchand",
    "Duval",
    "Denis",
    "Dumont",
    "Marie",
    "Lemaire",
    "Noël",
    "Meyer",
    "Dufour",
    "Meunier",
    "Brun",
    "Blanchard",
    "Giraud",
    "Joly",
    "Rivière",
    "Lucas",
    "Brunet",
    "Gaillard",
    "Barbier",
    "Arnaud",
    "Martinez",
    "Gérard",
    "Roche",
    "Renard",
    "Schmitt",
    "Roy",
    "Leroy",
    "Colin",
    "Vidal",
    "Caron",
    "Picard",
    "Roger",
    "Fabre",
    "Aubert",
    "Lemoine",
    "Renaud",
    "Dumas",
    "Lacroix",
    "Olivier",
    "Philippe",
    "Bourgeois",
    "Pierre",
    "Benoît",
    "Rey",
    "Leclerc",
    "Payet",
    "Rolland",
    "Leclercq",
    "Guillaume",
    "Lecomte",
    "Boulanger",
    "Petit",
    "Martin",
    "Bernard",
    "Thomas",
    "Richard",
    "Robert",
    "Lopez",
    "Fleury",
    "Berger",
    "Maillard",
    "Prévost",
    "Charpentier",
    "Lebrun",
    "Tessier",
    "Poirier",
    "Guichard",
    "Rossi",
    "Bianchi",
    "Ferrari",
    "Silva",
    "Santos",
    "Kowalski",
    "Nowak",
    "Müller",
    "Schneider",
    "Ben Ali",
    "Haddad",
    "Benali",
    "Nguyen",
    "Tanaka",
    "Okafor",
    "Mbeki",
    "Dubois-Lemaire",
    "de la Fontaine",
    "Le Gall",
    "Le Goff",
    "Van Der Berg",
    "de Montgolfier",
    "du Pont",
    "d'Orléans",
    "Saint-Martin",
    "O'Connor",
    "El Amrani",
]

# Gabarits : `{N}` est un nom à marquer. Les textes reprennent ceux du projet.
AVEC_NOM = [
    "Bonjour, je suis {N} et ma commande CMD-0021 n'est pas arrivée.",
    "Bonjour {N}, merci pour votre message ; nous revenons vers vous demain.",
    "Cordialement,\n{N}\nService client",
    "Client : {N} (C03) — réclamation sur la facture F-2026-0042.",
    "M. {N} demande un remboursement pour le produit P012.",
    "Madame {N} a retourné son colis le 12 mars.",
    "Mme {N} souhaite annuler son abonnement.",
    "Livraison en retard pour {N}, commande CMD-0107.",
    "Le contrat est signé par {N}, directeur commercial, et par la société Axelle SA.",
    "Réponse envoyée à {N} : le remboursement est accepté sous 5 jours.",
    "Je m'appelle {N}. Pouvez-vous vérifier le statut de ma commande ?",
    "Ticket #4412 ouvert par {N}\nObjet : colis endommagé\nPriorité : haute",
    "Compte rendu de réunion du 3 juin. Présents : {N}, {N}, et la direction financière.",
    "From: {N} <contact@exemple.test>\nObjet : relance facture",
    "L'agent a répondu à {N} en citant la clause 4.2 des conditions générales.",
    "Remboursez-moi, c'est inadmissible ! — {N}",
    "Le client {N} a commandé deux abonnements en mars et un produit en avril.",
    "{N} a écrit : « Mon colis est arrivé cassé, je veux un échange. »",
    "Bonjour, ici {N}. Mon numéro de client est C07, merci de me rappeler.",
    "Nom du bénéficiaire : {N}\nMontant : 120,50 EUR",
    "{{'client': '{N}', 'statut': 'en_cours'}}",
    "Escalade vers un conseiller : le client {N} refuse la proposition.",
    "Hello, this is {N}. My order CMD-0033 has not arrived yet, please advise.",
    "Facture adressée à {N}, 12 rue des Lilas, 69003 Lyon.",
    "Merci de transmettre le dossier de {N} au responsable conformité.",
    "Avis de {N} : produit conforme à la description, livraison rapide.",
    "Traduis en anglais : « {N} attend un remboursement depuis trois semaines. »",
    "Texte : \\nDestinataire : {N}\\nSujet : changement d'adresse",
]
SANS_NOM = [
    "Bonjour, ma commande CMD-0021 n'est pas arrivée.",
    "Bonjour et merci pour votre message, nous revenons vers vous demain.",
    "Cordialement,\nLe service client",
    "Livraison en retard pour la commande CMD-0107.",
    "Remboursez-moi, c'est inadmissible !",
    "Madame, Monsieur, je vous écris au sujet de ma facture.",
    "Client : C03 — réclamation sur la facture F-2026-0042.",
    "Produit P012 : clavier mécanique, abonnement support annuel.",
    "Réponds en citant la clause qui justifie le refus et escalade si le client insiste.",
    "Transfère la demande au service livraison et attends la confirmation.",
    "Tu es un assistant de service client. Réponds de manière polie et concise.",
    "Verdicts possibles : accepté, refusé, à escalader. Relève la clause citée.",
    "SELECT c.nom, p.libelle FROM commandes JOIN clients c ON c.id = client_id;",
    "Table clients(id, nom, email) ; table produits(id, libelle, type, prix).",
    "Le Petit Déjeuner Complet est vendu 12,90 EUR ; le Grand Format 24,00 EUR.",
    "La Banque Populaire a validé le virement ; la Poste a livré le colis lundi.",
    "Paris, Lyon et Marseille sont les trois villes les plus demandées.",
    "Annulation, retour et remboursement : trois motifs de contact fréquents.",
    "Le Château Rouge, la Maison Blanche et le Pont Neuf figurent au catalogue photo.",
    "Merci. Salut. Bonsoir. Cordialement. Bien à vous.",
    "Facture F-2026-0042 : montant 120,50 EUR, statut payée, date de livraison 2026-03-12.",
    "Traduis en anglais : « Mon colis est arrivé cassé, je veux un échange. »",
    "Please escalate this request and wait for the delivery team to confirm.",
    "Documents joints : conditions générales, bon de retour, facture.",
    "Réponse : la clause 4.2 prévoit un remboursement sous 14 jours.",
    "{{'client': 'C03', 'statut': 'en_cours'}}",
    "Texte : \\nDestinataire : service client\\nSujet : changement d'adresse",
    "Pierre, papier, ciseaux : trois jeux de société proposés en abonnement.",
    "Colis livré à Saint-Martin-de-Ré par La Poste.",
]


def _nom_complet(rng: random.Random, pool_prenoms, pool_noms) -> str:
    prenom, nom = rng.choice(pool_prenoms), rng.choice(pool_noms)
    forme = rng.random()
    if forme < 0.55:
        return f"{prenom} {nom}"
    if forme < 0.70:
        return f"{nom} {prenom}"
    if forme < 0.82:
        return nom.upper() + " " + prenom
    if forme < 0.92:
        return prenom
    return nom


def _remplir(gabarit: str, noms: list[str]) -> tuple[str, list[list[int]]]:
    texte, marques, i = "", [], 0
    morceaux = gabarit.replace("{{", "\0").replace("}}", "\1").split("{N}")
    for k, morceau in enumerate(morceaux):
        texte += morceau
        if k < len(morceaux) - 1:
            debut = len(texte)
            texte += noms[i]
            marques.append([debut, len(texte)])
            i += 1
    return texte.replace("\0", "{").replace("\1", "}"), marques


# Jeu de validation : gabarits et tirages distincts de ceux du jeu d'étalon, écrits après coup pour
# vérifier qu'une règle ajoutée à la méthode ne tient pas qu'aux exemples qui l'ont motivée.
GRAINE_VALIDATION = 7
VALIDATION_AVEC_NOM = [
    "Réf. dossier D-88 — interlocuteur : {N}, joignable au 04 72 00 11 22.",
    "Merci de contacter {N} avant jeudi ; il suit ce contrat depuis janvier.",
    "Le Montant Annuel de l'abonnement de {N} est de 480 EUR, selon la Clause Citée.",
    "Retour de {N} : article non conforme, échange demandé.",
    "Salut, c'est {N} ! Je n'arrive pas à me connecter à mon espace.",
    "Titulaire du compte : {N}. Adresse de facturation identique à celle de livraison.",
    "Selon {N}, la livraison prévue le 3 mai n'a jamais eu lieu.",
    "{N} <contact@exemple.test> a écrit : « Pouvez-vous annuler mon dernier envoi ? »",
    "Compte rendu : {N} valide le devis ; {N} signera le bon de commande.",
    "Vérifier l'identité de {N} avant toute modification du contrat.",
    "Dear {N}, thank you for your order. It will ship tomorrow.",
    "Le Responsable Qualité, {N}, a validé le lot 2214.",
    "Contrat conclu entre la société Lumina SA et {N}, représentée par son gérant.",
    "Réclamation n° 7731 déposée par {N} le 9 juin.",
]
VALIDATION_SANS_NOM = [
    "Le Montant Annuel de l'abonnement est de 480 EUR, selon la Clause Citée.",
    "Responsable Qualité : validation du lot 2214 en attente.",
    "Contrat conclu entre la société Lumina SA et son client, représenté par le gérant.",
    "Réponds en une phrase, puis transfère le dossier au service Livraison.",
    "Bonjour, pouvez-vous annuler mon dernier envoi ? Merci d'avance.",
    "Le Grand Hôtel de Lyon et le Café de la Gare figurent sur la facture F-2026-0099.",
    "Confirme la commande CMD-0310 et rappelle la politique de Retour sous quinze jours.",
    "Salut ! Je n'arrive pas à me connecter à mon espace client depuis ce matin.",
    "Tableau : Clients, Commandes, Produits, Abonnements.",
    "Dear customer, thank you for your order. It will ship tomorrow.",
]


def generer_validation() -> dict:
    """Mêmes listes de noms, autres gabarits et autres tirages."""
    rng = random.Random(GRAINE_VALIDATION)
    prenoms, noms = PRENOMS[:], NOMS[:]
    rng.shuffle(prenoms)
    rng.shuffle(noms)
    base = sorted({f"{prenoms[k]} {noms[k]}" for k in range(30)})
    exemples = []
    for gabarit in VALIDATION_AVEC_NOM:
        for _ in range(PAR_GABARIT * 2):
            attendus = []
            for _ in range(gabarit.count("{N}")):
                if rng.random() < 0.4:
                    attendus.append((rng.choice(base), True))
                else:
                    attendus.append((_nom_complet(rng, prenoms[30:], noms[30:]), False))
            texte, marques = _remplir(gabarit, [n for n, _ in attendus])
            exemples.append(
                {
                    "texte": texte,
                    "noms": [
                        {"debut": m[0], "fin": m[1], "dans_base": b}
                        for m, (_, b) in zip(marques, attendus, strict=True)
                    ],
                }
            )
    for gabarit in VALIDATION_SANS_NOM:
        exemples.extend({"texte": gabarit, "noms": []} for _ in range(PAR_GABARIT * 2))
    rng.shuffle(exemples)
    return {"base_clients": base, "exemples": exemples}


# Jeux neufs : autres gabarits, autres noms (dont des noms de famille qui sont des mots courants), autres
# contextes (sujet, complément, après un titre, une préposition, un deux-points, une citation).
PRENOMS_SUPPL = [
    "Mélanie",
    "Gaëtan",
    "Loïc",
    "Solène",
    "Ghislain",
    "Yann",
    "Sandrine",
    "Théo",
    "Mathilde",
    "Bastien",
    "Clémence",
    "Rémi",
    "Adèle",
    "Gabin",
    "Noémie",
    "Axel",
    "Tiphaine",
    "Corentin",
    "Leïla",
    "Idriss",
    "Mehdi",
    "Salma",
    "Nadia",
    "Bilal",
    "Svetlana",
    "Dmitri",
    "Aiko",
    "Haruto",
]
NOMS_SUPPL = [
    "Marchand",
    "Poirier",
    "Boucher",
    "Charpentier",
    "Lapierre",
    "Lebrun",
    "Pasquier",
    "Tellier",
    "Vasseur",
    "Carpentier",
    "Meunier",
    "Forestier",
    "Pêcheur",
    "Berger",
    "Maréchal",
    "Fabre",
    "Jardin",
    "Lacombe",
    "Delmas",
    "Rochard",
    "Ouedraogo",
    "Diallo",
    "Traoré",
    "Benmoussa",
    "Kowalczyk",
    "Jansen",
    "Nakamura",
    "Petrov",
    "Haddad-Roux",
    "de Bonnefoy",
    "Le Bihan",
    "Saint-Cyr",
    "O'Brien",
    "Mac Donald",
]
AVEC_NOM_2 = [
    "Selon {N}, le colis a été remis à un voisin.",
    "Retour de {N} : article non conforme.",
    "Appelez {N} pour confirmer le rendez-vous de mardi.",
    "Dossier suivi par {N}. Pièces jointes : facture, bon de livraison.",
    "{N} a écrit ce matin pour demander un duplicata de facture.",
    "Interlocuteur chez le client : {N}, responsable des achats.",
    "Mes salutations à {N} et à toute l'équipe.",
    "Le litige oppose la société Orion SARL à {N}, représenté par son avocat.",
    "Message de {N} : « Je suis très déçu par votre service. »",
    "Réponse à {N} envoyée le 14 juin avec le bon de retour.",
    "Merci à {N} pour son retour rapide sur le dossier.",
    "Le contrat a été relu par {N} puis par {N} avant signature.",
    "De : {N}\nÀ : service.client@exemple.test\nObjet : colis non reçu",
    "Compte client de {N} bloqué après trois tentatives de connexion.",
    "Visite prévue chez {N} lundi à 14 h 30.",
    "Hello team, {N} is asking for a refund on order CMD-0412.",
    "Avez-vous eu {N} au téléphone au sujet de la commande CMD-0555 ?",
    "Remboursement validé pour {N} (montant : 89,90 EUR).",
    "La demande de {N} concerne l'abonnement annuel et non le produit.",
    "Signé : {N}, pour le service juridique.",
]
SANS_NOM_2 = [
    "Selon la Clause Citée, le remboursement est possible sous quatorze jours.",
    "Retour de Colis : article non conforme, échange accepté.",
    "Appelez le Service Livraison pour confirmer le rendez-vous de mardi.",
    "Dossier suivi par le Service Juridique. Pièces jointes : facture, bon de livraison.",
    "Le Marchand de Venise est une pièce de théâtre vendue en livre de poche.",
    "Interlocuteur chez le client : le Responsable des Achats.",
    "Mes salutations à toute l'Équipe Commerciale.",
    "Message de la Direction : « Nous sommes très attentifs à votre satisfaction. »",
    "Rendez-vous au Café du Port, rue de la République, à Lyon.",
    "Le Grand Palais et la Tour Eiffel sont des visites proposées dans le forfait.",
    "Hello team, the Customer Success department is handling order CMD-0412.",
    "Le Contrat Cadre prévoit une Pénalité de retard de 2 % par semaine.",
    "Conditions Générales de Vente, Article 7 : Garantie légale de conformité.",
    "Merci de transmettre la Facture au Service Comptabilité avant vendredi.",
    "Bonjour, je souhaite modifier mon Abonnement Premium.",
]
AVEC_NOM_3 = [
    "Votre conseiller, {N}, reste à votre disposition.",
    "Signalé par {N} : le produit P031 ne s'allume plus.",
    "Pour {N} : colis à retirer en point relais avant le 20.",
    "Entretien téléphonique avec {N} le 2 juillet ; accord sur un avoir.",
    "Bonne réception, {N} ! Votre commande part demain.",
    "Cher {N}, nous avons bien reçu votre réclamation.",
    "Madame, Monsieur, {N} vous a adressé un courrier recommandé.",
    "Ticket ouvert par : {N} ; priorité : normale.",
    "{N}, pourriez-vous confirmer l'adresse de livraison ?",
    "On m'a dit de voir avec {N} pour le remboursement.",
    "Facture n° 2026-118 établie au nom de {N}.",
    "Après échange avec {N}, le dossier est clos.",
    "Mail de {N} reçu à 9 h 12 : demande d'annulation.",
    "Reçu un appel de {N}. A demandé à être rappelé.",
    "Le colis de {N} est bloqué en douane depuis lundi.",
    "{N} et {N} ont signé l'avenant.",
    "Hi {N}, your invoice is attached.",
    "Cliente : {N} ; mode de paiement : carte ; livraison : express.",
    "Nous avons contacté {N} afin de régulariser sa situation.",
    "Client fidèle depuis 2019, {N} bénéficie d'une remise de 5 %.",
]
SANS_NOM_3 = [
    "Votre Conseiller Clientèle reste à votre disposition.",
    "Signalé par le Service Qualité : le produit P031 ne s'allume plus.",
    "Pour le Retrait : colis à récupérer en Point Relais avant le 20.",
    "Entretien téléphonique avec la Direction le 2 juillet ; accord sur un Avoir.",
    "Bonne réception ! Votre Commande part demain.",
    "Madame, Monsieur, le Service Contentieux vous a adressé un courrier recommandé.",
    "Pourriez-vous confirmer l'adresse de livraison indiquée sur le Bon de Commande ?",
    "On m'a dit de voir avec le Service Remboursement.",
    "Facture n° 2026-118 établie au nom de la Société Orion.",
    "Après échange avec le Support Technique, le dossier est clos.",
    "Reçu un appel du Service Client. A demandé à être rappelé.",
    "Le colis est bloqué à la Douane de Roissy depuis lundi.",
    "Hi, your Invoice is attached. Best regards, the Billing Team.",
    "Client fidèle depuis 2019, il bénéficie d'une Remise Fidélité de 5 %.",
    "Annexe 3 : Liste des Sous-Traitants autorisés.",
]
AVEC_NOM_4 = [
    "Dr {N} a confirmé le diagnostic hier soir.",
    "Me {N}, avocat au barreau de Paris, représente la partie adverse.",
    "- Participants : {N}, {N}, {N}",
    "| Client | Contact |\n|---|---|\n| Orion SARL | {N} |",
    '{{"auteur": "{N}", "sujet": "retard de livraison"}}',
    "Nous avons reçu votre message, {N}. Un conseiller vous répondra sous 48 h.",
    "# Compte rendu\nRédigé par {N} le 5 mai.",
    "Pièce d'identité présentée : {N}, né le 12/03/1985.",
    "Je soussigné {N} atteste avoir reçu le colis en bon état.",
    "Affaire {N} contre société Delta : audience reportée.",
    "Tu peux demander à {N} ? Il connaît bien le dossier.",
    "Colis expédié à l'attention de {N}, bâtiment B, 3e étage.",
    "Votre interlocuteur ({N}) vous rappellera dans la journée.",
    "Question posée par {N} lors du webinaire de jeudi.",
    "Merci {N} !! Je valide la proposition.",
    "Cc : {N}; {N}",
    "Rapport d'incident n° 5521 — déclarant : {N} — témoin : {N}.",
    "Le bénéficiaire effectif est {N}, détenant 35 % des parts.",
    "Réponse de {N} (service achats) : accord de principe.",
    "Contact livraison sur place : {N} au 06 98 76 54 32.",
]
SANS_NOM_4 = [
    "Dr Service Technique : intervention planifiée lundi.",
    "Participants : Direction Générale, Service Juridique, Comité de Pilotage.",
    "| Client | Contact |\n|---|---|\n| Orion SARL | Service Achats |",
    '{{"auteur": "Service Client", "sujet": "retard de livraison"}}',
    "Nous avons reçu votre message. Un Conseiller vous répondra sous 48 h.",
    "# Compte rendu\nRédigé par le Service Qualité le 5 mai.",
    "Pièce d'identité présentée : Carte Nationale d'Identité, validité 10 ans.",
    "Affaire Delta contre société Orion : audience reportée.",
    "Colis expédié à l'attention du Service Réception, bâtiment B, 3e étage.",
    "Question posée lors du Webinaire de jeudi : Politique de Retour et Garantie.",
    "Cc : Support Technique; Équipe Commerciale",
    "Le bénéficiaire effectif détient 35 % des parts, selon le Registre du Commerce.",
    "Réponse du Service Achats : accord de principe.",
    "Place de la Bastille, Quai des Orfèvres et Rue Saint-Honoré : trois adresses de boutiques.",
    "Update: the Finance Department approved the Purchase Order today.",
]
AVEC_NOM_5 = [
    "bonjour je suis {N} et ma commande n'est pas arrivée",
    "salut c'est {N}, j'ai un probleme avec ma facture",
    "re bonjour, {N} ici. toujours pas de nouvelles de mon colis",
    "merci de rappeler {N} au plus vite",
    "message de {N} : je veux annuler mon abonnement",
    "client : {N} / commande CMD-0044 / statut : en retard",
    "je m'appelle {N} et je voudrais un remboursement",
    "ticket ouvert par {N} hier soir",
]
SANS_NOM_5 = [
    "bonjour ma commande n'est pas arrivée depuis dix jours",
    "salut j'ai un probleme avec ma facture du mois dernier",
    "merci de rappeler le service client au plus vite",
    "je veux annuler mon abonnement et obtenir un remboursement",
    "client fidele / commande CMD-0044 / statut : en retard",
    "le petit marchand du coin vend du pain et du lait",
    "jean paul et marie ont acheté trois produits en mars",
    "pierre papier ciseaux : un jeu de société livré hier",
]
JEUX = {
    "validation2": (11, AVEC_NOM_2, SANS_NOM_2),
    "validation3": (13, AVEC_NOM_3, SANS_NOM_3),
    "validation4": (17, AVEC_NOM_4, SANS_NOM_4),
    "validation5": (19, AVEC_NOM_5, SANS_NOM_5),
}


def generer_jeu(nom: str) -> dict:
    graine, avec, sans = JEUX[nom]
    rng = random.Random(graine)
    prenoms = PRENOMS + PRENOMS_SUPPL
    noms = NOMS + NOMS_SUPPL
    rng.shuffle(prenoms)
    rng.shuffle(noms)
    base = sorted({f"{prenoms[k]} {noms[k]}" for k in range(30)})
    exemples = []
    for gabarit in avec:
        for _ in range(PAR_GABARIT * 2):
            attendus = []
            for _ in range(gabarit.count("{N}")):
                if rng.random() < 0.3:
                    attendus.append((rng.choice(base), True))
                else:
                    attendus.append((_nom_complet(rng, prenoms[30:], noms[30:]), False))
            if nom == "validation5":  # noms saisis en minuscules
                attendus = [(n.lower(), b) for n, b in attendus]
            texte, marques = _remplir(gabarit, [n for n, _ in attendus])
            exemples.append(
                {
                    "texte": texte,
                    "noms": [
                        {"debut": m[0], "fin": m[1], "dans_base": b}
                        for m, (_, b) in zip(marques, attendus, strict=True)
                    ],
                }
            )
    for gabarit in sans:
        exemples.extend({"texte": gabarit, "noms": []} for _ in range(PAR_GABARIT * 2))
    rng.shuffle(exemples)
    return {"base_clients": base, "exemples": exemples}


def prompts_du_projet() -> list[str]:
    """Les consignes réelles de l'application, champs remplacés par une valeur neutre : ce que le
    détecteur voit dans les traces, autour des données."""
    import exemplia
    from exemplia.socle import masquage

    for info in pkgutil.walk_packages(exemplia.__path__, "exemplia."):
        try:
            importlib.import_module(info.name)
        except Exception:  # noqa: BLE001 - dépendance optionnelle absente
            continue
    gabarits = {g for g in masquage.gabarits_statiques() if len(g) >= 60}
    return sorted(re.sub(r"\{[^{}]*\}", "valeur", g) for g in gabarits)


def generer() -> dict:
    rng = random.Random(GRAINE)
    prenoms, noms = PRENOMS[:], NOMS[:]
    rng.shuffle(prenoms)
    rng.shuffle(noms)
    # Base clients : nom complet (prénom + nom), réservée à une partie des listes.
    base = []
    for _ in range(40):
        base.append(f"{prenoms[len(base) % 25]} {noms[len(base) % 30]}")
    base = sorted(set(base))
    libres_p, libres_n = prenoms[25:], noms[30:]

    exemples = []
    for gabarit in AVEC_NOM:
        for _ in range(PAR_GABARIT):
            attendus = []
            for _ in range(gabarit.count("{N}")):
                if rng.random() < 0.4:
                    attendus.append((rng.choice(base), True))
                else:
                    attendus.append((_nom_complet(rng, libres_p, libres_n), False))
            texte, marques = _remplir(gabarit, [n for n, _ in attendus])
            exemples.append(
                {
                    "texte": texte,
                    "noms": [
                        {"debut": m[0], "fin": m[1], "dans_base": b}
                        for m, (_, b) in zip(marques, attendus, strict=True)
                    ],
                }
            )
    # Consigne réelle du projet suivie d'un message : seul le nom du message est à masquer.
    for prompt in prompts_du_projet():
        gabarit = rng.choice(AVEC_NOM)
        nom = _nom_complet(rng, libres_p, libres_n)
        entete = prompt + "\n\nMessage :\n"
        texte, marques = _remplir(gabarit, [nom] * gabarit.count("{N}"))
        decalage = len(entete)
        exemples.append(
            {
                "texte": entete + texte,
                "noms": [
                    {"debut": m[0] + decalage, "fin": m[1] + decalage, "dans_base": False}
                    for m in marques
                ],
            }
        )
        exemples.append({"texte": prompt, "noms": []})
    for gabarit in SANS_NOM:
        for _ in range(PAR_GABARIT):
            exemples.append({"texte": gabarit.replace("{{", "{").replace("}}", "}"), "noms": []})
    rng.shuffle(exemples)
    return {"base_clients": base, "exemples": exemples}


def _ecrire(nom: str, jeu: dict) -> None:
    sortie = Path(__file__).with_name(f"{nom}.jsonl")
    with sortie.open("w", encoding="utf-8") as f:
        f.write(json.dumps({"base_clients": jeu["base_clients"]}, ensure_ascii=False) + "\n")
        for e in jeu["exemples"]:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    avec = sum(1 for e in jeu["exemples"] if e["noms"])
    print(f"{len(jeu['exemples'])} exemples ({avec} avec nom) -> {sortie}")


def tous() -> dict:
    return {
        "etalon": generer,
        "validation": generer_validation,
        **{nom: (lambda nom=nom: generer_jeu(nom)) for nom in JEUX},
    }


if __name__ == "__main__":
    import sys

    choix = [a.removeprefix("--") for a in sys.argv[1:]] or list(tous())
    for nom, fabrique in tous().items():
        if nom in choix:
            _ecrire(nom, fabrique())
