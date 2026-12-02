"""Lexique du français et de l'anglais, pour distinguer un mot courant d'un nom propre.

Les dictionnaires Hunspell du système (`fr_FR.dic`, `en_US.dic`, avec leurs règles `.aff`) donnent les
radicaux et les règles de flexion : « traduis » est reconnu comme forme de « traduire ». Pour le
français, chaque entrée porte sa nature (`po:prn` prénom, `po:patr` nom de famille, `po:nom`, `po:adj`,
`po:v…`). Un mot est :

- **nom** : l'entrée avec cette casse est un prénom ou un nom de famille (« Laure », « Dupont ») ;
- **commun** : le mot, ou le radical dont il est une forme, existe en minuscules (« Traduis ») ;
- **connu** : l'entrée existe avec cette casse sans être un nom de personne (« Paris ») ;
- **inconnu** : absent des deux dictionnaires, donc probablement un nom propre (« Okafor »).
"""

from __future__ import annotations

import logging
import os
import re
import unicodedata
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

journal = logging.getLogger(__name__)

DOSSIERS = ("/usr/share/hunspell", "/usr/share/myspell", "/usr/share/myspell/dicts")
NOMS_DE_PERSONNE = {"prn", "patr"}
LISTES_ANGLAISES = ("/usr/share/dict/american-english", "/usr/share/dict/words")


# Orthographe britannique -> américaine : le dictionnaire anglais du système est américain.
VARIANTES_BRITANNIQUES = (
    ("isation", "ization"),
    ("isations", "izations"),
    ("ise", "ize"),
    ("ised", "ized"),
    ("ises", "izes"),
    ("ising", "izing"),
    ("yse", "yze"),
    ("ysed", "yzed"),
    ("our", "or"),
    ("ours", "ors"),
    ("oured", "ored"),
    ("ogue", "og"),
    ("tre", "ter"),
    ("tres", "ters"),
    ("lling", "ling"),
    ("lled", "led"),
    ("ence", "ense"),
    ("ae", "e"),
)


def variantes_americaines(mot: str):
    for britannique, americain in VARIANTES_BRITANNIQUES:
        if mot.endswith(britannique) or (britannique == "ae" and "ae" in mot):
            yield (
                mot.replace("ae", "e")
                if britannique == "ae"
                else mot[: -len(britannique)] + americain
            )


def sans_accent(mot: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", mot.lower()) if not unicodedata.combining(c)
    )


def _chemin(nom: str) -> Path | None:
    for dossier in filter(None, [os.environ.get("EXEMPLIA_DICTIONNAIRES", ""), *DOSSIERS]):
        chemin = Path(dossier) / nom
        if chemin.exists():
            return chemin
    return None


def _lignes(chemin: Path):
    with chemin.open(encoding="utf-8", errors="replace") as f:
        yield from (ligne.rstrip("\n") for ligne in f)


class Dictionnaire:
    """Un dictionnaire Hunspell : radicaux, drapeaux, et règles de suffixes."""

    def __init__(self, dic: Path, aff: Path | None) -> None:
        self.mode = "ASCII"
        self.suffixes: dict[str, list[tuple[str, str, re.Pattern]]] = defaultdict(list)
        if aff is not None:
            self._regles(aff)
        self.entrees: dict[str, tuple[set[str], set[str]]] = {}
        self.par_forme_nue: dict[str, list[str]] = defaultdict(list)
        for ligne in list(_lignes(dic))[1:]:
            mot, _, reste = ligne.partition(" ")
            mot, _, drapeaux = mot.partition("/")
            if mot:
                tags = {t[3:] for t in reste.split() if t.startswith("po:")}
                ancien = self.entrees.get(mot, (set(), set()))
                ancien[0].update(self._drapeaux(drapeaux))
                ancien[1].update(tags)
                self.entrees[mot] = ancien

    def _drapeaux(self, texte: str) -> set[str]:
        if self.mode == "long":
            return {texte[i : i + 2] for i in range(0, len(texte), 2)}
        if self.mode == "num":
            return set(texte.split(","))
        return set(texte)

    def _regles(self, aff: Path) -> None:
        for ligne in _lignes(aff):
            champs = ligne.split()
            if champs[:1] == ["FLAG"] and len(champs) > 1:
                self.mode = champs[1]
            elif champs[:1] == ["SFX"] and len(champs) >= 5:
                _, drapeau, enlever, ajouter, condition = champs[:5]
                ajouter = ajouter.split("/")[0]
                self.suffixes["" if ajouter == "0" else ajouter].append(
                    (drapeau, "" if enlever == "0" else enlever, re.compile(condition + "$"))
                )

    def _indexer(self) -> None:
        for mot in self.entrees:
            self.par_forme_nue[sans_accent(mot)].append(mot)
        self.suffixes_nus: dict[str, list[tuple[str, str, re.Pattern]]] = defaultdict(list)
        for ajout, regles in self.suffixes.items():
            for drapeau, enlever, condition in regles:
                self.suffixes_nus[sans_accent(ajout)].append((drapeau, enlever, condition))

    def contient_sans_accent(self, mot: str) -> bool:
        """Le mot, écrit sans accents, est un radical ou une forme fléchie d'un mot accentué
        (« acces » pour « accès », « caracteres » pour « caractères »)."""
        if not self.par_forme_nue:
            self._indexer()
        nu = sans_accent(mot)
        for i in range(len(nu) + 1):
            for drapeau, enlever, condition in self.suffixes_nus.get(nu[i:], ()):
                for radical in self.par_forme_nue.get(nu[:i] + sans_accent(enlever), ()):
                    if drapeau in self.entrees[radical][0] and condition.search(radical):
                        return True
        return any(r for r in self.par_forme_nue.get(nu, ()))

    def contient(self, mot: str) -> bool:
        """Le mot est un radical, ou une forme obtenue par une règle de suffixe."""
        if mot in self.entrees:
            return True
        for i in range(len(mot) + 1):
            for drapeau, enlever, condition in self.suffixes.get(mot[i:], ()):
                radical = mot[:i] + enlever
                if (
                    radical in self.entrees
                    and drapeau in self.entrees[radical][0]
                    and condition.search(radical)
                ):
                    return True
        return False


class Lexique:
    def __init__(self) -> None:
        fr_dic, en_dic = _chemin("fr_FR.dic"), _chemin("en_US.dic")
        self.disponible = fr_dic is not None
        self.fr = (
            Dictionnaire(fr_dic, _chemin("fr_FR.aff") or _chemin("fr.aff")) if fr_dic else None
        )
        self.en = Dictionnaire(en_dic, _chemin("en_US.aff")) if en_dic else None
        self.anglais: set[str] = set()
        for chemin in LISTES_ANGLAISES:
            if Path(chemin).exists():
                # Seuls les mots écrits en minuscules : les capitalisés de la liste sont des noms propres.
                self.anglais = {
                    m for m in map(str.strip, _lignes(Path(chemin))) if m.isalpha() and m.islower()
                }
                break
        if not self.disponible:
            journal.warning("Dictionnaire français introuvable : lexique désactivé")

    def _commun(self, mot: str) -> bool:
        """Le mot, en minuscules, existe comme mot courant (et non comme nom de personne)."""
        for dico in (self.fr, self.en):
            if dico is None:
                continue
            if mot in dico.entrees and dico.entrees[mot][1] & NOMS_DE_PERSONNE:
                continue
            if dico.contient(mot):
                return True
        return False

    def est_commun(self, mot: str) -> bool:
        return self._commun(mot.lower())

    def est_anglais_seul(self, mot: str) -> bool:
        """Le mot existe en anglais et pas en français : le texte autour est de l'anglais, où les
        règles de voisinage du français ne valent pas."""
        bas = mot.lower()
        anglais = bas in self.anglais or (self.en is not None and self.en.contient(bas))
        return anglais and not (self.fr is not None and self.fr.contient(bas))

    def est_commun_hors_lieu(self, mot: str) -> bool:
        """Mot courant du dictionnaire, hors les noms de lieux écrits avec une capitale (« colis »
        oui ; « bordeaux », que le dictionnaire connaît aussi comme couleur et comme ville, non)."""
        bas = mot.lower()
        titre = self.fr.entrees.get(bas.capitalize(), (set(), set())) if self.fr else (set(), set())
        if "npr" in titre[1]:
            return False
        return self._commun(bas)

    def est_mot(self, mot: str) -> bool:
        """Le mot existe : mot courant des deux langues, accentué ou non."""
        bas = mot.lower()
        return (
            self._commun(bas)
            or bas in self.anglais
            or (self.fr is not None and self.fr.contient_sans_accent(bas))
            or any(v in self.anglais or self._commun(v) for v in variantes_americaines(bas))
        )

    def classer(self, forme: str, lemme: str = "") -> str:
        # « DUPONT » se cherche comme « Dupont ».
        titre = forme.capitalize() if forme.isupper() else forme
        if self.fr and self.fr.entrees.get(titre, (set(), set()))[1] & NOMS_DE_PERSONNE:
            return "nom"
        if self._commun(forme.lower()):
            return "commun"
        return "connu" if self.fr and titre in self.fr.entrees else "inconnu"


@lru_cache
def lexique() -> Lexique:
    return Lexique()
