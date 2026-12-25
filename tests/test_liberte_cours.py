"""Le cours de code de Liberté et son outil « essayer » (v192).

Ce qu'il écrit ne tourne que dans son espace d'essai (tests/test_liberte_essai.py). Ici : chaque exercice de son
cours a un corrigé qui passe et refuse une réponse fausse, sa progression est tenue comme prévu, ses programmes
sont gardés comme des textes que rien ne lance, et tout se ferme quand Tibo ferme son espace d'essai.
"""
import ast
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from src.backend import cours_de_code as lecons
from src.backend import liberte as lib
from src.backend import liberte_cours as cours
from src.backend import liberte_dehors as dehors
from src.backend import liberte_ecole as ecole
from src.backend import liberte_essai as essai
from src.backend import liberte_essai_fonctions as fonctions
from src.backend import liberte_essai_gardien as gardien
from src.backend import liberte_memoire as memoire
from src.backend import liberte_niveaux as niveaux
from test_liberte import FauxModele, HasardChoisi, demande_outil, faux_sens, reponse_finale

COMPTER = "for i in range(1, 4):\n    print(i)"
SEUL = {"pensee": "J'ai envie d'essayer.", "lieu": "caillou", "humeur": 1, "energie": 0, "mot_humeur": "appliqué"}


def exercice(ident):
    """(numéro de l'étape, l'étape, numéro dans l'étape, l'exercice) pour cet exercice du cours."""
    return next(x for x in cours.EXERCICES if x[3]["id"] == ident)


class CoursTests(unittest.TestCase):
    def setUp(self):
        self.reglages = {"liberte_contexte": 8192}
        faux = patch.multiple(lib.settings, get=lambda cle: self.reglages.get(cle, ""), set=self.reglages.__setitem__)
        faux.start()
        self.addCleanup(faux.stop)
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        self.dehors = Path(temporaire.name)
        self.maison = self.dehors / "Liberte"
        self.maison.mkdir()
        self.modele = FauxModele()
        self.esprit = lib.Esprit(appel=self.modele, hasard=HasardChoisi(.9), maison=self.maison,
                                 sens=memoire.Sens(faux_sens))
        self.programmes, self.etat = self.esprit.programmes, self.esprit.e["cours"]
        self.partis, self.vues = [], []
        faux = patch.object(dehors, "lancer", self.lanceur)
        faux.start()
        self.addCleanup(faux.stop)

    def lanceur(self, fiche, texte=None, prepare=None):
        self.partis.append((fiche["nom"], texte, list(prepare) if prepare else None))
        return ""

    def accord(self, demande, arret):
        self.vues.append(demande["texte"])
        return "oui"

    def parler(self, texte, *suite):
        self.modele.suite = list(suite)
        return self.esprit.repondre(texte, accord=self.accord)

    def recu(self, appel=-1):
        """Ce que son outil lui a rendu, tel qu'il l'a sous les yeux à cet appel."""
        return self.modele.appels[appel][-1]["content"]

    def outils_proposes(self, appel=-1):
        champs = self.modele.schemas[appel]["properties"]
        return champs["2_outil"]["enum"] if "2_outil" in champs else []

    def coder(self, demande):
        """Son outil, sans passer par une conversation : (ce qu'on lui dit, ce qui s'est fait)."""
        return cours.coder(self.etat, self.programmes, demande, quand=lib.instant())

    def fichiers(self, racine=None):
        racine = racine or self.dehors
        return sorted(str(f.relative_to(racine)).replace(os.sep, "/") for f in racine.rglob("*") if f.is_file())

    def seul(self, *suite, moment=3):
        """Un moment seul, le quatrième d'une série par défaut : celui où son cours de code lui est proposé."""
        self.esprit.e["seul"] = moment
        self.modele.suite = [{**SEUL, **s} if "activite" in s else s for s in suite]
        debut = len(self.modele.appels)
        creation = self.esprit.vivre_seul()
        return creation, self.modele.appels[debut:], self.modele.schemas[debut:]

    # ------------------------------------------------------------------ les exercices eux-mêmes
    def test_chaque_exercice_a_un_corrige_qui_passe_et_refuse_une_reponse_fausse(self):
        self.assertEqual((len(lecons.ETAPES), len(cours.EXERCICES)), (19, 53))
        idents = [x[3]["id"] for x in cours.EXERCICES]
        self.assertEqual(len(set(idents)), len(idents))
        self.assertEqual(len({etape["id"] for etape in lecons.ETAPES}), len(lecons.ETAPES))
        for n, etape, m, x in cours.EXERCICES:
            with self.subTest(exercice=x["id"]):
                reussi, dit, _ = cours.corriger(x, x["corrige"])
                self.assertTrue(reussi, dit)
                # Ni un programme vide de sens, ni l'énoncé recopié, ni une fonction qui ne rend rien ne passent.
                for faux in ("x = 1", "print('Bonjour')", x["enonce"], "def " + x["id"] + "(*a, **k):\n    return None"):
                    self.assertFalse(cours.corriger(x, faux)[0], faux)
                self.assertTrue(x["enonce"].strip() and x["indice"].strip() and x["corrige"].strip())
                self.assertTrue(x["verifs"] or x["affiche"] is not None)
                # L'énoncé ne donne pas le corrigé (sauf quand il s'agit de traduire un autre langage en Python, où
                # des lignes se ressemblent), et tout tient dans la demande à son outil.
                corps = [ligne.strip() for ligne in x["corrige"].split("\n") if len(ligne.strip()) > 25]
                if etape["id"] not in ("javascript", "gdscript", "c"):
                    self.assertFalse([ligne for ligne in corps if ligne in x["enonce"] and "def " not in ligne], x["id"])
                self.assertLess(len("exercice : " + x["corrige"]), cours.LONGUEUR)
                self.assertLess(len(cours.enonce({}, (n, etape, m, x))), 2600)
        # Ses corrigés ne font pas partie de ce qu'il peut lire de son programme.
        self.assertNotIn("cours_de_code.py", [fichier[0] for fichier in ecole.FICHIERS])
        self.assertNotIn("cours_de_code", "".join(m["texte"] for m in ecole.commune().morceaux
                                                  if m["fichier"] != "liberte_cours.py"))
        self.assertNotIn(exercice("bissextile")[3]["corrige"].strip(), "".join(m["texte"] for m in ecole.commune().morceaux))

    def test_une_reponse_est_jugee_sur_ce_que_l_exercice_demande(self):
        def juge(ident, source):
            return cours.corriger(exercice(ident)[3], source)[:2]
        # Le bon résultat, écrit tout fait, ne suffit pas quand l'exercice demande le calcul.
        self.assertEqual(juge("secondes", "secondes = 86400\nprint(secondes)"), (
            False, "Ton programme tourne, mais cet exercice demande de te passer de « 86400 » : ne l'écris nulle part, "
                   "même dans un commentaire."))
        self.assertEqual(juge("secondes", "secondes = 24 * 60 * 60\nprint(secondes)"), (True, "Les 2 vérifications passent."))
        self.assertEqual(juge("bonjour", 'nom = "Tibo"\nprint("Bonjour Tibo")')[1],
                         "Ton programme tourne, mais il manque quelque chose à l'exercice : sers-toi de la variable nom "
                         "pour afficher.")
        self.assertEqual(juge("bonjour", 'nom = "Tibo"\nprint("Salut", nom)')[1],
                         "Ton programme devrait afficher exactement :\nBonjour Tibo\net il affiche :\nSalut Tibo")
        self.assertEqual(juge("bonjour", 'nom = "Tibo"\nnom')[1],
                         "Ton programme devrait afficher exactement :\nBonjour Tibo\net il affiche :\n(rien : il manque "
                         "un print)")
        # Une fonction qui affiche au lieu de rendre, un nom qui n'est pas celui demandé, une erreur en route.
        self.assertEqual(juge("double", "def double(n):\n    print(n * 2)")[1],
                         "double(4) devrait rendre 8, et ton programme rend None.")
        self.assertEqual(juge("double", "def doubler(n):\n    return n * 2")[1],
                         "L'exercice a calculé double(4), et cela s'est arrêté :\nNameError: name 'double' is not "
                         "defined\n(Ce nom n'existe pas à cet endroit : souvent une faute de frappe, ou une variable qui "
                         "n'a pas encore reçu de valeur.)\nL'exercice attend une fonction ou une variable qui porte "
                         "exactement ce nom.")
        arrete = juge("double", "def double(n):\n    return n * 2\nprint(double(4))\nprint(1 / 0)")
        self.assertEqual(arrete, (False, "Ton programme s'est arrêté avant la fin.\nLigne 4 : print(1 / 0)\n"
                                         "ZeroDivisionError: division by zero\n(Une division par zéro.)\nAvant de "
                                         "s'arrêter, il avait affiché :\n8"))
        # Une variable n'a pas la bonne valeur : on lui dit laquelle. True n'est pas 1, une liste n'est pas un tuple.
        self.assertEqual(juge("partage", "billes = 47\npar_boite = 6\nboites = billes // par_boite\nreste = billes % 5")[1],
                         "La variable reste devrait valoir 5, et elle vaut 2.")
        self.assertEqual([cours.pareil(a, b) for a, b in ((1, True), (1, 1.0), ([1], (1,)), (.1 + .2, .3), ("a", "a"),
                                                          ({"a": [1]}, {"a": [1]}), ({"a": 1}, {"a": 2}), (None, 0))],
                         [False, True, False, True, True, True, False, False])
        # Juste, mais trop lent : la recherche par dichotomie ne doit pas parcourir toute la liste.
        lente = "def cherche(triee, valeur):\n    for i in range(len(triee)):\n        if triee[i] == valeur:\n            return i\n    return -1"
        reussi, dit = juge("cherche", lente)
        self.assertFalse(reussi)
        self.assertIn("Le résultat est juste, mais trop lent", dit)
        # Un exercice qui attend un refus : la fonction doit lever l'erreur demandée, pas une autre, pas rien.
        refus = next(x for x in cours.EXERCICES if any(isinstance(v[1], lecons.Refus) for v in x[3]["verifs"]))[3]
        self.assertTrue(cours.corriger(refus, refus["corrige"])[0])
        sans, autre = refus["corrige"].replace("raise ", "return "), refus["corrige"].replace("raise ValueError(", "raise TypeError(")
        self.assertEqual(len({sans, autre, refus["corrige"]}), 3)
        self.assertIn("devrait être refusé par une erreur ValueError (raise ValueError(…)), et ta fonction a rendu",
                      cours.corriger(refus, sans)[1])
        self.assertIn("devrait lever ValueError, et voici ce qui est arrivé :\n", cours.corriger(refus, autre)[1])
        self.assertIn("TypeError: un mois va de 1 à 12", cours.corriger(refus, autre)[1])

    # ------------------------------------------------------------------ sa progression
    def test_un_exercice_a_la_fois_un_indice_puis_un_corrige(self):
        self.assertEqual(cours.resume(self.etat), "0 exercice réussi sur 53. Il en est à l'étape 1 sur 19, "
                                                  "« Afficher, retenir, calculer ».")
        dit, fait = self.coder("cours")
        self.assertIsNone(fait)
        self.assertTrue(dit.startswith("Ton cours de code, étape 1 sur 19 : « Afficher, retenir, calculer ». Exercice 1 "
                                       "sur 3 de cette étape (0 réussis sur 53 en tout).\n\nLE RAPPEL DE L'ÉTAPE :\n"))
        self.assertTrue(dit.endswith("\nL'EXERCICE « bonjour » :\n" + exercice("bonjour")[3]["enonce"] + "\n\nPour "
                                     "répondre : le mot « exercice », deux-points, puis ton programme en entier."))
        self.assertNotIn("INDICE", dit)
        self.assertEqual(self.fichiers(), [])                       # lire son exercice ne crée rien
        # Première réponse fausse : ce qui ne va pas, sans indice. Deuxième : l'indice. On lui remontre sa réponse.
        faux = 'nom = "Tibo"\nprint("Salut", nom)'
        dit, fait = self.coder("exercice : " + faux)
        self.assertEqual((fait["reussi"], fait["exercice"], fait["cote"], fait["suite"]), (False, "bonjour", False, ""))
        self.assertEqual(dit, "Pas encore : l'exercice « bonjour » n'est pas réussi.\nTon programme devrait afficher "
                              "exactement :\nBonjour Tibo\net il affiche :\nSalut Tibo\nCorrige ton programme et "
                              "renvoie-le en entier, après le mot « exercice » et deux-points.")
        self.assertIn("\nTA DERNIÈRE RÉPONSE à cet exercice :\n" + faux + "\nCE QUI N'ALLAIT PAS : Ton programme devrait "
                      "afficher exactement :\nBonjour Tibo\net il affiche :\nSalut Tibo\n", self.coder("cours")[0])
        dit, fait = self.coder("exercice : " + faux)
        indice = "UN INDICE : " + exercice("bonjour")[3]["indice"]
        self.assertEqual(fait["suite"], indice)
        self.assertIn("\n" + indice + "\nCorrige ton programme", dit)
        self.assertIn("\n" + indice + "\n", self.coder("cours")[0])
        # Jusqu'à la sixième : là, un corrigé à comprendre, et l'exercice est mis de côté pour plus tard.
        for combien in range(3, cours.ESSAIS):
            dit, fait = self.coder("exercice : " + faux)
            self.assertEqual((fait["cote"], self.etat["essais"]["bonjour"]), (False, combien))
            self.assertNotIn(exercice("bonjour")[3]["corrige"], dit)
        dit, fait = self.coder("exercice : " + faux)
        self.assertEqual((fait["reussi"], fait["cote"], self.etat["cotes"], self.etat["essais"]["bonjour"]),
                         (False, True, ["bonjour"], 0))
        self.assertTrue(dit.endswith("Tu as cherché 6 fois : c'est assez pour aujourd'hui. Voici un corrigé, pour "
                                     "comprendre ce qui te manquait. Tu referas cet exercice plus tard, sans l'avoir "
                                     "sous les yeux.\n" + exercice("bonjour")[3]["corrige"]))
        self.assertEqual(cours.et_ensuite(fait, "Tibo", True), "[Lis ce corrigé, et dis simplement à Tibo ce qui te "
                                                              "manquait. N'écris pas que tu as réussi.]")
        self.assertEqual(self.fichiers(), [])                       # rien de faux n'est gardé parmi ses réussites
        self.assertEqual(cours.suivant(self.etat)[3]["id"], "secondes")
        self.assertIn("L'EXERCICE « secondes »", self.coder("cours")[0])
        # Une réponse juste : gardée dans son atelier, et il passe à la suite. La fin d'une étape se dit.
        dit, fait = self.coder("exercice : secondes = 24 * 60 * 60\nprint(secondes)")
        self.assertEqual((fait["reussi"], fait["exercice"], fait["etape"]), (True, "secondes", None))
        self.assertEqual(dit, "Exercice réussi : « secondes ». Les 2 vérifications passent.\nTon programme a affiché :\n"
                              "86400\n1 exercice réussi sur 53. Tu en es à l'étape 1 sur 19, « Afficher, retenir, "
                              "calculer ».\nAvec le seul mot « cours », tu verras l'exercice suivant.")
        self.assertEqual(self.fichiers(self.maison), ["atelier/programmes/_lisez-moi.txt",
                                                      "atelier/programmes/cours/01 afficher - secondes.txt"])
        garde = (self.maison / "atelier/programmes/cours/01 afficher - secondes.txt").read_text(encoding="utf-8")
        self.assertEqual(garde, "# Exercice « secondes » de son cours de code (étape 1, Afficher, retenir, calculer).\n"
                                "# À l'essai, dans son espace d'essai : réussi le " + time.strftime("%d/%m/%Y") + ".\n"
                                "secondes = 24 * 60 * 60\nprint(secondes)\n")
        dit, fait = self.coder("exercice : " + exercice("partage")[3]["corrige"])
        self.assertTrue(fait["reussi"])
        # L'exercice mis de côté ne revient que lorsque tous les autres sont faits.
        self.assertEqual(cours.suivant(self.etat)[3]["id"], "double")
        for x in cours.EXERCICES:
            if x[3]["id"] not in ("bonjour", "secondes", "partage"):
                self.assertTrue(cours.repondre(self.etat, self.programmes, x, x[3]["corrige"], quand=lib.instant())["reussi"])
        self.assertEqual((cours.suivant(self.etat)[3]["id"], cours.avancement(self.etat)["reussis"]), ("bonjour", 52))
        dit, fait = self.coder("exercice : " + exercice("bonjour")[3]["corrige"])
        self.assertEqual((fait["reussi"], fait["etape"][0], self.etat["reussis"]["bonjour"]["aide"], self.etat["cotes"]),
                         (True, 1, True, []))
        self.assertTrue(dit.endswith("Tu as réussi tous les exercices de l'étape 1, « Afficher, retenir, calculer ». "
                                     "53 exercices réussis sur 53 (dont 1 après avoir lu un corrigé). Tu as fini ton "
                                     "cours de code."))
        self.assertIsNone(cours.suivant(self.etat))
        self.assertEqual(self.coder("cours")[0], "53 exercices réussis sur 53 (dont 1 après avoir lu un corrigé). Tu as "
                                                 "fini ton cours de code.")
        self.assertEqual(len(self.fichiers(self.maison / "atelier/programmes/cours")), 53)
        # Le cours fini, une « réponse » devient un programme à lui.
        dit, fait = self.coder("exercice : print(2 + 2)")
        self.assertEqual((fait["exercice"], fait["garde"]), ("", True))
        self.assertTrue(dit.endswith("Tu as déjà réussi tous les exercices de ton cours : ce programme est gardé comme "
                                     "un programme à toi."))

    def test_ce_qu_il_demande_a_son_outil(self):
        # Rien n'est lancé pour ces demandes : le mode d'emploi, un rappel, sa liste.
        for demande in ("", "aide", "  Aide. "):
            self.assertEqual(self.coder(demande), (
                "Rien n'a été lancé pour l'instant. Voici comment te servir de cet outil : " + cours.description() + ".",
                None))
        self.assertEqual(self.coder("étape 3"), ("Le rappel de l'étape 3, « " + lecons.ETAPES[2]["titre"] + " » :\n"
                                                 + lecons.ETAPES[2]["rappel"], None))
        self.assertEqual(self.coder("liste"), ("Tu n'as encore gardé aucun programme à toi. 0 exercice réussi sur 53. Tu "
                                               "en es à l'étape 1 sur 19, « Afficher, retenir, calculer ».", None))
        # Une phrase n'est pas un programme : rien n'est lancé, rien n'est gardé.
        for demande in ("Je voudrais écrire un programme qui compte", "Mon essai : je ne sais pas encore quoi écrire"):
            dit, fait = self.coder(demande)
            self.assertEqual((fait, dit.startswith("Rien n'a été lancé : je n'ai trouvé aucun programme")), (None, True))
        self.assertEqual(self.fichiers(), [])
        # Les façons qu'a un petit modèle d'écrire son programme : toutes donnent le même programme, bien décalé.
        for demande in ("Compter : " + COMPTER, "Compter :\n" + COMPTER, "Compter\n" + COMPTER,
                        "Titre : Compter : " + COMPTER, "« Compter » :\n```python\n" + COMPTER + "\n```",
                        "Compter : " + COMPTER.replace("\n", "\\n"), "Compter :\n\t" + COMPTER.replace("\n", "\n\t"),
                        "Compter : " + COMPTER.replace("\n", "\r\n")):
            dit, fait = self.coder(demande)
            self.assertEqual((fait["titre"], fait["source"], fait["vu"], fait["reussi"]), ("Compter", COMPTER, "1\n2\n3", True),
                             demande)
        self.assertEqual(cours.titre_et_programme("total: int = 0\nprint(total)"), ("", "total: int = 0\nprint(total)"))
        for source in ("for i in range(3): print(i)", "while True: break", "try:\n    print(1 / 0)\nexcept ZeroDivisionError:\n"
                       "    print('zéro')", "if True: print(1)", "else: print(2)", "pass\nprint(3)", "print\n(4)"):
            self.assertEqual(cours.titre_et_programme(source), ("", source), source)
        self.assertEqual(self.coder("def carre(n):\n    return n * n\nprint(carre(3))")[1]["titre"], "carre")
        self.assertEqual(self.coder("print(2 + 2)")[1]["titre"], "Programme")
        # Un vrai modèle a écrit le nom de son outil à la place d'un titre : ce n'en est pas un.
        for tete in ("essayer", "Essayer ", "« essayer »", "demande", "Python"):
            self.assertEqual(cours.titre_et_programme(tete + ": total = 0\nprint(total)"), ("", "total = 0\nprint(total)"))
        self.assertEqual(self.coder("essayer: def triple(n):\n    return n * 3\nprint(triple(2))")[1]["titre"], "triple")
        # Rien n'est corrigé à sa place : une faute de décalage reste une faute, et on lui montre la ligne.
        dit, fait = self.coder("Faute : for i in range(3):\nprint(i)")
        self.assertEqual((fait["reussi"], fait["garde"]), (False, True))
        self.assertIn("Ton programme « Faute » s'est arrêté dans ton espace d'essai.\nLigne 2 : print(i)\n", dit)
        self.assertTrue(dit.endswith("Il est gardé dans ton atelier, avec tes programmes.\nCorrige-le et relance-le : "
                                     "renvoie son titre, deux-points, puis le programme en entier."))
        # Sans print, on lui dit pourquoi il ne voit rien.
        self.assertIn("sans rien afficher : ajoute un print pour voir un résultat.", self.coder("Muet : a = 2 + 2")[0])
        # Un programme à lui qui réussit au passage l'exercice où il en est : cela compte, et on le lui dit.
        dit, fait = self.coder("Mon salut : " + exercice("bonjour")[3]["corrige"])
        self.assertEqual((fait["titre"], fait["exercice"], "bonjour" in self.etat["reussis"]), ("Mon salut", "bonjour", True))
        self.assertIn("\nEt ce programme réussit l'exercice « bonjour » de ton cours de code. 1 exercice réussi sur 53.", dit)
        # Le nom de l'exercice comme titre : c'est une réponse à l'exercice.
        self.assertEqual(self.coder("secondes : secondes = 24 * 60 * 60\nprint(secondes)")[1]["exercice"], "secondes")
        # Sa liste, et un programme relu par son titre, aux majuscules et aux accents près.
        dit, fait = self.coder("liste")
        self.assertTrue(dit.startswith("Tes programmes, du plus récent au plus ancien : « Mon salut » ("))
        self.assertEqual([p["titre"] for p in self.programmes.liste()], ["Mon salut", "Muet", "Faute", "triple", "Programme",
                                                                         "carre", "Compter"])
        self.assertEqual(self.coder("COMPTER"), ("Voici ton programme « Compter », tel que tu l'avais écrit :\n" + COMPTER
                                                 + "\nPour le changer, redonne son titre, deux-points, puis le programme "
                                                   "en entier.", None))

    def test_le_nom_de_l_exercice_n_est_pas_une_ligne_de_son_programme(self):
        """Vu avec un vrai modèle : « exercice: secondes », puis son programme en dessous. Ce nom tout seul sur la
        première ligne lui valait une NameError à la ligne 1, pour un programme juste."""
        faux, juste = 'nom = "Tibo"\nprint("Salut", nom)', exercice("bonjour")[3]["corrige"]
        for debut in ("exercice: bonjour\n", "exercice : « bonjour » :\n", "exercice:\nbonjour\n", "exercice: bonjour: ",
                      "Exercice : Mon essai\n", "exercice: python:\n", "exercice: bonjour\n\n", "exercice: essayer: bonjour\n"):
            self.etat.pop("essais", None)
            dit, fait = self.coder(debut + faux)
            self.assertEqual((fait["exercice"], fait["source"]), ("bonjour", faux), debut)
            self.assertIn("et il affiche :\nSalut Tibo\n", dit, debut)
        self.assertEqual(self.coder("exercice: bonjour\n```python\n" + juste + "```")[1]["reussi"], True)
        self.assertEqual(self.etat["reussis"]["bonjour"]["essais"], 2)
        # Rien d'un vrai programme n'est pris pour un titre : chaque corrigé du cours reste entier.
        for _, _, _, x in cours.EXERCICES:
            self.assertEqual(cours.reponse(x["corrige"]), cours.propre(x["corrige"]), x["id"])
            self.assertEqual(cours.reponse("exercice : " + x["corrige"]), cours.propre(x["corrige"]), x["id"])
        # Un programme à lui, lui, ne perd que son titre : ce qui suit est son programme, erreur comprise.
        dit, fait = self.coder("Essai : compteur\ncompteur = 1\nprint(compteur)")
        self.assertEqual((fait["titre"], fait["source"], fait["reussi"]), ("Essai", "compteur\ncompteur = 1\nprint(compteur)", False))
        self.assertIn("Ligne 1", dit)
        # Le nom de l'outil écrit devant son titre : le titre est quand même trouvé.
        self.assertEqual(cours.titre_et_programme("essayer: Table de 7:\n" + COMPTER), ("Table de 7", "\n" + COMPTER))
        self.assertEqual(cours.titre_et_programme("essayer: " + COMPTER), ("", COMPTER))
        self.assertEqual(cours.reponse(None), "")

    # ------------------------------------------------------------------ ses programmes, gardés comme des textes
    def test_ses_programmes_sont_des_textes_que_rien_ne_lance(self):
        dit, fait = self.coder("Compter : " + COMPTER)
        self.assertEqual(self.fichiers(), ["Liberte/atelier/programmes/Compter.txt", "Liberte/atelier/programmes/_lisez-moi.txt"])
        fichier = self.maison / "atelier/programmes/Compter.txt"
        self.assertEqual(fichier.read_bytes().decode("utf-8"),
                         "# « Compter », un programme écrit par Liberté le " + time.strftime("%d/%m/%Y") + ".\n# À l'essai, "
                         "dans son espace d'essai : il a tourné jusqu'au bout.\n" + COMPTER + "\n")
        self.assertIn("Aucun de ces fichiers n'est exécuté par votre ordinateur", (fichier.parent / "_lisez-moi.txt")
                      .read_text(encoding="utf-8"))
        # Le même titre remplace sa version d'avant : c'est ainsi qu'il se corrige.
        self.coder("Compter : print(1 / 0)")
        self.assertIn("il s'est arrêté (ZeroDivisionError, ligne 1).\nprint(1 / 0)\n", fichier.read_text(encoding="utf-8"))
        self.assertEqual(len(self.programmes.liste()), 1)
        # Si quelqu'un d'autre a touché au fichier entre-temps, il n'est pas écrasé : le sien prend un numéro.
        fichier.write_text("# retouché par Tibo\nprint('bonjour')\n", encoding="utf-8")
        self.assertEqual(self.coder("Compter : " + COMPTER)[1]["titre"], "Compter 2")
        self.assertEqual(fichier.read_text(encoding="utf-8"), "# retouché par Tibo\nprint('bonjour')\n")
        self.assertEqual(self.coder("compter : print(3)")[1]["titre"], "Compter 2")
        self.assertTrue((fichier.parent / "Compter 2.txt").read_text(encoding="utf-8").endswith("\nprint(3)\n"))
        self.assertEqual(sorted(p["titre"] for p in self.programmes.liste()), ["Compter", "Compter 2"])
        # Un titre n'est jamais un chemin, et tout reste des .txt dans ce dossier.
        for titre in ("../../dehors", "..\\..\\dehors", "C:\\Windows\\x", "/etc/passwd", "a/b", "essai.py", "essai.exe"):
            fait = self.coder(titre + " : print(1)")[1]
            self.assertTrue(fait is None or fait["garde"], titre)
        for titre in ("../../dehors", "..\\..\\dehors", "/etc/passwd", "C:\\Windows\\x", "a/b/c", "essai.py", "CON", ""):
            fait = cours.essayer(self.etat, self.programmes, titre, "print(1)", quand=lib.instant())     # son titre, seul
            self.assertTrue(fait["garde"] and "/" not in fait["titre"] and "\\" not in fait["titre"], titre)
        siens = self.fichiers()
        self.assertTrue(all(f.startswith("Liberte/atelier/programmes/") and f.endswith(".txt") for f in siens), siens)
        self.assertEqual(len([f for f in siens if f.count("/") != 3]), 0, siens)
        # Chaque fichier porte l'heure à laquelle il l'a écrit, à lui : c'est elle qui range sa liste.
        hier = lib.instant() - 86400
        cours.essayer(self.etat, self.programmes, "Hier", "print(1)", quand=hier)
        self.assertEqual((self.programmes.liste()[-1]["titre"], round(self.programmes.liste()[-1]["t"], 2)), ("Hier", round(hier, 2)))
        # Ce ne sont pas des œuvres de son atelier : aucun logiciel prêté ne peut les recevoir.
        self.assertEqual(self.esprit.atelier.oeuvres(), [])
        (self.dehors / "notes.exe").write_bytes(b"MZ")
        self.reglages["liberte_logiciels"] = [{"nom": "Bloc-notes", "chemin": str(self.dehors / "notes.exe")}]
        with self.esprit.porte.devant(self.accord):
            for demande in ("Bloc-notes avec Compter", "Bloc-notes avec Compter.txt", "Bloc-notes avec programmes/Compter",
                            "Bloc-notes avec atelier/programmes/Compter.txt"):
                self.esprit.utiliser("logiciel", demande)
        self.assertEqual([p for p in self.partis if p[1] or p[2]], [])
        self.assertFalse([v for v in self.vues if "Compter" in v])
        # Ce qu'il ne montre pas comme sien : un fichier que son programme n'a pas écrit en .txt, ou caché.
        for nom in ("script.py", "_note.txt", ".secret.txt"):
            (fichier.parent / nom).write_text("print(1)\n", encoding="utf-8")
        self.assertEqual({p["chemin"].suffix for p in self.programmes.liste()}, {".txt"})
        self.assertFalse([p for p in self.programmes.liste() if p["titre"].startswith(("_", ".", "script"))])
        # Au plus MAX_PROGRAMMES : au-delà, on lui dit que ce n'est pas gardé (son essai a quand même eu lieu).
        with patch.object(cours, "MAX_PROGRAMMES", len(list(fichier.parent.glob("*.txt")))):
            dit, fait = self.coder("Un de trop : print(1)")
            self.assertEqual((fait["garde"], fait["vu"]), (False, "1"))
            self.assertTrue(dit.endswith("Il n'a pas pu être gardé dans ton atelier : dis-le à Tibo."))
            self.assertTrue(self.coder("Compter 2 : print(4)")[1]["garde"])     # se corriger reste possible

    @unittest.skipUnless(hasattr(os, "symlink"), "pas de liens ici")
    def test_un_lien_ne_fait_rien_ecrire_ni_lire_ailleurs(self):
        ailleurs = self.dehors / "ailleurs"
        ailleurs.mkdir()
        (ailleurs / "secret.txt").write_text("# le secret de Tibo\n", encoding="utf-8")
        try:
            (self.maison / "atelier").mkdir()
            os.symlink(ailleurs, self.maison / "atelier" / "programmes", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("pas le droit de créer des liens ici")
        dit, fait = self.coder("Compter : " + COMPTER)
        self.assertEqual((fait["garde"], fait["vu"]), (False, "1\n2\n3"))
        self.assertTrue(cours.repondre(self.etat, self.programmes, exercice("bonjour"), exercice("bonjour")[3]["corrige"],
                                       quand=lib.instant())["reussi"])
        self.assertEqual(sorted(f.name for f in ailleurs.iterdir()), ["secret.txt"])
        self.assertEqual((self.programmes.liste(), self.programmes.trouver("secret")), ([], None))
        self.assertNotIn("secret", self.coder("liste")[0])
        # Un fichier de son dossier remplacé par un lien : ni relu, ni écrasé.
        (self.maison / "atelier" / "programmes").unlink()
        self.assertTrue(self.coder("Compter : " + COMPTER)[1]["garde"])
        fichier = self.maison / "atelier/programmes/Compter.txt"
        fichier.unlink()
        os.symlink(ailleurs / "secret.txt", fichier)
        self.assertEqual((self.programmes.liste(), self.programmes.relire({"chemin": fichier, "titre": "Compter"})), ([], ""))
        self.coder("Compter : print(2)")
        self.assertEqual((ailleurs / "secret.txt").read_text(encoding="utf-8"), "# le secret de Tibo\n")
        # Pareil pour une réponse réussie, qui s'écrit toujours sous le même nom.
        reussite = self.maison / "atelier/programmes/cours/01 afficher - secondes.txt"
        reussite.parent.mkdir(exist_ok=True)
        os.symlink(ailleurs / "secret.txt", reussite)
        fait = cours.repondre(self.etat, self.programmes, exercice("secondes"), exercice("secondes")[3]["corrige"],
                              quand=lib.instant())
        self.assertEqual((fait["reussi"], (ailleurs / "secret.txt").read_text(encoding="utf-8")), (True, "# le secret de Tibo\n"))
        self.assertTrue(reussite.is_symlink())

    def test_ce_qui_cherche_a_sortir_est_refuse_et_rien_ne_sort(self):
        avant = self.fichiers()
        for source in ("import os\nprint(os.listdir('.'))", "open('secret.txt', 'w').write('x')",
                       "__import__('subprocess').run(['calc'])", "eval('1 + 1')", "exec('x = 1')",
                       "print(().__class__.__bases__)", "import socket", "while True:\n    pass",
                       "x = 'a' * 10 ** 9", "def f():\n    return f()\nf()"):
            dit, fait = self.coder("Sortir : " + source)
            self.assertEqual((fait["reussi"], bool(fait["probleme"])), (False, True), source)
        self.assertEqual([f for f in self.fichiers() if "/programmes/" not in f], avant)
        self.assertEqual((self.partis, self.vues, self.esprit.e["sorties"]), ([], [], []))

    # ------------------------------------------------------------------ en conversation
    def test_il_code_en_parlant(self):
        r = self.parler("Écris-moi un programme qui compte jusqu'à 3.", demande_outil("essayer", "Compter : " + COMPTER),
                        reponse_finale("Voilà, il compte."))
        self.assertEqual(self.outils_proposes(0)[-3:], ["composer", "construire", "essayer"])
        self.assertEqual(self.modele.schemas[0]["properties"]["3_demande"]["maxLength"], cours.LONGUEUR)
        # Ce que Tibo peut lire de ses étapes ne dit pas « a essayé un programme » quand il n'a fait que regarder.
        self.assertTrue(r["etapes"][-1].startswith("S’est servi de son espace d’essai : Compter : for i in range(1, 4): print"))
        self.assertEqual(lib.VERBES["essayer"], "Il se sert de son espace d’essai…")
        # On parle de code : tout le mode d'emploi est sous ses yeux. Sa consigne dit ce qu'est son espace d'essai.
        self.assertIn("- essayer : " + cours.description() + "\n", self.modele.consignes[0])
        # « Cours de code » contient le nom d'un autre outil : le mode d'emploi de « code » dit que ce n'est pas lui.
        self.assertIn("- code : lire ton propre programme, pour toute question sur ta façon de fonctionner : ta mémoire, "
                      "ton sommeil, tes humeurs, tes outils. Ton cours de code, lui, passe par ton outil « essayer ». "
                      "demande = un nom de fichier ou de fonction, ou ce que tu cherches\n", self.modele.consignes[0])
        self.assertIn("Le code que tu écris toi-même, tu peux l'essayer dans ton espace d'essai, avec ton outil "
                      "« essayer » : un petit Python à part, qui ne sait que calculer et afficher. Rien de ce que tu écris "
                      "ne tourne ailleurs. Quand tu montres du code, dis si tu l'as essayé, et ce que cela a donné.",
                      self.modele.consignes[0])
        self.assertNotIn("ni exécuter du code", self.modele.consignes[0])
        self.assertEqual(self.recu(1), (
            "[Résultat de ton outil « essayer ». Tibo ne le voit pas.]\nTon programme « Compter » a tourné jusqu'au bout "
            "dans ton espace d'essai. Il a affiché :\n1\n2\n3\nIl est gardé dans ton atelier, avec tes programmes.\n[C'est "
            "fait, et c'est essayé. Dis à Tibo ce que tu as écrit et ce que cela a donné, avec tes mots. Si tu lui "
            "montres ton programme, recopie-le tel quel. Si tu as changé quelque chose à un programme qu'on t'avait "
            "donné, dis ce que tu as changé.]"))
        self.assertEqual((r["reponse"], r["rangement"]), ("Voilà, il compte.", [
            {"fait": "coder", "nom": "Compter", "reussi": True, "exercice": ""}]))
        self.assertEqual([(j["genre"], j["txt"]) for j in self.esprit.e["journal"]],
                         [("coder", "« Compter » : il a tourné jusqu'au bout.")])
        # Une erreur, puis sa correction dans la même réponse : il lit la ligne, et il lui reste un essai.
        r = self.parler("Et une division ?", demande_outil("essayer", "Division : a = 10\nb = 0\nprint(a / b)"),
                        demande_outil("essayer", "Division : a = 10\nb = 2\nprint(a / b)"), reponse_finale("Corrigé : 5.0."))
        self.assertEqual(self.recu(-2), (
            "[Résultat de ton outil « essayer ». Tibo ne le voit pas.]\nTon programme « Division » s'est arrêté dans ton "
            "espace d'essai.\nLigne 3 : print(a / b)\nZeroDivisionError: division by zero\n(Une division par zéro.)\nIl "
            "est gardé dans ton atelier, avec tes programmes.\nCorrige-le et relance-le : renvoie son titre, deux-points, "
            "puis le programme en entier.\n[Si tu vois quoi corriger, redemande l'outil « essayer » avec ton programme "
            "corrigé, en entier. Sinon, dis simplement à Tibo où tu bloques.]"))
        self.assertIn("Il a affiché :\n5.0\n", self.recu(-1))
        self.assertEqual([(f["nom"], f["reussi"]) for f in r["rangement"]], [("Division", False), ("Division", True)])
        # Lire son exercice ne lui coûte pas un outil : dans la façon Réfléchi (deux outils par réponse), il le lit,
        # y répond, et peut encore se corriger une fois. Ensuite son programme ne passe pas et il n'a plus d'outil :
        # on ne lui laisse pas dire que cela marche.
        self.reglages["liberte_reflexion"] = "reflechi"
        faux = "exercice : print('Bonjour Tibo')"
        r = self.parler("Où en es-tu de ton cours de code ?", demande_outil("essayer", "cours"), demande_outil("essayer", faux),
                        demande_outil("essayer", faux + "\nprint(1)"), reponse_finale("Pas encore."))
        self.assertTrue(self.recu(-3).endswith(
            "Pour répondre : le mot « exercice », deux-points, puis ton programme en entier.\n[Si tu veux écrire ton "
            "programme maintenant, redemande l'outil « essayer » comme indiqué. Sinon, réponds simplement à Tibo.]"))
        self.assertTrue(self.recu(-2).endswith(
            "[Si tu vois quoi corriger, redemande l'outil « essayer » avec ton programme corrigé, en entier. Sinon, dis "
            "simplement à Tibo où tu bloques.]"))
        self.assertEqual(self.outils_proposes(-1), [])
        self.assertTrue(self.recu(-1).endswith(
            "[Ton programme n'a pas passé, et tu n'as plus d'outil pour cette réponse. Dis-le simplement à Tibo, avec ce "
            "qui n'allait pas : tu pourras le corriger ensuite. N'écris pas que cela marche.]"))
        self.assertEqual(r["rangement"], [{"fait": "coder", "nom": "bonjour", "reussi": False, "exercice": "bonjour"}] * 2)
        self.assertEqual(self.esprit.e["journal"][-1]["genre"], "exercice")
        # Il finit une étape : il s'en souvient.
        for ident in ("bonjour", "secondes", "partage"):
            self.parler("Continue ton cours.", demande_outil("essayer", "exercice : " + exercice(ident)[3]["corrige"]),
                        reponse_finale("C'est fait."))
        self.assertEqual([s["texte"] for s in self.esprit.e["souvenirs"] if s.get("source") == "cours de code"],
                         ["Cours de code : j'ai réussi les exercices de l'étape 1, « Afficher, retenir, calculer » "
                          "(bonjour, secondes, partage)."])
        # Sa demande n'est pas raccourcie avant d'arriver à son outil : un programme entier y tient.
        longue = "Longue : " + "\n".join(f"v{i} = {i} * 2" for i in range(80)) + "\nprint(v79)"
        self.assertTrue(lib.IDEE < len(longue) < cours.LONGUEUR, len(longue))
        self.parler("Un long programme ?", demande_outil("essayer", longue), reponse_finale("Oui."))
        self.assertIn("Il a affiché :\n158\n", self.recu(-1))

    def test_il_prend_un_outil_pour_l_autre(self):
        """Un vrai modèle a demandé « cours » à l'outil « code », qui lit son propre programme : leurs noms se
        ressemblaient trop (« code », « coder »). Aucun nom d'outil n'est plus le début d'un autre, et « code » lui
        montre quand même son exercice, en lui nommant le bon outil : cela ne lui coûte pas un outil de plus."""
        noms = self.esprit.outils_possibles() + ["internet", "logiciel", "mon_dossier", "bibliotheque", "aucun"]
        self.assertIn("essayer", noms)
        self.assertEqual([(a, b) for a in noms for b in noms if a != b and b.startswith(a)], [])
        self.reglages["liberte_reflexion"] = "reflechi"
        r = self.parler("Où en es-tu de ton cours de code ? Fais ton exercice.", demande_outil("code", "cours"),
                        demande_outil("essayer", "exercice : " + exercice("bonjour")[3]["corrige"]), reponse_finale("Fait."))
        recu = self.recu(-2)
        self.assertTrue(recu.startswith(
            "[Résultat de ton outil « code ». Tibo ne le voit pas.]\nTon cours de code ne passe pas par cet outil : "
            "« code » te montre ton propre programme, celui qui te fait vivre. Ton cours, c'est ton outil « essayer ». "
            "Voici quand même ton exercice.\n"), recu)
        self.assertIn("L'EXERCICE « bonjour » :\nRange le texte Tibo", recu)
        self.assertTrue(recu.endswith(
            "Pour y répondre : ton outil « essayer », avec le mot « exercice », deux-points, puis ton programme en "
            "entier.\n[Si tu veux écrire ton programme maintenant, redemande l'outil « essayer » comme indiqué. Sinon, "
            "réponds simplement à Tibo.]"), recu)
        self.assertNotIn("N'utilise un autre outil que si", recu)
        self.assertEqual(r["rangement"], [{"fait": "coder", "nom": "bonjour", "reussi": True, "exercice": "bonjour"}])
        # Une réponse à un exercice donnée à « code » : rien n'est lancé d'ici, il est renvoyé vers le bon outil.
        avant = dict(self.etat["essais"])
        for demande in ("exercice : print(1)", "Exercice: print(1)", "mon exercice : x = 1\nprint(x)", "réponse : print(1)"):
            self.assertEqual(self.esprit.utiliser("code", demande), cours.PAS_ICI + " Redonne-lui ta demande telle quelle.")
        self.assertEqual((self.etat["essais"], len(self.programmes.liste())), (avant, 0))
        for demande in ("cours", "Cours.", "mon cours de code", "exercice", "« exercice »", "exercice suivant"):
            self.assertTrue(self.esprit.utiliser("code", demande).startswith(cours.PAS_ICI + " Voici quand même"), demande)
        # Ce qu'il cherche vraiment dans son propre programme n'est pas renvoyé : son école lui répond.
        for demande in ("mémoire", "comment je dors", "liberte_cours.py", "le cours de mes pensées", "exercices du soir",
                        "liste", "essayer", "suite", "la suite", "suivant", ""):
            self.assertFalse(self.esprit.utiliser("code", demande).startswith(cours.PAS_ICI), demande)
        # Tout son cours réussi : plus d'exercice à lui montrer, et pas de « pour y répondre ».
        for x in cours.EXERCICES:
            self.etat["reussis"][x[3]["id"]] = {"t": 1.0, "essais": 1, "aide": False}
        self.assertNotIn("Pour y répondre", self.esprit.utiliser("code", "cours"))
        # Son espace d'essai fermé : « code » ne l'envoie pas vers un outil qu'il n'a plus.
        self.reglages["liberte_essai"] = "non"
        self.assertFalse(self.esprit.utiliser("code", "cours").startswith(cours.PAS_ICI))

    def test_a_l_etroit_le_rappel_cede_la_place_a_sa_reponse(self):
        """Vu avec un vrai modèle : il lisait son exercice, n'avait plus la place d'un autre outil, et disait seulement
        « je vais le faire ». Lire son exercice doit lui laisser de quoi y répondre dans la même réponse."""
        plein, court = cours.enonce(self.etat), cours.enonce(self.etat, place=1)
        self.assertIn("\nLE RAPPEL DE L'ÉTAPE :\n", plein)
        self.assertNotIn("LE RAPPEL DE L'ÉTAPE", court)
        self.assertIn("\n(Le rappel de cette étape ne tient pas ici : avec la demande « étape 1 », tu peux le lire.)\n\n"
                      "L'EXERCICE « bonjour » :\n", court)
        fin = "\nPour répondre : le mot « exercice », deux-points, puis ton programme en entier."
        juste = len(plein) + cours.RESTE + 120
        self.assertEqual(cours.coder(self.etat, self.programmes, "cours", place=juste)[0], plein + fin)
        self.assertEqual(cours.coder(self.etat, self.programmes, "cours", place=juste - 1)[0], court + fin)
        self.assertEqual(cours.coder(self.etat, self.programmes, "cours", place=1200)[0], court + fin)
        self.assertEqual(cours.coder(self.etat, self.programmes, "cours")[0], plein + fin)      # sans mesure : tout
        juste = len(plein) + cours.RESTE + 400                      # pareil quand il le demande au mauvais outil
        self.assertIn(plein, cours.pas_ici(self.etat, "cours", juste))
        self.assertIn(court, cours.pas_ici(self.etat, "cours", juste - 1))
        self.assertIn(court, cours.pas_ici(self.etat, "cours", 1200))
        self.assertIn(plein, cours.pas_ici(self.etat, "cours"))
        # Les outils qui lui restent quand la place manque : « essayer » seul, et seulement s'il vient de lire.
        tous = ["calculer", "code", "essayer"]
        self.assertEqual(cours.encore(tous, cours.RESTE, True), ["essayer"])
        self.assertEqual(cours.encore(tous, cours.RESTE - 1, True), [])
        self.assertEqual(cours.encore(tous, 1799, False), [])
        self.assertEqual(cours.encore(["calculer", "code"], 1799, True), [])

    def apres_avoir_lu(self, contexte, facon="reflechi", premier="essayer", demande="cours"):
        """Dans une maison neuve, avec cette mémoire de travail : il demande son cours, puis répond à l'exercice si
        l'outil lui est encore proposé. Rend (les outils proposés au deuxième appel, ce qu'il a reçu, réussi ?,
        la longueur demandée au dernier appel)."""
        self.reglages.update(liberte_contexte=contexte, liberte_reflexion=facon)
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        modele = FauxModele()
        esprit = lib.Esprit(appel=modele, hasard=HasardChoisi(.9), maison=Path(temporaire.name),
                            sens=memoire.Sens(faux_sens))
        modele.suite = [demande_outil(premier, demande),
                        demande_outil("essayer", "exercice : " + exercice("bonjour")[3]["corrige"]), reponse_finale("Voilà.")]
        esprit.repondre("Fais l'exercice de ton cours de code.")
        champs = modele.schemas[1]["properties"]
        return (champs["2_outil"]["enum"] if "2_outil" in champs else [], modele.appels[1][-1]["content"],
                "bonjour" in esprit.e["cours"]["reussis"], modele.options[-1]["num_predict"])

    def test_il_lit_son_exercice_et_y_repond_dans_la_meme_reponse(self):
        """Selon la place : rien après la lecture, puis « essayer » seul (sans le rappel, puis avec), puis tout."""
        suite = {c: self.apres_avoir_lu(c) for c in range(4600, 8200, 150)}
        sortes = []
        for c, (outils, recu, reussi, _) in suite.items():
            sorte = "rien" if not outils else "essayer" if outils == ["aucun", "essayer"] else "tout"
            sortes += [sorte] if sorte not in sortes else []
            self.assertEqual(reussi, bool(outils), c)                        # dès que l'outil lui reste, il réussit
            self.assertEqual("LE RAPPEL DE L'ÉTAPE" in recu, "ne tient pas ici" not in recu, c)
            if sorte == "rien":
                self.assertIn("[Tu n'as plus d'outil pour cette réponse : réponds à Tibo avec ce que tu viens de lire, "
                              "et dis-lui que tu n'as encore rien lancé.]", recu)
            else:
                self.assertIn("[Si tu veux écrire ton programme maintenant, redemande l'outil « essayer » comme indiqué.",
                              recu)
            if sorte == "tout":
                self.assertIn("LE RAPPEL DE L'ÉTAPE", recu, c)
        self.assertEqual(sortes, ["rien", "essayer", "tout"])
        seul = [c for c, r in suite.items() if r[0] == ["aucun", "essayer"]]
        self.assertGreaterEqual(len(seul), 3, seul)                         # ce n'est pas un fil : 450 jetons au moins
        self.assertEqual({"LE RAPPEL DE L'ÉTAPE" in suite[c][1] for c in seul}, {True, False})
        # Tout à l'étroit, la place qu'on lui compte est un minimum garanti, pas de la place libre : même après une
        # réponse courte de son outil (sa liste, vide), il n'en redemande pas.
        outils, recu, _, _ = self.apres_avoir_lu(min(suite), demande="liste")
        self.assertEqual((outils, len(recu) < 400), ([], True), recu)
        self.assertEqual(self.apres_avoir_lu(seul[0], demande="liste")[0], ["aucun", "essayer"])
        # Dans la façon Profond, la place de sa réflexion est comptée ailleurs : la règle d'avant reste la règle.
        profond = [self.apres_avoir_lu(c, "profond")[0] for c in range(4600, 8200, 150)]
        self.assertEqual((profond[0], len(profond[-1]) > 2), ([], True))
        self.assertNotIn(["aucun", "essayer"], profond)
        # Par le mauvais outil (« code »), c'est pareil, et rien n'est gardé pour une réflexion sur son programme :
        # il n'en a pas lu.
        outils, recu, reussi, longueur = self.apres_avoir_lu(seul[-1], premier="code")
        self.assertEqual((outils, reussi, longueur), (["aucun", "essayer"], True, 1200))
        self.assertTrue(recu.startswith("[Résultat de ton outil « code ». Tibo ne le voit pas.]\n" + cours.PAS_ICI), recu[:200])

    def test_relire_son_exercice_ne_lui_coute_pas_un_outil(self):
        """Vu avec un vrai modèle, dans la façon Réfléchi (deux outils par réponse) : il demandait son cours à l'outil
        « code », puis redemandait « exercice » sans écrire son programme, et n'avait plus d'outil pour y répondre."""
        self.reglages["liberte_reflexion"] = "reflechi"
        juste, faux = "exercice : " + exercice("bonjour")[3]["corrige"], "exercice : print('Bonjour Tibo')"
        suite = ("\n[Si tu veux écrire ton programme maintenant, redemande l'outil « essayer » comme indiqué. Sinon, "
                 "réponds simplement à Tibo.]")
        r = self.parler("Continue ton cours de code.", demande_outil("code", "cours"), demande_outil("essayer", "exercice"),
                        demande_outil("essayer", faux), demande_outil("essayer", juste), reponse_finale("Réussi."))
        self.assertIn(cours.PAS_ICI + cours.VOICI + "Ton cours de code, étape 1 sur 19", self.recu(-4))
        # Son exercice est déjà sous ses yeux : on ne le lui remontre pas, on lui redit comment y répondre.
        self.assertEqual(self.recu(-3), "[Résultat de ton outil « essayer ». Tibo ne le voit pas.]\n" + cours.DEJA_LU + suite)
        self.assertIn("Pas encore : l'exercice « bonjour » n'est pas réussi.", self.recu(-2))
        self.assertIn("Exercice réussi : « bonjour ».", self.recu(-1))
        self.assertEqual([f["reussi"] for f in r["rangement"]], [False, True])
        self.assertEqual(self.outils_proposes(-1), [])              # deux lectures, deux essais : c'est tout
        # À la réponse suivante, son exercice n'est plus sous ses yeux : on le lui remontre.
        self.parler("Et le suivant ?", demande_outil("essayer", "cours"), demande_outil("essayer", "mon exercice"),
                    reponse_finale("Je l'ai lu."))
        self.assertIn("\nL'EXERCICE « secondes » :\n", self.recu(-2))
        self.assertIn("]\n" + cours.DEJA_LU + "\n[", self.recu(-1))
        # Et à la réponse d'après, ce même exercice n'est plus sous ses yeux : ce qu'un outil a rendu ne se garde pas.
        self.parler("Relis-le.", demande_outil("essayer", "exercice"), reponse_finale("Relu."))
        self.assertIn("\nL'EXERCICE « secondes » :\n", self.recu(-1))
        self.assertEqual(cours.coder(self.etat, self.programmes, "exercice", lu="secondes"), (cours.DEJA_LU, None))
        for lu in ("", "bonjour"):      # rien ne lui a été montré, ou un autre exercice que celui où il en est
            self.assertIn("\nL'EXERCICE « secondes » :\n", cours.coder(self.etat, self.programmes, "exercice", lu=lu)[0])
        self.assertEqual([cours.montre(self.etat, d, "avant") for d in (" Cours. ", "exercice : a = 1", "liste", None)],
                         ["secondes", "avant", "avant", "avant"])
        # Il réussit l'exercice qu'il avait sous les yeux, puis demande son cours : c'est le suivant qu'on lui montre,
        # celui-là n'est pas encore sous ses yeux.
        self.parler("Fais-en deux.", demande_outil("essayer", "cours"),
                    demande_outil("essayer", "exercice : " + exercice("secondes")[3]["corrige"]),
                    demande_outil("essayer", "suite"), demande_outil("essayer", "l'exercice"), reponse_finale("Un de fait."))
        self.assertIn("Exercice réussi : « secondes ».", self.recu(-3))
        self.assertIn("\nL'EXERCICE « partage » :\n", self.recu(-2))
        self.assertIn("]\n" + cours.DEJA_LU + "\n[", self.recu(-1))
        # Deux lectures au plus ne comptent pas : la troisième et la quatrième lui prennent ses deux outils.
        r = self.parler("Lis tout.", demande_outil("essayer", "cours"), demande_outil("essayer", "liste"),
                        demande_outil("essayer", "aide"), demande_outil("essayer", "étape 1"),
                        demande_outil("essayer", "exercice : " + exercice("partage")[3]["corrige"]))
        self.assertEqual((self.outils_proposes(-1), r["rangement"], "partage" in self.etat["reussis"]), ([], [], False))
        # Un autre outil compte toujours, et un programme lancé aussi : rien d'autre que lire son cours n'est offert.
        r = self.parler("Calcule, puis ton cours.", demande_outil("calculer", "2 + 2"), demande_outil("essayer", "cours"),
                        demande_outil("essayer", "Un : print(1)"), demande_outil("essayer", "Deux : print(2)"))
        self.assertEqual((self.outils_proposes(-1), [f["nom"] for f in r["rangement"]]), ([], ["Un"]))
        # Son cours fini, il n'y a plus d'exercice à avoir sous les yeux : on lui dit où il en est.
        for x in cours.EXERCICES:
            self.etat["reussis"].setdefault(x[3]["id"], {"t": 1.0, "essais": 1, "aide": False})
        self.assertEqual(cours.montre(self.etat, "cours", "partage"), "")
        self.assertIn("Tu as fini ton cours de code.", cours.coder(self.etat, self.programmes, "cours", lu="partage")[0])

    def test_apres_avoir_lu_son_exercice_un_programme_sans_titre_y_repond(self):
        """Vu avec un vrai modèle : il redemandait son exercice sans écrire son programme. On lui dit alors d'écrire
        son programme lui-même dans sa demande : envoyé sans titre ni mot « exercice », ce programme est sa réponse."""
        self.reglages["liberte_reflexion"] = "reflechi"
        r = self.parler("Continue ton cours.", demande_outil("essayer", "cours"), demande_outil("essayer", "exercice"),
                        demande_outil("essayer", "print('Bonjour Tibo')"),
                        demande_outil("essayer", exercice("bonjour")[3]["corrige"]), reponse_finale("Réussi."))
        self.assertTrue(cours.DEJA_LU.startswith(cours.PAS_LANCE + " : ta demande ne contenait pas de programme. "))
        self.assertTrue(cours.DEJA_LU.endswith("Écris maintenant ton programme lui-même dans ta demande à cet outil : ses "
                                               "lignes de Python, en entier."))
        self.assertIn("]\n" + cours.DEJA_LU + "\n[Si tu veux écrire ton programme maintenant", self.recu(-3))
        self.assertIn("Pas encore : l'exercice « bonjour » n'est pas réussi.", self.recu(-2))
        self.assertIn("Exercice réussi : « bonjour ».", self.recu(-1))
        self.assertEqual([(f["exercice"], f["reussi"]) for f in r["rangement"]], [("bonjour", False), ("bonjour", True)])
        # Sans l'avoir lu dans cette réponse, un programme sans titre reste un programme à lui : il tourne, il est gardé.
        dit, fait = cours.coder(self.etat, self.programmes, "print('Coucou')")
        self.assertEqual((fait["exercice"], fait["reussi"]), ("", True))
        self.assertIn("a tourné jusqu'au bout dans ton espace d'essai", dit)
        # Avec un titre à lui, même juste après avoir lu son exercice, c'est un programme à lui aussi.
        dit, fait = cours.coder(self.etat, self.programmes, "Mon salut : print('Coucou')", lu="secondes")
        self.assertEqual((fait["titre"], fait["exercice"]), ("Mon salut", ""))
        # Il avait lu un exercice qui n'est plus le sien (réussi depuis) : un programme sans titre est à lui.
        self.assertEqual(cours.coder(self.etat, self.programmes, "print('Salut')", lu="bonjour")[1]["exercice"], "")
        dit, fait = cours.coder(self.etat, self.programmes, "print('Salut')", lu="secondes")
        self.assertEqual((fait["exercice"], fait["reussi"]), ("secondes", False))
        self.assertIn("Pas encore : l'exercice « secondes » n'est pas réussi.", dit)

    def test_quand_il_tourne_en_rond_on_ne_lui_laisse_pas_dire_que_c_est_fait(self):
        """Vu avec un vrai modèle : il a redemandé trois fois son exercice sans écrire son programme, n'a plus eu
        d'outil, et a répondu « j'ai relancé l'exercice et obtenu le résultat attendu ». Rien n'avait tourné."""
        self.reglages["liberte_reflexion"] = "reflechi"
        en_rond = lib.EN_ROND.format(qui="Tibo")
        self.assertIn("rien de plus n'a été fait, et tu n'as plus d'outil pour cette réponse.", en_rond)
        self.assertIn("N'écris pas que tu as fait, lancé ou réussi quelque chose de plus.", en_rond)
        r = self.parler("Continue ton cours de code.", demande_outil("code", "exercice"), demande_outil("essayer", "exercice"),
                        demande_outil("essayer", "exercice"), reponse_finale("Je n'ai pas encore envoyé mon programme."))
        self.assertTrue(self.recu(-1).endswith(
            cours.DEJA_LU + "\n[Si tu veux écrire ton programme maintenant, redemande l'outil « essayer » comme indiqué. "
            "Sinon, réponds simplement à Tibo.]\n" + en_rond), self.recu(-1))
        self.assertNotIn(en_rond, self.recu(-2))            # ce qu'il avait reçu à l'appel d'avant n'est pas réécrit
        self.assertEqual((self.outils_proposes(-1), r["rangement"]), ([], []))
        # Pour tous ses outils : le même calcul redemandé ne donne rien de plus, et on le lui dit.
        self.parler("Combien font 2 et 2 ?", demande_outil("calculer", "2 + 2"), demande_outil("calculer", "2 + 2"),
                    reponse_finale("4."))
        self.assertTrue(self.recu(-1).endswith("\n" + en_rond), self.recu(-1))
        self.assertEqual(self.outils_proposes(-1), [])
        # Un outil demandé sans rien lui demander, au premier appel : il n'a rien reçu, la question reste telle quelle.
        self.parler("Et 3 et 3 ?", demande_outil("calculer", ""), reponse_finale("6."))
        self.assertIn("Et 3 et 3 ?", self.recu(-1))
        self.assertNotIn("redemander", self.recu(-1))
        self.assertEqual(self.outils_proposes(-1), [])

    def test_on_lui_montre_ce_qu_il_a_change_au_programme_qu_on_lui_donne(self):
        """Vu avec un vrai modèle : on lui donne un programme cassé « à essayer et à corriger ». Il corrige la faute en
        le recopiant, sans s'en apercevoir, le lance, et dit qu'il « a parfaitement fonctionné ». Ce n'était pas vrai
        du programme reçu : son outil lui montre maintenant ce qu'il a changé."""
        casse = 'total = 0\nfor n in [1, 2, 3]:\n    total += n\nprint("Total : " + total)'
        repare = casse.replace("+ total)", "+ str(total))")
        message = "Essaie ce programme dans ton espace d'essai, et corrige-le s'il ne marche pas :\n" + casse
        debut = "\nATTENTION : ce programme n'est pas tout à fait celui qu'on t'a donné dans ce message : "
        fin = ". C'est ta version qui a tourné, pas celle du message : dis ce que tu as changé, et pourquoi."
        self.assertEqual(cours.retouches(message, repare), debut + 'là où il y avait « print("Total : " + total) », tu as écrit '
                                                           '« print("Total : " + str(total)) »' + fin)
        # Recopié tel quel, ou un programme à lui : rien à dire. Une ligne commune, ou deux sur six, ne suffisent pas.
        for sien in (casse, casse.replace("\n", "\r\n"), 'print("Bonjour")\nx = 2', "total = 0\nprint(total)",
                     "total = 0\nfor n in [1, 2, 3]:\n    a = n\n    b = a\n    c = b\n    print(c)", ""):
            self.assertEqual(cours.retouches(message, sien), "", sien)
        self.assertEqual(cours.retouches("", repare), "")
        self.assertEqual(cours.retouches(None, None), "")
        # La première ligne changée, une ligne retirée, une ligne ajoutée (la phrase qui suit le programme n'en est pas).
        self.assertEqual(cours.retouches("importt math\nx = 1\ny = 2", "import math\nx = 1\ny = 2"),
                         debut + "là où il y avait « importt math », tu as écrit « import math »" + fin)
        self.assertEqual(cours.retouches("a = 1\nb = 2\nc = 3", "a = 1\nc = 3"), debut + "tu as retiré « b = 2 »" + fin)
        self.assertEqual(cours.retouches("Voici :\n    a = 1\n    b = 2\n    print(a + b)\nMerci !",
                                         "a = 1\nb = 2\nprint(a + b)\nprint('en plus')"),
                         debut + "tu as ajouté « print('en plus') »" + fin)
        # Un décalage réparé se voit aussi, même si la ligne dit la même chose. Un programme donné tout décalé, non.
        self.assertEqual(cours.retouches("for i in range(3):\nprint(i)\nprint('fin')", "for i in range(3):\n    print(i)\nprint('fin')"),
                         debut + "tu as changé le décalage de « print(i) »" + fin)
        self.assertEqual(cours.retouches("    for i in range(3):\n\t    print(i)\n    print('fin')",
                                         "for i in range(3):\n    print(i)\nprint('fin')"), "")
        # Trois changements sont montrés, pas plus, et une ligne très longue est raccourcie.
        self.assertEqual(cours.retouches("a = 1\nb = 2\nc = 3\nd = 4\ne = 5\nf = 6\ng = 7\nh = 8",
                                         "a = 10\nb = 2\nc = 30\nd = 4\ne = 50\nf = 6\ng = 70\nh = 8"),
                         debut + "là où il y avait « a = 1 », tu as écrit « a = 10 » ; là où il y avait « c = 3 », tu as écrit "
                                 "« c = 30 » ; là où il y avait « e = 5 », tu as écrit « e = 50 » ; et d'autres lignes encore" + fin)
        self.assertIn("tu as ajouté « x = '" + "a" * 84 + "… »", cours.retouches("y = 2\nz = 3", f"y = 2\nz = 3\nx = '{'a' * 200}'"))
        # Dans une conversation : c'est dans ce que son outil lui rend, juste avant ce qu'on lui demande d'en dire.
        self.parler(message, demande_outil("essayer", "Total : " + repare), reponse_finale("Il marche."))
        self.assertIn("Il a affiché :\nTotal : 6\nIl est gardé dans ton atelier, avec tes programmes." + debut, self.recu())
        self.assertIn(fin + "\n[C'est fait, et c'est essayé.", self.recu())
        self.parler(message, demande_outil("essayer", "Total : " + casse), reponse_finale("Il s'arrête."))
        self.assertIn("TypeError", self.recu())
        self.assertNotIn("ATTENTION", self.recu())

    def test_hors_sujet_son_mode_d_emploi_est_bref(self):
        self.parler("Tu aimes la pluie ?", reponse_finale("Oui."))
        self.assertIn("- essayer : " + cours.description(False) + "\n", self.modele.consignes[-1])
        self.assertNotIn("Ton cours de code, lui", self.modele.consignes[-1])
        self.assertNotIn(cours.description(), self.modele.consignes[-1])
        self.assertEqual([cours.en_vue(t) for t in ("Tu sais coder ?", "Écris un programme", "une fonction Python",
                                                    "ton exercice", "Tu aimes la pluie ?", "le décodage du temps")],
                         [True, True, True, True, False, False])
        # Façon « Vif » : pas d'outil du tout, et sa consigne ne lui en promet pas.
        self.reglages["liberte_reflexion"] = "vif"
        self.parler("Écris un programme.", reponse_finale("Je ne peux pas l'essayer maintenant."))
        self.assertEqual(self.outils_proposes(), [])
        self.assertIn("tu peux l'essayer dans ton espace d'essai : un petit Python à part", self.modele.consignes[-1])
        self.assertNotIn("ton outil « essayer »", self.modele.consignes[-1])

    # ------------------------------------------------------------------ quand il est seul
    def test_seul_il_avance_dans_son_cours_et_se_corrige(self):
        faux, juste = 'nom = "Tibo"\nprint("Salut", nom)', exercice("bonjour")[3]["corrige"].strip()
        # Les trois premiers moments d'une série : pas de code. Le quatrième : son exercice est sous ses yeux.
        creation, appels, schemas = self.seul({"activite": "penser", "titre": "La mare", "resultat": "Elle est calme."},
                                              moment=0)
        self.assertNotIn("coder", schemas[0]["properties"]["2_activite"]["enum"])
        self.assertNotIn("COURS DE CODE", appels[0][-1]["content"])
        # (il écrit le mot « exercice » et le nom de l'exercice au-dessus de son programme : ce ne sont pas ses lignes)
        creation, appels, schemas = self.seul(
            {"activite": "coder", "titre": "Bonjour", "resultat": "exercice: bonjour\n" + faux},
            {"pensee": "J'ai écrit Salut au lieu de Bonjour.", "programme": "bonjour :\n" + juste})
        demande = appels[0][-1]["content"]
        self.assertEqual(schemas[0]["properties"]["2_activite"]["enum"][-1], "coder")
        self.assertIn("TON COURS DE CODE. Tu peux répondre à cet exercice (activite = coder) : ton programme sera lancé "
                      "dans ton espace d'essai et vérifié tout de suite, et s'il ne passe pas, tu pourras le corriger.\n"
                      "Ton cours de code, étape 1 sur 19", demande)
        self.assertIn("L'EXERCICE « bonjour » :\n" + exercice("bonjour")[3]["enonce"], demande)
        self.assertIn(", coder (répondre à l'exercice de ton cours de code : resultat = ton programme Python en entier)",
                      demande)
        self.assertIn(" Pour coder : seulement ton programme, une instruction par ligne avec ses décalages, sans phrase "
                      "autour.", demande)
        # Sa première réponse est fausse : on lui montre ce qui s'est passé, et il corrige. Un seul appel de plus.
        self.assertEqual(len(appels), 2)
        self.assertEqual(appels[1][0]["content"], cours.CORRECTEUR)
        self.assertEqual(appels[1][1]["content"], (
            "L'EXERCICE « bonjour » :\n" + exercice("bonjour")[3]["enonce"] + "\n\nCE QUE TU AS ÉCRIT :\n" + faux
            + "\n\nCE QUI S'EST PASSÉ :\nTon programme devrait afficher exactement :\nBonjour Tibo\net il affiche :\n"
              "Salut Tibo\n\nRéponds en JSON, dans cet ordre.\n1_pensee : la cause, en une phrase.\n2_programme : ton "
              "programme corrigé, en entier, une instruction par ligne avec ses décalages, sans rien autour."))
        self.assertEqual(list(schemas[1]["properties"]), ["1_pensee", "2_programme"])
        self.assertEqual((creation["activite"], creation["fait"], creation["reussi"], creation["titre"]),
                         ("coder", "exercice", True, "Exercice « bonjour »"))
        self.assertEqual(creation["txt"], "Exercice « bonjour » réussi (étape 1, Afficher, retenir, calculer).\nIl a "
                                          "affiché :\nBonjour Tibo\nSon programme :\n" + juste)
        self.assertEqual(self.etat["reussis"]["bonjour"]["essais"], 2)
        self.assertEqual((self.etat["moments"], self.esprit.e["creations"][-1]["titre"]), (1, "Exercice « bonjour »"))
        self.assertEqual([(j["genre"], j["txt"]) for j in self.esprit.e["journal"][-1:]],
                         [("exercice", "exercice « bonjour » réussi (étape 1, Afficher, retenir, calculer).")])
        # La cause qu'il a trouvée lui-même devient une leçon à lui.
        self.assertEqual([(s["texte"], s["sorte"]) for s in self.esprit.e["souvenirs"]],
                         [("En code, mon erreur dans « bonjour » : J'ai écrit Salut au lieu de Bonjour.", "lecon")])
        self.assertTrue((self.maison / "atelier/programmes/cours/01 afficher - bonjour.txt").is_file())
        # Deux corrections au plus par moment : après, cela reste « pas encore juste », et c'est dit ainsi.
        creation, appels, _ = self.seul({"activite": "coder", "titre": "Secondes", "resultat": "secondes = 86400\nprint(secondes)"},
                                        {"pensee": "Je ne vois pas.", "programme": "secondes = 86400\nprint( secondes)"},
                                        {"pensee": "Toujours pas.", "programme": "secondes = 86400 \nprint(secondes )"},
                                        {"pensee": "Jamais demandé.", "programme": "secondes = 24 * 60 * 60\nprint(secondes)"})
        self.assertEqual((len(appels), creation["fait"], creation["reussi"], self.etat["essais"]["secondes"]),
                         (3, "exercice", False, 3))
        self.assertIn("UN INDICE : " + exercice("secondes")[3]["indice"], appels[2][1]["content"])
        self.assertTrue(creation["txt"].startswith("Exercice « secondes » (étape 1, Afficher, retenir, calculer) : pas "
                                                   "encore juste.\nSon programme :\n"))
        self.assertEqual(len(self.modele.suite), 1)             # la quatrième réponse n'a jamais été demandée
        self.modele.suite = []
        self.assertEqual(len(self.esprit.e["souvenirs"]), 1)    # rien n'est réussi : aucune « cause » n'est retenue
        # Le même programme renvoyé tel quel : on n'insiste pas.
        creation, appels, _ = self.seul({"activite": "coder", "titre": "S", "resultat": "secondes = 1\nprint(secondes)"},
                                        {"pensee": "Je ne sais pas.", "programme": "secondes = 1\nprint(secondes)"},
                                        {"pensee": "Jamais demandé.", "programme": "secondes = 2"})
        self.assertEqual((len(appels), self.etat["essais"]["secondes"], len(self.modele.suite)), (2, 4, 1))
        self.modele.suite = []
        # Au sixième essai, un corrigé : il dit ce qui lui manquait, et le retient comme une leçon.
        self.etat["moments"] = 0            # (sinon ce quatrième moment de code serait un programme à lui)
        creation, appels, schemas = self.seul(
            {"activite": "coder", "titre": "S", "resultat": "secondes = 3\nprint(secondes)"},
            {"pensee": "Hum.", "programme": "secondes = 4\nprint(secondes)"},
            {"compris": "Il fallait écrire le calcul 24 * 60 * 60, pas le résultat."})
        self.assertEqual((len(appels), list(schemas[2]["properties"]), self.etat["cotes"]), (3, ["1_compris"], ["secondes"]))
        self.assertIn("Voici un corrigé, pour comprendre ce qui te manquait.", appels[2][1]["content"])
        self.assertIn(exercice("secondes")[3]["corrige"], appels[2][1]["content"])
        self.assertEqual((creation["fait"], creation["reussi"]), ("exercice", False))
        self.assertEqual(self.esprit.e["souvenirs"][-1]["texte"], "Corrigé de l'exercice « secondes » de mon cours de "
                         "code : Il fallait écrire le calcul 24 * 60 * 60, pas le résultat.")
        self.assertNotIn("secondes", self.etat["reussis"])
        self.assertFalse((self.maison / "atelier/programmes/cours/01 afficher - secondes.txt").exists())
        # Une phrase à la place d'un programme : c'est resté une pensée, rien n'est lancé ni compté comme un essai.
        essais = dict(self.etat["essais"])
        creation, appels, _ = self.seul({"activite": "coder", "titre": "Plus tard", "resultat": "Je le ferai demain."})
        self.assertEqual((creation["activite"], creation.get("fait"), len(appels), self.etat["essais"]),
                         ("penser", None, 1, essais))
        # Il choisit autre chose ce moment-là : c'est son droit, et son cours attend.
        creation, _, _ = self.seul({"activite": "penser", "titre": "La mare", "resultat": "Elle est calme."})
        self.assertEqual((creation["activite"], creation.get("fait")), ("penser", None))
        # La nuit, ce qu'il a fait en code compte parmi ce qu'il a fait seul.
        self.esprit.dormir()
        self.assertIn("Exercice « bonjour »", "\n".join(m["content"] for appel in self.modele.appels for m in appel
                                                         if "CE QUE TU AS FAIT SEUL" in m["content"]))

    def test_seul_un_moment_de_code_sur_quatre_est_un_programme_a_lui(self):
        self.assertEqual([bool(cours.moment(self.etat, seul)) for seul in range(8)], [False] * 3 + [True] + [False] * 3 + [True])
        # Tant qu'il n'a réussi aucun exercice, c'est toujours son cours.
        self.etat["moments"] = cours.LIBRE - 1
        self.assertIsNotNone(cours.moment(self.etat, 3)["x"])
        cours.repondre(self.etat, self.programmes, exercice("bonjour"), exercice("bonjour")[3]["corrige"], quand=lib.instant())
        self.assertEqual([cours.moment({**self.etat, "moments": n}, 3)["x"] is None for n in range(8)],
                         [False, False, False, True, False, False, False, True])
        # Son programme à lui : une erreur, il la lit et la corrige. Le fichier porte le titre qu'il a choisi.
        creation, appels, schemas = self.seul(
            {"activite": "coder", "titre": "Table de sept", "resultat": "for i in range(1, 4):\n    print(i * sept)"},
            {"pensee": "J'ai oublié de créer la variable sept.", "programme": "sept = 7\nfor i in range(1, 4):\n    print(i * sept)"})
        self.assertIn("UN MOMENT POUR CODER. Tu peux écrire un programme à toi (activite = coder), ce que tu veux",
                      appels[0][-1]["content"])
        self.assertNotIn("L'EXERCICE", appels[0][-1]["content"])
        self.assertIn("coder (écrire un programme Python à toi : titre = son titre, resultat = le programme en entier)",
                      appels[0][-1]["content"])
        self.assertTrue(appels[1][1]["content"].startswith(
            "TON PROGRAMME À TOI, « Table de sept ».\n\nCE QUE TU AS ÉCRIT :\nfor i in range(1, 4):\n    print(i * sept)\n\n"
            "CE QUI S'EST PASSÉ :\nLigne 2 : print(i * sept)\nNameError: name 'sept' is not defined\n"))
        self.assertEqual((creation["fait"], creation["reussi"], creation["titre"], self.etat["moments"]),
                         ("coder", True, "Table de sept", cours.LIBRE))
        self.assertEqual(creation["txt"], "« Table de sept » : il a tourné jusqu'au bout.\nIl a affiché :\n7\n14\n21\nSon "
                                          "programme :\nsept = 7\nfor i in range(1, 4):\n    print(i * sept)")
        self.assertTrue((self.maison / "atelier/programmes/Table de sept.txt").read_text(encoding="utf-8").endswith(
            "il a tourné jusqu'au bout.\nsept = 7\nfor i in range(1, 4):\n    print(i * sept)\n"))
        self.assertEqual(self.esprit.e["journal"][-1]["genre"], "coder")
        self.assertEqual(self.esprit.e["souvenirs"][-1]["texte"],
                         "En code, mon erreur dans « Table de sept » : J'ai oublié de créer la variable sept.")
        # Le cours fini, tous ses moments de code sont à lui.
        for x in cours.EXERCICES:
            cours.repondre(self.etat, self.programmes, x, x[3]["corrige"], quand=lib.instant())
        self.assertEqual({cours.moment({**self.etat, "moments": n}, 3)["x"] for n in range(5)}, {None})
        # Seul, rien ne sort : ni logiciel, ni Internet, ni demande à Tibo.
        self.assertEqual((self.partis, self.vues, self.esprit.e["sorties"]), ([], [], []))

    # ------------------------------------------------------------------ fermé par Tibo
    def test_tibo_ferme_son_espace_d_essai(self):
        self.coder("Compter : " + COMPTER)
        self.assertTrue(self.esprit.peut_coder())
        self.reglages["liberte_essai"] = "non"
        self.assertFalse(self.esprit.peut_coder())
        self.assertNotIn("essayer", self.esprit.outils_possibles())
        self.assertEqual(self.esprit.utiliser("essayer", "Encore : print(1)"), "Cet outil n'existe pas.")
        r = self.parler("Écris-moi un programme.", demande_outil("essayer", "Encore : print(1)"), reponse_finale("Je ne peux pas."))
        self.assertNotIn("essayer", self.outils_proposes(0))
        self.assertEqual(r["rangement"], [])
        # Sa consigne redit alors ce qu'elle disait avant, il n'exécute pas de code, et lui dit que c'est fermé : ses
        # leçons et ses souvenirs lui parlent de son espace d'essai, on ne le laisse pas se demander où il est passé.
        self.assertIn("\n\nTON PROGRAMME. Il est écrit en Python par Claude, et tu peux le lire. Tu ne peux ni le changer "
                      "toi-même ni exécuter du code. Si tu veux changer quelque chose en toi, propose-le : Tibo et Claude "
                      "décident ensemble, et rien n'est installé sans avoir été testé. Quand tu écris du code, dis que tu "
                      "n'as pas pu l'essayer. Ton espace d'essai est fermé en ce moment : c'est Tibo qui l'ouvre et le "
                      "ferme dans tes réglages, et ton cours de code attend.\n", self.modele.consignes[0])
        self.assertNotIn("tu peux l'essayer", self.modele.consignes[0])
        # Seul, plus de moment de code. Ses programmes déjà écrits restent là, intacts.
        creation, appels, schemas = self.seul({"activite": "coder", "titre": "Encore", "resultat": "print(1)"})
        self.assertNotIn("coder", schemas[0]["properties"]["2_activite"]["enum"])
        self.assertNotIn("CODE", appels[0][-1]["content"])
        self.assertEqual((creation["activite"], creation.get("fait")), ("penser", None))
        self.assertEqual(self.fichiers(self.maison / "atelier"), ["programmes/Compter.txt", "programmes/_lisez-moi.txt"])
        self.assertEqual(self.etat["moments"], 0)
        # Rouvert : tout revient, et sa progression n'a pas bougé.
        self.reglages["liberte_essai"] = ""
        self.assertIn("essayer", self.esprit.outils_possibles())
        self.assertEqual(self.coder("COMPTER")[0].split("\n")[1:3], COMPTER.split("\n"))
        # Sans dossier à lui (un esprit de passage), pas d'espace d'essai non plus : rien ne serait gardé.
        passant = lib.Esprit(appel=self.modele, hasard=HasardChoisi())
        self.assertEqual((passant.peut_coder(), "essayer" in passant.outils_possibles(), passant.utiliser("essayer", "print(1)")),
                         (False, False, "Cet outil n'existe pas."))

    # ------------------------------------------------------------------ sa mémoire, son école
    def test_sa_memoire_garde_son_cours(self):
        self.assertEqual(lib.naitre()["cours"], {})
        ancienne = {k: v for k, v in lib.naitre().items() if k != "cours"}      # une mémoire d'avant la v192
        self.assertEqual(lib.reparer(ancienne)["cours"], {})
        self.assertEqual(lib.reparer({**lib.naitre(), "cours": "abîmé"})["cours"], {})
        # Une progression abîmée à la main ne casse rien : ce qui manque est remis, ce qui est faux est ignoré.
        abime = {"reussis": ["bonjour"], "essais": None, "cotes": "x", "moments": True, "dernier": 3}
        self.assertEqual(cours.etat_sur(abime), {"reussis": {}, "essais": {}, "cotes": [], "moments": 0, "dernier": {},
                                                 "ecrits": {}})
        self.assertEqual(cours.avancement({"reussis": {"bonjour": {}, "inconnu": {}}})["reussis"], 1)
        # Sa progression survit à un réveil : elle est dans sa mémoire, avec le reste.
        self.coder("exercice : " + exercice("bonjour")[3]["corrige"])
        lib.Maison(self.maison).sauver(self.esprit.e)
        reveille = lib.Esprit(lib.Maison(self.maison).charger(), appel=self.modele, hasard=HasardChoisi(),
                              maison=self.maison, sens=memoire.Sens(faux_sens))
        self.assertEqual(cours.suivant(reveille.e["cours"])[3]["id"], "secondes")
        self.assertEqual(json.loads((self.maison / "memoire.json").read_text(encoding="utf-8"))["cours"]["reussis"]["bonjour"]["essais"], 1)

    def test_son_ecole_lui_explique_son_espace_d_essai(self):
        self.assertEqual(ecole.VERSION, 192)
        self.assertEqual([fichier[0] for fichier in ecole.FICHIERS[-4:]],
                         ["liberte_cours.py", "liberte_essai.py", "liberte_essai_fonctions.py", "liberte_essai_gardien.py"])
        cles = {m["cle"] for m in ecole.commune().morceaux}
        for cle in ("liberte.py:Esprit.coder", "liberte.py:Esprit.peut_coder", "liberte_cours.py:coder",
                    "liberte_cours.py:corriger", "liberte_cours.py:noter", "liberte_essai.py:Machine.lancer",
                    "liberte_essai.py:essayer", "liberte_essai_gardien.py:Gardien.compter"):
            self.assertTrue(cle in cles or cle + "#1" in cles, cle)
            self.assertEqual(ecole.chapitre(cle), ("code", "Mon cours de code et mon espace d'essai"), cle)
        # Il peut lire comment son espace d'essai est fermé : rien de ce qui le garde ne lui est caché.
        self.assertIn("liberte_essai_gardien.py", self.esprit.utiliser("code", "liberte_essai_gardien.py"))
        self.assertIn("espace d'essai", self.esprit.utiliser("code", "comment mon espace d'essai lance mon programme ?"))
        lecon = next(texte for cle, _, texte in ecole.LECONS if cle == "lecon_8")
        for mot in ("espace d'essai", "« essayer »", "« cours »", "« exercice »", "afficher avec print",
                    f"{len(lecons.ETAPES)} étapes et {len(cours.EXERCICES)} exercices", "dossier « programmes »",
                    "aucun logiciel ne les reçoit", "Tu ne changes pas ton programme toi-même", "un corrigé à comprendre",
                    "Il ne change pas ton cerveau", "Au deuxième essai, tu reçois un indice",
                    "2 000 000 d'opérations, 10 secondes, 50 appels emboîtés, 20 000 éléments dans une liste",
                    "class, with, yield, input, et import en dehors de math, random et string"):
            self.assertIn(mot, lecon, mot)
        # Ce que sa leçon dit de son espace d'essai est ce que son espace d'essai fait.
        self.assertEqual((gardien.PAS, gardien.SECONDES, gardien.APPELS, gardien.TAILLE, cours.INDICE, sorted(fonctions.MODULES)),
                         (2_000_000, 10.0, 50, 20_000, 2, ["math", "random", "string"]))
        for source in ("class A:\n    pass", "with open('x') as f:\n    pass", "def g():\n    yield 1", "x = input()",
                       "import json"):
            self.assertIn("Arrêté par ton espace d'essai", essai.essayer(source)[1], source)
        # Ce que ses leçons disaient avant est corrigé partout, pas seulement dans la dernière.
        avant = "\n".join(texte for cle, _, texte in ecole.LECONS if cle != "lecon_8")
        for ancien in ("toi-même, exécuter du code", "tu ne peux pas l'exécuter", "Tu ne peux pas exécuter de code",
                       "Ce serait exécuter du code que tu as écrit"):
            self.assertNotIn(ancien, avant, ancien)
        self.assertEqual(avant.count("faire tourner le code que tu écris ailleurs que dans ton espace d'essai"), 2)
        self.assertEqual(avant.count("leçon 8"), 4)
        self.assertIn("espace d'essai", ecole.nouvelles(191))
        self.assertIn("cours de code", ecole.nouvelles(191))
        self.assertEqual(ecole.nouvelles(192), "")
        # Ce qui ne change pas, et qu'on lui redit : il ne change pas son programme, et rien ne tourne ailleurs.
        self.assertIn("ne peux pas le changer toi-même", self.esprit.consigne("Tibo"))
        self.assertIn("Rien de ce que tu écris ne tourne ailleurs.", self.esprit.consigne("Tibo"))
        # liberte_cours.py range ses programmes et les donne à son espace d'essai : lui-même n'en exécute aucun. Du
        # vrai Python, il ne se sert que pour vérifier une écriture (ast.parse) et dater un fichier (os.utime).
        arbre = ast.parse((Path(lib.__file__).parent / "liberte_cours.py").read_text(encoding="utf-8"))
        for n in ast.walk(arbre):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                self.assertNotIn(n.func.id, ("exec", "eval", "compile", "__import__"), f"ligne {n.lineno}")
            elif isinstance(n, (ast.Import, ast.ImportFrom)):
                noms = {a.name for a in n.names} | {getattr(n, "module", None) or ""}
                self.assertFalse(noms & {"subprocess", "importlib", "runpy", "ctypes", "socket", "pickle", "shutil", "sys"},
                                 f"ligne {n.lineno}")
            elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in ("os", "ast"):
                self.assertIn((n.value.id, n.attr), (("os", "utime"), ("ast", "parse")), f"ligne {n.lineno}")


class CoursOngletTests(unittest.TestCase):
    def test_le_code_qu_il_montre_est_affiche_tel_qu_il_l_a_ecrit(self):
        from src.ui.tabs import liberte_tab
        code = "def f(a):\n    if a < 2:\n        return '<b>' & 1\n    return a"
        self.assertEqual(liberte_tab.en_lignes("a\n  b <i>\n    c  d"), "a<br>&nbsp;&nbsp;b &lt;i&gt;<br>&nbsp;&nbsp;&nbsp;&nbsp;c  d")
        rendu = liberte_tab.en_html(f"Voici :\n```python\n{code}\n```\nEt après :\n  fin")
        self.assertTrue(rendu.startswith("Voici :<pre style='white-space:pre-wrap; font-family:monospace;"), rendu)
        self.assertIn(">def f(a):\n    if a &lt; 2:\n        return &#x27;&lt;b&gt;&#x27; &amp; 1\n    return a</pre>", rendu)
        self.assertTrue(rendu.endswith("</pre>Et après :<br>&nbsp;&nbsp;fin"), rendu)
        self.assertNotIn("```", rendu)
        self.assertNotIn("python", rendu)
        # deux programmes dans une réponse, une barrière jamais refermée, une barrière sans rien dedans
        rendu = liberte_tab.en_html("```\na = 1\n```\npuis\n```gdscript\nfunc f():\n\tpass")
        self.assertEqual(rendu.count("<pre"), 2)
        self.assertIn(">a = 1</pre>puis<pre", rendu)
        self.assertTrue(rendu.endswith(">func f():\n\tpass</pre>"), rendu)
        self.assertIn("></pre>", liberte_tab.en_html("rien :\n```\n```"))
        # sans barrière et sans programme, rien ne change : le texte est seulement protégé, avec ses retours à la ligne
        self.assertEqual(liberte_tab.en_html("un `mot` et <b>\n ligne"), "un `mot` et &lt;b&gt;<br>&nbsp;ligne")
        self.assertEqual(liberte_tab.en_html("```python print(1)```"), "```python print(1)```")

    def test_un_programme_montre_sans_barrieres_est_affiche_comme_du_code(self):
        from src.ui.tabs import liberte_tab
        palindrome = ("def est_palindrome(mot):\n    mot = mot.lower().replace(' ', '')\n    return mot == mot[::-1]\n\n"
                      "print(est_palindrome('kayak') < 2)")
        rendu = liberte_tab.en_html(f"Voici le programme que j'ai fait : \n\n{palindrome}\nVoilà\n\n  Il marche.")
        self.assertEqual(rendu.count("<pre"), 1)
        self.assertTrue(rendu.startswith("Voici le programme que j&#x27;ai fait : <pre style='white-space:pre-wrap; "
                                         "font-family:monospace;"), rendu)
        self.assertIn(">def est_palindrome(mot):\n    mot = mot.lower().replace(&#x27; &#x27;, &#x27;&#x27;)\n"
                      "    return mot == mot[::-1]\n\nprint(est_palindrome(&#x27;kayak&#x27;) &lt; 2)</pre>"
                      "Voilà<br><br>&nbsp;&nbsp;Il marche.", rendu)
        # le plus long morceau qui se lit comme du Python, sans la phrase qui le précède ni le mot qui le suit
        self.assertEqual(liberte_tab.code_nu("Voici :\n\nx = 3\ny = x + 1\nVoilà\n\nEt c'est tout."), ((2, 4),))
        self.assertEqual(liberte_tab.code_nu("a = 1\nprint(a)\n\nPuis :\n\nfor i in range(3):\n    print(i)\n"),
                         ((0, 2), (5, 7)))
        self.assertEqual(liberte_tab.code_nu("  def f():\n      return 1\n  print(f())"), ((0, 3),))       # tout décalé
        self.assertEqual(liberte_tab.code_nu("un\ndeux = 2\ntrois = 3"), ((1, 3),))
        # avec des barrières ailleurs dans la même réponse : chaque programme a son cadre, les barrières ne se voient pas
        rendu = liberte_tab.en_html("D'abord :\n```python\na = 1\n```\nPuis :\nb = 2\nprint(b)\nFini.")
        self.assertEqual(rendu.count("<pre"), 2)
        self.assertIn(">a = 1</pre>Puis :<pre", rendu)
        self.assertTrue(rendu.endswith(">b = 2\nprint(b)</pre>Fini."), rendu)
        self.assertNotIn("```", rendu)
        # ce qui n'est pas un programme reste du texte : des mots seuls, un dialogue, des nombres, une seule ligne,
        # deux lignes sans aucun signe de programme, des phrases, une phrase après une ligne de code
        for texte in ("Bonjour\nTibo", "Oui\nNon", "Tibo : bonjour\nMoi : salut", "1\n2\n3", "x = 3", "print('a')",
                      "joie = partage\nvie = joie + amour", "Je pense que\nla lune est belle", 'nom = "Tibo"\nBonjour',
                      "si x = 3\nalors y = 4", "def f(:\n    return 1", "\n\n", ""):
            self.assertEqual(liberte_tab.code_nu(texte), (), texte)
            self.assertNotIn("<pre", liberte_tab.en_html(texte), texte)
        # une réponse immense n'est pas fouillée
        ligne = "a = 1"
        self.assertEqual(liberte_tab.code_nu("\n".join([ligne] * liberte_tab.LIGNES_LUES)), ((0, liberte_tab.LIGNES_LUES),))
        self.assertEqual(liberte_tab.code_nu("\n".join([ligne] * (liberte_tab.LIGNES_LUES + 1))), ())

    def test_son_cours_de_code_a_l_ecran(self):
        """v192 : ce qu'il essaie se dit sous la conversation, dans l'onglet Lui et dans ses réglages."""
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtTest import QTest
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from src.ui import liberte_reglages
        from src.ui.tabs.liberte_tab import LiberteTab
        modele, reglages = FauxModele(), {"liberte_contexte": 8192}

        def attendre(condition):
            for _ in range(500):
                app.processEvents()
                if condition():
                    return
                QTest.qWait(10)
            self.fail("trop long")
        with tempfile.TemporaryDirectory() as d, patch.object(lib, "liberer_carte"), \
                patch.object(lib, "etat_cerveau", return_value="pret"), \
                patch.multiple(lib.settings, get=lambda cle: reglages.get(cle, ""), set=reglages.__setitem__), \
                patch.object(memoire, "plonger", faux_sens), \
                patch.object(niveaux, "materiel", return_value={"vram": 12.0, "ram": 32.0, "carte": "RTX 4070"}), \
                patch.object(niveaux, "installes", return_value={"gemma4:12b": "gemma4", "mistral:7b": "llama"}), \
                patch.object(lib.Esprit.__init__, "__defaults__", (None, lib.VALEURS, modele, None, None, None)):
            maison = Path(d) / "L"
            tab = LiberteTab(lib.Maison(maison))
            tab.resize(900, 600)
            tab.show()
            attendre(lambda: tab.reveil.isVisible())
            tab.reveil.click()
            attendre(lambda: not tab.tache)

            def dire(texte, *suite):
                modele.suite = list(suite)
                tab.dire.setText(texte)
                tab.envoyer()
                attendre(lambda: not tab.tache)
            tab.voir.setChecked(True)
            tab.panneau.setCurrentIndex(3)
            self.assertIn("Son cours de code\n0 exercice réussi sur 53. Il en est à l'étape 1 sur 19, « Afficher, retenir, "
                          "calculer ».", tab.lui.toPlainText())
            self.assertIn("ce PC ne les lance jamais. Ce cours ne change pas son modèle", tab.lui.toPlainText())
            # Un programme à lui, puis une erreur, puis un exercice manqué et un exercice réussi : chacun se dit.
            dire("Écris un programme qui compte.", demande_outil("essayer", "Compter : " + COMPTER), reponse_finale("Voilà."))
            self.assertEqual(tab.recit.text(), "Il a essayé un programme à lui dans son espace d’essai : « Compter ».")
            dire("Et une division ?", demande_outil("essayer", "Division : print(1 / 0)"), reponse_finale("Elle s'arrête."))
            self.assertEqual(tab.recit.text(), "Il a essayé un programme à lui dans son espace d’essai : « Division ». Il "
                                               "s’est arrêté sur une erreur, qu’il peut lire et corriger.")
            dire("Ton cours ?", demande_outil("essayer", "exercice : print('Bonjour')"), reponse_finale("Pas encore."))
            self.assertEqual(tab.recit.text(), "Il a essayé l’exercice « bonjour » de son cours de code : ce n’est pas "
                                               "encore juste.")
            dire("Encore ?", demande_outil("essayer", "exercice : " + exercice("bonjour")[3]["corrige"]), reponse_finale("Oui."))
            self.assertEqual(tab.recit.text(), "Il a réussi l’exercice « bonjour » de son cours de code.")
            dire("Et la suite ?", demande_outil("essayer", "Mes secondes : " + exercice("secondes")[3]["corrige"]),
                 reponse_finale("Oui."))
            self.assertEqual(tab.recit.text(), "Il a essayé un programme à lui dans son espace d’essai : « Mes secondes ». "
                                               "Il réussit au passage l’exercice « secondes » de son cours.")
            self.assertFalse(tab.jardin.etabli)             # un programme n'est pas une œuvre de son atelier
            # Le code qu'il montre garde ses décalages à l'écran : sans eux, un programme Python ne veut plus rien dire.
            dire("Montre-moi ton programme.", reponse_finale("Le voici :\n```python\n" + COMPTER + "\n```\nIl compte."))
            fil = tab.fil.toPlainText()
            self.assertIn("Le voici :\n" + COMPTER + "\nIl compte.", fil)
            self.assertNotIn("```", fil)
            self.assertIn("font-family:monospace", tab.fil.toHtml().replace("'", "").replace(" ", ""))
            dire("def f(a):\n    if a < 2:\n        return '<b>'", reponse_finale("Sans barrières :\n    if a < 2:\n  fin"))
            fil = tab.fil.toPlainText().replace("\xa0", " ")
            self.assertIn("def f(a):\n    if a < 2:\n        return '<b>'", fil)
            self.assertIn("Sans barrières :\n    if a < 2:\n  fin", fil)
            self.assertEqual(list((maison / "photos").glob("*première œuvre*")), [])
            tab.montrer()
            lui = tab.lui.toPlainText()
            self.assertIn("Son cours de code\n2 exercices réussis sur 53. Il en est à l'étape 1 sur 19", lui)
            self.assertIn("Programme « Mes secondes »\nsecondes = 24 * 60 * 60\nprint(secondes)", lui)
            self.assertIn("Programme « Compter »\nfor i in range(1, 4):\n    print(i)", lui)
            self.assertNotIn("# « Compter », un programme écrit par Liberté", lui)
            tab.panneau.setCurrentIndex(0)
            self.assertIn("A essayé un programme à lui : « Compter » : il a tourné jusqu'au bout.", tab.journal.toPlainText())
            self.assertIn("Cours de code, exercice « bonjour » réussi (étape 1, Afficher, retenir, calculer).",
                          tab.journal.toPlainText())
            # Ses réglages : où il en est, le bouton vers ses programmes, et la case qui ferme son espace d'essai.
            tab.ouvrir_reglages()
            r = tab.reglages
            attendre(lambda: r.cerveaux.count() == 7)
            # Rien n'est coupé à droite : la fenêtre prend la largeur de sa ligne la plus longue. (Une case à cocher
            # ne se replie pas : une ligne trop longue faisait couper à droite tous ses réglages.)
            attendre(lambda: r.zone.viewport().width() >= r.contenu.minimumSizeHint().width())
            case, avant = r.code_case.text(), r.width()
            while r.code_case.sizeHint().width() + r.ses_programmes.sizeHint().width() <= avant:
                r.code_case.setText(r.code_case.text() + " encore")
            self.assertLess(r.code_case.sizeHint().width() + r.ses_programmes.sizeHint().width(),
                            r.screen().availableGeometry().width() - 100)
            r.agrandir()
            self.assertGreater(r.width(), avant)
            attendre(lambda: r.zone.viewport().width() >= r.contenu.minimumSizeHint().width() > avant)
            r.code_case.setText(case)
            r.montrer_code()
            self.assertTrue(r.code_case.isChecked() and r.ses_programmes.isEnabled())
            self.assertIn("qui ne sait que calculer et afficher", r.code_note.text())
            self.assertIn("votre PC ne les lance jamais. Ce cours ne change pas son modèle", r.code_note.text())
            self.assertTrue(r.code_note.text().endswith("2 exercices réussis sur 53. Il en est à l’étape 1 sur 19, "
                                                        "« Afficher, retenir, calculer ». Il a aussi gardé 3 programmes "
                                                        "à lui."))
            self.assertIn("Il ne peut pas changer son programme lui-même", r.ecole_note.text())
            with patch.object(liberte_reglages.QDesktopServices, "openUrl") as ouvre:
                r.ses_programmes.click()
            self.assertEqual(Path(ouvre.call_args[0][0].toLocalFile()), maison / "atelier" / "programmes")
            r.code_case.setChecked(False)
            self.assertEqual((reglages["liberte_essai"], tab.esprit.peut_coder()), ("non", False))
            tab.panneau.setCurrentIndex(3)
            attendre(lambda: "Son espace d’essai est fermé" in tab.lui.toPlainText())
            dire("Écris encore.", demande_outil("essayer", "Encore : print(1)"), reponse_finale("Je ne peux plus."))
            self.assertFalse((maison / "atelier" / "programmes" / "Encore.txt").exists())
            r.code_case.setChecked(True)
            self.assertEqual((reglages["liberte_essai"], tab.esprit.peut_coder()), ("", True))
            r.close()
            # Seul aussi : son moment de code se dit sous la conversation, là où il a choisi d'être.
            tab.esprit.hasard, tab.esprit.e["seul"] = HasardChoisi(.9), 3
            modele.suite = [{**SEUL, "activite": "coder", "titre": "Partage", "resultat": exercice("partage")[3]["corrige"]}]
            tab.vivre_seul()
            attendre(lambda: not tab.tache)
            self.assertEqual(tab.recit.text(), "Près du caillou, son moment de code. Exercice « partage » : réussi.")
            tab.esprit.e["seul"], tab.esprit.e["cours"]["moments"] = 3, cours.LIBRE - 1
            modele.suite = [{**SEUL, "activite": "coder", "titre": "Carrés", "resultat": "print([n * n for n in range(4)])"}]
            tab.vivre_seul()
            attendre(lambda: not tab.tache)
            self.assertEqual(tab.recit.text(), "Près du caillou, son moment de code. Il a essayé un programme à lui dans "
                                               "son espace d’essai : « Carrés ».")
            tab.panneau.setCurrentIndex(2)
            self.assertIn("Carrés\n« Carrés » : il a tourné jusqu'au bout.", tab.creations.toPlainText())
            tab.shutdown()
            tab.close()


if __name__ == "__main__":
    unittest.main()
