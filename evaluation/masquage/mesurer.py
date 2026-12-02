"""Mesure le rappel et la précision des méthodes de détection des noms sur le jeu d'étalon.

uv run python evaluation/masquage/mesurer.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from exemplia.garde import controles
from exemplia.socle import masquage

ETALON = Path(__file__).with_name("etalon.jsonl")
VALIDATION = Path(__file__).with_name("validation.jsonl")


def jeu(nom: str) -> Path:
    return Path(__file__).with_name(f"{nom}.jsonl")


def charger(chemin: Path = ETALON) -> tuple[list[str], list[dict]]:
    lignes = [json.loads(ligne) for ligne in chemin.read_text(encoding="utf-8").splitlines()]
    return lignes[0]["base_clients"], lignes[1:]


def _recouvre(a: tuple[int, int], b: tuple[int, int]) -> int:
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def methode_brut(texte: str, base: list[str]) -> list[tuple[int, int]]:
    analyseur = controles._analyseur()
    res = analyseur.analyze(texte, language="fr", entities=["PERSON"], score_threshold=0.4)
    return [(r.start, r.end) for r in res]


def methode_propn(texte: str, base: list[str]) -> list[tuple[int, int]]:
    res = controles.detecter_donnees_personnelles(texte, ("PERSON",))
    return [(r.start, r.end) for r in res]


def _lexique(**options):
    def methode(texte: str, base: list[str]) -> list[tuple[int, int]]:
        res = controles.detecter_donnees_personnelles(texte, ("PERSON",), **options)
        return [(r.start, r.end) for r in res]

    return methode


def methode_actuelle(texte: str, base: list[str]) -> list[tuple[int, int]]:
    return [(d, f) for d, f, t in masquage._reperer(texte) if t == "PERSONNE"]


def methode_base(texte: str, base: list[str]) -> list[tuple[int, int]]:
    trouves = []
    for nom in sorted(base, key=len, reverse=True):
        for m in re.finditer(rf"(?<!\w){re.escape(nom)}(?!\w)", texte, flags=re.IGNORECASE):
            trouves.append((m.start(), m.end()))
    return trouves


def _union(*methodes):
    def f(texte, base):
        return sorted({s for m in methodes for s in m(texte, base)})

    return f


METHODES = {
    "modèle seul": methode_brut,
    "+ filtre « nom propre »": _lexique(lexique=False),
    "+ lexique : rejet des mots communs": _lexique(prenoms=False, inconnus=False),
    "+ lexique : prénoms et noms du dictionnaire": _lexique(inconnus=False),
    "+ lexique : mots inconnus capitalisés": _lexique(),
    "+ texte de l'application retiré": methode_actuelle,
    "base clients seule": methode_base,
    "**retenue** : tout ce qui précède + base clients": _union(methode_actuelle, methode_base),
}


def mesurer(methode, base, exemples) -> dict:
    gold = {True: [0, 0], False: [0, 0]}  # dans_base -> [trouvés, total]
    faux = trouves_total = 0
    for e in exemples:
        golds = [(n["debut"], n["fin"], n["dans_base"]) for n in e["noms"]]
        trouves = methode(e["texte"], base)
        for d, f, dans in golds:
            gold[dans][1] += 1
            if any(_recouvre((d, f), s) * 2 >= f - d for s in trouves):
                gold[dans][0] += 1
        for s in trouves:
            trouves_total += 1
            if not any(_recouvre((d, f), s) > 0 for d, f, _ in golds):
                faux += 1

    def taux(a, b):
        return a / b if b else float("nan")

    return {
        "rappel_base": taux(*gold[True]),
        "rappel_libre": taux(*gold[False]),
        "precision": taux(trouves_total - faux, trouves_total),
        "masques_a_tort": faux,
        "noms_manques": sum(t - a for a, t in gold.values()),
    }


def main() -> int:
    sys.path.insert(0, str(Path(__file__).parent))
    import generer

    generer.prompts_du_projet()  # charge les modules de l'application, comme en production
    nom = next((a.removeprefix("--") for a in sys.argv[1:] if a.startswith("--")), "etalon")
    chemin = jeu(nom)
    base, exemples = charger(chemin)
    print(
        f"{chemin.name} : {len(exemples)} exemples, {sum(len(e['noms']) for e in exemples)} noms\n"
    )
    print("| Méthode | Rappel base | Rappel libre | Précision | Masqués à tort | Noms manqués |")
    print("|---|---|---|---|---|---|")
    for nom, methode in METHODES.items():
        r = mesurer(methode, base, exemples)
        print(
            f"| {nom} | {r['rappel_base']:.1%} | {r['rappel_libre']:.1%} | {r['precision']:.1%} "
            f"| {r['masques_a_tort']} | {r['noms_manques']} |"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
