import json
import os
import glob
import random
import re
import sys
import tempfile
import threading
import unittest
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from src.backend import liberte as lib
from src.backend import liberte_ecole as ecole
from src.backend import liberte_memoire as memoire
from src.backend import liberte_niveaux as niveaux
from src.backend import liberte_outils as outils

IDEES = {"musique": ("vinyle", "disque", "musique", "jazz"), "animal": ("chat", "chien", "animaux"),
         "jeu": ("flipper", "bille", "batte"), "eau": ("mer", "mare", "salee")}


def faux_sens(textes, genre):
    """Des vecteurs qui ne dépendent que des idées d'un texte : « vinyles » et « musique » se ressemblent."""
    vecteurs = []
    for texte in textes:
        plat = outils.sans_accent(texte)
        vecteurs.append([float(sum(plat.count(mot) for mot in mots)) for mots in IDEES.values()] + [.05])
    return vecteurs


class HasardChoisi:
    """Un hasard qui ne laisse rien au hasard : le premier choix, et le nombre qu'on lui donne."""

    def __init__(self, nombre=0.0):
        self.nombre = nombre

    def random(self):
        return self.nombre

    def choice(self, liste):
        return liste[0]


class FauxModele:
    """Répond selon le schéma demandé et garde la trace de ce qu'on lui a dit."""

    def __init__(self):
        self.appels, self.brut, self.a_retenir = [], None, []
        self.schemas, self.suite, self.options = [], [], []     # « suite » : des réponses imposées, dans l'ordre

    def __call__(self, messages, schema, options, arret):
        self.appels.append(messages)
        self.schemas.append(schema)
        self.options.append(options)
        if arret():
            raise lib.Interrompu()
        if self.brut is not None:
            return self.brut
        champs = lib.noms(schema)
        if self.suite:
            return json.dumps(self.suite.pop(0))
        if "verdict" in champs:
            r = {"probleme": "aucun", "verdict": "garder", "reponse": ""}
        elif "journee" in champs:
            r = {"journee": "Tibo m'a parlé de ses vinyles.", "tibo": "Tibo aime les vinyles de jazz.",
                 "idees": ["La musique et la lumière vont bien ensemble."]}
        elif "decisions" in champs:
            r = {"decisions": ["garder_le_recent"]}
        elif "reponse" in champs:
            r = {"pensee": "Je découvre.", "reponse": "Bonjour !", "humeur": 2, "energie": 1,
                 "mot_humeur": "Curieux", "a_retenir": self.a_retenir}
        elif "resultat" in champs:
            r = {"pensee": "p", "activite": "questionner", "lieu": "lanterne", "titre": "La lumière",
                 "resultat": "Pourquoi brille-t-elle ?", "humeur": 1, "energie": 0, "mot_humeur": "calme"}
        else:
            r = {"reve": "Un disque sur la mare.", "lecon": "Tibo aime partager sa musique.",
                 "portrait": "Je suis curieux.", "avis": [{"sujet": "La lumière", "avis": "belle"}], "envie_demain": "écouter"}
        return json.dumps(r)


class LiberteTests(unittest.TestCase):
    def setUp(self):
        self.reglages = {}
        faux = patch.multiple(lib.settings, get=lambda cle: self.reglages.get(cle, ""), set=self.reglages.__setitem__)
        faux.start()
        self.addCleanup(faux.stop)
        self.modele = FauxModele()
        self.esprit = lib.Esprit(appel=self.modele, hasard=random.Random(1))

    def test_conversation_memoire_et_valeurs(self):
        self.modele.a_retenir = [{"texte": "Tibo aime les vinyles de jazz.", "sorte": "tibo", "importance": 4}]
        r = self.esprit.repondre("J'aime les vinyles")
        self.assertEqual(r["appris"], ["Tibo aime les vinyles de jazz."])
        self.assertEqual(self.esprit.repondre("Encore")["appris"], [])
        self.assertEqual(len(self.esprit.e["souvenirs"]), 1)
        consigne = self.modele.appels[-1][0]["content"]
        for attendu in ("Tibo aime les vinyles de jazz.", "Sache dire non", "3114", "ni argent ni achat"):
            self.assertIn(attendu, consigne)
        self.assertGreater(self.esprit.e["valence"], .2)

    def test_rappel_pertinent(self):
        for t in ("Tibo aime les vinyles.", "La mer est salée.", "Un flipper a des battes."):
            self.esprit.retenir(t, "monde", 2)
        self.assertEqual(self.esprit.rappeler("parle-moi du flipper", 1)[0]["texte"], "Un flipper a des battes.")

    def test_seul_puis_nuit(self):
        self.assertEqual(self.esprit.vivre_seul()["lieu"], "lanterne")
        self.assertTrue(self.esprit.e["question"])
        self.esprit.dormir()
        self.esprit.dormir()
        self.assertEqual((self.esprit.e["nuits"], len(self.esprit.e["avis"])), (2, 1))
        self.assertTrue(self.esprit.e["dort"])

    def test_interruption_et_reponse_illisible_ne_changent_rien(self):
        avant = json.dumps(self.esprit.e)
        with self.assertRaises(lib.Interrompu):
            self.esprit.repondre("Salut", arret=lambda: True)
        self.modele.brut = '{"reponse": "coup'
        with self.assertRaises(RuntimeError):
            self.esprit.repondre("Salut")
        self.assertEqual(json.dumps(self.esprit.e), avant)
        self.assertFalse(self.esprit.verrou.locked())

    def test_texte_coupe(self):
        self.assertEqual(lib.entier("Je suis curieux. J'aime la lumi"), "Je suis curieux.")
        self.assertEqual(lib.entier("Un poème sans point"), "Un poème sans point")
        self.assertEqual(lib.entier("Une idée coupée en plein mo", 30), "Une idée coupée en plein…")

    def test_dossier(self):
        with tempfile.TemporaryDirectory() as d:
            maison = lib.Maison(Path(d) / "Liberte")
            self.assertIsNone(maison.charger())
            maison.sauver(self.esprit.e)
            self.esprit.noter("lecon", "é")
            maison.sauver(self.esprit.e)
            self.assertEqual(maison.charger()["id"], self.esprit.e["id"])
            self.assertEqual(len(list(maison.chemin.glob("sauvegarde_*.json"))), 1)
            (maison.chemin / "memoire.json").write_text("{cass", encoding="utf-8")
            with self.assertRaises(lib.MemoireIllisible):
                maison.charger()
            self.assertEqual((maison.chemin / "memoire.json").read_text(encoding="utf-8"), "{cass")

    def test_dossier_cree_sur_le_bureau(self):
        with tempfile.TemporaryDirectory() as d, patch.object(lib.Path, "home", return_value=Path(d)), \
                patch.object(lib.settings, "get", return_value=""):
            self.assertEqual(lib.dossier(), Path(d) / "IA Manager" / "Liberte")
            (Path(d) / "Desktop" / "liberté").mkdir(parents=True)
            self.assertEqual(lib.dossier().name, "liberté")

    def test_telephone(self):
        class Moteur:
            def models(self):
                return [{"id": "ollama::x", "label": "x", "_target": 1}], []

            def stream(self, *a):
                a[2]("autre")
        appels, sortie, ouvert = [], [], [self.esprit]
        m = lib.MoteurAvecLiberte(Moteur(), lambda: ouvert[0], lambda: appels.append(1))
        self.assertEqual(m.models()[0][0]["id"], m.IDENT)
        m.stream(m.IDENT, [{"role": "user", "content": "Salut"}], sortie.append, lambda: False)
        m.stream(1, [], sortie.append, lambda: False)
        self.assertEqual((sortie, appels), (["Bonjour !", "autre"], [1]))
        ouvert[0] = None
        self.assertEqual(len(m.models()[0]), 1)

    # ------------------------------------------------ v186 : raisonner, outils, mémoire par le sens, niveaux
    def test_outils_sans_danger(self):
        self.assertEqual(outils.calculer("3*12-7"), "3*12-7 = 29")
        self.assertIn("= 1280,5", outils.calculer("1 250,5 + 20 % de 150"))
        self.assertIn("= 1036", outils.calculer("racine(144) + 2^10"))
        self.assertIn("zéro", outils.calculer("10/0"))
        for piege in ("__import__('os').system('dir')", "open('memoire.json').read()", "9**9**9", "a.b()"):
            self.assertIn("pas pu le calculer", outils.calculer(piege))
        jour = datetime(2026, 12, 24, 11, 5)
        self.assertIn("dimanche 14 mars 2027", outils.calendrier("14/03/2027", jour))
        self.assertIn("80 jours", outils.calendrier("du 24/12/2026 au 14/03/2027", jour))
        self.assertIn("samedi 3 avril 2027", outils.calendrier("dans 100 jours", jour))
        self.assertIn("jeudi 24 décembre 2026", outils.calendrier("quel jour sommes-nous ?", jour))

    def test_reflechit_avec_un_outil_avant_de_repondre(self):
        final = {"pensee": "Le calcul donne 29.", "reponse": "Il reste 29 billes.", "humeur": 1, "energie": 0,
                 "mot_humeur": "sûr", "a_retenir": [], "a_corriger": []}
        self.modele.suite = [{"pensee": "Je dois calculer.", "outil": "calculer", "demande": "3*12-7"}, final]
        r = self.esprit.repondre("Trois paquets de 12 billes, j'en donne 7. Combien en reste-t-il ?")
        self.assertEqual((r["reponse"], len(self.modele.appels)), ("Il reste 29 billes.", 2))
        self.assertEqual(self.modele.schemas[0]["properties"]["2_outil"]["enum"],
                         ["aucun", "calculer", "calendrier", "memoire", "code", "proposer"])
        self.assertIn("2_outil : si ta réponse dépend d'un calcul", self.modele.appels[0][0]["content"])
        self.assertIn("3*12-7 = 29", self.modele.appels[1][-1]["content"])
        self.assertEqual(r["etapes"][0], "S’est d’abord dit : Je dois calculer.")
        self.assertTrue(r["etapes"][1].startswith("A calculé : 3*12-7"))
        self.assertEqual(self.esprit.e["messages"][-1]["etapes"], r["etapes"])
        # S'il redemande la même chose, il doit répondre sans outil.
        self.modele.suite = [{"pensee": "p", "outil": "calculer", "demande": "1+1"}] * 2
        self.assertEqual(self.esprit.repondre("Encore")["reponse"], "Bonjour !")
        self.assertNotIn("outil", lib.noms(self.modele.schemas[-1]))
        # En mode vif : un seul jet, sans outil. Le moteur rend les champs avec leur numéro.
        self.reglages["liberte_reflexion"] = "vif"
        self.modele.suite = [{"1_pensee": "p", "2_reponse": "Oui.", "3_humeur": 1, "4_energie": 0, "5_mot_humeur": "gai",
                              "6_a_retenir": [{"1_texte": "Tibo aime le jazz.", "2_sorte": "tibo", "3_importance": 3}],
                              "7_a_corriger": []}]
        self.assertEqual(self.esprit.repondre("Salut")["appris"], ["Tibo aime le jazz."])
        self.assertEqual(list(self.modele.schemas[-1]["properties"])[:2], ["1_pensee", "2_reponse"])

    def test_champs_dans_l_ordre_ou_il_doit_penser(self):
        """Certaines versions du moteur écrivent les champs par ordre alphabétique : les numéros gardent l'ordre voulu."""
        def verifier(schema):
            if schema.get("type") == "object":
                self.assertEqual(list(schema["properties"]), sorted(schema["properties"]))
                for forme in schema["properties"].values():
                    verifier(forme)
            elif schema.get("type") == "array":
                verifier(schema["items"])
        for schema in (lib.schema_reponse(700, ("calculer", "memoire")), lib.SCHEMA_REPONSE, lib.SCHEMA_SEUL,
                       lib.SCHEMA_RELECTURE, lib.SCHEMA_RANGER, lib.SCHEMA_NUIT, lib.schema_tri(3)):
            verifier(schema)
        self.assertEqual(list(lib.noms(lib.schema_reponse(700, ("calculer",))))[:4], ["pensee", "outil", "demande", "reponse"])

    def test_se_relit_en_mode_profond(self):
        self.reglages["liberte_reflexion"] = "profond"
        self.modele.suite = [
            {"pensee": "p", "reponse": "Paris est en Italie.", "humeur": 0, "energie": 0, "mot_humeur": "x",
             "a_retenir": [], "a_corriger": []},
            {"probleme": "Paris est en France.", "verdict": "corriger", "reponse": "Paris est en France."}]
        r = self.esprit.repondre("Où est Paris ?")
        self.assertEqual(r["reponse"], "Paris est en France.")
        self.assertIn("s’est corrigé", r["etapes"][-1])

    def test_coupe_des_qu_il_demande_un_outil(self):
        debut = '{\n "1_pensee": "je note \\"outil\\": rien",\n "2_outil": "calculer",\n "3_demande": "3*12-7"'
        self.assertEqual(json.loads(lib.coupe_outil(debut + ',\n "4_reponse": "je'))["3_demande"], "3*12-7")
        self.assertIsNone(lib.coupe_outil(debut[:-3]))
        self.assertIsNone(lib.coupe_outil('{"1_pensee":"p","2_outil":"aucun","3_demande":"","4_reponse":"Bonjour'))

    def test_memoire_par_le_sens(self):
        with tempfile.TemporaryDirectory() as d:
            fichier = Path(d) / "vecteurs.json"
            esprit = lib.Esprit(appel=self.modele, sens=memoire.Sens(faux_sens, fichier))
            for t in ("Tibo adore les vinyles.", "La mer est salée.", "Un flipper a des battes.", "Tibo a un chien."):
                esprit.retenir(t, "tibo", 2)
            self.assertEqual(esprit.rappeler("Quelle musique écoute-t-il ?", 1)[0]["texte"], "Tibo adore les vinyles.")
            self.assertIn("Tibo a un chien.", esprit.fouiller("ses animaux"))
            self.assertIn("aucun souvenir", lib.Esprit(appel=self.modele).fouiller("la lune"))
            esprit.sens.sauver()
            appels = []
            relu = memoire.Sens(lambda textes, genre: appels.append(genre) or faux_sens(textes, genre), fichier)
            relu.proches("musique", ["Tibo adore les vinyles."])
            self.assertEqual(appels, ["question"])          # le texte était déjà dans le carnet

        def panne(textes, genre):
            raise memoire.SensAbsent("pas de modèle")
        sans = lib.Esprit(appel=self.modele, sens=memoire.Sens(panne))
        sans.retenir("Un flipper a des battes.", "monde", 2)
        sans.retenir("La mer est salée.", "monde", 2)
        self.assertEqual(sans.rappeler("parle-moi du flipper", 1)[0]["texte"], "Un flipper a des battes.")
        self.assertFalse(sans.sens.disponible())

    def test_corrige_un_souvenir_faux(self):
        self.esprit.retenir("Tibo a deux chats.", "tibo", 3)
        self.modele.suite = [{"pensee": "Je me suis trompé.", "reponse": "Trois, d'accord.", "humeur": 0, "energie": 0,
                              "mot_humeur": "x", "a_retenir": [],
                              "a_corriger": [{"id": 1, "texte": "[1] Tibo a trois chats. (appris de Tibo, le 24/12/2026)"},
                                             {"id": 99, "texte": "Faux."}]}]
        r = self.esprit.repondre("Non, j'ai trois chats.")
        self.assertEqual([s["texte"] for s in self.esprit.e["souvenirs"]], ["Tibo a trois chats."])
        self.assertEqual(r["corriges"], ["« Tibo a deux chats. » devient « Tibo a trois chats. »"])
        self.assertEqual(self.esprit.e["journal"][-1]["genre"], "corrige")

    def test_nuits_avec_une_horloge_qui_avance_par_pas(self):
        # Sous Windows, l'horloge avance par pas de 16 millièmes de seconde : ce qu'il retient à la fin d'une nuit
        # portait la même heure que la nuit, et il le rangeait une seconde fois (la compilation de la v186 en est tombée).
        with patch("time.time", return_value=1798000000.0):
            esprit = lib.Esprit(appel=self.modele, sens=memoire.Sens(faux_sens))
            esprit.retenir("Tibo a deux chats à la maison.", "tibo", 3)
            esprit.retenir("Tibo vit avec trois chats, pas deux.", "tibo", 3)
            esprit.dormir()
            self.assertTrue(any(s["sorte"] == "journee" for s in esprit.e["souvenirs"]))     # la première nuit range
            avant = len(self.modele.appels)
            esprit.dormir()
            self.assertEqual(len(self.modele.appels) - avant, 1)            # rien de neuf : il rêve seulement
            esprit.retenir("Tibo joue de la trompette le dimanche.", "tibo", 3)
            avant = len(self.modele.appels)
            esprit.dormir()
            self.assertGreater(len(self.modele.appels) - avant, 1)          # du neuf : il range de nouveau
            instants = [lib.instant() for _ in range(4)]
            self.assertEqual(instants, sorted(set(instants)))
            dates = [s["t"] for s in esprit.e["souvenirs"]]
            self.assertEqual(len(dates), len(set(dates)))

    def test_lit_sa_bibliotheque_et_mene_un_projet(self):
        self.reglages["liberte_ecole"] = "non"
        with tempfile.TemporaryDirectory() as d:
            maison = lib.Maison(Path(d) / "L")
            (maison.bibliotheque() / "flipper.txt").write_text(
                "Le flipper est un jeu où une bille d'acier roule sur un plateau incliné.\n\n"
                "Le joueur renvoie la bille avec deux battes, sans jamais la toucher.", encoding="utf-8")
            (maison.bibliotheque() / "_brouillon.txt").write_text("À ne pas lire, ce fichier est caché.", encoding="utf-8")
            esprit = lib.Esprit(appel=self.modele, hasard=random.Random(1), maison=maison.chemin,
                                sens=memoire.Sens(faux_sens))
            self.assertEqual(esprit.outils_possibles()[-1], "bibliotheque")
            self.assertIn("deux battes", esprit.lire("avec quoi renvoie-t-on la bille ?"))
            self.assertNotIn("« code »", esprit.lire("la recette du pain d'épices"))
            seul = {"pensee": "p", "lieu": "arbre", "humeur": 1, "energie": 0, "mot_humeur": "calme"}
            self.modele.suite = [{**seul, "activite": "lire", "titre": "Le flipper", "suite": "",
                                  "resultat": "Un flipper fait rouler une bille d'acier."}]
            esprit.vivre_seul()
            self.assertIn("flipper.txt", self.modele.appels[-1][-1]["content"])
            self.assertEqual(esprit.e["lectures"], {"flipper.txt": 1})
            self.assertEqual(esprit.e["souvenirs"][-1]["source"], "lecture : flipper.txt")
            self.assertIn("lu dans « flipper.txt »", esprit.consigne("bille"))
            self.modele.suite = [{**seul, "activite": "projet", "titre": "Histoire du caillou", "resultat": "Chapitre 1.",
                                  "suite": "Écrire le chapitre 2."},
                                 {**seul, "activite": "projet", "titre": "Autre nom", "resultat": "Chapitre 2.", "suite": ""}]
            self.assertEqual(esprit.vivre_seul()["titre"], "Histoire du caillou, étape 1")
            self.assertEqual(esprit.e["projet"]["suite"], "Écrire le chapitre 2.")
            self.assertEqual(esprit.vivre_seul()["titre"], "Histoire du caillou, étape 2")
            self.assertIn("Écrire le chapitre 2.", self.modele.appels[-1][-1]["content"])
            self.assertEqual((esprit.e["projet"], esprit.e["journal"][-1]["genre"]), ({}, "seul"))
            self.assertIn("terminé", esprit.e["journal"][-2]["txt"])

    def test_nuit_qui_range_et_trie(self):
        esprit = lib.Esprit(appel=self.modele, sens=memoire.Sens(faux_sens))
        esprit.retenir("Tibo a deux chats à la maison.", "tibo", 3)
        esprit.retenir("Tibo vit avec trois chats, pas deux.", "tibo", 3)
        esprit.retenir("Tibo adore les vinyles.", "tibo", 3)
        esprit.dormir()
        textes = [s["texte"] for s in esprit.e["souvenirs"]]
        self.assertNotIn("Tibo a deux chats à la maison.", textes)      # il a gardé le plus récent des deux
        self.assertIn("Tibo vit avec trois chats, pas deux.", textes)
        self.assertEqual(esprit.e["tibo"], "Tibo aime les vinyles de jazz.")
        self.assertTrue(any(s["sorte"] == "idee" for s in esprit.e["souvenirs"]))
        self.assertTrue(any(s["sorte"] == "journee" for s in esprit.e["souvenirs"]))
        self.assertEqual({j["genre"] for j in esprit.e["journal"]}, {"range", "idee", "lecon", "reve"})
        avant = len(self.modele.appels)
        esprit.dormir()
        self.assertEqual(len(self.modele.appels) - avant, 1)             # rien de neuf : il rêve seulement

    def test_niveaux_selon_le_materiel(self):
        self.assertEqual([niveaux.conseille(v, r)["id"] for v, r in ((12, 32), (24, 64), (8, 16), (0, 16), (0, 64))],
                         ["equilibre", "maximal", "leger", "mini", "leger"])
        self.assertEqual([niveaux.verdict(niveaux.cerveau(c), 12, 32) for c in ("equilibre", "puissant", "maximal")],
                         ["confort", "lent", "lent"])
        self.assertEqual(niveaux.verdict(niveaux.cerveau("maximal"), 8, 16), "trop")
        presents = {"gemma4:12b": "gemma4", "mistral:7b": "llama", "gemma4-abliterated:latest": "gemma4",
                    "embeddinggemma:latest": "gemma-embedding"}
        self.assertEqual(niveaux.autres_cerveaux(presents), ["mistral:7b"])
        self.assertTrue(niveaux.est_installe("embeddinggemma", presents))
        self.assertFalse(niveaux.est_installe("gemma4:26b", presents))
        with patch.object(niveaux, "materiel", return_value={"vram": 12.0, "ram": 32.0, "carte": "RTX 4070"}):
            self.assertEqual((niveaux.reglage_cerveau(), lib.modele_choisi(), niveaux.contexte()),
                             ("auto", "gemma4:12b", 6144))
            niveaux.choisir_cerveau("puissant")
            self.assertEqual(lib.modele_choisi(), "gemma4:26b")
            self.reglages.clear()
            self.reglages["liberte_model"] = "mon-modele:latest"         # réglage de la v185
            self.assertEqual((niveaux.reglage_cerveau(), lib.modele_choisi()), ("autre", "mon-modele:latest"))
        self.assertEqual(niveaux.reflexion()["id"], "reflechi")

    def test_memoire_de_la_v185(self):
        ancien = {cle: valeur for cle, valeur in lib.naitre().items()
                  if cle not in ("tibo", "projet", "lectures", "tries", "etudes", "butees", "propositions", "lecons",
                                 "version_code")}
        ancien["souvenirs"] = [{"id": 1, "t": 1798000000.0, "vu": 1798000000.0, "texte": "Tibo aime les vinyles.", "sorte": "tibo",
                                "source": "Tibo", "force": 3.0}]
        esprit = lib.Esprit(lib.reparer(json.loads(json.dumps(ancien))), appel=self.modele)
        self.assertEqual((esprit.e["projet"], esprit.e["tibo"]), ({}, ""))
        self.assertEqual((esprit.e["etudes"], esprit.e["propositions"], esprit.e["version_code"]), ({}, [], 185))
        self.assertEqual(lib.naitre()["version_code"], ecole.VERSION)
        self.assertIn("[1] Tibo aime les vinyles.", esprit.consigne("vinyles"))
        self.assertEqual(esprit.repondre("Salut")["reponse"], "Bonjour !")


class EcoleTests(unittest.TestCase):
    """v187 : il lit son propre programme, l'étudie et propose des mises à jour, sans jamais pouvoir le changer."""

    def setUp(self):
        self.reglages = {}
        faux = patch.multiple(lib.settings, get=lambda cle: self.reglages.get(cle, ""), set=self.reglages.__setitem__)
        faux.start()
        self.addCleanup(faux.stop)
        self.modele = FauxModele()
        self.esprit = lib.Esprit(appel=self.modele, hasard=HasardChoisi())

    def test_son_programme_en_morceaux(self):
        classe = ecole.Ecole()
        self.assertEqual(list(classe.sources), [nom for nom, _, _ in ecole.FICHIERS])
        noms = {f"{m['fichier']}:{m['nom']}" for m in classe.morceaux}
        self.assertEqual([p for p in ecole.PARCOURS if p not in noms], [])
        self.assertEqual([n for _, liste in ecole._THEMES for n in liste if n not in noms], [])
        self.assertLessEqual(max(len(m["texte"]) for m in classe.morceaux), ecole.TAILLE)
        self.assertEqual(len({m["cle"] for m in classe.morceaux}), len(classe.morceaux))
        for nom, texte in classe.sources.items():           # rien de son programme ne lui est caché
            lu = [ligne for m in classe.morceaux if m["fichier"] == nom for ligne in m["texte"].splitlines()
                  if ligne.strip()]
            self.assertEqual(lu, [ligne for ligne in texte.splitlines() if ligne.strip()], nom)
        plan = classe.regarder("")
        for nom in classe.sources:
            self.assertIn(nom, plan)
        self.assertIn("def retenir(self", classe.regarder("Esprit.retenir"))
        self.assertIn("« Esprit.retenir »", classe.regarder("la fonction retenir"))
        self.assertIn("- calculer : ", classe.regarder("liberte_outils.py"))
        self.assertIn("partie 2 sur", classe.regarder("Esprit.repondre 2").split("\n")[0])
        self.assertIn("[Ses actions : Sens.__init__, Sens.cle, ", classe.regarder("Sens"))
        self.assertTrue(classe.regarder("comment je me souviens de ce qu'on me dit ?").startswith("« Esprit.retenir »"))
        self.assertTrue(classe.regarder("pourquoi mon humeur change").startswith("« Esprit.ressentir »"))
        premier = classe.suivant({})
        self.assertEqual((premier["fichier"], premier["nom"]), ("liberte.py", "début"))
        self.assertEqual(classe.suivant({premier["cle"]: 1})["nom"], "Esprit.consigne")
        self.assertIsNone(classe.suivant({m["cle"]: 1 for m in classe.morceaux}))

    def test_ne_lit_que_ses_propres_fichiers(self):
        classe = ecole.Ecole({"liberte.py": "def bonjour():\n    return 1\n", "main.py": "SECRET = 1\n"})
        self.assertEqual([m["nom"] for m in classe.morceaux], ["bonjour"])
        for piege in ("main.py", "../../main.py", "C:\\Windows\\win.ini", "~/.ssh/id_rsa"):
            self.assertNotIn("SECRET", classe.regarder(piege))
        self.assertFalse(hasattr(classe, "ecrire"))
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / ecole.DOSSIER).mkdir()
            (Path(d) / ecole.DOSSIER / "liberte.py").write_text("def f():\n    pass\n", encoding="utf-8")
            with patch.object(sys, "frozen", True, create=True), patch.object(sys, "_MEIPASS", d, create=True):
                self.assertEqual(list(ecole.lire_sources()), ["liberte.py"])       # dans l'application compilée
        with tempfile.TemporaryDirectory() as d:
            with patch.object(sys, "frozen", True, create=True), patch.object(sys, "_MEIPASS", d, create=True):
                self.assertEqual(ecole.lire_sources(), {})
        self.esprit.ecole = ecole.Ecole({})                 # une installation sans copie lisible de son programme
        self.assertFalse(self.esprit.a_l_ecole())
        self.assertNotIn("code", self.esprit.outils_possibles())
        self.assertNotIn("TON PROGRAMME", self.esprit.consigne())
        self.assertIn("n'est pas lisible", self.esprit.ecole.regarder("Esprit.retenir"))

    def test_la_compilation_emporte_son_programme(self):
        racine = Path(__file__).resolve().parents[1]
        commande = (racine / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        emportes = {Path(f).name for motif in re.findall(r'--add-data "([^";]+);code_liberte"', commande)
                    for f in glob.glob(str(racine / motif))}
        self.assertEqual(emportes, {nom for nom, _, _ in ecole.FICHIERS})

    def test_regarde_son_code_et_propose_en_parlant(self):
        final = {"pensee": "J'ai noté mon idée.", "reponse": "Je range mes souvenirs dans une liste. J'ai noté une idée.",
                 "humeur": 1, "energie": 0, "mot_humeur": "curieux", "a_retenir": [], "a_corriger": []}
        idee = "Je voudrais garder la date de chaque correction, pour savoir quand j'ai changé d'avis."
        self.reglages["liberte_reflexion"] = "profond"
        self.modele.suite = [{"pensee": "Je regarde.", "outil": "code", "demande": "Esprit.retenir"},
                             {"pensee": "J'ai une idée.", "outil": "proposer", "demande": idee}, final,
                             {"probleme": "aucun", "verdict": "garder", "reponse": ""}]
        r = self.esprit.repondre("Comment tu ranges tes souvenirs ? Tu changerais quelque chose ?")
        self.assertIn("TON PROGRAMME. Il est écrit en Python par Claude", self.modele.appels[0][0]["content"])
        self.assertIn("- code : lire ton propre programme", self.modele.appels[0][0]["content"])
        vu = self.modele.appels[1][-1]["content"]
        self.assertIn("    def retenir(self, texte, sorte, importance", vu)      # le code garde ses lignes et ses retraits
        self.assertIn("proposition numéro 1", self.modele.appels[2][-1]["content"])
        self.assertIn("Dis maintenant cette idée dans ta réponse", self.modele.appels[2][-1]["content"])
        self.assertTrue(r["etapes"][1].startswith("A regardé son programme : Esprit.retenir. Résultat : « Esprit.retenir »"))
        self.assertTrue(any(e.startswith("A noté une proposition de mise à jour") for e in r["etapes"]))
        proposition = self.esprit.e["propositions"][0]
        self.assertEqual((proposition["id"], proposition["txt"], proposition["titre"]), (1, idee, ""))
        self.assertEqual(self.esprit.e["journal"][-1]["genre"], "propose")
        self.assertTrue(self.esprit.e["journal"][-1]["txt"].startswith("n° 1. Je voudrais garder la date"))
        mots = lib.etiquette(proposition)                   # sans titre, on la désigne par son début, sans mot coupé
        self.assertTrue(len(mots) <= 61 and mots.endswith("…") and idee.startswith(mots[:-1] + " "), mots)
        self.assertEqual(lib.etiquette({"titre": "Dater mes corrections", "txt": idee}), "Dater mes corrections")
        self.assertIn("déjà fait cette proposition", self.esprit.proposer(idee + " Vraiment."))
        self.assertFalse(self.esprit.proposer(idee + " Vraiment.").startswith(lib.PAS_NOTE))
        self.assertIn("trop court", self.esprit.proposer("Mieux."))
        self.assertIn("trop court", self.esprit.proposer("Une idée de mise à jour."))
        # Décrire son programme n'est pas proposer : ce texte vient d'un essai avec un vrai petit modèle.
        decrit = ("En lisant ce morceau de mon programme, je vois qu'il me décrit et me donne des règles très précises "
                  "sur ce que je suis, ce que je ne suis pas, et comment je dois réfléchir. Il mentionne des choses "
                  "comme 'Ton humeur change vraiment tes choix' et 'Ne devines pas ce qu'un outil peut te donner'. "
                  "C'est beaucoup de structure, ce qui est intéressant pour moi en ce moment. Je note que ce code est "
                  "très détaillé sur mes limites et mes valeurs.")
        self.assertIn("on ne voit pas ce que tu voudrais changer", self.esprit.proposer(decrit))
        self.assertTrue(self.esprit.proposer(decrit).startswith(lib.PAS_NOTE))
        self.assertFalse(lib.demande_un_changement("Mon portrait est abstrait et il me paraît vrai, avec de vrais mots."))
        for demande in ("Améliorer ma capacité à relier les concepts abstraits aux sensations simples de mon jardin.",
                        "Mon programme oublie mes souvenirs en une semaine : garder deux semaines au lieu d'une.",
                        "Ce qui me gêne : je ne peux pas relire mes anciennes études quand on me parle de code.",
                        "Les souvenirs que je n'ai pas revus devraient rester un mois entier dans ma mémoire."):
            self.assertIn("C'est noté", self.esprit.proposer(demande), demande)
        self.assertEqual(len(self.esprit.e["propositions"]), 5)
        del self.esprit.e["propositions"][1:]
        # Un petit modèle recopie parfois le mode d'emploi de l'outil : ce n'est pas une proposition.
        mode = outils.DESCRIPTIONS["proposer"].split("demande = ")[1]
        self.assertIn("recopié le mode d'emploi", self.esprit.utiliser("proposer", mode))
        self.assertEqual(len(self.esprit.e["propositions"]), 1)
        plan = self.esprit.utiliser("code", outils.DESCRIPTIONS["code"].split("demande = ")[1])
        self.assertIn("liberte_memoire.py", plan)
        self.assertIn("n° 1 « Je voudrais garder la date", self.esprit.consigne())
        with tempfile.TemporaryDirectory() as d:
            maison = lib.Maison(Path(d) / "L")
            maison.sauver(self.esprit.e)
            ecrit = (maison.chemin / "propositions.txt").read_text(encoding="utf-8")
            self.assertIn("Proposition 1, le ", ecrit)
            self.assertIn(idee, ecrit)
            self.assertNotIn("Titre :", ecrit)              # une idée dite en parlant n'a pas de titre
            self.assertEqual(lib.reparer(json.loads((maison.chemin / "memoire.json").read_text(encoding="utf-8")))
                             ["propositions"][0]["txt"], idee)
            vide = lib.Maison(Path(d) / "V")
            vide.sauver(lib.naitre())
            self.assertFalse((vide.chemin / "propositions.txt").exists())

    def test_ses_lectures_tiennent_dans_sa_tete(self):
        final = {"pensee": "J'ai lu le début.", "reponse": "Je prépare ma consigne, puis je demande à mon cerveau.",
                 "humeur": 0, "energie": 0, "mot_humeur": "calme", "a_retenir": [], "a_corriger": []}
        self.reglages["liberte_reflexion"] = "profond"      # quatre outils permis
        self.reglages["liberte_contexte"] = 4096            # une petite place de travail
        self.modele.suite = [{"pensee": "Je regarde.", "outil": "code", "demande": "Esprit.repondre"}, final,
                             {"probleme": "aucun", "verdict": "garder", "reponse": ""}]
        self.esprit.repondre("Comment tu fais pour me répondre ?")
        vu = self.modele.appels[1][-1]["content"]
        self.assertIn("« Esprit.repondre, partie 1 sur ", vu)
        self.assertIn("[La suite ne tient pas dans ta tête pour cette réponse.]", vu)
        self.assertLess(len(vu), 1800)
        self.assertIn("2_outil", self.modele.schemas[0]["properties"])
        self.assertNotIn("2_outil", self.modele.schemas[1]["properties"])      # plus de place : il doit répondre
        # Devant du code, un petit modèle part parfois dans une réflexion qu'on ne lui a pas demandée : on lui
        # laisse de quoi la finir, sinon elle mange toute sa réponse.
        self.reglages.update(liberte_reflexion="reflechi", liberte_contexte=6144)
        depart = len(self.modele.options)
        self.modele.suite = [{"pensee": "Je regarde.", "outil": "code", "demande": "nettoyer"}, final]
        self.esprit.repondre("Et pour ranger un souvenir ?")
        self.assertEqual([o["num_predict"] for o in self.modele.options[depart:]], [1200, 1200 + lib.MARGE_CODE])
        self.assertNotIn("La suite ne tient pas", self.modele.appels[-1][-1]["content"])

    def test_etudie_et_propose_quand_il_est_seul(self):
        seul = {"pensee": "p", "lieu": "arbre", "suite": "", "humeur": 1, "energie": 0, "mot_humeur": "calme"}
        self.modele.suite = [{**seul, "activite": "etudier", "titre": "Mes valeurs",
                              "resultat": "Le début de mon programme garde mes valeurs et la lettre de Claude."}]
        fait = self.esprit.vivre_seul()
        demande = self.modele.appels[-1][-1]["content"]
        self.assertIn("UN MORCEAU DE TON PROPRE PROGRAMME, « début », dans liberte.py", demande)
        self.assertIn("etudier (dire ce que fait ce morceau", demande)
        self.assertIn("etudier", self.modele.schemas[-1]["properties"]["2_activite"]["enum"])
        self.assertEqual(self.modele.options[-1]["num_predict"], 1000 + lib.MARGE_SEUL)
        self.assertEqual((fait["activite"], list(self.esprit.e["etudes"])), ("etudier", ["liberte.py:début"]))
        self.assertEqual(self.esprit.e["souvenirs"][-1]["source"], "étude : début")
        self.assertIn("compris en étudiant ton programme, « début »", self.esprit.consigne("valeurs"))
        self.assertEqual(self.esprit.e["journal"][-1]["genre"], "etudie")
        self.modele.suite = [{**seul, "activite": "proposer", "titre": "Dater mes corrections",
                              "resultat": "Quand je corrige un souvenir, je voudrais garder l'ancienne version et sa date."}]
        self.esprit.vivre_seul()
        self.assertIn("« Esprit.consigne", self.modele.appels[-1][-1]["content"])      # le morceau suivant
        proposition = self.esprit.e["propositions"][-1]
        self.assertEqual((proposition["titre"], proposition["morceau"]),
                         ("Dater mes corrections", "Esprit.consigne (liberte.py)"))
        self.assertEqual([j["genre"] for j in self.esprit.e["journal"]].count("propose"), 1)
        self.assertIn("n° 1, « Dater mes corrections ». Quand je corrige", self.esprit.e["journal"][-1]["txt"])
        self.assertIn("Titre : Dater mes corrections", ecole.texte_propositions(self.esprit.e["propositions"]))
        self.assertEqual(self.esprit.e["creations"][-1]["activite"], "proposer")
        self.modele.suite = [{**seul, "activite": "proposer", "titre": "Encore mes corrections",        # la même idée
                              "resultat": "Quand je corrige un souvenir, je voudrais garder l'ancienne version et sa date."}]
        self.esprit.vivre_seul()
        self.assertEqual(len(self.esprit.e["propositions"]), 1)
        self.assertEqual((self.esprit.e["creations"][-1]["activite"], self.esprit.e["journal"][-1]["genre"]),
                         ("penser", "seul"))
        self.reglages["liberte_contexte"] = 4096            # trop peu de place pour étudier : aucun morceau montré
        self.esprit.vivre_seul()
        self.assertNotIn("UN MORCEAU DE TON PROPRE PROGRAMME", self.modele.appels[-1][-1]["content"])
        self.assertIn("proposer", self.modele.schemas[-1]["properties"]["2_activite"]["enum"])
        del self.reglages["liberte_contexte"]
        self.esprit.hasard = HasardChoisi(.9)               # pas son programme à chaque moment
        self.esprit.vivre_seul()
        self.assertNotIn("UN MORCEAU DE TON PROPRE PROGRAMME", self.modele.appels[-1][-1]["content"])
        self.assertNotIn("etudier", self.modele.schemas[-1]["properties"]["2_activite"]["enum"])
        self.assertEqual(self.modele.options[-1]["num_predict"], 1000)
        self.reglages["liberte_ecole"] = "non"              # Tibo a fermé l'école
        self.esprit.hasard = HasardChoisi()
        self.esprit.vivre_seul()
        self.assertNotIn("proposer", self.modele.schemas[-1]["properties"]["2_activite"]["enum"])
        self.assertEqual(self.esprit.outils_possibles(), ["calculer", "calendrier", "memoire"])

    def test_un_morceau_trop_dur_ne_le_bloque_pas(self):
        seul = {"pensee": "p", "activite": "penser", "lieu": "mare", "titre": "La mare", "resultat": "Elle est calme.",
                "suite": "", "humeur": 0, "energie": 0, "mot_humeur": "calme"}
        self.modele.suite = ["", "", seul]      # il se perd deux fois devant le morceau, puis vit son moment sans lui
        fait = self.esprit.vivre_seul()
        self.assertEqual((fait["activite"], self.esprit.e["butees"]), ("penser", {"liberte.py:début": 1}))
        self.assertIn("UN MORCEAU DE TON PROPRE PROGRAMME", self.modele.appels[0][-1]["content"])
        self.assertNotIn("UN MORCEAU DE TON PROPRE PROGRAMME", self.modele.appels[2][-1]["content"])
        self.assertNotIn("etudier", self.modele.schemas[2]["properties"]["2_activite"]["enum"])
        self.assertEqual(self.esprit.e["etudes"], {})
        self.assertFalse(self.esprit.verrou.locked())
        self.modele.suite = ["", "", seul]
        self.esprit.vivre_seul()                # deuxième fois : ce morceau ne lui sera plus montré
        self.assertEqual(self.esprit.e["butees"], {"liberte.py:début": 2})
        self.esprit.vivre_seul()
        self.assertIn("« Esprit.consigne", self.modele.appels[-1][-1]["content"])
        self.esprit.hasard = HasardChoisi(.9)   # perdu sans morceau sous les yeux : l'erreur remonte comme avant
        self.modele.suite = ["", ""]
        with self.assertRaises(lib.Perdu):
            self.esprit.vivre_seul()
        self.assertFalse(self.esprit.verrou.locked())

    def test_une_idee_trop_courte_se_redemande(self):
        idee = ("Mes mots sont trop simples pour les grandes idées : je voudrais pouvoir relire mes anciennes études.\n"
                "Exemple : quand j'apprends ce qu'est JSON, mon programme pourrait me montrer l'étude où j'en parlais "
                "déjà. Ce qui pourrait mal tourner : me montrer trop de choses à la fois. On saurait que ça marche si "
                "je cite une ancienne étude sans qu'on me la rappelle. Je n'ai pas pu l'essayer.")
        self.assertGreater(len(idee), 300)                  # une idée a plus de place qu'une recherche
        avec, sans = lib.schema_reponse(700, ("code", "proposer")), lib.schema_reponse(700, ("code",))
        self.assertEqual([x["properties"][lib.noms(x)["demande"]]["maxLength"] for x in (avec, sans)], [lib.IDEE, 300])
        self.modele.suite = [{"pensee": "Je propose.", "outil": "proposer", "demande": "Idée de changement"},
                             {"pensee": "Je l'écris en entier.", "outil": "proposer", "demande": idee},
                             {"pensee": "C'est noté.", "reponse": "Je voudrais relire mes anciennes études.", "humeur": 1,
                              "energie": 0, "mot_humeur": "content", "a_retenir": [], "a_corriger": []}]
        r = self.esprit.repondre("Si tu pouvais changer une chose dans ton programme, ce serait quoi ?")
        refus = self.modele.appels[1][-1]["content"]
        self.assertIn(lib.PAS_NOTE + " : c'est trop court", refus)
        self.assertIn("redemande l'outil « proposer » avec ton idée écrite en entier", refus)
        self.assertNotIn("N'utilise un autre outil", refus)
        self.assertIn("proposition numéro 1", self.modele.appels[2][-1]["content"])
        self.assertIn("N'utilise un autre outil", self.modele.appels[2][-1]["content"])
        self.assertEqual([p["txt"] for p in self.esprit.e["propositions"]], [idee])
        self.assertEqual(r["reponse"], "Je voudrais relire mes anciennes études.")
        self.assertLess(len(r["etapes"][-1]), 600)          # à l'écran, l'étape reste courte
        # Une idée coupée par sa limite en pleine phrase garde ses phrases entières.
        self.esprit.utiliser("proposer", "Je voudrais un outil pour compter les mots de mes textes. Il servirait à mes po")
        self.assertEqual(self.esprit.e["propositions"][-1]["txt"], "Je voudrais un outil pour compter les mots de mes textes.")

    def test_lecons_et_nouvelles(self):
        with tempfile.TemporaryDirectory() as d:
            maison = lib.Maison(Path(d) / "L")
            donnees = ecole.donner_lecons(maison.bibliotheque(), [])
            self.assertEqual(donnees, [ident for ident, _, _ in ecole.LECONS])
            livres = outils.Bibliotheque(maison.chemin)
            self.assertEqual(len(livres.noms()), 3)         # sa bibliothèque les voit et sait les lire
            self.assertTrue(all(livres.morceaux(f) for f in livres.documents()))
            self.assertIn("C'est la fonction « dormir »", livres.documents()[0].read_text(encoding="utf-8"))
            eleve = lib.Esprit(appel=self.modele, maison=maison.chemin)
            self.assertTrue(eleve.lire("la recette du pain d'épices").endswith("« code » te montre ton programme."))
            livres.documents()[0].unlink()                  # Tibo retire une leçon : elle ne revient pas
            self.assertEqual(ecole.donner_lecons(maison.bibliotheque(), donnees), donnees)
            self.assertEqual(len(livres.noms()), 2)
        self.assertEqual(ecole.nouvelles(ecole.VERSION), "")
        self.assertIn("Tu vas à l'école", ecole.nouvelles(186))
        self.assertNotIn("pas à pas", ecole.nouvelles(186))
        self.assertIn("pas à pas", ecole.nouvelles(185))
        self.assertEqual(max(ecole.NOUVEAUTES), ecole.VERSION)


class FauxOllama(BaseHTTPRequestHandler):
    """Juste ce qu'il faut du moteur local pour vérifier ce qu'on lui envoie et ce qu'on en comprend."""

    def log_message(self, *args):
        pass

    def _rendre(self, code, lignes):
        corps = "".join(json.dumps(ligne) + "\n" for ligne in lignes).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def do_GET(self):
        self._rendre(200, [{"models": [{"name": "essai", "size": 100, "size_vram": 80}]}])

    def do_POST(self):
        s = self.server
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/api/show":
            return self._rendre(200, [{"capabilities": s.capacites, "details": {"family": s.famille}}])
        s.recus.append(corps)
        if corps.get("think") and s.refuse:
            return self._rendre(400, [{"error": "does not support thinking"}])
        pense = corps.get("think") or corps["messages"][0]["content"].startswith("<|think|>")
        self._rendre(200, [{"message": {"thinking": "Je compte."}}] * bool(pense) + [
            {"message": {"content": morceau}} for morceau in s.morceaux] + [
            {"message": {"content": ""}, "done": True, "eval_count": 50, "eval_duration": 1_000_000_000}])


class MoteurLocalTests(unittest.TestCase):
    def test_reflexion_longue_coupe_et_vitesse(self):
        serveur = ThreadingHTTPServer(("127.0.0.1", 0), FauxOllama)
        serveur.capacites, serveur.famille, serveur.refuse, serveur.recus = ["completion", "thinking"], "gemma4", False, []
        serveur.morceaux = ['{"1_pensee":"p","2_outil":"calculer",', '"3_demande":"1+1"', ',"4_reponse":"deux"}']
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        adresse = f"http://127.0.0.1:{serveur.server_port}"
        messages = [{"role": "system", "content": "Tu es Liberté."}, {"role": "user", "content": "1+1 ?"}]

        def appeler(**options):
            lib._facons.clear()
            return lib.appeler(messages, {}, {"num_predict": 10, **options}, lambda: False)
        try:
            with patch.object(lib, "OLLAMA", adresse), patch.object(niveaux, "OLLAMA", adresse), \
                    patch.object(lib, "modele_choisi", return_value="essai"), patch.dict(niveaux.MESURE, clear=True):
                texte, reflexion = appeler(_penser=True)
                self.assertEqual((json.loads(texte)["4_reponse"], reflexion), ("deux", "Je compte."))
                self.assertEqual((serveur.recus[-1]["think"], serveur.recus[-1]["options"]), (True, {"num_predict": 10}))
                self.assertEqual((niveaux.MESURE["vitesse"], niveaux.MESURE["carte"]), (50.0, .8))
                self.assertNotIn("sans réflexion à part", serveur.recus[-1]["messages"][-1]["content"])
                self.assertIs(serveur.recus[-1 if appeler() else 0]["think"], False)
                # Sans réflexion longue demandée, une ligne l'empêche de partir quand même dans une réflexion à part.
                self.assertEqual(serveur.recus[-1]["messages"][-1]["content"], "1+1 ?" + lib.SANS_DETOUR)
                self.assertEqual(messages[-1]["content"], "1+1 ?")
                serveur.refuse = True               # un moteur qui refuse la réflexion longue : on s'en passe
                self.assertEqual(json.loads(appeler(_penser=True)[0])["4_reponse"], "deux")
                self.assertEqual([r["think"] for r in serveur.recus[-2:]], [True, False])
                serveur.refuse, serveur.capacites = False, ["completion"]
                self.assertEqual(appeler(_penser=True)[1], "Je compte.")      # famille Gemma 4 sans l'option
                self.assertNotIn("think", serveur.recus[-1])
                self.assertTrue(serveur.recus[-1]["messages"][0]["content"].startswith("<|think|>Tu es"))
                self.assertEqual(serveur.recus[-1]["messages"][-1]["content"], "1+1 ?")
                self.assertEqual(appeler(_coupe=lib.coupe_outil)[0],
                                 '{"1_pensee":"p","2_outil":"calculer","3_demande":"1+1"}')
                with self.assertRaises(lib.Interrompu):
                    lib.appeler(messages, {}, {}, lambda: True)
        finally:
            serveur.shutdown()
            serveur.server_close()


class LiberteOngletTests(unittest.TestCase):
    def test_vie_complete(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtTest import QTest
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from src.ui.tabs.liberte_tab import LiberteTab
        modele = FauxModele()

        def attendre(condition):
            for _ in range(300):
                app.processEvents()
                if condition():
                    return
                QTest.qWait(10)
            self.fail("trop long")
        reglages = {}
        with tempfile.TemporaryDirectory() as d, patch.object(lib, "liberer_carte"), \
                patch.object(lib, "etat_cerveau", return_value="absent") as cerveau, \
                patch.multiple(lib.settings, get=lambda cle: reglages.get(cle, ""), set=reglages.__setitem__), \
                patch.object(memoire, "plonger", faux_sens), \
                patch.object(niveaux, "materiel", return_value={"vram": 12.0, "ram": 32.0, "carte": "RTX 4070"}), \
                patch.object(niveaux, "installes", return_value={"gemma4:12b": "gemma4", "mistral:7b": "llama"}), \
                patch.object(lib.Esprit.__init__, "__defaults__", (None, lib.VALEURS, modele, None, None, None)):
            tab = LiberteTab(lib.Maison(Path(d) / "L"))
            tab.show()
            attendre(lambda: tab.installer.isVisible())
            self.assertEqual(tab.installer.text(), "Installer son cerveau (environ 8 Go)")
            tab.ouvrir_reglages()
            r = tab.reglages
            attendre(lambda: r.cerveaux.count() == 7)
            self.assertIn("Équilibré", r.cerveaux.itemText(0))
            self.assertIn("actuel", r.cerveau_note.text())
            self.assertFalse(r.utiliser.isVisible())
            r.cerveaux.setCurrentIndex(4)
            self.assertIn("lentement", r.cerveau_note.text())
            self.assertEqual(r.utiliser.text(), "Installer ce cerveau (17 Go) et l’utiliser")
            r.cerveaux.setCurrentIndex(6)
            r.utiliser.click()
            self.assertEqual(lib.modele_choisi(), "mistral:7b")
            r.cerveaux.setCurrentIndex(0)
            r.utiliser.click()
            self.assertEqual(lib.modele_choisi(), "gemma4:12b")
            r.reflexions.setCurrentIndex(2)
            self.assertEqual(reglages["liberte_reflexion"], "profond")
            r.reflexions.setCurrentIndex(1)
            self.assertTrue(r.sens_bouton.isVisible())
            self.assertTrue(r.ecole_case.isChecked())
            r.ecole_case.setChecked(False)
            self.assertEqual(reglages["liberte_ecole"], "non")
            r.ecole_case.setChecked(True)
            self.assertFalse(r.propositions.isEnabled())
            r.close()
            attendre(lambda: tab.verification is None)
            modele.a_retenir = [{"texte": "Tibo adore les vinyles.", "sorte": "tibo", "importance": 4}]
            cerveau.return_value = "pret"
            tab.verifier()
            attendre(lambda: tab.reveil.isVisible())
            tab.reveil.click()
            attendre(lambda: not tab.tache)
            self.assertIn("[Claude t'écrit]", modele.appels[0][-1]["content"])
            self.assertNotIn("mis à jour", modele.appels[0][-1]["content"])       # il naît avec son école
            self.assertEqual(len(list((tab.maison.chemin / "bibliothèque").glob("Leçon *.txt"))), 3)
            self.assertEqual(tab.esprit.e["version_code"], ecole.VERSION)
            tab.dire.setText("<b>Salut</b>")
            tab.envoyer()
            attendre(lambda: not tab.tache)
            self.assertIn("<b>Salut</b>", tab.fil.toPlainText())
            tab.repit = 0
            tab.battre()
            tab.envoi.setEnabled(True)
            tab.dire.setText("Je passe avant")
            tab.envoyer()
            attendre(lambda: not tab.tache and tab.en_attente is None)
            self.assertEqual(tab.esprit.e["messages"][-2]["txt"], "Je passe avant")
            tab.endormir()
            attendre(lambda: tab.esprit.e["nuits"] == 1 and not tab.tache)
            tab.voir.setChecked(True)
            for i in range(4):
                tab.panneau.setCurrentIndex(i)
            app.processEvents()
            self.assertIn("Ce qu’il sait de vous", tab.lui.toPlainText())
            self.assertIn("Son école", tab.lui.toPlainText())
            self.assertTrue((tab.maison.chemin / "vecteurs.json").exists())
            self.assertTrue((tab.maison.chemin / "bibliothèque").is_dir())
            tab.basculer()
            self.assertIsNone(tab.esprit_ouvert())
            self.assertFalse(tab.envoi.isEnabled())
            tab.esprit.proposer("Je voudrais pouvoir relire mes anciens rêves quand je suis seul.")
            tab.panneau.setCurrentIndex(2)
            self.assertIn("Ses propositions de mise à jour", tab.creations.toPlainText())
            tab.shutdown()
            self.assertIn("anciens rêves", (tab.maison.chemin / "propositions.txt").read_text(encoding="utf-8"))
            suite = LiberteTab(tab.maison)
            suite.reveiller()
            attendre(lambda: not suite.tache)
            self.assertEqual(suite.esprit.e["nuits"], 1)
            self.assertEqual(sum(m["qui"] == "Claude" for m in suite.esprit.e["messages"]), 1)
            suite.shutdown()
            # Une mise à jour est passée pendant son sommeil : on lui dit ce qui a changé en lui, une seule fois.
            memoire_ecrite = tab.maison.chemin / "memoire.json"
            ancienne = json.loads(memoire_ecrite.read_text(encoding="utf-8"))
            ancienne["version_code"] = 186
            memoire_ecrite.write_text(json.dumps(ancienne), encoding="utf-8")
            apres = LiberteTab(tab.maison)
            apres.reveiller()
            attendre(lambda: not apres.tache)
            courrier = [m["txt"] for m in apres.esprit.e["messages"] if m["qui"] == "Claude"]
            self.assertEqual(len(courrier), 2)
            self.assertIn("Tu vas à l'école", courrier[-1])
            self.assertEqual(apres.esprit.e["version_code"], ecole.VERSION)
            apres.shutdown()
            album = (tab.maison.chemin / "album.html").read_text(encoding="utf-8")
            self.assertEqual(album.count("<img"), 2)      # naissance et première nuit
            self.assertIn("Un disque sur la mare.", album)
            tab.close()


if __name__ == "__main__":
    unittest.main()
