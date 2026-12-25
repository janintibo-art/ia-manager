"""Les réglages de Liberté : la taille de son cerveau selon le PC, sa façon de réfléchir, sa mémoire, sa
bibliothèque, son école, le dossier qu'il peut créer lui-même, et ce que Tibo lui ouvre hors de son dossier."""
import sys

from PyQt6.QtCore import QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QInputDialog, QLabel, QProgressBar, QPushButton,
    QScrollArea, QVBoxLayout, QWidget,
)

from src.backend import liberte as lib
from src.backend import liberte_dehors as dehors
from src.backend import liberte_ecole as ecole
from src.backend import liberte_memoire as memoire
from src.backend import liberte_niveaux as niveaux
from src.backend import settings
from src.ui.workers import DownloadWorker, FunctionWorker


def go(nombre):
    return f"{nombre:.1f}".replace(".", ",").replace(",0", "") + " Go"


class ReglagesLiberte(QDialog):
    change = pyqtSignal(bool)       # un réglage a changé ; True si c'est son cerveau

    def __init__(self, maison, parent=None, etat=None):
        super().__init__(parent)
        self.maison = maison
        self.etat = etat or (lambda: None)      # sa mémoire s'il est réveillé, pour dire où il en est
        self.presents = None        # les modèles installés dans Ollama ; None tant qu'on ne sait pas
        self.lecture = None
        self.telechargement = None
        self.apres = None
        self.liberation = None
        self.refus_de_pret = ""     # pourquoi le dernier logiciel choisi ne se prête pas, s'il ne se prête pas
        self.setWindowTitle("Les réglages de Liberté")
        self.setMinimumWidth(620)
        # Les réglages défilent au-dessus d'une rangée de boutons fixe : sur un petit écran, tout reste atteignable.
        self.contenu = QWidget()
        racine = QVBoxLayout(self.contenu)
        racine.setSpacing(8)
        self.zone = zone = QScrollArea()
        zone.setWidgetResizable(True)
        zone.setFrameShape(QFrame.Shape.NoFrame)
        zone.setWidget(self.contenu)
        cadre = QVBoxLayout(self)
        cadre.setContentsMargins(0, 0, 0, 0)
        cadre.setSpacing(0)
        cadre.addWidget(zone, 1)

        def titre(texte):
            label = QLabel(texte)
            label.setObjectName("Title")
            racine.addWidget(label)

        def note():
            label = QLabel()
            label.setObjectName("Muted")
            label.setWordWrap(True)
            racine.addWidget(label)
            return label

        titre("Son cerveau")
        self.pc = note()
        self.cerveaux = QComboBox()
        self.cerveaux.setAccessibleName("Taille de son cerveau")
        self.cerveaux.currentIndexChanged.connect(self.montrer_cerveau)
        racine.addWidget(self.cerveaux)
        self.cerveau_note = note()
        self.barre = QProgressBar()
        self.barre.hide()
        racine.addWidget(self.barre)
        rang = QHBoxLayout()
        self.utiliser = QPushButton()
        self.utiliser.setObjectName("Primary")
        self.utiliser.clicked.connect(self.choisir_cerveau)
        self.annuler = QPushButton("Annuler le téléchargement")
        self.annuler.clicked.connect(lambda: self.telechargement and self.telechargement.stop())
        self.annuler.hide()
        rang.addWidget(self.utiliser)
        rang.addWidget(self.annuler)
        rang.addStretch(1)
        racine.addLayout(rang)

        titre("Sa façon de réfléchir")
        self.reflexions = QComboBox()
        self.reflexions.setAccessibleName("Sa façon de réfléchir")
        for r in niveaux.REFLEXIONS:
            self.reflexions.addItem(r["nom"], r["id"])
        self.reflexions.setCurrentIndex(self.reflexions.findData(niveaux.reflexion()["id"]))
        self.reflexions.currentIndexChanged.connect(self.choisir_reflexion)
        racine.addWidget(self.reflexions)
        self.reflexion_note = note()

        titre("Sa mémoire par le sens")
        self.sens_note = note()
        rang = QHBoxLayout()
        self.sens_bouton = QPushButton("Installer sa mémoire par le sens (0,6 Go)")
        self.sens_bouton.clicked.connect(lambda: self.telecharger(memoire.modele_sens(), None))
        rang.addWidget(self.sens_bouton)
        rang.addStretch(1)
        racine.addLayout(rang)

        titre("Sa bibliothèque")
        self.livres_note = note()

        titre("Son école")
        self.ecole_note = note()
        self.ecole_case = QCheckBox("Il peut lire son programme et proposer des mises à jour")
        self.ecole_case.setChecked(ecole.active())
        self.ecole_case.toggled.connect(self.choisir_ecole)
        racine.addWidget(self.ecole_case)

        titre("Son dossier à lui")
        self.rangement_note = note()
        self.rangement_case = QCheckBox("Il peut créer un dossier à lui et y ranger ce qu’il veut")
        self.rangement_case.setChecked(settings.get("liberte_rangement") != "non")
        self.rangement_case.toggled.connect(self.choisir_rangement)
        self.a_lui = QPushButton("Ouvrir ce dossier")
        self.a_lui.setToolTip("Le dossier qu’il a créé lui-même, avec ce qu’il y a rangé")
        self.a_lui.clicked.connect(self.ouvrir_rangement)
        rang = QHBoxLayout()            # son bouton est ici : le rang du bas n'a de place que pour trois
        rang.addWidget(self.rangement_case)
        rang.addStretch(1)
        rang.addWidget(self.a_lui)
        racine.addLayout(rang)

        titre("Son atelier")
        self.atelier_note = note()
        self.atelier_case = QCheckBox("Il peut composer des mélodies et construire des scènes en 3D")
        self.atelier_case.setChecked(lib.atelier.ouvert())
        self.atelier_case.toggled.connect(self.choisir_atelier)
        self.son_atelier = QPushButton("Ouvrir son atelier")
        self.son_atelier.setToolTip("Ses mélodies (fichiers .mid) et ses scènes (projets Godot, fichiers Blender)")
        self.son_atelier.clicked.connect(self.ouvrir_atelier)
        rang = QHBoxLayout()
        rang.addWidget(self.atelier_case)
        rang.addStretch(1)
        rang.addWidget(self.son_atelier)
        racine.addLayout(rang)

        # Son espace d'essai : ouvert tant que Tibo ne le ferme pas ici. Fermé, il n'a plus ni l'outil ni le cours.
        titre("Son cours de code et son espace d’essai")
        self.code_note = note()
        self.code_case = QCheckBox("Il peut suivre son cours de code et essayer ses programmes")
        self.code_case.setChecked(lib.cours.ouvert())
        self.code_case.toggled.connect(self.choisir_code)
        self.ses_programmes = QPushButton("Ouvrir ses programmes")
        self.ses_programmes.setToolTip("Les programmes qu’il a écrits, gardés comme des textes : votre PC ne les lance pas")
        self.ses_programmes.clicked.connect(self.ouvrir_programmes)
        rang = QHBoxLayout()
        rang.addWidget(self.code_case)
        rang.addStretch(1)
        rang.addWidget(self.ses_programmes)
        racine.addLayout(rang)

        # Hors de son dossier : fermé tant que Tibo n'a pas coché ou prêté, et toujours par son accord ensuite.
        titre("Internet et logiciels")
        self.internet_note = note()
        self.internet_case = QCheckBox("Il peut me demander d’aller lire sur Internet")
        self.internet_case.setChecked(settings.get("liberte_internet") == "oui")
        self.internet_case.toggled.connect(self.choisir_internet)
        self.redemander = QPushButton("Tout redemander")
        self.redemander.setToolTip("Retire vos « oui, toujours » : chaque recherche et chaque site repassent par vous")
        self.redemander.clicked.connect(self.tout_redemander)
        rang = QHBoxLayout()
        rang.addWidget(self.internet_case)
        rang.addStretch(1)
        rang.addWidget(self.redemander)
        racine.addLayout(rang)
        self.logiciels_note = note()
        self.pretes = QComboBox()
        self.pretes.setAccessibleName("Les logiciels que vous lui prêtez")
        self.preter = QPushButton("Prêter un logiciel…")
        self.preter.clicked.connect(self.choisir_logiciel)
        self.reprendre = QPushButton("Reprendre")
        self.reprendre.setToolTip("Ne plus lui prêter le logiciel choisi dans la liste")
        self.reprendre.clicked.connect(self.reprendre_logiciel)
        rang = QHBoxLayout()
        rang.addWidget(self.preter)
        rang.addWidget(self.pretes, 1)
        rang.addWidget(self.reprendre)
        racine.addLayout(rang)
        racine.addStretch(1)
        self.pied = QWidget()
        rang = QHBoxLayout(self.pied)
        ouvrir = QPushButton("Sa bibliothèque")
        ouvrir.clicked.connect(self.ouvrir_bibliotheque)
        self.propositions = QPushButton("Ses propositions")
        self.propositions.clicked.connect(self.ouvrir_propositions)
        self.carnet = QPushButton("Son carnet")
        self.carnet.clicked.connect(self.ouvrir_carnet)
        fermer = QPushButton("Fermer")
        fermer.clicked.connect(self.close)
        rang.addWidget(QLabel("Ouvrir :"))      # trois boutons : leur nom doit rester court pour tenir sur un rang
        rang.addWidget(ouvrir)
        rang.addWidget(self.propositions)
        rang.addWidget(self.carnet)
        rang.addStretch(1)
        rang.addWidget(fermer)
        cadre.addWidget(self.pied)
        self.montrer_reflexion()
        self.montrer_ecole()
        self.montrer_rangement()
        self.montrer_atelier()
        self.montrer_code()
        self.montrer_dehors()

    # ---------------------------------------------------------------- ce que le PC permet
    def showEvent(self, event):
        super().showEvent(event)
        self.relire()

    def relire(self):
        """Regarde, sans bloquer l'écran, ce qui est installé et ce que le PC a dans le ventre."""
        if self.lecture is not None:
            return
        self.lecture = FunctionWorker(lambda: (niveaux.installes(), niveaux.materiel()))
        self.lecture.done.connect(self.lu)
        self.lecture.start()

    def lu(self, ok, valeur):
        self.lecture = None
        self.presents, m = valeur if ok else (None, niveaux.materiel())
        carte = f"{m['carte']}, {go(m['vram'])}" if m["vram"] else "pas de carte graphique reconnue"
        self.pc.setText(f"Ce PC : {carte} ; {go(m['ram'])} de mémoire vive. Changer de cerveau ne change ni sa "
                        "mémoire ni son caractère : ils sont dans son dossier.")
        actuel = niveaux.reglage_cerveau()
        choisi = self.cerveaux.currentData() or (actuel, settings.get("liberte_model") or "")
        self.cerveaux.blockSignals(True)
        self.cerveaux.clear()
        conseil = niveaux.conseille(m["vram"], m["ram"])
        self.cerveaux.addItem(f"Automatique : {conseil['nom']}, le mieux adapté à ce PC", ("auto", ""))
        for c in niveaux.CERVEAUX:
            self.cerveaux.addItem(f"{c['nom']} · {go(c['go'])} · {niveaux.VERDICTS[niveaux.verdict(c, m['vram'], m['ram'])]}",
                                  (c["id"], ""))
        for nom in niveaux.autres_cerveaux(self.presents):
            self.cerveaux.addItem(f"Autre modèle déjà installé : {nom}", ("autre", nom))
        rang = next((i for i in range(self.cerveaux.count()) if self.cerveaux.itemData(i) == tuple(choisi)), 0)
        self.cerveaux.setCurrentIndex(rang)
        self.cerveaux.blockSignals(False)
        self.montrer_cerveau()
        self.montrer_sens()
        self.montrer_livres()
        self.montrer_ecole()
        self.montrer_rangement()
        self.montrer_atelier()
        self.montrer_code()
        self.montrer_dehors()
        self.agrandir()

    def agrandir(self):
        """Donne à la fenêtre la taille de son contenu, sans dépasser l'écran ni jamais la rétrécir. La largeur
        d'abord : une case à cocher ne se replie pas, et une ligne plus longue que la fenêtre ferait couper à
        droite tous ses réglages."""
        self.ensurePolished()
        self.contenu.layout().activate()        # sinon il répond de mémoire, avec ses mesures d'avant
        ecran = self.screen().availableGeometry() if self.screen() else None
        large = self.contenu.minimumSizeHint().width() + self.zone.verticalScrollBar().sizeHint().width() + 4
        large = max(self.width(), min(large, ecran.width() - 40) if ecran else large)
        voulue = self.contenu.heightForWidth(max(large, 620))
        voulue = (voulue if voulue > 0 else self.contenu.sizeHint().height()) + self.pied.sizeHint().height() + 12
        voulue = max(self.height(), min(ecran.height() - 80 if ecran else 900, voulue))
        if (large, voulue) != (self.width(), self.height()):
            self.resize(large, voulue)

    # ---------------------------------------------------------------- son cerveau
    def vise(self):
        """Le cerveau montré dans la liste : (réglage, fiche du niveau)."""
        ident, nom = self.cerveaux.currentData() or ("auto", "")
        m = niveaux.materiel()
        if ident == "auto":
            return ident, niveaux.conseille(m["vram"], m["ram"])
        if ident == "autre":
            return ident, {"id": "autre", "nom": "Autre modèle", "modele": nom, "go": 0.0, "besoin": 0.0,
                           "texte": "Un modèle que vous avez installé vous-même. Les modèles « débridés » ne sont "
                                    "pas proposés : Liberté doit pouvoir dire non."}
        return ident, niveaux.cerveau(ident)

    def montrer_cerveau(self, *_args):
        ident, fiche = self.vise()
        m = niveaux.materiel()
        installe = niveaux.est_installe(fiche["modele"], self.presents)
        actuel = ident == niveaux.reglage_cerveau() and fiche["modele"] == lib.modele_choisi()
        lignes = [fiche["texte"]]
        if fiche["besoin"]:
            lignes.append(niveaux.EXPLICATIONS[niveaux.verdict(fiche, m["vram"], m["ram"])])
        if self.presents is None:
            lignes.append("Ollama ne répond pas : ouvrez-le pour voir ce qui est installé.")
        elif actuel and installe:
            lignes.append("C’est son cerveau actuel." + self.mesure(fiche["modele"]))
        elif installe:
            lignes.append("Déjà installé sur ce PC.")
        else:
            lignes.append(f"Pas encore installé : « {fiche['modele']} », gratuit, téléchargé une seule fois.")
        self.cerveau_note.setText(" ".join(lignes))
        self.utiliser.setText("Utiliser ce cerveau" if installe else
                              f"Installer ce cerveau ({go(fiche['go'])}) et l’utiliser" if fiche["go"] else
                              "Installer ce cerveau et l’utiliser")
        self.utiliser.setVisible(self.presents is not None and not (actuel and installe))
        self.utiliser.setEnabled(self.telechargement is None)

    @staticmethod
    def mesure(modele):
        mesure = niveaux.MESURE
        if mesure.get("modele") != modele or not mesure.get("vitesse"):
            return ""
        texte = f" Vitesse mesurée : environ {max(1, round(mesure['vitesse'] * .75))} mots par seconde."
        if "carte" in mesure and niveaux.materiel()["vram"]:
            part = round(mesure["carte"] * 100)
            texte += (" Il tient en entier dans la carte graphique." if part >= 97 else
                      f" {part} % tient dans la carte graphique, le reste tourne sur le processeur : c’est plus "
                      "lent. Fermez les jeux ouverts, ou choisissez un cerveau plus petit.")
        return texte

    def choisir_cerveau(self):
        ident, fiche = self.vise()
        if niveaux.est_installe(fiche["modele"], self.presents):
            self.appliquer(ident, fiche["modele"])
        else:
            self.telecharger(fiche["modele"], lambda: self.appliquer(ident, fiche["modele"]))

    def appliquer(self, ident, modele):
        ancien = lib.modele_choisi()
        niveaux.choisir_cerveau(ident, modele)
        if lib.modele_choisi() != ancien:       # l'ancien cerveau rend sa place dans la carte graphique
            self.liberation = FunctionWorker(lib.liberer_carte, ancien)
            self.liberation.start()
        self.montrer_cerveau()
        self.change.emit(True)

    # ---------------------------------------------------------------- téléchargements
    def telecharger(self, modele, apres):
        if self.telechargement is not None:
            return
        from src.backend.ai_manager import AIManager
        self.apres = apres
        self.barre.setRange(0, 0)
        self.barre.show()
        self.annuler.show()
        self.utiliser.setEnabled(False)
        self.sens_bouton.setEnabled(False)
        self.telechargement = DownloadWorker(AIManager(), modele)
        self.telechargement.progress.connect(self.progression)
        self.telechargement.finished_ok.connect(self.telecharge)
        self.telechargement.start()

    def progression(self, fait, total):
        if total:
            self.barre.setRange(0, 100)
            self.barre.setValue(int(fait * 100 / total))
            self.barre.setFormat(f"{fait / 1e9:.1f} Go sur {total / 1e9:.1f} Go")

    def telecharge(self, ok, erreur):
        apres, self.apres, self.telechargement = self.apres, None, None
        self.barre.hide()
        self.annuler.hide()
        self.sens_bouton.setEnabled(True)
        if ok:
            if apres:
                self.presents = {**(self.presents or {}), self.vise()[1]["modele"]: ""}
                apres()
            else:
                self.change.emit(False)
            self.relire()
        else:
            self.montrer_cerveau()
            self.cerveau_note.setText(f"Le téléchargement n’est pas terminé. {erreur} Il reprendra où il s’est "
                                      "arrêté. Si le modèle est refusé, mettez Ollama à jour.")

    # ---------------------------------------------------------------- réflexion, mémoire, bibliothèque
    def choisir_reflexion(self, *_args):
        settings.set("liberte_reflexion", self.reflexions.currentData())
        self.montrer_reflexion()
        self.change.emit(False)

    def montrer_reflexion(self):
        sans_outils = not niveaux.reflexion()["outils"] and (dehors.internet_ouvert() or dehors.logiciels())
        self.reflexion_note.setText(niveaux.reflexion()["texte"] + (
            " Dans cette façon de réfléchir il n’a pas ses outils : ni Internet, ni logiciels." if sans_outils else ""))

    def montrer_sens(self):
        installe = niveaux.est_installe(memoire.modele_sens(), self.presents)
        self.sens_note.setText(
            "Installée. Il retrouve ses souvenirs par ce qu’ils veulent dire, et trie en dormant ceux qui se "
            "répètent ou se contredisent." if installe else
            "Un petit modèle gratuit qui lui fait retrouver un souvenir par ce qu’il veut dire, même avec d’autres "
            "mots. Sans lui, il cherche seulement par les mots.")
        self.sens_bouton.setVisible(self.presents is not None and not installe)

    def montrer_livres(self):
        try:
            nombre = len(lib.outils.Bibliotheque(self.maison.chemin).documents())
        except OSError:
            nombre = 0
        self.livres_note.setText(
            ("Elle est vide. " if not nombre else "1 document. " if nombre == 1 else f"{nombre} documents. ")
            + "Déposez-y des textes (.txt, .md, .pdf, .docx) : il les lira quand il est seul et s’en servira pour "
              "réfléchir. " + ("Sur Internet aussi, c’est vous qui décidez de ce qu’il lit, en répondant oui ou non."
                               if dehors.internet_ouvert() else
                               "Il n’a pas Internet : c’est vous qui choisissez ce qu’il lit."))

    def montrer_ecole(self):
        e = self.etat()
        etudes, idees = (len(e.get("etudes") or {}), len(e.get("propositions") or [])) if e else (0, 0)
        pages = len(e.get("carnet") or {}) if e else 0
        ou_il_en_est = (f" Il a étudié {etudes} {'morceau' if etudes < 2 else 'morceaux'} de son programme, écrit "
                        f"{pages} {'page' if pages < 2 else 'pages'} de son carnet et fait "
                        f"{idees} {'proposition' if idees < 2 else 'propositions'}." if e else "")
        self.ecole_note.setText(
            "Il lit son propre programme, tient un carnet de ce qu’il en comprend, et écrit ses idées de mise à jour "
            "dans son dossier. Il ne peut pas changer son programme lui-même : c’est vous et Claude qui décidez."
            + ou_il_en_est)
        self.propositions.setEnabled((self.maison.chemin / "propositions.txt").exists())
        self.carnet.setEnabled((self.maison.chemin / "carnet.txt").exists())

    def rangement(self):
        """Le dossier qu'il a créé lui-même : (son chemin, combien de textes), ou (None, 0). D'après sa mémoire s'il
        est réveillé, sinon d'après le mot que son programme laisse dans ce dossier."""
        e = self.etat()
        etat = (e.get("rangement") or {}) if e else {"nom": lib.rangement.retrouver(self.maison.chemin)}
        a_lui = lib.rangement.Rangement(self.maison.chemin, etat if isinstance(etat, dict) else {})
        racine = a_lui.racine()
        return (racine, len(a_lui.textes())) if racine is not None and racine.is_dir() else (None, 0)

    def montrer_rangement(self):
        racine, textes = self.rangement()
        ou_il_en_est = (" Il ne l’a pas encore créé : c’est lui qui décide quand." if racine is None else
                        f" Il l’a appelé « {racine.name} » et y a rangé "
                        f"{'un texte' if textes == 1 else f'{textes} textes' if textes else 'encore rien'}.")
        self.rangement_note.setText(
            "Un dossier qu’il crée lui-même, à l’intérieur du sien. Il choisit son nom et y garde les textes qu’il "
            "veut, sans que rien s’y efface. Il n’y écrit que du texte, rien n’en sort, et vous pouvez tout lire."
            + (ou_il_en_est if self.etat() or racine is not None else ""))
        self.a_lui.setEnabled(racine is not None)

    def choisir_rangement(self, ouvert):
        settings.set("liberte_rangement", "" if ouvert else "non")
        self.change.emit(False)

    def ouvrir_rangement(self):
        racine, _ = self.rangement()
        if racine is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(racine)))

    # ---------------------------------------------------------------- son atelier
    def atelier(self):
        """Son atelier, tel qu'il est sur le disque : il ne prend pas le nom du dossier que Liberté a créé lui-même."""
        e = self.etat()
        etat = (e.get("rangement") or {}) if e else {"nom": lib.rangement.retrouver(self.maison.chemin)}
        a_lui = lib.rangement.Rangement(self.maison.chemin, etat if isinstance(etat, dict) else {})
        return lib.atelier.Atelier(self.maison.chemin, a_lui)

    def montrer_atelier(self):
        atelier = self.atelier()
        oeuvres = atelier.oeuvres()
        melodies = sum(1 for o in oeuvres if o["genre"] == "melodie")
        self.atelier_note.setText(
            "Il y écrit des notes ou des formes, et son programme en fait de vrais fichiers : une mélodie (fichier "
            ".mid) pour FL Studio ou un autre logiciel de musique, une scène en 3D pour Godot et pour Blender. Il "
            "ne pilote aucun logiciel : il n’entend pas et ne voit pas ce qu’il crée, c’est vous qui lui direz ce "
            "que cela donne. Prêtez-lui ces logiciels ci-dessous s’il doit pouvoir vous proposer d’y ouvrir une œuvre."
            + (f" Il a composé {melodies} mélodie{'s' if melodies > 1 else ''} et construit "
               f"{len(oeuvres) - melodies} scène{'s' if len(oeuvres) - melodies > 1 else ''}." if oeuvres else ""))
        self.son_atelier.setEnabled(atelier.existe())

    def choisir_atelier(self, ouvert):
        settings.set("liberte_atelier", "" if ouvert else "non")
        self.change.emit(False)

    def ouvrir_atelier(self):
        atelier = self.atelier()
        if atelier.existe():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(atelier.racine())))

    # ---------------------------------------------------------------- son cours de code
    def programmes(self):
        """Le dossier de ses programmes s'il existe, et combien il en a écrit à lui : (chemin ou None, nombre)."""
        siens = lib.cours.Programmes(self.atelier())
        try:
            dossier = siens.dossier()
        except OSError:
            return None, 0
        return (dossier, len(siens.liste())) if dossier.is_dir() else (None, 0)

    def montrer_code(self):
        e = self.etat()
        dossier, siens = self.programmes()
        ou_il_en_est = (" " + lib.cours.resume(dict(e.get("cours") or {})).replace("'", "’") if e else "") + (
            f" Il a aussi gardé {siens} programme{'s' if siens > 1 else ''} à lui." if siens else "")
        self.code_note.setText(
            "Son espace d’essai est un petit Python à part, écrit pour lui, qui ne sait que calculer et afficher : il "
            "n’ouvre aucun fichier, ne va pas sur Internet et ne touche à rien sur votre PC. Liberté y lance les "
            "programmes qu’il écrit, lit ses erreurs et se corrige. Son cours de code lui donne un exercice à la "
            "fois et vérifie sa réponse. Ses programmes sont gardés dans son atelier comme des textes : votre PC ne "
            "les lance jamais. Ce cours ne change pas son modèle : il lui donne de l’entraînement, une méthode et "
            "des souvenirs." + ou_il_en_est)
        self.ses_programmes.setEnabled(dossier is not None)

    def choisir_code(self, ouvert):
        settings.set("liberte_essai", "" if ouvert else "non")
        self.change.emit(False)

    def ouvrir_programmes(self):
        dossier, _ = self.programmes()
        if dossier is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(dossier)))

    # ---------------------------------------------------------------- hors de son dossier
    def montrer_dehors(self):
        """Ce qui lui est ouvert hors de son dossier : Internet, et les logiciels prêtés."""
        libres = dehors.sans_redemander()
        hors_ligne = bool(settings.get("offline_mode"))
        self.internet_note.setText(
            "Fermé tant que la case n’est pas cochée. Ensuite, quand il vous parle (jamais seul), il peut demander à "
            "chercher ou à lire une page : sa demande s’affiche sous la conversation, telle qu’elle partira, et vous "
            "répondez oui ou non. Sans réponse, c’est non. Il lit seulement : ni envoi, ni compte, ni achat, ni "
            "téléchargement, et jamais les appareils de votre maison. Ce qu’il cherche part vers "
            f"{dehors.web.moteur()} : il sait qu’il ne doit pas y mettre ce que vous lui confiez, mais c’est un "
            "petit modèle, relisez sa demande avant de dire oui."
            + (" Vous avez mis toute l’application hors ligne (onglet Connexions) : Internet lui reste fermé."
               if hors_ligne else "")
            + (" Sans redemander : " + " ; ".join("ses recherches" if c == "chercher" else c for c in libres)
               + " (sauf une adresse qu’il a écrite lui-même, et jamais si vous n’êtes pas devant l’écran)."
               if libres else ""))
        self.redemander.setVisible(bool(libres))
        pretes = dehors.logiciels()
        self.logiciels_note.setText(
            "Vous pouvez lui prêter des logiciels de ce PC. Quand il vous parle, il peut alors demander à en ouvrir "
            "un sur votre écran, avec si besoin un texte de son dossier à lui ou une œuvre de son atelier ; vous "
            "répondez oui ou non à chaque fois. Il choisit seulement lequel : il ne voit pas ce qui s’y passe et ne "
            "s’en sert pas lui-même. Les invites de commandes et les langages de programmation ne se prêtent pas."
            + (" " + self.refus_de_pret if self.refus_de_pret else ""))
        choisi = self.pretes.currentText()
        self.pretes.clear()
        self.pretes.addItems([fiche["nom"] for fiche in pretes])
        if choisi:
            self.pretes.setCurrentIndex(max(0, self.pretes.findText(choisi)))
        self.pretes.setVisible(bool(pretes))
        self.reprendre.setVisible(bool(pretes))
        self.preter.setEnabled(len(pretes) < dehors.PRETES)
        self.montrer_reflexion()
        self.montrer_livres()

    def choisir_internet(self, ouvert):
        settings.set("liberte_internet", "oui" if ouvert else "")
        self.montrer_dehors()
        self.change.emit(False)

    def tout_redemander(self):
        dehors.tout_redemander()
        self.montrer_dehors()
        self.change.emit(False)

    def choisir_logiciel(self):
        """Tibo choisit un logiciel de son PC, puis le nom sous lequel Liberté le connaîtra."""
        filtre = "Logiciels (*.exe)" if sys.platform == "win32" else "Tous les fichiers (*)"
        chemin, _ = QFileDialog.getOpenFileName(self, "Choisir un logiciel à lui prêter", "", filtre)
        if not chemin:
            return
        nom, ok = QInputDialog.getText(self, "Prêter un logiciel", "Sous quel nom Liberté le connaîtra-t-il ?",
                                       text=dehors.nom_propose(chemin))
        if ok:
            self.preter_logiciel(chemin, nom)

    def preter_logiciel(self, chemin, nom=""):
        """Prête ce logiciel à Liberté ; s'il ne se prête pas, la raison s'affiche sous la liste."""
        self.refus_de_pret = dehors.preter(chemin, nom)
        self.montrer_dehors()
        if not self.refus_de_pret:
            self.pretes.setCurrentIndex(self.pretes.count() - 1)
            self.change.emit(False)

    def reprendre_logiciel(self):
        if self.pretes.currentText():
            self.refus_de_pret = ""
            dehors.reprendre(self.pretes.currentText())
            self.montrer_dehors()
            self.change.emit(False)

    def choisir_ecole(self, ouverte):
        settings.set("liberte_ecole", "" if ouverte else "non")
        self.change.emit(False)

    def ouvrir_propositions(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.maison.chemin / "propositions.txt")))

    def ouvrir_carnet(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.maison.chemin / "carnet.txt")))

    def ouvrir_bibliotheque(self):
        try:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.maison.bibliotheque())))
        except OSError as erreur:
            self.livres_note.setText(f"Sa bibliothèque ne s’ouvre pas : {erreur}")

    def arreter(self):
        if self.telechargement is not None:
            self.telechargement.stop()
