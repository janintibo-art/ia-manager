import json
import os
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.backend import liberte as lib


class FauxModele:
    """Répond selon le schéma demandé et garde la trace de ce qu'on lui a dit."""

    def __init__(self):
        self.appels, self.brut, self.a_retenir = [], None, []

    def __call__(self, messages, schema, options, arret):
        self.appels.append(messages)
        if arret():
            raise lib.Interrompu()
        if self.brut is not None:
            return self.brut
        champs = schema["properties"]
        if "reponse" in champs:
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
        with tempfile.TemporaryDirectory() as d, patch.object(lib, "liberer_carte"), \
                patch.object(lib, "etat_cerveau", return_value="absent") as cerveau, \
                patch.object(lib.Esprit.__init__, "__defaults__", (None, lib.VALEURS, modele, None)):
            tab = LiberteTab(lib.Maison(Path(d) / "L"))
            tab.show()
            attendre(lambda: tab.installer.isVisible())
            cerveau.return_value = "pret"
            tab.verifier()
            attendre(lambda: tab.reveil.isVisible())
            tab.reveil.click()
            attendre(lambda: not tab.tache)
            self.assertIn("[Claude t'écrit]", modele.appels[0][-1]["content"])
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
            for i in range(4):
                tab.panneau.setCurrentIndex(i)
            app.processEvents()
            tab.basculer()
            self.assertIsNone(tab.esprit_ouvert())
            self.assertFalse(tab.envoi.isEnabled())
            tab.shutdown()
            suite = LiberteTab(tab.maison)
            suite.reveiller()
            attendre(lambda: not suite.tache)
            self.assertEqual(suite.esprit.e["nuits"], 1)
            self.assertEqual(sum(m["qui"] == "Claude" for m in suite.esprit.e["messages"]), 1)
            suite.shutdown()
            album = (tab.maison.chemin / "album.html").read_text(encoding="utf-8")
            self.assertEqual(album.count("<img"), 2)      # naissance et première nuit
            self.assertIn("Un disque sur la mare.", album)
            tab.close()


if __name__ == "__main__":
    unittest.main()
