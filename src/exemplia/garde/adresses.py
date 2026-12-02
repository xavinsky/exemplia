"""Adresses postales dans un texte : numéro et voie, code postal et ville.

Règles, sans modèle : un type de voie (rue, avenue, place…) est une classe fermée de mots ; ce qui le
suit est le nom de la voie. Une adresse n'est retenue que si elle a une forme d'adresse :

- `12 rue Victor Hugo`, `3 bis avenue de la République` : un numéro, un type de voie, un nom (écrit
  comme on le saisit, avec ou sans majuscules) ;
- `rue de la Paix`, `place Bellecour` : sans numéro, le nom doit commencer par une capitale (« place de
  la commande » n'est pas une adresse) ;
- `69003 Lyon`, `75008 PARIS CEDEX 08` : un code postal suivi d'un nom de ville.
"""

from __future__ import annotations

import re

TYPES_DE_VOIE = (
    "rue|avenue|av|boulevard|bd|bld|impasse|allée|allee|chemin|place|quai|cours|route|passage|square|"
    "villa|cité|cite|résidence|residence|lotissement|chaussée|chaussee|esplanade|promenade|sentier|"
    "ruelle|faubourg|hameau|lieu-dit|parvis|traverse|voie|mail|rond-point"
)
PARTICULES = r"(?:de la|de l['’]|du|des|de|d['’]|la|le|les|l['’])"
MOT = r"(?:[A-Za-zÀ-ÿŒœŸ][A-Za-zÀ-ÿŒœŸ'’-]*|\d{1,4})"
CAPITALE = r"(?:[A-ZÀ-ÝŒŸ][A-Za-zÀ-ÿŒœŸ'’-]*|\d{1,4})"
NUMERO = r"\d{1,4}(?:\s?(?:bis|ter|quater|[a-d]))?"

# Nom de voie : jusqu'à six mots, qui s'arrêtent à une virgule, un retour à la ligne ou un chiffre.
NOM_MINUSCULES = rf"(?:{PARTICULES}\s+)?{MOT}(?:[ ](?:{PARTICULES}[ ])?{MOT}){{0,5}}"
NOM_CAPITALE = rf"(?:{PARTICULES}\s+)?{CAPITALE}(?:[ ](?:{PARTICULES}[ ])?{CAPITALE}){{0,5}}"

AVEC_NUMERO = re.compile(
    rf"(?<![\w/-]){NUMERO}[ ,]+(?:{TYPES_DE_VOIE})\.?[ ]+{NOM_MINUSCULES}(?![\w-])", re.IGNORECASE
)
# Ces types sont aussi des mots courants (« le cours Python », « la place Verte ») : sans numéro, la
# voie doit être suivie d'un code postal.
AMBIGUS = "cours|place|route|passage|square|voie|mail|traverse|parvis|promenade|sentier"
SANS_NUMERO = re.compile(rf"(?<![\w/-])(?:(?i:{TYPES_DE_VOIE}))\.?[ ]+{NOM_CAPITALE}(?![\w-])")
SUIVI_D_UN_CODE_POSTAL = re.compile(r"^[ ,\n-]+\d{5}(?![\w/-])")
CEDEX = r"(?:[ ]+(?i:cedex)(?:[ ]+\d{1,2})?)"
CODE_POSTAL = re.compile(
    rf"(?<![\w/.,-])\d{{5}}(?![\w/-])[ ]+(?:{CAPITALE}(?:[ -]{CAPITALE}){{0,3}}(?:(?<=[Cc][Ee][Dd][Ee][Xx])[ ]+\d{{1,2}}(?!\d))?|[a-zà-ÿ'’-]+{CEDEX}?)"
)
# « 12345 EUR », « 20000 requêtes » : un nombre suivi d'une unité n'est pas un code postal.
UNITES = re.compile(
    r"^\d{5}[ ]+(?:eur|euros?|usd|gbp|chf|kg|km|m|cm|mm|g|l|ml|jours?|mois|ans?|heures?|minutes?|"
    r"secondes?|requêtes?|appels?|lignes?|octets?|ko|mo|go|to|tokens?|jetons?|fois|exemplaires?|"
    r"pièces?|unités?|articles?|produits?|commandes?|clients?|%)(?![\w'’-])",
    re.IGNORECASE,
)


def _ville_plausible(correspondance: str) -> bool:
    """La ville qui suit un code postal : un mot capitalisé, ou en minuscules un lieu connu du
    dictionnaire (« 33000 bordeaux » oui ; « 31000 colis », « 75011 du » non)."""
    from exemplia.garde.lexique import lexique

    lex = lexique()
    mots = [m for m in re.split(r"[ ]+", correspondance)[1:] if not m.isdigit()]
    if not mots or mots[0][:1].isupper() or not lex.disponible:
        return True
    return any(
        p.capitalize() in lex.fr.entrees and not lex.est_commun_hors_lieu(p)
        for p in re.split(r"-", mots[0])
    )


def detecter_adresses(texte: str) -> list[tuple[int, int]]:
    """Positions (début, fin) des adresses du texte, sans recouvrement."""
    trouves: list[tuple[int, int]] = []
    for motif in (AVEC_NUMERO, SANS_NUMERO):
        for m in motif.finditer(texte):
            type_de_voie = m.group().split()[0].lower().rstrip(".")
            if (
                motif is SANS_NUMERO
                and type_de_voie in AMBIGUS.split("|")
                and not SUIVI_D_UN_CODE_POSTAL.match(texte[m.end() :])
            ):
                continue
            trouves.append((m.start(), m.end()))
    voies = list(trouves)
    for m in CODE_POSTAL.finditer(texte):
        if UNITES.match(m.group()):
            continue
        # Collé à une voie, le code postal est celui de son adresse, quelle que soit la casse de la ville.
        apres_une_voie = any(
            fin <= m.start() and re.fullmatch(r"[ ,\n-]{1,3}", texte[fin : m.start()])
            for _, fin in voies
        )
        if apres_une_voie or _ville_plausible(m.group()):
            trouves.append((m.start(), m.end()))
    retenus: list[tuple[int, int]] = []
    for debut, fin in sorted(trouves, key=lambda p: (p[0], -p[1])):
        if retenus and debut <= retenus[-1][1]:
            retenus[-1] = (retenus[-1][0], max(retenus[-1][1], fin))
        else:
            retenus.append((debut, fin))
    return retenus
