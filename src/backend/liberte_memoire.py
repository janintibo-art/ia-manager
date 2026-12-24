"""La mémoire par le sens de Liberté : retrouver un souvenir par ce qu'il veut dire, pas seulement par ses mots.

Un petit modèle local transforme chaque texte en une liste de nombres ; deux textes qui parlent de la même
chose ont des listes proches. Ces listes sont gardées dans « vecteurs.json » : ce fichier se refait tout
seul, on peut l'effacer sans rien perdre. Sans ce modèle, Liberté retrouve ses souvenirs par leurs mots.
"""
import base64
import hashlib
import json
import math
import os
import time
from array import array
from operator import mul
from pathlib import Path

import requests

from src.backend import settings

OLLAMA = "http://127.0.0.1:11434"
MODELE = "embeddinggemma"
DIMENSIONS = 256            # les premières dimensions suffisent et le fichier reste petit
LOT = 32


class SensAbsent(Exception):
    """Le modèle de mémoire par le sens n'est pas disponible."""


def modele_sens():
    return str(settings.get("liberte_embed") or MODELE)


def _prefixe(modele, genre):
    nom = modele.lower()
    if "embeddinggemma" in nom:
        return "task: search result | query: " if genre == "question" else "title: none | text: "
    if "nomic" in nom:
        return "search_query: " if genre == "question" else "search_document: "
    return ""


def plonger(textes, genre):
    """Demande au modèle local les nombres de chaque texte. Sur le processeur : la carte reste à son cerveau."""
    modele = modele_sens()
    corps = {"model": modele, "input": [_prefixe(modele, genre) + t[:2000] for t in textes], "truncate": True,
             "keep_alive": "5m", "options": {"num_gpu": 0}}
    try:
        with requests.Session() as session:
            session.trust_env = False
            reponse = session.post(OLLAMA + "/api/embed", json=corps, timeout=(3, 120))
            if reponse.status_code != 200:
                raise SensAbsent(reponse.text[:200])
            vecteurs = reponse.json().get("embeddings")
    except (requests.RequestException, ValueError) as erreur:
        raise SensAbsent(str(erreur)) from erreur
    if not isinstance(vecteurs, list) or len(vecteurs) != len(textes):
        raise SensAbsent("réponse inattendue")
    return vecteurs


def reduire(vecteur):
    """Garde les premières dimensions, sur un octet chacune."""
    v = [float(x) for x in vecteur[:DIMENSIONS]]
    norme = math.sqrt(sum(x * x for x in v)) or 1.0
    return array("b", (max(-127, min(127, round(x / norme * 127))) for x in v))


def proximite(a, b):
    """Entre -1 et 1 : 1 quand deux textes veulent dire la même chose."""
    na, nb = math.sqrt(sum(map(mul, a, a))), math.sqrt(sum(map(mul, b, b)))
    return sum(map(mul, a, b)) / (na * nb) if na and nb and len(a) == len(b) else 0.0


class Sens:
    """Le carnet des vecteurs. Tout échec le met en veille quelques minutes, sans jamais bloquer Liberté."""

    def __init__(self, plonge=plonger, fichier=None):
        self.plonge, self.fichier = plonge, Path(fichier) if fichier else None
        self.v, self.questions = {}, {}
        self.repos, self.change, self.erreur = 0.0, False, ""
        self.charger()

    @staticmethod
    def cle(texte):
        return hashlib.sha1(texte.encode("utf-8", "replace")).hexdigest()[:16]

    def charger(self):
        if self.fichier is None or not self.fichier.exists():
            return
        try:
            donnees = json.loads(self.fichier.read_text(encoding="utf-8"))
            if donnees.get("modele") == modele_sens() and donnees.get("dimensions") == DIMENSIONS:
                self.v = {cle: array("b", base64.b64decode(code)) for cle, code in donnees["v"].items()}
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            self.v = {}         # ce n'est qu'un carnet : il se refera

    def sauver(self, vivants=None):
        """Écrit le carnet s'il a changé. « vivants » : les textes encore utiles, le reste est oublié."""
        if self.fichier is None:
            return
        if vivants is not None:
            cles = {self.cle(t) for t in vivants}
            if len(self.v) > len(cles) + 200:
                self.v = {cle: v for cle, v in self.v.items() if cle in cles}
                self.change = True
        if not self.change:
            return
        try:
            temporaire = self.fichier.with_name(self.fichier.name + ".nouveau")
            temporaire.write_text(json.dumps({
                "modele": modele_sens(), "dimensions": DIMENSIONS,
                "v": {cle: base64.b64encode(v.tobytes()).decode("ascii") for cle, v in self.v.items()}}),
                encoding="utf-8")
            os.replace(temporaire, self.fichier)
            self.change = False
        except OSError:
            pass

    def disponible(self):
        return self.plonge is not None and time.monotonic() >= self.repos

    def _demander(self, textes, genre):
        try:
            return [reduire(v) for v in self.plonge(textes, genre)]
        except SensAbsent as erreur:
            self.repos, self.erreur = time.monotonic() + 300, str(erreur)
            raise

    def connus(self, textes):
        return sum(self.cle(t) in self.v for t in textes)

    def apprendre(self, textes, budget=None, arret=lambda: False):
        """Calcule les vecteurs manquants, « budget » au plus. Rend False si le modèle n'est pas là."""
        if not self.disponible():
            return False
        manquants = list(dict.fromkeys(t for t in textes if t and self.cle(t) not in self.v))[:budget]
        try:
            for debut in range(0, len(manquants), LOT):
                if arret():
                    break
                lot = manquants[debut:debut + LOT]
                for texte, vecteur in zip(lot, self._demander(lot, "texte")):
                    self.v[self.cle(texte)] = vecteur
                    self.change = True
        except SensAbsent:
            return False
        return True

    def proches(self, question, textes, budget=None):
        """La proximité de chaque texte avec la question (None pour un texte pas encore connu).

        Rend None si la mémoire par le sens n'est pas disponible."""
        question = str(question).strip()
        if not question or not textes or not self.apprendre(textes, budget):
            return None
        try:
            q = self.questions.get(question)
            if q is None:
                q = self._demander([question], "question")[0]
                if len(self.questions) > 40:
                    self.questions.clear()
                self.questions[question] = q
        except SensAbsent:
            return None
        return [proximite(q, self.v[c]) if c in self.v else None for c in map(self.cle, textes)]

    def paires(self, textes, nouveaux, seuil, maximum=6):
        """Parmi les textes, ceux qui disent presque la même chose qu'un texte nouveau (donné par son rang) :
        (i, j, proximité), les plus proches d'abord."""
        vecteurs = [self.v.get(self.cle(t)) for t in textes]
        trouvees = {}
        for i in nouveaux:
            if vecteurs[i] is None:
                continue
            for j, autre in enumerate(vecteurs):
                if j != i and autre is not None and (min(i, j), max(i, j)) not in trouvees:
                    p = proximite(vecteurs[i], autre)
                    if p >= seuil:
                        trouvees[(min(i, j), max(i, j))] = p
        return sorted(((i, j, p) for (i, j), p in trouvees.items()), key=lambda x: -x[2])[:maximum]
